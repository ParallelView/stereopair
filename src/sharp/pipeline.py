"""Shared SHARP prediction and rendering for the web app and ComfyUI."""

import logging
import os
import re
from contextlib import nullcontext
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont

from sharp.models import PredictorParams, create_predictor
from sharp.utils.device import translate_memory_errors
from sharp.utils.gaussians import (
    Gaussians3D, GaussiansWithCovariances, SceneMetaData, apply_transform,
    transform_covariances,
)
from sharp.video_processing import H264_OPTIONS

LOGGER = logging.getLogger(__name__)

DEFAULT_MODEL_URL = "https://ml-site.cdn-apple.com/models/sharp/sharp_2572gikvuh.pt"
STEREO_SWEEP_PERCENTAGES = (100, 300, 600, 900, 1200, 1600)
# Default for the farthest screen plane, as a multiple of the nearest depth in the scene.
NEAR_LIMIT = 2.5
VIDEO_PREDICTION_MODES = {
    "standard": (1536, True, 35),
    "mixed": (1536, True, 35),
    "fewer_tiles": (1536, False, 21),
    "compact": (768, False, 6),
    "draft": (384, False, 3),
}


def load_predictor(device: torch.device, checkpoint_path: str | Path | None = None):
    """Load SHARP for a device, and download the default checkpoint if no path is given.

    Apple GPUs use MLX, which reaches matrix hardware that PyTorch does not.
    """
    if checkpoint_path is None:
        checkpoint_path = Path(torch.hub.get_dir(), "checkpoints", Path(DEFAULT_MODEL_URL).name)
        if not checkpoint_path.exists():
            LOGGER.info("Downloading the default model from %s", DEFAULT_MODEL_URL)
            checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
            torch.hub.download_url_to_file(DEFAULT_MODEL_URL, str(checkpoint_path))
    if device.type == "mps":
        try:
            from sharp.models.mlx_predictor import MLXPredictor
        except ImportError:
            LOGGER.warning("MLX is not installed. Using PyTorch, which is slower on Apple GPUs.")
        else:
            return MLXPredictor.from_checkpoint(checkpoint_path)

    model = create_predictor(PredictorParams())
    model.load_state_dict(torch.load(checkpoint_path, weights_only=True, map_location=device))
    return model.eval().to(device)


def queue_prediction(
    model, image: np.ndarray, f_px: float, *, use_bf16=False, fewer_tiles=False,
    prediction_size=1536,
):
    """Start predicting one image in the background, if the model supports it.

    Pass the result to `predict_images` with the same settings.
    """
    if not hasattr(model, "submit"):
        return None
    from sharp.models.mlx_predictor import PredictionOptions

    # Weights are always 16-bit here. BF16 depth only helps below full resolution.
    options = PredictionOptions(prediction_size, not fewer_tiles, use_bf16 and prediction_size < 1536)
    return model.submit(image, f_px / image.shape[1], options)


@torch.no_grad()
def predict_images(
    model, images: np.ndarray, f_px: float, device: torch.device, direct_covariances=False,
    *, use_bf16=False, fewer_tiles=False, prediction_size=1536, queued=None,
) -> Gaussians3D | GaussiansWithCovariances:
    """Predict a batch with shared source dimensions and focal length.

    `queued` optionally holds one `queue_prediction` result per image.
    """
    settings = {
        "use_bf16": use_bf16, "fewer_tiles": fewer_tiles, "prediction_size": prediction_size,
    }
    _, height, width, _ = images.shape
    if hasattr(model, "submit"):
        # Queue what is missing, and retry predictions that failed before this call.
        queued = [
            queue_prediction(model, image, f_px, **settings)
            if item is None or (item.done() and item.exception()) else item
            for image, item in zip(images, queued or [None] * len(images))
        ]
        with translate_memory_errors():
            values = torch.stack([torch.from_numpy(item.result()).to(device) for item in queued])
        gaussians_ndc = Gaussians3D(
            values[..., :3], values[..., 3:6], values[..., 6:10], values[..., 10:13],
            values[..., 13],
        )
    else:
        gaussians_ndc = _predict_with_torch(model, images, f_px, device, **settings)

    # Centered intrinsics and an identity camera give a diagonal unprojection.
    # Its analytic inverse avoids a CUDA synchronization for a 4x4 matrix solve.
    transform = gaussians_ndc.mean_vectors.new_tensor([
        [width / (2 * f_px), 0, 0, 0],
        [0, height / (2 * f_px), 0, 0],
        [0, 0, 1, 0],
    ])
    if direct_covariances:
        return transform_covariances(gaussians_ndc, transform)
    return apply_transform(gaussians_ndc, transform)


def _predict_with_torch(model, images, f_px, device, *, use_bf16, fewer_tiles, prediction_size):
    internal_shape = (prediction_size, prediction_size)
    image_pt = torch.from_numpy(images).to(device).permute(0, 3, 1, 2).float() / 255.0
    count, _, _, width = image_pt.shape
    disparity_factor = image_pt.new_full((count,), f_px / width)

    image_resized = F.interpolate(
        image_pt, size=internal_shape, mode="bilinear", align_corners=True
    )
    precision = torch.autocast(device.type, dtype=torch.bfloat16) if use_bf16 else nullcontext()
    if fewer_tiles:
        encoder = model.monodepth_model.monodepth_predictor.encoder
        previous_overlap = encoder.use_patch_overlap
        previous_reduction = encoder.pyramid_reduction
        encoder.use_patch_overlap = False
        encoder.pyramid_reduction = model.internal_resolution() // prediction_size
    try:
        with translate_memory_errors(), precision:
            gaussians_ndc = model(image_resized, disparity_factor)
    finally:
        if fewer_tiles:
            encoder.use_patch_overlap = previous_overlap
            encoder.pyramid_reduction = previous_reduction

    if use_bf16:
        gaussians_ndc = Gaussians3D(*(value.float() for value in gaussians_ndc))
    return gaussians_ndc


def predict_image(
    model, image: np.ndarray, f_px: float, device: torch.device, direct_covariances=False,
) -> Gaussians3D | GaussiansWithCovariances:
    return predict_images(model, image[None].copy(), f_px, device, direct_covariances)


@torch.no_grad()
def render_novel_views(
    gaussians: Gaussians3D | GaussiansWithCovariances,
    metadata: SceneMetaData,
    depth_strength: float,
    stereo: bool,
    renderer,
    *, color_only=False, cross_eyed=False, near_limit=NEAR_LIMIT,
):
    """Render one shifted camera, or a stereo pair with the left eye first (last if cross-eyed)."""

    width, height = metadata.resolution_px
    focal = metadata.focal_length_px
    points = gaussians.mean_vectors
    depth = points[0, ::64, 2]
    depth = depth[torch.isfinite(depth) & (depth > 0)]
    if depth.numel() == 0:
        raise ValueError("The scene has no visible depth for stereo rendering.")

    # Shift the principal points to align the views at the median scene depth. When a distant
    # background holds the median, a close subject would split far apart, so stay near the subject.
    nearest = torch.quantile(depth.float(), 0.02)
    screen_depth = torch.minimum(depth.median(), near_limit * nearest)
    eye_shift_px = 0.005 * width * depth_strength
    half_baseline = screen_depth * eye_shift_px / focal
    intrinsics = points.new_tensor([
        [focal, 0, (width - 1) / 2, 0],
        [0, focal, (height - 1) / 2, 0],
        [0, 0, 1, 0],
        [0, 0, 0, 1],
    ])
    cameras = []
    pair = (1, -1) if cross_eyed else (-1, 1)
    for eye in (pair if stereo else (1,)):
        extrinsics = torch.eye(4, device=points.device, dtype=points.dtype)
        extrinsics[0, 3] = -eye * half_baseline
        eye_intrinsics = intrinsics.clone()
        eye_intrinsics[0, 2] += eye * eye_shift_px
        cameras.append((extrinsics, eye_intrinsics))

    if color_only:
        extrinsics, intrinsics = zip(*cameras)
        colors = renderer.render_color_views(
            gaussians, torch.stack(extrinsics), torch.stack(intrinsics), width, height
        )
    else:
        colors = (
            renderer(gaussians, extrinsics[None], intrinsics[None], width, height).color[0]
            for extrinsics, intrinsics in cameras
        )
    views = [(color.permute(1, 2, 0).clamp(0, 1) * 255).to(torch.uint8) for color in colors]

    combined = torch.cat(views, dim=1) if stereo else views[0]
    return combined.cpu().numpy()


def parse_sweep_depths(value):
    """Return unique decimal percentage labels in the order requested."""
    if value is None:
        return tuple(map(str, STEREO_SWEEP_PERCENTAGES))
    depths = []
    for part in value.split(","):
        label = part.strip().removesuffix("%").strip()
        if len(label) > 128 or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", label):
            raise ValueError("Enter comma-separated nonnegative percentages, such as 75,350.5,2000.")
        if float(label) > 3.4e38:
            raise ValueError("Depth is too large for the stereo renderer.")
        whole, dot, fraction = label.partition(".")
        label = (whole.lstrip("0") or "0") + (dot + fraction.rstrip("0") if fraction.rstrip("0") else "")
        depths.append(label)
    return tuple(dict.fromkeys(depths))


def mark_stereo_percentage(image: Image.Image, percentage: str, font):
    """Place identical screen-plane labels on both eyes of an SBS image."""
    draw = ImageDraw.Draw(image)
    text = f"{percentage}%"
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
    padding = max(2, min(image.width // 2, image.height) // 80)
    for eye_x in (0, image.width // 2):
        x, y = eye_x + padding, padding
        draw.rectangle((x, y, x + right - left + 2 * padding, y + bottom - top + 2 * padding),
                       fill="black")
        draw.text((x + padding - left, y + padding - top), text, font=font, fill="white")


def write_stereo_sweep(gaussians, metadata, depths, output, progress=None):
    """Save a ZIP of labeled, left-eye-first stereo images."""
    from sharp.utils.gsplat import GSplatRenderer

    renderer = GSplatRenderer(color_space=metadata.color_space)
    font = ImageFont.load_default(size=max(8, round(min(metadata.resolution_px) * 0.05)))
    with ZipFile(output, "w") as archive:
        for index, percentage in enumerate(depths):
            if progress is not None:
                progress(index, len(depths))
            views = render_novel_views(gaussians, metadata, float(percentage) / 100, True, renderer)
            image = Image.fromarray(views)
            mark_stereo_percentage(image, percentage, font)
            with BytesIO() as encoded:
                image.save(encoded, format="PNG")
                archive.writestr(f"{percentage}% - Stereo.png", encoded.getvalue())
    if progress is not None:
        progress(len(depths), len(depths))


@torch.no_grad()
def write_orbit_video(
    gaussians: Gaussians3D, metadata: SceneMetaData, output_path: Path, progress=None,
):
    """Render the web app's 30 fps camera trajectory to MP4."""
    import imageio.v2 as iio

    from sharp.utils import camera, gsplat

    width, height = metadata.resolution_px
    focal = metadata.focal_length_px
    device = gaussians.mean_vectors.device
    intrinsics = torch.tensor([
        [focal, 0, (width - 1) / 2.0, 0],
        [0, focal, (height - 1) / 2.0, 0],
        [0, 0, 1, 0],
        [0, 0, 0, 1],
    ], device=device, dtype=torch.float32)
    camera_model = camera.create_camera_model(gaussians, intrinsics, resolution_px=(width, height))
    trajectory = camera.create_eye_trajectory(
        gaussians, camera.TrajectoryParams(), resolution_px=(width, height), f_px=focal,
    )
    renderer = gsplat.GSplatRenderer(color_space=metadata.color_space)

    output_path.parent.mkdir(exist_ok=True, parents=True)
    options = {}
    if os.environ.get("IMAGEIO_FFMPEG_EXE"):
        # The desktop app's FFmpeg has hardware encoders only.
        codec, *parameters = H264_OPTIONS[1:]
        options = {"codec": codec, "output_params": parameters, "quality": None}
    with iio.get_writer(str(output_path), fps=30, **options) as writer:
        for index, eye_position in enumerate(trajectory):
            if progress is not None:
                progress(index, len(trajectory))
            info = camera_model.compute(eye_position)
            rendering = renderer(
                gaussians, info.extrinsics[None].to(device), info.intrinsics[None].to(device),
                info.width, info.height,
            )
            color = (rendering.color[0].permute(1, 2, 0).clamp(0, 1) * 255).to(torch.uint8)
            writer.append_data(color.cpu().numpy())
    if progress is not None:
        progress(len(trajectory), len(trajectory))

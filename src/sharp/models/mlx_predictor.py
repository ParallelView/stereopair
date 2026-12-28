"""SHARP inference for Apple GPUs, written with MLX.

This runs the same network and checkpoint as `RGBGaussianPredictor`, arranged so that most of
the work reaches the GPU's matrix hardware:

- Stride-2 transposed convolutions and wide 3x3 convolutions run as matrix products.
- Adjacent linear layers are merged into one weight matrix when the model loads.
- Reduced resolutions encode each distinct image tile once. The PyTorch path also encodes
  enlarged low-resolution copies of tiles that it has already seen.
"""

from __future__ import annotations

import math
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

import mlx.core as mx
import mlx.nn as nn
import numpy as np
import torch

TILE = 384
GRID = TILE // 16
HEADS = 16
FEATURE_BLOCKS = (5, 11)
MONODEPTH = "monodepth_model.monodepth_predictor."
ENCODER = MONODEPTH + "encoder."
# Unused at inference: the ViT classifiers and the ground-truth depth alignment.
UNUSED = ("depth_alignment.", ENCODER + "patch_encoder.head.", ENCODER + "image_encoder.head.")
# Matrix products beat the convolution kernels from about this many input channels.
WIDE_CHANNELS = 512
# MLX uses its fast Winograd kernels only when both channel counts are large enough.
WINOGRAD_CHANNELS = 128


class PredictionOptions(NamedTuple):
    """Settings that select one compiled network."""

    size: int = 1536
    overlap: bool = True
    # Run the depth head in BF16, as PyTorch's autocast does. Its rounding offsets the two
    # Gaussian layers slightly, which measurably improves renders below full resolution.
    bf16_depth: bool = False


# Weight conversion ----------------------------------------------------------------------------


def _upsample_matrix(weight):
    """Express a stride-2, 2x2 transposed convolution as a matrix: in -> 2 x 2 x out."""
    return weight.permute(0, 2, 3, 1).flatten(1)


def _compose(first, second_upsample):
    """Merge a 1x1 convolution (out, in) with a following 2x2 upsampling."""
    return first.flatten(1).T @ _upsample_matrix(second_upsample)


def _merge_upsample_conv(up, up_bias, conv, conv_bias):
    """Merge a 2x2 upsampling (in, 4 * mid) with the 3x3 convolution (out, mid, 3, 3) after it.

    Each output pixel sees 3x3 upsampled pixels, which come from at most 2x2 source pixels. The
    pair therefore equals one 3x3 convolution with 4 * out channels at the source resolution.
    The upsampling bias is not present in the convolution's zero padding, so the merged bias
    depends on whether a pixel is on the border: rows and columns of a 3 x 3 table.
    """
    outputs, middle = conv.shape[:2]
    up = up.reshape(len(up), 2, 2, middle)
    weight = up.new_zeros(2, 2, outputs, 3, 3, len(up))
    bias = up.new_zeros(3, 3, 2, 2, outputs)
    for a in range(2):
        for b in range(2):
            for i in range(3):
                for j in range(3):
                    y, x = a + i - 1, b + j - 1  # Position in the upsampled image.
                    row, column = y // 2 + 1, x // 2 + 1
                    kernel = conv[:, :, i, j]
                    weight[a, b, :, row, column] += kernel @ up[:, y % 2, x % 2].T
                    inside = up.new_ones(3, 3)
                    if row != 1:
                        inside[row] = 0
                    if column != 1:
                        inside[:, column] = 0
                    bias[:, :, a, b] += inside[..., None] * (kernel @ up_bias)
    return weight.flatten(0, 2), (bias + conv_bias).flatten(2)


def _convert_weights(state: dict[str, torch.Tensor]) -> dict[str, torch.Tensor]:
    """Rearrange a SHARP checkpoint into channel-last, merged weights."""
    state = {k: v.float() for k, v in state.items() if not k.startswith(UNUSED)}
    out = {}

    for name in ("patch_encoder", "image_encoder"):
        prefix = f"{ENCODER}{name}."
        # A 16x16, stride-16 convolution is a matrix product on flattened patches.
        out[f"{name}.embed"] = state[prefix + "patch_embed.proj.weight"].permute(0, 2, 3, 1).flatten(1).T
        out[f"{name}.embed_bias"] = state[prefix + "patch_embed.proj.bias"]
        out[f"{name}.cls"] = state[prefix + "cls_token"]
        out[f"{name}.pos"] = state[prefix + "pos_embed"]
        out[f"{name}.norm.w"] = state[prefix + "norm.weight"]
        out[f"{name}.norm.b"] = state[prefix + "norm.bias"]
        for i in range(24):
            block, short = f"{prefix}blocks.{i}.", f"{name}.{i}."
            for norm in ("norm1", "norm2"):
                out[f"{short}{norm}.w"] = state[f"{block}{norm}.weight"]
                out[f"{short}{norm}.b"] = state[f"{block}{norm}.bias"]
            # The layer scales multiply linear outputs, so fold them into those weights.
            for layer, scale in (("attn.qkv", None), ("attn.proj", "ls1"), ("mlp.fc1", None),
                                 ("mlp.fc2", "ls2")):
                gamma = 1.0 if scale is None else state[f"{block}{scale}.gamma"]
                out[f"{short}{layer}.w"] = state[f"{block}{layer}.weight"].T * gamma
                out[f"{short}{layer}.b"] = state[f"{block}{layer}.bias"] * gamma

    for name in ("upsample_latent0", "upsample_latent1", "upsample0", "upsample1"):
        out[f"{name}.0"] = _compose(
            state[f"{ENCODER}{name}.0.weight"], state[f"{ENCODER}{name}.1.weight"]
        )
        for i in (2, 3):
            if (key := f"{ENCODER}{name}.{i}.weight") in state:
                out[f"{name}.{i - 1}"] = _upsample_matrix(state[key])

    # fuse_lowres is linear in both of its upsampled inputs.
    fuse = state[ENCODER + "fuse_lowres.weight"].flatten(1)
    fuse_patch, fuse_image = fuse.T.split(1024)
    patch = _compose(state[ENCODER + "upsample2.0.weight"], state[ENCODER + "upsample2.1.weight"])
    image = _upsample_matrix(state[ENCODER + "upsample_lowres.weight"])
    out["low.patch"] = (patch.reshape(1024, 4, 1024) @ fuse_patch).flatten(1)
    out["low.image"] = (image.reshape(1024, 4, 1024) @ fuse_image).flatten(1)
    out["low.b"] = (
        state[ENCODER + "upsample_lowres.bias"] @ fuse_image + state[ENCODER + "fuse_lowres.bias"]
    )

    def conv(target, source):
        out[f"{target}.w"] = state[f"{source}.weight"].permute(0, 2, 3, 1)
        if f"{source}.bias" in state:
            out[f"{target}.b"] = state[f"{source}.bias"]

    def dense(target, source):
        out[f"{target}.w"] = state[f"{source}.weight"].flatten(1).T
        if f"{source}.bias" in state:
            out[f"{target}.b"] = state[f"{source}.bias"]

    def fusion(target, source):
        for resnet in ("resnet1", "resnet2"):
            for layer in (1, 3):
                key = f"{source}.{resnet}.residual.{layer}"
                if f"{key}.weight" in state:
                    conv(f"{target}.{resnet}.{layer}", key)
        project = state[f"{source}.out_conv.weight"].flatten(1).T
        if f"{source}.deconv.weight" in state:
            up = _upsample_matrix(state[f"{source}.deconv.weight"])
            project = (up.reshape(len(up), 4, -1) @ project).flatten(1)
        out[f"{target}.out.w"] = project
        out[f"{target}.out.b"] = state[f"{source}.out_conv.bias"]

    decoders = {"depth": MONODEPTH + "decoder", "feature": "feature_model.decoder"}
    for target, source in decoders.items():
        for level in range(5):
            fusion(f"{target}.{level}", f"{source}.fusions.{level}")
    dense("feature.in0", "feature_model.decoder.convs.0")
    # Both decoders filter the same encodings, so each level needs only one convolution.
    for level in range(1, 5):
        out[f"in{level}.w"] = torch.cat([
            state[f"{source}.convs.{level}.weight"] for source in decoders.values()
        ]).permute(0, 2, 3, 1)

    conv("head.0", MONODEPTH + "head.0")
    out["head.2.w"], out["head.2.b"] = _merge_upsample_conv(
        _upsample_matrix(state[MONODEPTH + "head.1.weight"]), state[MONODEPTH + "head.1.bias"],
        state[MONODEPTH + "head.2.weight"], state[MONODEPTH + "head.2.bias"],
    )
    dense("head.4", MONODEPTH + "head.4")

    skip = "feature_model.image_encoder.conv"
    out["skip.w"] = state[f"{skip}.weight"].permute(0, 2, 3, 1).flatten(1).T
    out["skip.b"] = state[f"{skip}.bias"]
    fusion("fusion", "feature_model.fusion")
    for head in ("texture", "geometry"):
        for block in (0, 1):
            for layer in (0, 3):
                source = f"feature_model.{head}_head.{block}.residual.{layer}"
                out[f"{head}.{block}.{layer}.w"] = state[f"{source}.weight"]
                out[f"{head}.{block}.{layer}.b"] = state[f"{source}.bias"]
            for layer in (2, 5):
                conv(f"{head}.{block}.{layer}", f"feature_model.{head}_head.{block}.residual.{layer}")
        dense(f"{head}.3", f"feature_model.{head}_head.3")
        dense(f"{head}.out", f"prediction_head.{head}_prediction_head")
    return out


# Layers. Images use the layout batch x height x width x channels. ------------------------------


def _affine(x, weight, bias=None):
    return x @ weight if bias is None else mx.addmm(bias, x, weight)


def _conv3x3(x, weight, bias=None):
    channels = x.shape[-1]
    if channels >= WIDE_CHANNELS:
        height, width = x.shape[1:3]
        padded = mx.pad(x, ((0, 0), (1, 1), (1, 1), (0, 0)))
        neighbors = mx.concatenate(
            [padded[:, i:i + height, j:j + width] for i in range(3) for j in range(3)], axis=-1
        )
        return _affine(neighbors, weight.reshape(len(weight), -1).T, bias)
    outputs = len(weight)
    extra_in, extra_out = (max(0, WINOGRAD_CHANNELS - n) for n in (channels, outputs))
    if extra_in:
        x = mx.pad(x, ((0, 0), (0, 0), (0, 0), (0, extra_in)))
    if extra_in or extra_out:
        weight = mx.pad(weight, ((0, extra_out), (0, 0), (0, 0), (0, extra_in)))
    x = mx.conv2d(x, weight, padding=1)
    if extra_out:
        x = x[..., :outputs]
    return x if bias is None else x + bias


def _upsample(x, weight, bias=None):
    """Apply a matrix with 2 x 2 x out columns and arrange the results as pixels."""
    x = _shuffle(x @ weight)
    return x if bias is None else x + bias


def _shuffle(x):
    batch, height, width, _ = x.shape
    x = x.reshape(batch, height, width, 2, 2, -1)
    return x.transpose(0, 1, 3, 2, 4, 5).reshape(batch, 2 * height, 2 * width, -1)


def _blocks(x, size):
    """Split an image into non-overlapping size x size blocks: B x H x W x size x size x C."""
    batch, height, width, channels = x.shape
    x = x.reshape(batch, height // size, size, width // size, size, channels)
    return x.transpose(0, 1, 3, 2, 4, 5)


def _pool(x, size):
    return x if size == 1 else _blocks(x, size).mean(axis=(3, 4))


def _group_norm(x, weight, bias, groups=8):
    batch, height, width, channels = x.shape
    x = x.reshape(batch, height * width, groups, -1).transpose(0, 2, 1, 3)
    shape = x.shape
    x = mx.fast.layer_norm(x.reshape(batch, groups, -1), None, None, 1e-5)
    x = x.reshape(shape).transpose(0, 2, 1, 3).reshape(batch, height, width, channels)
    return x * weight + bias


def _resize(x, height, width, align_corners=False):
    """Resize bilinearly with the sampling positions that PyTorch uses."""
    for axis, target in ((1, height), (2, width)):
        source = x.shape[axis]
        if source == target:
            continue
        if align_corners:
            position = np.arange(target) * ((source - 1) / max(1, target - 1))
        else:
            position = (np.arange(target) + 0.5) * (source / target) - 0.5
        position = np.clip(position, 0, source - 1)
        low = np.floor(position).astype(np.int32)
        high = np.minimum(low + 1, source - 1)
        fraction = mx.array((position - low).astype(np.float32))
        fraction = fraction.reshape([-1 if i == axis else 1 for i in range(4)])
        first = mx.take(x, mx.array(low), axis=axis)
        x = first + (mx.take(x, mx.array(high), axis=axis) - first) * fraction
    return x


def _split(x, overlap):
    stride = round(TILE * (1 - overlap))
    starts = range(0, x.shape[1] - TILE + 1, stride)
    return [x[:, j:j + TILE, i:i + TILE] for j in starts for i in starts]


def _merge(tiles, padding):
    steps = math.isqrt(len(tiles))
    rows = []
    for j in range(steps):
        row = []
        for i in range(steps):
            top, left = (padding if k else 0 for k in (j, i))
            bottom, right = (GRID - padding if k < steps - 1 else GRID for k in (j, i))
            row.append(tiles[j * steps + i:j * steps + i + 1, top:bottom, left:right])
        rows.append(mx.concatenate(row, axis=2))
    return mx.concatenate(rows, axis=1)


def _to_linear_rgb(x):
    return mx.where(x <= 0.04045, x / 12.92, ((mx.maximum(x, 0.04045) + 0.055) / 1.055) ** 2.4)


def _logit(x):
    return mx.log(x / (1 - x))


# Network --------------------------------------------------------------------------------------


class MLXPredictor:
    """Run SHARP on the Apple GPU. One worker thread owns every MLX operation."""

    def __init__(self, state_dict: dict[str, torch.Tensor]) -> None:
        """Convert a PyTorch SHARP checkpoint to half precision."""
        self._worker = ThreadPoolExecutor(1, thread_name_prefix="sharp-mlx")
        self._compiled = {}
        self._weights = {}
        self._last_options = None
        self._worker.submit(self._load, state_dict).result()

    @classmethod
    def from_checkpoint(cls, path: Path) -> MLXPredictor:
        """Load a checkpoint without copying it to the GPU in full precision."""
        return cls(torch.load(path, weights_only=True, map_location="cpu", mmap=True))

    def _load(self, state_dict):
        # Share memory with PyTorch's renderer and the system instead of swapping.
        working_set = mx.device_info()["max_recommended_working_set_size"]
        mx.set_memory_limit(working_set)
        mx.set_cache_limit(working_set // 3)
        with torch.no_grad():
            for name, value in _convert_weights(state_dict).items():
                # Distant depths are sensitive to rounding, so round the depth head only once.
                dtype = mx.float32 if name.startswith("head.") else mx.float16
                self._weights[name] = mx.array(value.contiguous().numpy()).astype(dtype)
                mx.eval(self._weights[name])

    def close(self) -> None:
        """Release the weights and cached buffers."""
        def release():
            self._compiled.clear()
            self._weights.clear()
            mx.clear_cache()

        self._worker.submit(release).result()
        self._worker.shutdown()

    def submit(self, image: np.ndarray, disparity_factor: float, options: PredictionOptions) -> Future:
        """Queue one uint8 RGB image. The result is an N x 14 float32 array.

        Columns are the mean (3), singular values (3), quaternion (4), color (3), and opacity.
        """
        return self._worker.submit(self._predict, image, disparity_factor, options)

    def _predict(self, image, disparity_factor, options):
        if options != self._last_options:
            mx.clear_cache()  # Buffers rarely fit another resolution.
            self._last_options = options
        if options not in self._compiled:
            self._compiled[options] = mx.compile(
                lambda pixels, factor: self._forward(pixels, factor, options)
            )
        output = self._compiled[options](mx.array(image), mx.array(disparity_factor, mx.float32))
        mx.eval(output)
        return np.array(output, copy=False)

    def _vit(self, name, x):
        w = self._weights
        batch = len(x)
        x = _blocks(x, 16).reshape(batch, GRID * GRID, -1).astype(mx.float16)
        x = _affine(x, w[f"{name}.embed"], w[f"{name}.embed_bias"])
        cls = mx.broadcast_to(w[f"{name}.cls"], (batch, 1, x.shape[-1]))
        x = mx.concatenate([cls, x], axis=1) + w[f"{name}.pos"]
        count, dim = x.shape[1:]
        features = []

        def spatial(value):
            return value[:, 1:].reshape(batch, GRID, GRID, dim)

        for i in range(24):
            p = f"{name}.{i}."
            y = mx.fast.layer_norm(x, w[p + "norm1.w"], w[p + "norm1.b"], 1e-6)
            y = _affine(y, w[p + "attn.qkv.w"], w[p + "attn.qkv.b"])
            y = y.reshape(batch, count, 3 * HEADS, -1).transpose(0, 2, 1, 3)
            query, key, value = mx.split(y, 3, axis=1)
            y = mx.fast.scaled_dot_product_attention(
                query, key, value, scale=(dim // HEADS) ** -0.5
            )
            y = y.transpose(0, 2, 1, 3).reshape(batch, count, dim)
            x = x + _affine(y, w[p + "attn.proj.w"], w[p + "attn.proj.b"])
            y = mx.fast.layer_norm(x, w[p + "norm2.w"], w[p + "norm2.b"], 1e-6)
            y = nn.gelu(_affine(y, w[p + "mlp.fc1.w"], w[p + "mlp.fc1.b"]))
            x = x + _affine(y, w[p + "mlp.fc2.w"], w[p + "mlp.fc2.b"])
            if i in FEATURE_BLOCKS:
                features.append(spatial(x))
        x = mx.fast.layer_norm(x, w[f"{name}.norm.w"], w[f"{name}.norm.b"], 1e-6)
        return spatial(x), features

    def _encode(self, x, options):
        """Encode an image pyramid into five feature levels."""
        w = self._weights
        size = options.size
        reduction = 1536 // size
        low = _resize(x, size // 4, size // 4)
        if reduction > 1:
            low = _resize(low, TILE, TILE)
        high_tiles = _split(x, 0.25 if options.overlap else 0.0)
        tiles = list(high_tiles)
        if size >= 2 * TILE:
            tiles += _split(_resize(x, size // 2, size // 2), 0.5 if options.overlap else 0.0)
        if reduction == 1:
            tiles.append(low)
        encoded, features = self._vit("patch_encoder", mx.concatenate(tiles))
        low_encoded, _ = self._vit("image_encoder", low)

        count = len(high_tiles)
        padding = 3 if options.overlap else 0
        latent0, latent1 = (_merge(value[:count], padding) for value in features)
        high = _merge(encoded[:count], padding)
        # In reduced modes, the last tile already covers the whole image.
        whole = encoded[-1:]
        if reduction == 1:
            middle = _merge(encoded[count:-1], 2 * padding)
        else:
            middle = _pool(whole, reduction // 2)

        for i in range(3):
            latent0 = _upsample(latent0, w[f"upsample_latent0.{i}"])
        for i in range(2):
            latent1 = _upsample(latent1, w[f"upsample_latent1.{i}"])
        lowest = _upsample(_pool(whole, reduction), w["low.patch"])
        lowest = lowest + _upsample(_pool(low_encoded, reduction), w["low.image"], w["low.b"])
        return [
            latent0, latent1, _upsample(high, w["upsample0.0"]), _upsample(middle, w["upsample1.0"]),
            lowest,
        ]

    def _residual(self, name, x):
        w = self._weights
        y = _conv3x3(nn.relu(x), w[f"{name}.1.w"], w[f"{name}.1.b"])
        return x + _conv3x3(nn.relu(y), w[f"{name}.3.w"], w[f"{name}.3.b"])

    def _fuse(self, name, x, skip=None, upsample=True):
        w = self._weights
        if skip is not None:
            x = x + self._residual(f"{name}.resnet1", skip)
        x = self._residual(f"{name}.resnet2", x)
        return (_upsample if upsample else _affine)(x, w[f"{name}.out.w"], w[f"{name}.out.b"])

    def _decode(self, name, levels):
        x = self._fuse(f"{name}.4", levels[4])
        for level in range(3, -1, -1):
            x = self._fuse(f"{name}.{level}", x, levels[level], upsample=level > 0)
        return x

    def _head(self, name, x):
        w = self._weights
        for block in (0, 1):
            y = x
            for norm, conv in ((0, 2), (3, 5)):
                p = f"{name}.{block}."
                y = nn.relu(_group_norm(y, w[f"{p}{norm}.w"], w[f"{p}{norm}.b"]))
                y = _conv3x3(y, w[f"{p}{conv}.w"], w[f"{p}{conv}.b"])
            x = x + y
        x = nn.relu(_affine(nn.relu(x), w[f"{name}.3.w"], w[f"{name}.3.b"]))
        return _affine(x, w[f"{name}.out.w"], w[f"{name}.out.b"]).astype(mx.float32)

    def _forward(self, pixels, disparity_factor, options):
        w = self._weights
        image = _resize(pixels[None].astype(mx.float32) / 255, options.size, options.size, True)
        encodings = self._encode(2 * image - 1, options)

        depth_levels, feature_levels = [encodings[0]], [_affine(encodings[0], w["feature.in0.w"])]
        for level in range(1, 5):
            both = _conv3x3(encodings[level], w[f"in{level}.w"])
            depth_levels.append(both[..., :256])
            feature_levels.append(both[..., 256:])

        x = self._decode("depth", depth_levels)
        precision = mx.bfloat16 if options.bf16_depth else mx.float16
        x = x.astype(precision)
        head = {key: w[key].astype(precision) for key in w if key.startswith("head.")}
        x = _conv3x3(x, head["head.0.w"], head["head.0.b"])
        edge = mx.array([0] + [1] * (x.shape[1] - 2) + [2])
        x = _conv3x3(x, head["head.2.w"]) + head["head.2.b"][edge][:, edge]
        x = nn.relu(_shuffle(x))
        x, weight, bias = (
            value.astype(precision).astype(mx.float32)
            if options.bf16_depth else value.astype(mx.float32)
            for value in (x, w["head.4.w"], w["head.4.b"])
        )
        # Small disparities are differences of large terms. The M5's neural accelerators round
        # even 32-bit matrix products, so add the terms (inputs x two depth layers) directly.
        disparity = nn.relu((x[..., None] * weight).sum(axis=-2) + bias)

        # Normalize depth so that the nearest point is at 1.
        depth = disparity_factor / mx.clip(disparity, 1e-4, 1e4)
        scale = 1 / (depth.min() + 1e-6)
        disparity = 1 / mx.minimum(depth * scale, 100.0)

        x = _blocks(2 * mx.concatenate([image, disparity], axis=-1) - 1, 2)
        x = _affine(x.flatten(3).astype(mx.float16), w["skip.w"], w["skip.b"])
        x = self._fuse("fusion", self._decode("feature", feature_levels), x, upsample=False)
        geometry = self._head("geometry", x)
        texture = self._head("texture", x)
        return self._compose(image, disparity, geometry, texture, scale)

    @staticmethod
    def _compose(image, disparity, geometry, texture, scale):
        """Add the predicted deltas to one base Gaussian per 2x2 pixels and layer."""
        side = image.shape[1] // 2

        def layers(x):  # 1 x H x W x (C * layers) -> layers x H x W x C
            return x.reshape(side, side, -1, 2).transpose(3, 0, 1, 2)

        geometry, texture = layers(geometry), layers(texture)
        base = _blocks(disparity, 2).max(axis=(3, 4))[0].transpose(2, 0, 1)[..., None]
        grid = (mx.arange(side, dtype=mx.float32) + 0.5) * (2 / side) - 1
        x = grid[None, None, :, None] + 0.001 * geometry[..., :1]
        y = grid[None, :, None, None] + 0.001 * geometry[..., 1:2]
        # softplus(inverse_softplus(base) + delta), written with expm1 for accuracy.
        base = mx.maximum(base, 1e-6)
        inverse = base + mx.log(-mx.expm1(-base)) + 0.001 * geometry[..., 2:3]
        z = 1 / (mx.logaddexp(inverse, mx.array(0.0)) + 1e-3)

        # A zero delta gives a scale factor of 1 with unit slope.
        max_scale = 10.0
        slope, offset = max_scale / (max_scale - 1), -math.log(max_scale - 1)
        size = 2 / side * z * max_scale * mx.sigmoid(slope * texture[..., :3] + offset)
        quaternions = texture[..., 3:7] + mx.array([1.0, 0.0, 0.0, 0.0])
        color = mx.clip(_pool(image, 2), 0.01, 0.99)
        color = _to_linear_rgb(mx.sigmoid(_logit(color) + 0.1 * texture[..., 7:10]))
        opacity = mx.sigmoid(texture[..., 10:])  # The base opacity is 0.5, whose logit is 0.
        gaussians = [mx.concatenate([x * z, y * z, z], axis=-1) / scale, size / scale,
                     quaternions, color, opacity]
        return mx.concatenate(gaussians, axis=-1).reshape(-1, 14)

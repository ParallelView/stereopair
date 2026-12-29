"""Make finished pictures and GIFs small enough to upload."""

import math
from io import BytesIO
from pathlib import Path

from PIL import Image

from sharp.video_processing import (
    GIF_PALETTE_FILTER, VIDEO_INPUT_OPTIONS, ffmpeg_error, ffmpeg_process, probe_video,
)

# Decimal megabytes, so a file fits whichever way a site counts them.
REDDIT_IMAGE_BYTES = 20_000_000
REDDIT_GIF_BYTES = 100_000_000
JPEG_MAX_SIDE = 65500
JPEG_QUALITIES = (95, 90, 85)
SLOW_GIF_FPS = 12
MIN_GIF_WIDTH = 160


def shrink_image(source: Path, output: Path, limit: int):
    """Write a JPEG under `limit` bytes. Lower the quality slightly before the resolution."""
    with Image.open(source) as opened:
        image = opened.convert("RGB")
    scale = min(1, JPEG_MAX_SIDE / max(image.size))
    qualities = JPEG_QUALITIES
    while True:
        # An even width keeps the border between the eyes on a whole pixel.
        size = (max(2, round(image.width * scale / 2) * 2), max(1, round(image.height * scale)))
        resized = image if scale == 1 else image.resize(size, Image.Resampling.LANCZOS)
        for quality in qualities:
            encoded = BytesIO()
            resized.save(encoded, format="JPEG", quality=quality, subsampling=0)
            if encoded.tell() < limit:
                output.write_bytes(encoded.getbuffer())
                return
        qualities = JPEG_QUALITIES[-1:]
        scale *= min(0.95, math.sqrt(0.95 * limit / encoded.tell()))


def shrink_gif(source: Path, output: Path, limit: int):
    """Write a GIF under `limit` bytes, with the same length and fewer frames or pixels."""
    width, height, fps, _ = probe_video(source, None, gif_output=True)
    ratio = limit / source.stat().st_size
    filters = "format=rgb24,"
    if ratio < 0.6 and fps > SLOW_GIF_FPS:
        # Fewer frames look better than a very small picture.
        filters += f"fps={SLOW_GIF_FPS},"
        ratio *= float(fps) / SLOW_GIF_FPS
    scale = min(1, math.sqrt(0.85 * ratio))
    while True:
        new_width, new_height = (max(2, round(side * scale / 2) * 2) for side in (width, height))
        if new_width < min(width, MIN_GIF_WIDTH):
            raise ValueError("This GIF is too long for Reddit. Shorten it, or choose MP4.")
        command = [
            "ffmpeg", "-nostdin", "-v", "error", *VIDEO_INPUT_OPTIONS, "-i", str(source),
            "-filter_complex",
            f"[0:v]{filters}scale={new_width}:{new_height}:flags=lanczos,{GIF_PALETTE_FILTER}",
            "-fps_mode", "passthrough", "-c:v", "gif", "-loop", "0", "-f", "gif", "-y", str(output),
        ]
        with ffmpeg_process(command) as (process, errors):
            if process.wait():
                raise ffmpeg_error(errors, "Could not make this GIF smaller.")
        size = output.stat().st_size
        if size < limit:
            return
        scale *= min(0.95, math.sqrt(0.85 * limit / size))

"""Stream sampled video frames through SHARP and FFmpeg without frame files."""

import json
import math
import subprocess
import sys
import tempfile
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, suppress
from fractions import Fraction
from pathlib import Path

VIDEO_EXTENSIONS = {
    ".3gp", ".avi", ".gif", ".m4v", ".mkv", ".mov", ".mp4", ".mpeg", ".mpg",
    ".m2ts", ".mts", ".ogv", ".ts", ".webm", ".wmv",
}

if sys.platform == "darwin":
    H264_ENCODER_NAME = "Apple VideoToolbox"
    H264_OPTIONS = ["-c:v", "h264_videotoolbox", "-q:v", "65", "-allow_sw", "1", "-bf", "0"]
else:
    H264_ENCODER_NAME = "NVIDIA NVENC"
    H264_OPTIONS = [
        "-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "20",
        "-bf", "0", "-rc-lookahead", "0", "-zerolatency", "1", "-delay", "0",
    ]

GIF_PALETTE_FILTER = (
    "split[frames][colors];[colors]palettegen=stats_mode=single:max_colors=128[palette];"
    "[frames][palette]paletteuse=new=1:dither=bayer:bayer_scale=4:diff_mode=rectangle"
)

# Without this, every FFmpeg run would open a console window from the Windows app.
PROCESS_OPTIONS = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}

# Frames to decode ahead of the renderer, and rendered frames that may wait for the encoder.
LOOKAHEAD_FRAMES = 2

VIDEO_INPUT_OPTIONS = [
    "-protocol_whitelist", "file",
    "-format_whitelist", "mov,matroska,avi,asf,mpeg,mpegts,mpegvideo,ogg,gif",
]


def extract_video_frame(input_path: Path, output_path: Path, seconds: float):
    """Decode one frame at the selected playback time."""
    try:
        subprocess.run(
            [
                "ffmpeg", "-nostdin", "-v", "error", "-ss", str(seconds),
                *VIDEO_INPUT_OPTIONS,
                "-i", str(input_path), "-map", "0:V:0", "-frames:v", "1",
                "-threads", "1", str(output_path),
            ],
            check=True,
            capture_output=True,
            **PROCESS_OPTIONS,
            timeout=60,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise ValueError("Could not decode this video frame.") from exc
    if not output_path.is_file():
        raise ValueError("No video frame at that time. Choose an earlier position.")


def probe_video(path: Path, requested_fps: int | None, *, gif_output=False, stereo=False):
    """Find display dimensions and a constant output rate."""
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", *VIDEO_INPUT_OPTIONS, "-select_streams", "V:0",
             "-show_streams", "-show_format", "-of", "json", str(path)],
            capture_output=True, check=True, timeout=30, **PROCESS_OPTIONS,
        )
        info = json.loads(result.stdout)
        stream = info["streams"][0]
        width, height = stream["width"], stream["height"]
        rotation = next(
            (item["rotation"] for item in stream.get("side_data_list", []) if "rotation" in item),
            0,
        )
        if rotation % 180 == 90:
            width, height = height, width

        # Keep either orientation within common hardware H.264 limits, including SBS.
        if gif_output:
            # Cap the final GIF dimensions, including both eye views for stereo.
            scale = min(1, 960 / max(width * (2 if stereo else 1), height))
        else:
            scale = min(1, 1920 / max(width, height))
        width, height = (max(2, round(size * scale / 2) * 2) for size in (width, height))

        fps = next(
            (Fraction(rate) for key in ("avg_frame_rate", "r_frame_rate")
             if (rate := stream.get(key)) and rate not in {"0", "0/0", "N/A"}),
            Fraction(30),
        )
        if requested_fps is not None:
            fps = min(fps, requested_fps)
        if gif_output:
            fps = min(fps, 20)
        duration = stream.get("duration", info.get("format", {}).get("duration"))
        duration = float(duration) if duration not in (None, "N/A") else 0
        estimated_frames = math.ceil(duration * fps) if math.isfinite(duration) and duration > 0 else None
        return width, height, fps, estimated_frames
    except (subprocess.SubprocessError, ValueError, IndexError, KeyError, ZeroDivisionError) as exc:
        raise ValueError("Could not read a video stream from the upload.") from exc


@contextmanager
def ffmpeg_process(command, **pipes):
    """Keep stderr readable and reap the process on both success and failure."""
    with tempfile.TemporaryFile() as errors:
        with subprocess.Popen(command, stderr=errors, **PROCESS_OPTIONS, **pipes) as process:
            try:
                yield process, errors
            finally:
                if process.poll() is None:
                    process.kill()
                if process.stdin is not None:
                    with suppress(BrokenPipeError):
                        process.stdin.close()


def ffmpeg_error(errors, prefix):
    errors.seek(0, 2)
    errors.seek(max(0, errors.tell() - 2000))
    detail = errors.read().decode(errors="replace").strip()
    return RuntimeError(f"{prefix} {detail}" if detail else prefix)


def wait_for_encoder_start(encoder, errors, output_path):
    """Wait for FFmpeg to write the MP4 header after opening the encoder."""
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if encoder.poll() is not None:
            raise ffmpeg_error(errors, f"{H264_ENCODER_NAME} could not start encoding.")
        if output_path.is_file() and output_path.stat().st_size > 0:
            return
        time.sleep(0.05)
    raise ffmpeg_error(errors, f"Timed out starting {H264_ENCODER_NAME}.")


def swap_eyes(input_path: Path, output_path: Path):
    """Exchange the halves of a finished side-by-side MP4 or GIF."""
    swap = ("split[a][b];[a]crop=iw/2:ih:iw/2:0[right];[b]crop=iw/2:ih:0:0[left];"
            "[right][left]hstack")
    if input_path.suffix == ".gif":
        encode = ["-filter_complex", f"[0:v]format=rgb24,{swap},{GIF_PALETTE_FILTER}",
                  "-c:v", "gif", "-loop", "0", "-f", "gif"]
    else:
        encode = ["-filter_complex", f"[0:v]{swap}[video]", "-map", "[video]", "-map", "0:a?",
                  *H264_OPTIONS, "-pix_fmt", "yuv420p", "-c:a", "copy",
                  "-movflags", "+faststart", "-f", "mp4"]
    command = ["ffmpeg", "-nostdin", "-v", "error", *VIDEO_INPUT_OPTIONS, "-i", str(input_path),
               *encode, "-fps_mode", "passthrough", "-y", str(output_path)]
    with ffmpeg_process(command) as (process, errors):
        if process.wait():
            raise ffmpeg_error(errors, "Could not swap the eye views.")


def process_video(input_path, output_path, requested_fps, stereo, render_batch, progress,
                  release_gpu_cache, get_batch_size, stop_requested, output_format="mp4",
                  prepare_frame=None):
    """Render sampled frames into an animated GIF or an H.264 video with audio.

    Decoding, rendering, and encoding overlap. `prepare_frame(frame, width, height)` runs as soon
    as a frame is decoded, and `render_batch` receives its results instead of the raw frames.
    """
    gif_output = output_format == "gif"
    width, height, fps, estimated_frames = probe_video(
        input_path, requested_fps, gif_output=gif_output, stereo=stereo
    )
    output_width = width * (2 if stereo else 1)
    ffmpeg = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-filter_threads", "1"]
    decode = [
        *ffmpeg, *VIDEO_INPUT_OPTIONS, "-i", str(input_path), "-map", "0:V:0",
        "-vf", f"fps={fps}:start_time=0:eof_action=pass,scale={width}:{height},setsar=1",
        "-pix_fmt", "rgb24", "-threads", "1", "-f", "rawvideo", "pipe:1",
    ]
    encode_input = [
        *ffmpeg, "-probesize", "32", "-analyzeduration", "0",
        "-f", "rawvideo", "-pixel_format", "rgb24",
        "-video_size", f"{output_width}x{height}", "-framerate", str(fps), "-i", "pipe:0",
    ]
    encoder_name = "GIF encoder" if gif_output else H264_ENCODER_NAME
    if gif_output:
        encode = [
            *encode_input, "-filter_complex_threads", "1", "-filter_complex",
            GIF_PALETTE_FILTER,
            "-c:v", "gif", "-loop", "0", "-f", "gif", str(output_path),
        ]
    else:
        encode = [
            *encode_input, *VIDEO_INPUT_OPTIONS, "-i", str(input_path),
            "-map", "0:v:0", "-map", "1:a:0?",
            *H264_OPTIONS, "-pix_fmt", "yuv420p", "-c:a", "aac", "-af", "apad",
            "-shortest", "-flush_packets", "1", "-movflags", "+faststart", "-f", "mp4",
            str(output_path),
        ]

    progress(0, estimated_frames)
    frames_done = 0
    stopped = False
    frame_size = width * height * 3
    def read_frame(decoder, errors):
        """Return a prepared frame in a list, or an empty list at the end of the video."""
        frame = decoder.stdout.read(frame_size)
        if not frame or stopped:
            return []
        if len(frame) != frame_size:
            raise ffmpeg_error(errors, "FFmpeg returned an incomplete video frame.")
        return [prepare_frame(frame, width, height) if prepare_frame else frame]

    # Closing the FFmpeg processes first unblocks the two pipe threads if rendering fails.
    with (
        ThreadPoolExecutor(1) as reader,
        ThreadPoolExecutor(1) as writer,
        ffmpeg_process(decode, stdout=subprocess.PIPE) as (decoder, decode_errors),
        ffmpeg_process(encode, stdin=subprocess.PIPE) as (encoder, encode_errors),
    ):
        reads, writes = deque(), deque()
        try:
            while True:
                size = 1 if not frames_done else get_batch_size()
                while len(reads) < size + LOOKAHEAD_FRAMES:
                    reads.append(reader.submit(read_frame, decoder, decode_errors))
                batch = [frame for _ in range(size) for frame in reads.popleft().result()]
                if not batch:
                    break
                rendered_batch = render_batch(batch, width, height)
                if len(rendered_batch) != len(batch):
                    raise RuntimeError("The renderer returned an unexpected number of frames.")
                for rendered in rendered_batch:
                    if len(rendered) != output_width * height * 3:
                        raise RuntimeError("The renderer returned an unexpected frame size.")
                    if not frames_done and not gif_output:
                        release_gpu_cache()
                    writes.append(writer.submit(encoder.stdin.write, rendered))
                    if not frames_done and not gif_output:
                        writes.popleft().result()
                        encoder.stdin.flush()
                        wait_for_encoder_start(encoder, encode_errors, output_path)
                    while len(writes) > LOOKAHEAD_FRAMES:
                        writes.popleft().result()
                    frames_done += 1
                progress(frames_done, estimated_frames)
                if stop_requested():
                    stopped = True
                    if decoder.poll() is None:
                        decoder.kill()
                    break
            while writes:
                writes.popleft().result()
            if decoder.wait(timeout=30) and not stopped:
                raise ffmpeg_error(decode_errors, "FFmpeg could not decode the video.")
            if not frames_done:
                raise ValueError("The upload did not contain any decodable video frames.")
            encoder.stdin.close()
            if encoder.wait(timeout=60):
                raise ffmpeg_error(encode_errors, f"{encoder_name} could not encode the output.")
        except BrokenPipeError as exc:
            raise ffmpeg_error(encode_errors, f"{encoder_name} could not encode the output.") from exc

    return frames_done, stopped

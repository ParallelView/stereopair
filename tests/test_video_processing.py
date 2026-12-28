"""Encode short clips with the platform's hardware encoder."""

import json
import shutil
import subprocess
import sys

import numpy as np
import pytest

from sharp.video_processing import process_video, swap_eyes

pytestmark = pytest.mark.skipif(
    sys.platform != "darwin" or not shutil.which("ffmpeg"), reason="Requires macOS and FFmpeg"
)


def convert(tmp_path, size, output_format="mp4", stop_after=None, stereo=True):
    source, output = tmp_path / "in.mp4", tmp_path / f"out.{output_format}"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc=size={size}:rate=10:duration=1",
         "-f", "lavfi", "-i", "sine=duration=1", "-pix_fmt", "yuv420p", str(source)], check=True,
    )
    done = 0

    def render(frames, width, height):
        nonlocal done
        done += len(frames)
        rows = [[f[i:i + width * 3] for i in range(0, len(f), width * 3)] for f in frames]
        return [b"".join(row * (2 if stereo else 1) for row in frame) for frame in rows]

    result = process_video(
        source, output, None, stereo, render, lambda *_: None, lambda: None, lambda: 4,
        lambda: stop_after is not None and done >= stop_after, output_format,
    )
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-count_frames", "-of", "json", str(output)],
        check=True, capture_output=True,
    )
    return result, json.loads(probe.stdout)["streams"]


@pytest.mark.parametrize("size,expected", [
    ("320x240", (640, 240)), ("1920x1080", (3840, 1080)), ("1080x1920", (2160, 1920)),
    ("1920x1920", (3840, 1920)),
])
def test_mp4(tmp_path, size, expected):
    (frames, stopped), streams = convert(tmp_path, size)
    video, audio = streams
    assert (frames, stopped) == (10, False)
    assert video["codec_name"] == "h264" and audio["codec_name"] == "aac"
    assert (video["width"], video["height"]) == expected
    assert int(video["nb_read_frames"]) == 10


def test_stop_saves_partial_video(tmp_path):
    (frames, stopped), streams = convert(tmp_path, "320x240", stop_after=5)
    assert stopped and frames == 5
    assert int(streams[0]["nb_read_frames"]) == 5


def test_gif(tmp_path):
    (frames, _), streams = convert(tmp_path, "160x120", "gif")
    assert frames == 10 and streams[0]["codec_name"] == "gif"


def test_stereo_gif_is_capped_from_video(tmp_path):
    (frames, _), streams = convert(tmp_path, "1280x720", "gif")
    assert frames == 10
    assert (streams[0]["width"], streams[0]["height"]) == (960, 270)


@pytest.mark.parametrize("extension", ["mp4", "gif"])
def test_swap_eyes(tmp_path, extension):
    source, output = tmp_path / f"pair.{extension}", tmp_path / "swapped.partial"
    audio = ["-f", "lavfi", "-i", "sine=duration=1"] if extension == "mp4" else []
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=10:duration=1",
         *audio, "-filter_complex", "[0:v]split[a][b];[b]negate[c];[a][c]hstack",
         *(["-pix_fmt", "yuv420p"] if audio else []), str(source)], check=True,
    )
    swap_eyes(source, output)

    def read(path):
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,duration", "-of", "json",
             str(path)], check=True, capture_output=True,
        )
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(path), "-fps_mode", "passthrough",
             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True,
        ).stdout
        return json.loads(probe.stdout)["streams"], np.frombuffer(raw, np.uint8).reshape(-1, 240, 640, 3)

    (before, original), (after, swapped) = read(source), read(output)
    assert [stream["codec_name"] for stream in before] == [stream["codec_name"] for stream in after]
    assert float(after[0]["duration"]) == pytest.approx(float(before[0]["duration"]), abs=0.02)
    assert original.shape == swapped.shape and len(original) == 10
    expected = np.concatenate([original[:, :, 320:], original[:, :, :320]], axis=2)
    assert np.abs(expected.astype(int) - swapped).mean() < 3

"""Check that finished files are made small enough, and only when needed."""

import json
import shutil
import subprocess

import numpy as np
import pytest
from PIL import Image

pytest.importorskip("flasgger")
import app as web


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(web, "OUTPUT_DIR", tmp_path)
    return web.app.test_client()


def noise(width, height):
    return Image.fromarray(np.random.default_rng(0).integers(0, 255, (height, width, 3), np.uint8))


def fit(client, name):
    reply = client.post(f"/api/files/{name}/reddit")
    assert reply.status_code == 200, reply.json
    return reply.json["url"].split("/")[-1]


@pytest.mark.parametrize("extension,limit,same_size", [
    ("png", 700_000, True), ("jpg", 600_000, True), ("png", 100_000, False), ("jpg", 100_000, False),
])
def test_large_image_shrinks(client, tmp_path, monkeypatch, extension, limit, same_size):
    monkeypatch.setattr(web, "REDDIT_IMAGE_BYTES", limit)
    source = tmp_path / f"aaaaaaaa.{extension}"
    noise(800, 400).save(source, **({"quality": 95, "subsampling": 0} if extension == "jpg" else {}))
    before = source.read_bytes()
    assert len(before) > limit
    result = tmp_path / fit(client, source.name)
    assert source.read_bytes() == before and result != source
    assert limit * 0.5 < result.stat().st_size < limit
    with Image.open(result) as image:
        assert (image.size == (800, 400)) == same_size
        assert image.width % 2 == 0 and image.width / image.height == pytest.approx(2, abs=0.03)
    assert not list(tmp_path.glob("*.partial"))


def test_files_that_fit_and_videos_are_unchanged(client, tmp_path, monkeypatch):
    noise(40, 20).save(tmp_path / "aaaaaaaa.png")
    assert fit(client, "aaaaaaaa.png") == "aaaaaaaa.png"
    monkeypatch.setattr(web, "REDDIT_IMAGE_BYTES", 10)
    monkeypatch.setattr(web, "REDDIT_GIF_BYTES", 10)
    (tmp_path / "bbbbbbbb.mp4").write_bytes(bytes(5000))
    assert fit(client, "bbbbbbbb.mp4") == "bbbbbbbb.mp4"


def test_missing_and_invalid_files(client):
    assert client.post("/api/files/aaaaaaaa.gif/reddit").status_code == 404
    assert client.post("/api/files/aaaaaaaa.ply/reddit").status_code == 400


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="Requires FFmpeg")
def test_large_gif_shrinks_and_keeps_its_length(client, tmp_path, monkeypatch):
    source = tmp_path / "aaaaaaaa.gif"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=960x270:rate=20:duration=3",
         "-vf", "noise=alls=40:allf=t", str(source)], check=True)

    def probe(path):
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", str(path)],
            check=True, capture_output=True)
        return json.loads(result.stdout)["streams"][0]

    size, before = source.stat().st_size, probe(source)
    for share in (0.8, 0.25):
        limit = int(size * share)
        monkeypatch.setattr(web, "REDDIT_GIF_BYTES", limit)
        result = tmp_path / fit(client, source.name)
        after = probe(result)
        assert limit * 0.4 < result.stat().st_size < limit
        assert float(after["duration"]) == pytest.approx(float(before["duration"]), abs=0.1)
        assert int(after["nb_read_frames"]) == (60 if share == 0.8 else 36)
        assert after["width"] / after["height"] == pytest.approx(960 / 270, abs=0.1)
    assert source.stat().st_size == size
    monkeypatch.setattr(web, "REDDIT_GIF_BYTES", 2000)
    assert client.post("/api/files/aaaaaaaa.gif/reddit").status_code == 422
    assert not list(tmp_path.glob("*.partial"))

"""Check stereo depth redraws without loading the model."""

from io import BytesIO

import numpy as np
import pytest
import torch
from PIL import Image

pytest.importorskip("flasgger")
if not torch.backends.mps.is_available():
    pytest.skip("Requires an Apple GPU", allow_module_level=True)

import app as web
from sharp.utils.gaussians import GaussiansWithCovariances


@pytest.fixture
def client(tmp_path, monkeypatch):
    def predict(model, image, f_px, device, direct_covariances=False):
        generator = torch.Generator().manual_seed(0)
        means = torch.rand(1, 4000, 3, generator=generator) * 2 - 1
        means[..., 2] = 1 + 3 * torch.rand(1, 4000, generator=generator)
        covariances = 0.002 * torch.eye(3).expand(1, 4000, 3, 3)
        colors = torch.rand(1, 4000, 3, generator=generator)
        return GaussiansWithCovariances(
            means.to(device), covariances.to(device), colors.to(device),
            torch.full((1, 4000), 0.9, device=device),
        )

    monkeypatch.setattr(web, "OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(web, "predict_image", predict)
    monkeypatch.setattr(web.gpu_manager, "get_model", lambda load: object())
    monkeypatch.setattr(web.gpu_manager, "device", torch.device("mps"))
    web.recent_scenes.clear()
    yield web.app.test_client()
    web.recent_scenes.clear()


def convert(client, **fields):
    photo = BytesIO()
    Image.new("RGB", (300, 200), "teal").save(photo, format="JPEG")
    photo.seek(0)
    reply = client.post("/api/predict", data={
        "file": (photo, "photo.jpg"), "output_mode": "stereo", **fields,
    })
    assert reply.status_code == 200, reply.json
    return reply.json


def pixels(data):
    return np.asarray(Image.open(BytesIO(data))).astype(float)


def test_redraw_matches_a_new_conversion(client, tmp_path):
    first = convert(client, depth_strength="2")["task_id"]
    expected = convert(client, depth_strength="5", image_format="png")["stereo_url"]
    saved = client.post(f"/api/scenes/{first}/stereo?depth_strength=5&image_format=png").json
    assert saved["stereo_url"] == f"/api/files/{first}.png"
    assert not (tmp_path / f"{first}.jpg").exists()
    redrawn, converted = (client.get(url).data for url in (saved["stereo_url"], expected))
    np.testing.assert_array_equal(pixels(redrawn), pixels(converted))


def test_preview_is_scaled_and_changes_with_depth(client):
    task = convert(client)["task_id"]
    flat, deep = (
        pixels(client.get(f"/api/scenes/{task}/stereo?max_side=150&depth_strength={depth}").data)
        for depth in (0, 8)
    )
    assert flat.shape == deep.shape == (100, 300, 3)
    left, right = np.split(flat, 2, axis=1)
    assert np.abs(left - right).mean() < 1.5
    left, right = np.split(deep, 2, axis=1)
    assert np.abs(left - right).mean() > 5


def test_cross_eyed_swaps_the_views(client):
    parallel = convert(client, image_format="png")
    cross = convert(client, image_format="png", view_layout="cross")["stereo_url"]
    left, right = np.split(pixels(client.get(parallel["stereo_url"]).data), 2, axis=1)
    swapped = np.concatenate([right, left], axis=1)
    np.testing.assert_array_equal(pixels(client.get(cross).data), swapped)
    url = f"/api/scenes/{parallel['task_id']}/stereo?image_format=png&view_layout=cross"
    np.testing.assert_array_equal(pixels(client.get(client.post(url).json["stereo_url"]).data), swapped)


def test_invalid_and_forgotten_scenes(client, monkeypatch):
    monkeypatch.setattr(web, "RECENT_SCENES", 1)
    old, new = (convert(client)["task_id"] for _ in range(2))
    assert client.get(f"/api/scenes/{old}/stereo").status_code == 404
    assert client.get(f"/api/scenes/{new}/stereo").status_code == 200
    for query in ("depth_strength=9", "depth_strength=nan", "max_side=9999", "image_format=bmp", "view_layout=x"):
        assert client.get(f"/api/scenes/{new}/stereo?{query}").status_code == 400

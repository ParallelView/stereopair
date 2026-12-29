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
    for query in ("depth_strength=9", "depth_strength=nan", "near_limit=0.5", "near_limit=nan", "max_side=9999", "image_format=bmp", "view_layout=x"):
        assert client.get(f"/api/scenes/{new}/stereo?{query}").status_code == 400


def test_close_subject_keeps_its_depth_in_front_of_a_distant_background():
    """A background that holds the median depth must not multiply the subject's disparity."""
    class Cameras:
        def render_color_views(self, gaussians, extrinsics, intrinsics, width, height):
            self.extrinsics, self.intrinsics = extrinsics, intrinsics
            return torch.zeros(2, 3, height, width)

    def disparity(depths, at, **options):
        means = torch.zeros(1, len(depths), 3)
        means[0, :, 2] = depths
        scene = GaussiansWithCovariances(means, None, None, None)
        cameras = Cameras()
        metadata = web.SceneMetaData(1000, (1000, 500), "linearRGB")
        web.render_novel_views(scene, metadata, 2, True, cameras, color_only=True, **options)
        x = 1000 * cameras.extrinsics[:, 0, 3] / at + cameras.intrinsics[:, 0, 2]
        return float(x[0] - x[1])

    ordinary = torch.linspace(1, 3, 64000)
    assert disparity(ordinary, 2) == pytest.approx(0, abs=0.1)  # Aligned at the median, as before.
    split = torch.cat([torch.linspace(1, 1.2, 25600), torch.linspace(50, 100, 38400)])
    assert 0 < disparity(split, 1) < 40  # 4% of the width. It was over 1000 pixels.
    assert disparity(split, 1, near_limit=1.5) < disparity(split, 1) < disparity(split, 1, near_limit=5)
    assert -21 < disparity(split, 100) < 0


def test_zip_names_end_with_stereo(client):
    result = convert(client)
    files = f'[{{"filename": "{result["stereo_url"].split("/")[-1]}", "source_name": "a.jpg"}}]'
    for folder, name in (("Trip", "Trip - Stereo.zip"), ("Trip - Stereo", "Trip - Stereo.zip"),
                         ("", "Stereopair - Stereo.zip")):
        reply = client.post("/api/files/archive", data={"files": files, "folder_name": folder})
        assert name in reply.headers["Content-Disposition"]
    photo = BytesIO()
    Image.new("RGB", (300, 200), "teal").save(photo, format="JPEG")
    photo.seek(0)
    reply = client.post("/api/predict", data={
        "file": (photo, "photo.jpg"), "output_mode": "stereo_sweep", "sweep_depths": "100"})
    assert "photo - Stereo.zip" in reply.headers["Content-Disposition"]

"""Compare the MLX network with the PyTorch network, and check the shared prediction API."""

from pathlib import Path

import numpy as np
import pytest
import torch
import torch.nn.functional as F

mx = pytest.importorskip("mlx.core")
if not torch.backends.mps.is_available():
    pytest.skip("Requires an Apple GPU", allow_module_level=True)

from sharp import pipeline
from sharp.models import PredictorParams, create_predictor
from sharp.models.mlx_predictor import (
    MLXPredictor, PredictionOptions, _conv3x3, _merge_upsample_conv, _resize, _upsample_matrix,
)
from sharp.utils.gaussians import SceneMetaData
from sharp.utils.gsplat import GSplatRenderer

CHECKPOINT = Path(torch.hub.get_dir(), "checkpoints", Path(pipeline.DEFAULT_MODEL_URL).name)
DEVICE = torch.device("mps")


def test_merged_upsample_and_convolution_are_exact():
    torch.manual_seed(0)
    x, up, up_bias, conv, conv_bias = (
        torch.randn(*shape, dtype=torch.double)
        for shape in ((1, 8, 6, 6), (8, 5, 2, 2), (5,), (4, 5, 3, 3), (4,))
    )
    expected = F.conv2d(F.conv_transpose2d(x, up, up_bias, stride=2), conv, conv_bias, padding=1)
    weight, bias = _merge_upsample_conv(_upsample_matrix(up), up_bias, conv, conv_bias)
    y = F.conv2d(x, weight.permute(0, 3, 1, 2), padding=1)
    edge = torch.tensor([0, 1, 1, 1, 1, 2])
    y = y + bias[edge][:, edge].permute(2, 0, 1)
    # Channels are ordered row, column, output, while pixel_shuffle expects output first.
    y = F.pixel_shuffle(y.unflatten(1, (4, 4)).transpose(1, 2).flatten(1, 2), 2)
    torch.testing.assert_close(y, expected)


@pytest.mark.parametrize("inputs,outputs", [(128, 64), (64, 128), (128, 128), (512, 16)])
def test_convolution_kernels(inputs, outputs):
    x, weight = torch.randn(1, inputs, 24, 24), torch.randn(outputs, inputs, 3, 3)
    expected = F.conv2d(x, weight, padding=1).permute(0, 2, 3, 1).numpy()
    actual = _conv3x3(
        mx.array(x.permute(0, 2, 3, 1).numpy()), mx.array(weight.permute(0, 2, 3, 1).numpy())
    )
    np.testing.assert_allclose(np.array(actual), expected, atol=0.01 * np.abs(expected).max())


@pytest.mark.parametrize("align_corners", [True, False])
def test_resize(align_corners):
    x = torch.rand(1, 3, 20, 31)
    expected = F.interpolate(x, (48, 16), mode="bilinear", align_corners=align_corners)
    actual = _resize(mx.array(x.permute(0, 2, 3, 1).numpy()), 48, 16, align_corners)
    np.testing.assert_allclose(np.array(actual), expected.permute(0, 2, 3, 1), atol=1e-5)


@pytest.mark.skipif(not CHECKPOINT.exists(), reason="Requires the downloaded checkpoint")
def test_matches_pytorch_and_recovers_from_failures():
    y, x = np.mgrid[0:240, 0:320]
    image = np.stack([x * 0.7, y, 128 + 100 * np.sin(x / 9) * np.cos(y / 13)], -1).astype(np.uint8)
    settings = dict(direct_covariances=True, fewer_tiles=True, prediction_size=1536)

    model = pipeline.load_predictor(DEVICE)
    assert isinstance(model, MLXPredictor)
    try:
        actual = pipeline.predict_images(model, image[None], 300.0, DEVICE, **settings)
        # A failed background prediction is repeated instead of failing the frame.
        failed = model.submit(image, 1.0, PredictionOptions(size=100))
        assert failed.exception()
        repeated = pipeline.predict_images(
            model, image[None], 300.0, DEVICE, queued=[failed], **settings
        )
        torch.testing.assert_close(actual.mean_vectors, repeated.mean_vectors)
    finally:
        model.close()

    reference = create_predictor(PredictorParams())
    reference.load_state_dict(torch.load(CHECKPOINT, weights_only=True, mmap=True))
    expected = pipeline.predict_images(
        reference.eval().to(DEVICE), image[None], 300.0, DEVICE, **settings
    )
    # Splat sizes are very sensitive to rounding where it is not visible, so compare renders.
    renderer = GSplatRenderer(color_space="linearRGB")
    metadata = SceneMetaData(300.0, (320, 240), "linearRGB")
    first, second = (
        pipeline.render_novel_views(scene, metadata, 2.0, True, renderer).astype(float)
        for scene in (actual, expected)
    )
    psnr = 10 * np.log10(255**2 / np.mean((first - second) ** 2))
    assert psnr > 48

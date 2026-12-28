"""Compare the Metal rasterizer with a direct CPU implementation of gsplat's rules."""

import math

import pytest
import torch

from sharp.utils.gaussians import Gaussians3D, GaussiansWithCovariances, compose_covariance_matrices
from sharp.utils.gsplat import GSplatRenderer

pytestmark = pytest.mark.skipif(
    not torch.backends.mps.is_available(), reason="Requires an Apple GPU"
)
THRESHOLD = 1 / 255


def reference(means, covariances, opacities, colors, viewmat, K, width, height):
    """Blend every Gaussian over the whole image in double precision, without tiles."""
    means, covariances, opacities, colors, viewmat, K = (
        x.double() for x in (means, covariances, opacities, colors, viewmat, K)
    )
    fx, fy, cx, cy = (float(K[i, j]) for i, j in ((0, 0), (1, 1), (0, 2), (1, 2)))
    points = means @ viewmat[:3, :3].T + viewmat[:3, 3]
    covariances = viewmat[:3, :3] @ covariances @ viewmat[:3, :3].T
    v, u = torch.meshgrid(
        torch.arange(height).double() + 0.5, torch.arange(width).double() + 0.5, indexing="ij"
    )
    image = torch.zeros(height, width, 4, dtype=torch.float64)
    T = torch.ones(height, width, dtype=torch.float64)
    done = torch.zeros(height, width, dtype=torch.bool)
    for i in points[:, 2].argsort(stable=True).tolist():
        x, y, z = points[i].tolist()
        opacity = float(opacities[i])
        if z < 0.01 or opacity < THRESHOLD:
            continue
        sx = min((width - cx) / fx + 0.15 * width / fx, max(-(cx / fx + 0.15 * width / fx), x / z))
        sy = min((height - cy) / fy + 0.15 * height / fy, max(-(cy / fy + 0.15 * height / fy), y / z))
        J = torch.tensor([[fx / z, 0, -fx * sx / z], [0, fy / z, -fy * sy / z]], dtype=torch.float64)
        cov = J @ covariances[i] @ J.T
        inverse = torch.linalg.inv(cov)
        mx, my = fx * x / z + cx, fy * y / z + cy
        extend = min(3.33, math.sqrt(2 * math.log(opacity / THRESHOLD)))
        rx, ry = (math.ceil(extend * math.sqrt(cov[k, k])) for k in (0, 1))
        if mx + rx <= 0 or mx - rx >= width or my + ry <= 0 or my - ry >= height:
            continue
        # gsplat evaluates a splat in every 16 px tile that its bounding box touches.
        x0, x1 = math.floor((mx - rx) / 16) * 16, math.ceil((mx + rx) / 16) * 16
        y0, y1 = math.floor((my - ry) / 16) * 16, math.ceil((my + ry) / 16) * 16
        box = (u > x0) & (u < x1) & (v > y0) & (v < y1)
        dx, dy = mx - u, my - v
        sigma = 0.5 * (inverse[0, 0] * dx**2 + inverse[1, 1] * dy**2) + inverse[0, 1] * dx * dy
        alpha = (opacity * torch.exp(-sigma)).clamp(max=0.999)
        hit = box & ~done & (alpha >= THRESHOLD)
        done |= hit & (T * (1 - alpha) <= 1e-4)
        hit &= ~done
        value = torch.cat([colors[i], points[i, 2:3]])
        image += torch.where(hit, alpha * T, 0.0)[..., None] * value
        T = torch.where(hit, T * (1 - alpha), T)
    return image, 1 - T


def random_scene(count, seed=0, behind_camera=True):
    generator = torch.Generator().manual_seed(seed)

    def rand(*shape):
        return torch.rand(*shape, generator=generator)

    means = (rand(count, 3) - 0.5) * torch.tensor([6.0, 5.0, 4.0]) + torch.tensor([0, 0, 3.5])
    if behind_camera:
        means[::17, 2] = -1.0
    return Gaussians3D(
        means[None], (0.01 + 0.25 * rand(count, 3))[None], (rand(count, 4) - 0.5)[None],
        rand(count, 3)[None], rand(count)[None],
    )


def cameras(width, height):
    focal = 0.9 * width
    K = torch.eye(4).repeat(2, 1, 1)
    K[:, 0, 0], K[:, 1, 1], K[:, 0, 2], K[:, 1, 2] = focal, focal * 1.1, width / 2 + 3, height / 2
    views = torch.eye(4).repeat(2, 1, 1)
    c, s = math.cos(0.2), math.sin(0.2)
    views[1, :3, :3] = torch.tensor([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    views[1, :3, 3] = torch.tensor([0.2, -0.1, 0.3])
    return views, K


@pytest.mark.parametrize("width,height", [(97, 61), (64, 128)])
def test_matches_reference(width, height):
    scene = random_scene(500)
    views, K = cameras(width, height)
    covariances = compose_covariance_matrices(scene.quaternions, scene.singular_values)
    renderer = GSplatRenderer(color_space="sRGB")
    for index in range(2):
        out = renderer(
            scene.to("mps"), views[index:index + 1].to("mps"), K[index:index + 1].to("mps"),
            width, height,
        )
        image, alpha = reference(
            scene.mean_vectors[0], covariances[0], scene.opacities[0], scene.colors[0],
            views[index], K[index], width, height,
        )
        assert alpha.max() > 0.9
        color_error = (out.color[0].cpu().permute(1, 2, 0) - image[..., :3]).abs()
        # Single precision may flip a threshold test at isolated pixels.
        assert color_error.mean() < 1e-4
        assert color_error.max() < 0.02
        assert (out.alpha[0, 0].cpu() - alpha).abs().max() < 0.02
        depth = image[..., 3] / alpha.clamp(min=1e-8)
        assert (out.depth[0, 0].cpu() - depth).abs().mean() < 1e-3


def test_stereo_batch_and_direct_covariances_match_single_views():
    scene = random_scene(300, seed=1).to("mps")
    direct = GaussiansWithCovariances(
        scene.mean_vectors, compose_covariance_matrices(scene.quaternions, scene.singular_values),
        scene.colors, scene.opacities,
    )
    views, K = (x.to("mps") for x in cameras(80, 48))
    renderer = GSplatRenderer(color_space="linearRGB")
    batch = renderer.render_color_views(direct, views, K, 80, 48)
    for index in range(2):
        single = renderer(scene, views[index:index + 1], K[index:index + 1], 80, 48).color
        assert torch.equal(batch[index], single[0])


def test_empty_view_is_black():
    scene = random_scene(20, behind_camera=False)
    scene = scene._replace(mean_vectors=-scene.mean_vectors.abs()).to("mps")
    views, K = (x[:1].to("mps") for x in cameras(33, 17))
    out = GSplatRenderer()(scene, views, K, 33, 17)
    assert out.color.shape == (1, 3, 17, 33)
    assert not out.color.any() and not out.alpha.any()


def test_non_finite_gaussians_are_ignored():
    scene = random_scene(50)
    means = scene.mean_vectors.clone()
    means[0, :5] = float("nan")
    views, K = (x[:1].to("mps") for x in cameras(40, 40))
    out = GSplatRenderer()(scene._replace(mean_vectors=means).to("mps"), views, K, 40, 40)
    assert torch.isfinite(out.color).all()

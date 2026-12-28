"""Tile-based 3D Gaussian rasterizer for Apple GPUs.

This follows the projection, culling, and blending rules of gsplat's "classic" CUDA
rasterizer (v1.5.3, https://github.com/nerfstudio-project/gsplat, Apache-2.0).
PyTorch compiles the Metal kernels at runtime, so Xcode is not required.
"""

from __future__ import annotations

from functools import lru_cache

import torch

TILE_SIZE = 16
NEAR_PLANE = 0.01
FAR_PLANE = 1e10

_SOURCE = """
#include <metal_stdlib>
using namespace metal;

constant float ALPHA_THRESHOLD = 1.0f / 255.0f;

struct Camera {
    float4 rows[3];      // World-to-camera rotation and translation.
    float4 intrinsics;   // fx, fy, cx, cy
    float4 limits;       // near, far, eps2d, tile size
    float4 image;        // width, height, tile columns, tile rows
};

struct Splat {
    float4 center_opacity;  // x, y, opacity, camera depth
    float4 conic;           // Inverse 2D covariance: xx, xy, yy
};

// Project one Gaussian and find the tiles its bounding box touches.
kernel void project(
    device const packed_float3* means [[buffer(0)]],
    device const float* covariances [[buffer(1)]],
    device const float* opacities [[buffer(2)]],
    constant Camera& camera [[buffer(3)]],
    device Splat* splats [[buffer(4)]],
    device int4* bounds [[buffer(5)]],
    device int* tile_counts [[buffer(6)]],
    device float* depths [[buffer(7)]],
    uint id [[thread_position_in_grid]])
{
    tile_counts[id] = 0;
    bounds[id] = int4(0);
    depths[id] = INFINITY;

    const float4 mean = float4(float3(means[id]), 1.0f);
    const float3 p = float3(dot(camera.rows[0], mean), dot(camera.rows[1], mean),
                            dot(camera.rows[2], mean));
    const float opacity = opacities[id];
    if (!(p.z >= camera.limits.x && p.z <= camera.limits.y) || !(opacity >= ALPHA_THRESHOLD)) return;

    device const float* c = covariances + id * 9;
    const float3x3 covariance = float3x3(c[0], c[1], c[2], c[3], c[4], c[5], c[6], c[7], c[8]);
    // Rows of the projection Jacobian, rotated back into world space.
    const float inv_z = 1.0f / p.z;
    const float3 rx = camera.rows[0].xyz, ry = camera.rows[1].xyz, rz = camera.rows[2].xyz;
    // Limit the off-axis slope, as gsplat does, to keep splats outside the view stable.
    const float2 size = camera.image.xy;
    const float2 focal = camera.intrinsics.xy, principal = camera.intrinsics.zw;
    const float2 margin = 0.15f * size / focal;
    const float2 slope = clamp(p.xy * inv_z, -(principal / focal + margin),
                               (size - principal) / focal + margin);
    const float3 jx = focal.x * inv_z * (rx - slope.x * rz);
    const float3 jy = focal.y * inv_z * (ry - slope.y * rz);
    const float3 cx = covariance * jx, cy = covariance * jy;
    const float xx = dot(jx, cx) + camera.limits.z;
    const float xy = dot(jx, cy);
    const float yy = dot(jy, cy) + camera.limits.z;
    const float det = xx * yy - xy * xy;
    if (!(det > 0.0f) || !isfinite(det)) return;

    const float2 center = focal * p.xy * inv_z + principal;
    const float extend = min(3.33f, sqrt(2.0f * log(opacity / ALPHA_THRESHOLD)));
    const float2 radius = ceil(extend * sqrt(float2(xx, yy)));
    if (!all(radius > 0.0f) || !all(center + radius > 0.0f) || !all(center - radius < size)) return;

    const float2 tiles = camera.image.zw;
    const float tile_size = camera.limits.w;
    const int2 low = int2(clamp(floor((center - radius) / tile_size), 0.0f, tiles));
    const int2 high = int2(clamp(ceil((center + radius) / tile_size), 0.0f, tiles));
    bounds[id] = int4(low, high);
    tile_counts[id] = (high.x - low.x) * (high.y - low.y);
    depths[id] = p.z;
    splats[id].center_opacity = float4(center, opacity, p.z);
    splats[id].conic = float4(yy / det, -xy / det, xx / det, 0.0f);
}

// List every (tile, Gaussian) pair in front-to-back order.
kernel void bin(
    device const int* order [[buffer(0)]],
    device const int4* bounds [[buffer(1)]],
    device const int* ends [[buffer(2)]],
    constant Camera& camera [[buffer(3)]],
    device int* pair_tiles [[buffer(4)]],
    device int* pair_ids [[buffer(5)]],
    device atomic_int* tile_totals [[buffer(6)]],
    uint rank [[thread_position_in_grid]])
{
    const int id = order[rank];
    const int4 box = bounds[id];
    const int columns = int(camera.image.z);
    int slot = rank == 0 ? 0 : ends[rank - 1];
    for (int y = box.y; y < box.w; ++y) {
        for (int x = box.x; x < box.z; ++x, ++slot) {
            const int tile = y * columns + x;
            pair_tiles[slot] = tile;
            pair_ids[slot] = id;
            atomic_fetch_add_explicit(&tile_totals[tile], 1, memory_order_relaxed);
        }
    }
}

// Blend each pixel front to back. Channels 0-2 are RGB, 3 is alpha, and 4 is depth.
kernel void rasterize(
    device const Splat* splats [[buffer(0)]],
    device const packed_float3* colors [[buffer(1)]],
    device const int* pair_ids [[buffer(2)]],
    device const int* tile_ends [[buffer(3)]],
    constant Camera& camera [[buffer(4)]],
    device float* output [[buffer(5)]],
    uint2 pixel [[thread_position_in_grid]])
{
    const uint tile_size = uint(camera.limits.w);
    const uint tile = pixel.y / tile_size * uint(camera.image.z) + pixel.x / tile_size;
    const float2 position = float2(pixel) + 0.5f;
    const int end = tile_ends[tile];
    float transmittance = 1.0f;
    float4 blended = 0.0f;
    for (int i = tile == 0 ? 0 : tile_ends[tile - 1]; i < end; ++i) {
        const int id = pair_ids[i];
        const float4 splat = splats[id].center_opacity;
        const float3 conic = splats[id].conic.xyz;
        const float2 d = splat.xy - position;
        const float sigma = 0.5f * (conic.x * d.x * d.x + conic.z * d.y * d.y) + conic.y * d.x * d.y;
        const float alpha = min(0.999f, splat.z * exp(-sigma));
        if (sigma < 0.0f || !(alpha >= ALPHA_THRESHOLD)) continue;
        const float remaining = transmittance * (1.0f - alpha);
        if (remaining <= 1e-4f) break;
        blended += alpha * transmittance * float4(float3(colors[id]), splat.w);
        transmittance = remaining;
    }
    device float* out = output + (pixel.y * uint(camera.image.x) + pixel.x) * 5;
    out[0] = blended.x;
    out[1] = blended.y;
    out[2] = blended.z;
    out[3] = 1.0f - transmittance;
    out[4] = blended.w;
}
"""


@lru_cache(maxsize=1)
def _library():
    return torch.mps.compile_shader(_SOURCE)


@torch.no_grad()
def rasterize(
    means: torch.Tensor,
    covariances: torch.Tensor,
    opacities: torch.Tensor,
    colors: torch.Tensor,
    viewmats: torch.Tensor,
    intrinsics: torch.Tensor,
    width: int,
    height: int,
    eps2d: float = 0.0,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Render N Gaussians to C cameras.

    Args:
        means: World-space centers with shape N x 3.
        covariances: World-space covariances with shape N x 3 x 3.
        opacities: Opacities with shape N.
        colors: RGB colors with shape N x 3.
        viewmats: World-to-camera matrices with shape C x 4 x 4.
        intrinsics: Camera matrices with shape C x 3 x 3.
        width: Image width.
        height: Image height.
        eps2d: Value added to the diagonal of each projected covariance.

    Returns:
        Colors (C x H x W x 3), accumulated depths (C x H x W x 1), and alphas (C x H x W x 1).
    """
    # The kernels read raw buffers, so strides and types must be exact.
    means, covariances, opacities, colors = (
        value.detach().to("mps", torch.float32).contiguous()
        for value in (means, covariances, opacities, colors)
    )
    width, height = int(width), int(height)
    views = [
        _rasterize_view(means, covariances, opacities, colors, viewmat, matrix, width, height, eps2d)
        for viewmat, matrix in zip(viewmats.detach().cpu(), intrinsics.detach().cpu())
    ]
    output = torch.stack(views)
    return output[..., :3], output[..., 4:5], output[..., 3:4]


def _rasterize_view(
    means, covariances, opacities, colors, viewmat, intrinsics, width, height, eps2d
):
    library = _library()
    device = means.device
    count = len(means)
    if count == 0:
        return torch.zeros((height, width, 5), device=device)
    columns, rows = -(-width // TILE_SIZE), -(-height // TILE_SIZE)
    camera = torch.tensor([
        *viewmat[:3].flatten().tolist(),
        intrinsics[0, 0], intrinsics[1, 1], intrinsics[0, 2], intrinsics[1, 2],
        NEAR_PLANE, FAR_PLANE, eps2d, TILE_SIZE,
        width, height, columns, rows,
    ], dtype=torch.float32, device=device)

    splats = torch.empty((count, 8), device=device)
    bounds = torch.empty((count, 4), dtype=torch.int32, device=device)
    tile_counts = torch.empty(count, dtype=torch.int32, device=device)
    depths = torch.empty(count, device=device)
    library.project(means, covariances, opacities, camera, splats, bounds, tile_counts, depths,
                    threads=count)

    total = int(tile_counts.sum(dtype=torch.int64))
    if total == 0:
        return torch.zeros((height, width, 5), device=device)
    if total >= 2**31:
        raise torch.OutOfMemoryError("The scene covers too many screen tiles to render.")

    order = torch.argsort(depths, stable=True).to(torch.int32)
    ends = tile_counts[order].cumsum(0, dtype=torch.int32)
    pair_tiles = torch.empty(total, dtype=torch.int32, device=device)
    pair_ids = torch.empty(total, dtype=torch.int32, device=device)
    tile_totals = torch.zeros(columns * rows, dtype=torch.int32, device=device)
    library.bin(order, bounds, ends, camera, pair_tiles, pair_ids, tile_totals, threads=count)

    # Pairs are already in depth order, so a stable sort by tile finishes the lists.
    pair_ids = pair_ids[torch.sort(pair_tiles, stable=True).indices]
    tile_ends = tile_totals.cumsum(0, dtype=torch.int32)
    output = torch.empty((height, width, 5), device=device)
    library.rasterize(splats, colors, pair_ids, tile_ends, camera, output, threads=(width, height))
    return output

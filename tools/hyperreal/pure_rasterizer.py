"""Pixel-identical fallback for Hunyuan3D-2.1's `custom_rasterizer` module.

Used automatically if the compiled HIP/CUDA `custom_rasterizer_kernel` extension is
missing or shadowed, matching the exact NDC -> pixel coordinates, z-buffer depth test,
1-based face indices, and perspective-correct barycentrics of `rasterizer_gpu.cu`.
"""

from __future__ import annotations

import numpy as np
import torch

try:
    from numba import njit
except ImportError:  # pragma: no cover
    def njit(*args, **kwargs):
        def _wrap(fn):
            return fn
        return _wrap


@njit(cache=True)
def _rasterize_numba(
    v: np.ndarray,
    faces: np.ndarray,
    width: int,
    height: int,
    use_depth_prior: int,
    d_prior: np.ndarray,
    occ_trunc: float,
):
    findices = np.zeros((height, width), dtype=np.int32)
    zbuf = np.full((height, width), 1e30, dtype=np.float32)
    bary = np.zeros((height, width, 3), dtype=np.float32)

    n_faces = faces.shape[0]
    w_m1 = float(width - 1)
    h_m1 = float(height - 1)

    for f in range(n_faces):
        i0 = faces[f, 0]
        i1 = faces[f, 1]
        i2 = faces[f, 2]

        w0 = v[i0, 3]
        w1 = v[i1, 3]
        w2 = v[i2, 3]
        if abs(w0) < 1e-12 or abs(w1) < 1e-12 or abs(w2) < 1e-12:
            continue

        x0 = (v[i0, 0] / w0 * 0.5 + 0.5) * w_m1 + 0.5
        y0 = (v[i0, 1] / w0 * 0.5 + 0.5) * h_m1 + 0.5
        z0 = v[i0, 2] / w0 * 0.49999 + 0.5

        x1 = (v[i1, 0] / w1 * 0.5 + 0.5) * w_m1 + 0.5
        y1 = (v[i1, 1] / w1 * 0.5 + 0.5) * h_m1 + 0.5
        z1 = v[i1, 2] / w1 * 0.49999 + 0.5

        x2 = (v[i2, 0] / w2 * 0.5 + 0.5) * w_m1 + 0.5
        y2 = (v[i2, 1] / w2 * 0.5 + 0.5) * h_m1 + 0.5
        z2 = v[i2, 2] / w2 * 0.49999 + 0.5

        denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(denom) < 1e-12:
            continue
        inv_denom = 1.0 / denom

        xmin = int(min(x0, min(x1, x2)))
        xmax = int(max(x0, max(x1, x2))) + 1
        ymin = int(min(y0, min(y1, y2)))
        ymax = int(max(y0, max(y1, y2))) + 1

        if xmin < 0:
            xmin = 0
        if ymin < 0:
            ymin = 0
        if xmax > width:
            xmax = width
        if ymax > height:
            ymax = height

        for py in range(ymin, ymax):
            vy = float(py) + 0.5
            for px in range(xmin, xmax):
                vx = float(px) + 0.5
                b0 = ((y1 - y2) * (vx - x2) + (x2 - x1) * (vy - y2)) * inv_denom
                if b0 < -1e-5:
                    continue
                b1 = ((y2 - y0) * (vx - x2) + (x0 - x2) * (vy - y2)) * inv_denom
                if b1 < -1e-5:
                    continue
                b2 = 1.0 - b0 - b1
                if b2 < -1e-5:
                    continue

                depth = b0 * z0 + b1 * z1 + b2 * z2
                d_thres = 0.0
                if use_depth_prior != 0:
                    d_thres = d_prior[py, px] * 0.49999 + 0.5 + occ_trunc
                if depth < d_thres or depth >= zbuf[py, px]:
                    continue

                zbuf[py, px] = depth
                findices[py, px] = f + 1

                pb0 = b0 / w0
                pb1 = b1 / w1
                pb2 = b2 / w2
                pw = pb0 + pb1 + pb2
                if abs(pw) > 1e-12:
                    inv_pw = 1.0 / pw
                    bary[py, px, 0] = pb0 * inv_pw
                    bary[py, px, 1] = pb1 * inv_pw
                    bary[py, px, 2] = pb2 * inv_pw
                else:
                    bary[py, px, 0] = b0
                    bary[py, px, 1] = b1
                    bary[py, px, 2] = b2

    return findices, bary


def rasterize(pos, tri, resolution, clamp_depth=None, use_depth_prior=0):
    """Drop-in replacement for `custom_rasterizer.rasterize(pos, tri, resolution)`."""
    dev = pos.device
    height = int(resolution[0])
    width = int(resolution[1])

    v_np = np.ascontiguousarray(pos[0].detach().to(device="cpu", dtype=torch.float32).numpy())
    f_np = np.ascontiguousarray(tri.detach().to(device="cpu", dtype=torch.int32).numpy())

    if use_depth_prior and clamp_depth is not None and clamp_depth.numel() > 0:
        d_np = np.ascontiguousarray(
            clamp_depth.detach().to(device="cpu", dtype=torch.float32).reshape(height, width).numpy()
        )
        udp = 1
    else:
        d_np = np.zeros((1, 1), dtype=np.float32)
        udp = 0

    findices_np, bary_np = _rasterize_numba(v_np, f_np, width, height, udp, d_np, 1e-6)
    findices = torch.from_numpy(findices_np).to(device=dev, dtype=torch.int32)
    barycentric = torch.from_numpy(bary_np).to(device=dev, dtype=torch.float32)
    return findices, barycentric


def interpolate(col, findices, barycentric, tri):
    """Exact match to `custom_rasterizer/render.py::interpolate`."""
    f = findices - 1 + (findices == 0)
    vcol = col[0, tri.long()[f.long()]]
    result = barycentric.view(*barycentric.shape, 1) * vcol
    result = torch.sum(result, dim=-2)
    return result.view(1, *result.shape)

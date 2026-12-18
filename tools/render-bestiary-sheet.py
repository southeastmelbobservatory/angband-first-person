#!/usr/bin/env python3
"""Render real textured 3D preview thumbnails for Angband: First Person's full bestiary
(all depths, Town DL 0 through DL 100) and generate an interactive HTML review & marking
workbench.

Features:
  - Pure Python + NumPy + ffmpeg (no Blender or Pillow required)
  - Automatic KHR_draco_mesh_compression decoding via @gltf-transform/cli (cached)
  - Vectorized Z-buffer rasterizer for crisp, solid renders of high-poly sculpted meshes
  - Uses each creature's verified manifest rotation_offset for heroic 3/4 front portraits
  - Interactive marking UI (click any monster or 3D model to flag for improvement + copy list)
"""

import argparse
import base64
import html as html_lib
import importlib.util
import json
import math
import re
import struct
import subprocess
import urllib.request
import zlib
from pathlib import Path

import numpy as np


def load_merger(repo_root: Path):
    spec = importlib.util.spec_from_file_location(
        "abfp_merge_kaykit", str(repo_root / "tools" / "merge-kaykit-glb.py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.merge_kaykit_glb


def write_png(path: Path, rgb: np.ndarray):
    h, w, _ = rgb.shape
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw.extend(rgb[y].tobytes())

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def write_gray_png(path: Path, gray: np.ndarray):
    h, w = gray.shape
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw.extend(gray[y].tobytes())

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def decode_image_bytes(img_bytes: bytes, tex_res: int = 512):
    """Decode PNG/JPEG bytes into an (H, W, 3) float32 [0..1] array using ffmpeg."""
    try:
        proc = subprocess.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                "pipe:0",
                "-vf",
                f"scale={tex_res}:{tex_res}:flags=bilinear",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "pipe:1",
            ],
            input=img_bytes,
            capture_output=True,
            timeout=15,
        )
        if proc.returncode == 0 and len(proc.stdout) == tex_res * tex_res * 3:
            return (
                np.frombuffer(proc.stdout, dtype=np.uint8)
                .reshape((tex_res, tex_res, 3))
                .astype(np.float32)
                / 255.0
            )
    except Exception:
        pass
    return None


def node_matrix(node):
    if "matrix" in node:
        return np.array(node["matrix"], dtype=np.float64).reshape((4, 4)).T
    t = node.get("translation", [0.0, 0.0, 0.0])
    r = node.get("rotation", [0.0, 0.0, 0.0, 1.0])
    s = node.get("scale", [1.0, 1.0, 1.0])
    qx, qy, qz, qw = r
    sx, sy, sz = s
    xx, yy, zz = qx * qx, qy * qy, qz * qz
    xy, xz, yz = qx * qy, qx * qz, qy * qz
    wx, wy, wz = qw * qx, qw * qy, qw * qz
    return np.array(
        [
            [(1 - 2 * (yy + zz)) * sx, (2 * (xy - wz)) * sy, (2 * (xz + wy)) * sz, t[0]],
            [(2 * (xy + wz)) * sx, (1 - 2 * (xx + zz)) * sy, (2 * (yz - wx)) * sz, t[1]],
            [(2 * (xz - wy)) * sx, (2 * (yz + wx)) * sy, (1 - 2 * (xx + yy)) * sz, t[2]],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )


def read_accessor_np(gltf, buffers, acc_idx):
    acc = gltf["accessors"][acc_idx]
    if "bufferView" not in acc:
        raise KeyError(f"Accessor {acc_idx} has no bufferView (likely Draco-compressed)")
    bv = gltf["bufferViews"][acc["bufferView"]]
    buf = buffers[bv["buffer"]]
    count = acc["count"]
    comp_map = {
        5120: np.int8,
        5121: np.uint8,
        5122: np.int16,
        5123: np.uint16,
        5125: np.uint32,
        5126: np.float32,
    }
    n_map = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    dtype = np.dtype(comp_map[acc["componentType"]]).newbyteorder("<")
    n_comp = n_map[acc["type"]]
    elem_bytes = dtype.itemsize * n_comp
    stride = bv.get("byteStride", elem_bytes)
    offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    if stride == elem_bytes:
        arr = np.frombuffer(buf, dtype=dtype, count=count * n_comp, offset=offset).reshape(
            (count, n_comp)
        )
    else:
        raw = np.frombuffer(buf, dtype=np.uint8, count=count * stride, offset=offset).reshape(
            (count, stride)
        )
        arr = np.frombuffer(np.ascontiguousarray(raw[:, :elem_bytes]), dtype=dtype).reshape(
            (count, n_comp)
        )
    return arr.astype(np.float32) if acc["componentType"] == 5126 else arr


def maybe_decode_draco(src: Path, cache_dir: Path, cid: str) -> Path:
    """Decode KHR_draco_mesh_compression GLB once into cache_dir via @gltf-transform/cli."""
    if src.suffix.lower() != ".glb":
        return src
    try:
        data = src.read_bytes()
        jlen = struct.unpack_from("<I", data, 12)[0]
        gltf = json.loads(data[20 : 20 + jlen].decode("utf-8"))
        if "KHR_draco_mesh_compression" not in gltf.get("extensionsUsed", []):
            return src
    except Exception:
        return src

    cache_dir.mkdir(parents=True, exist_ok=True)
    decoded = cache_dir / f"{cid}_decoded.glb"
    if decoded.is_file() and decoded.stat().st_mtime >= src.stat().st_mtime:
        return decoded

    for cmd in (
        ["npx", "--no-install", "@gltf-transform/cli", "copy", str(src), str(decoded)],
        ["npx", "--yes", "@gltf-transform/cli", "copy", str(src), str(decoded)],
    ):
        try:
            res = subprocess.run(cmd, capture_output=True, timeout=60)
            if res.returncode == 0 and decoded.is_file():
                return decoded
        except Exception:
            continue
    return src


def load_gltf_mesh(path: Path, entry: dict):
    if path.suffix.lower() == ".glb":
        data = path.read_bytes()
        jlen = struct.unpack_from("<I", data, 12)[0]
        gltf = json.loads(data[20 : 20 + jlen].decode("utf-8"))
        bin_off = 20 + jlen + 8
        bin_len = struct.unpack_from("<I", data, 20 + jlen)[0]
        buffers = [data[bin_off : bin_off + bin_len]]
    else:
        gltf = json.loads(path.read_text(encoding="utf-8"))
        buffers = []
        for b in gltf.get("buffers", []):
            uri = b.get("uri", "")
            if uri.startswith("data:"):
                buffers.append(base64.b64decode(uri.split(",", 1)[1]))
            else:
                buffers.append((path.parent / uri).read_bytes())

    nodes = gltf.get("nodes", [])
    scenes = gltf.get("scenes", [])
    roots = scenes[gltf.get("scene", 0)].get("nodes", []) if scenes else list(range(len(nodes)))
    world = {}

    def walk(idx, parent):
        m = parent @ node_matrix(nodes[idx])
        world[idx] = m
        for ch in nodes[idx].get("children", []):
            walk(ch, m)

    for r in roots:
        walk(r, np.eye(4))

    images = gltf.get("images", [])
    textures = gltf.get("textures", [])
    decoded_images = {}

    def get_image_rgb(img_idx: int):
        if img_idx in decoded_images:
            return decoded_images[img_idx]
        if img_idx < 0 or img_idx >= len(images):
            decoded_images[img_idx] = None
            return None
        im = images[img_idx]
        raw_img = None
        if "bufferView" in im:
            bv = gltf["bufferViews"][im["bufferView"]]
            off = bv.get("byteOffset", 0)
            raw_img = buffers[bv["buffer"]][off : off + bv["byteLength"]]
        elif "uri" in im:
            uri = im["uri"]
            if uri.startswith("data:"):
                raw_img = base64.b64decode(uri.split(",", 1)[1])
            elif (path.parent / uri).is_file():
                raw_img = (path.parent / uri).read_bytes()
        decoded_images[img_idx] = decode_image_bytes(raw_img) if raw_img else None
        return decoded_images[img_idx]

    materials = gltf.get("materials", [])
    mat_colors = []
    mat_textures = []
    for m in materials:
        pbr = m.get("pbrMetallicRoughness", {})
        c = pbr.get("baseColorFactor", [1.0, 1.0, 1.0, 1.0])
        mat_colors.append(np.array(c[:3], dtype=np.float32))
        tex_img = None
        bc_tex = pbr.get("baseColorTexture")
        if bc_tex is not None and "index" in bc_tex:
            ti = int(bc_tex["index"])
            if 0 <= ti < len(textures):
                src_idx = textures[ti].get("source")
                if src_idx is not None:
                    tex_img = get_image_rgb(int(src_idx))
        mat_textures.append(tex_img)

    is_hyperreal = bool(entry.get("_is_hyperreal", False))
    has_skinned_mesh = any("mesh" in n and "skin" in n for n in nodes)
    fallback_srgb = None
    if not is_hyperreal and entry.get("fallback_color") and not entry.get("use_vertex_color"):
        fc = np.array(entry["fallback_color"], dtype=np.float32)
        fallback_srgb = np.power(np.clip(fc, 0.0, 1.0), 1.0 / 2.2)

    tris_v = []
    tris_n = []
    tris_col = []
    tris_mask = []
    rect = entry.get("tint_uv_rect", [0.0, 0.0, 1.0, 1.0])
    u_min, v_min, u_max, v_max = float(rect[0]), float(rect[1]), float(rect[2]), float(rect[3])
    is_full_rect = (u_min <= 0.001 and v_min <= 0.001 and u_max >= 0.999 and v_max >= 0.999)

    for idx, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        # Skip stray unskinned studio backdrop planes in multi-part character GLBs (e.g. giant_rat)
        node_name_l = (node.get("name") or "").lower()
        if has_skinned_mesh and "skin" not in node and node_name_l.startswith("plane"):
            continue
        m = world.get(idx, np.eye(4))
        rot = m[:3, :3]
        mesh = gltf["meshes"][node["mesh"]]
        for prim in mesh.get("primitives", []):
            attrs = prim.get("attributes", {})
            if "POSITION" not in attrs:
                continue
            try:
                pos = read_accessor_np(gltf, buffers, attrs["POSITION"]).astype(np.float64)
            except KeyError:
                continue
            pos_h = np.concatenate([pos, np.ones((len(pos), 1))], axis=1)
            wpos = (pos_h @ m.T)[:, :3].astype(np.float32)

            if "NORMAL" in attrs:
                nor = read_accessor_np(gltf, buffers, attrs["NORMAL"]).astype(np.float64)
                wnor = (nor @ rot.T).astype(np.float32)
                nlen = np.linalg.norm(wnor, axis=1, keepdims=True)
                wnor = np.where(
                    nlen > 1e-6,
                    wnor / np.maximum(nlen, 1e-6),
                    np.array([0.0, 1.0, 0.0], dtype=np.float32),
                )
            else:
                wnor = np.tile(np.array([0.0, 1.0, 0.0], dtype=np.float32), (len(pos), 1))

            if "TEXCOORD_0" in attrs:
                uv = read_accessor_np(gltf, buffers, attrs["TEXCOORD_0"]).astype(np.float32)
            else:
                uv = np.zeros((len(pos), 2), dtype=np.float32)

            if "indices" in prim:
                inds = read_accessor_np(gltf, buffers, prim["indices"]).reshape(-1).astype(np.int32)
            else:
                inds = np.arange(len(pos), dtype=np.int32)
            if len(inds) < 3:
                continue
            tri_idx = inds[: (len(inds) // 3) * 3].reshape((-1, 3))
            n_tris = len(tri_idx)

            mi = prim.get("material", 0)
            tex_img = mat_textures[mi] if 0 <= mi < len(mat_textures) else None
            mc = (
                mat_colors[mi]
                if 0 <= mi < len(mat_colors)
                else np.array([0.75, 0.75, 0.75], dtype=np.float32)
            )

            uv_c = uv[tri_idx].mean(axis=1)
            if fallback_srgb is not None and tex_img is None:
                pcol = np.tile(fallback_srgb, (n_tris, 1))
            elif tex_img is not None and (is_hyperreal or not bool(entry.get("use_vertex_color"))):
                th, tw = tex_img.shape[0] - 1, tex_img.shape[1] - 1
                ti = np.clip((np.mod(uv_c[:, 0], 1.0) * tw).astype(np.int32), 0, tw)
                tj = np.clip((np.mod(uv_c[:, 1], 1.0) * th).astype(np.int32), 0, th)
                pcol = np.clip(tex_img[tj, ti] * mc[None, :], 0.0, 1.0)
            elif "COLOR_0" in attrs:
                vc = read_accessor_np(gltf, buffers, attrs["COLOR_0"]).astype(np.float32)
                if vc.max() > 1.5:
                    vc = vc / 255.0
                vc = vc[:, :3]
                pcol = np.clip(vc[tri_idx].mean(axis=1), 0.0, 1.0)
            else:
                pcol = np.tile(np.clip(mc, 0.0, 1.0), (n_tris, 1))

            # Selective tint mask (255 = tintable body/robe/skin, 128 = untinted foreground like face/weapon/crown)
            if mi == 0:
                if is_full_rect or tex_img is None:
                    pmask = np.full(n_tris, 255, dtype=np.uint8)
                else:
                    uu = np.mod(uv_c[:, 0], 1.0)
                    vv = np.mod(uv_c[:, 1], 1.0)
                    inside = (uu >= u_min) & (uu <= u_max) & (vv >= v_min) & (vv <= v_max)
                    pmask = np.where(inside, 255, 128).astype(np.uint8)
            else:
                pmask = np.full(n_tris, 128, dtype=np.uint8)

            tris_v.append(wpos[tri_idx])
            tris_n.append(wnor[tri_idx])
            tris_col.append(pcol)
            tris_mask.append(pmask)

    if not tris_v:
        return None
    V = np.concatenate(tris_v, axis=0)
    N = np.concatenate(tris_n, axis=0)
    TC = np.concatenate(tris_col, axis=0)
    TM = np.concatenate(tris_mask, axis=0)
    return V, N, TC, TM


def preview_yaw_for_entry(entry: dict) -> float:
    """Compute a heroic 3/4 front preview yaw (degrees) from the creature's manifest rotation_offset."""
    if entry.get("_is_hyperreal"):
        return 28.0
    rot = entry.get("rotation_offset", [0.0, -90.0, 0.0])
    ue_yaw = float(rot[1]) if len(rot) >= 2 else -90.0
    # UE yaw=-90 => glTF +Z front (cam yaw=0), yaw=90 => glTF -Z front (cam yaw=180),
    # yaw=0 => glTF +X front (cam yaw=-90), yaw=180 => glTF -X front (cam yaw=90).
    base_cam_yaw = -(ue_yaw + 90.0)
    return base_cam_yaw + 28.0


def render_mesh_thumbnail(path: Path, out_png: Path, entry: dict, size: int = 144, out_mask_png: Path = None):
    loaded = load_gltf_mesh(path, entry)
    img = np.zeros((size, size, 3), dtype=np.float32)
    mbuf = np.zeros((size, size), dtype=np.uint8)
    grad = np.linspace(0.17, 0.08, size, dtype=np.float32)[:, None, None]
    img[:, :, 0] = grad[:, :, 0] * 0.90
    img[:, :, 1] = grad[:, :, 0] * 1.00
    img[:, :, 2] = grad[:, :, 0] * 1.25
    if loaded is None:
        write_png(out_png, (np.clip(img, 0, 1) * 255).astype(np.uint8))
        if out_mask_png is not None:
            write_gray_png(out_mask_png, mbuf)
        return

    V, N, tri_col, tri_mask = loaded
    vmin = V.reshape(-1, 3).min(axis=0)
    vmax = V.reshape(-1, 3).max(axis=0)
    center = 0.5 * (vmin + vmax)
    scale = max(float(np.max(vmax - vmin)), 1e-5)
    V = (V - center) / (scale * 0.56)

    yaw = math.radians(preview_yaw_for_entry(entry))
    pitch = math.radians(14.0)
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float32)
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]], dtype=np.float32)
    Vr = V @ (Rx @ Ry).T

    e1 = Vr[:, 1] - Vr[:, 0]
    e2 = Vr[:, 2] - Vr[:, 0]
    fn = np.cross(e1, e2)
    flen = np.linalg.norm(fn, axis=1, keepdims=True)
    fn = fn / np.maximum(flen, 1e-6)

    z_cam = 3.2 - Vr[:, :, 2]
    persp = 2.6 / np.maximum(z_cam, 0.5)
    px = (Vr[:, :, 0] * persp * 0.45 + 0.5) * (size - 1)
    py = (0.5 - Vr[:, :, 1] * persp * 0.45) * (size - 1)
    pz = Vr[:, :, 2]

    light_dir = np.array([0.42, 0.65, 0.64], dtype=np.float32)
    light_dir /= np.linalg.norm(light_dir)
    rim_dir = np.array([-0.55, 0.35, -0.75], dtype=np.float32)
    rim_dir /= np.linalg.norm(rim_dir)
    ndotl = np.abs(np.sum(fn * light_dir[None, :], axis=1))
    rim = np.maximum(0.0, np.sum(fn * rim_dir[None, :], axis=1)) * 0.24
    shade = np.clip(0.32 + 0.72 * ndotl + rim, 0.0, 1.18)

    lit_col = np.clip(tri_col * shade[:, None], 0.0, 1.0)

    # Vectorized Z-buffer rasterizer: splat sub-2.5px triangles (fast & solid for 300K-tri sculpts)
    # and exact barycentric-fill all larger triangles into the same Z-buffer.
    zbuf = np.full((size, size), -1e9, dtype=np.float32)
    bw = np.maximum(np.maximum(px[:, 0], px[:, 1]), px[:, 2]) - np.minimum(
        np.minimum(px[:, 0], px[:, 1]), px[:, 2]
    )
    bh = np.maximum(np.maximum(py[:, 0], py[:, 1]), py[:, 2]) - np.minimum(
        np.minimum(py[:, 0], py[:, 1]), py[:, 2]
    )
    small = (bw <= 2.5) & (bh <= 2.5)
    if small.any():
        psx, psy, psz, psc, psm = px[small], py[small], pz[small], lit_col[small], tri_mask[small]
        cx = psx.mean(axis=1)
        cy_ = psy.mean(axis=1)
        cz = psz.mean(axis=1)
        all_x = np.concatenate(
            [
                psx[:, 0],
                psx[:, 1],
                psx[:, 2],
                cx,
                0.5 * (psx[:, 0] + psx[:, 1]),
                0.5 * (psx[:, 1] + psx[:, 2]),
                0.5 * (psx[:, 2] + psx[:, 0]),
            ]
        )
        all_y = np.concatenate(
            [
                psy[:, 0],
                psy[:, 1],
                psy[:, 2],
                cy_,
                0.5 * (psy[:, 0] + psy[:, 1]),
                0.5 * (psy[:, 1] + psy[:, 2]),
                0.5 * (psy[:, 2] + psy[:, 0]),
            ]
        )
        all_z = np.concatenate(
            [
                psz[:, 0],
                psz[:, 1],
                psz[:, 2],
                cz,
                0.5 * (psz[:, 0] + psz[:, 1]),
                0.5 * (psz[:, 1] + psz[:, 2]),
                0.5 * (psz[:, 2] + psz[:, 0]),
            ]
        )
        all_c = np.tile(psc, (7, 1))
        all_m = np.tile(psm, 7)
        ix = np.clip(np.round(all_x).astype(np.int32), 0, size - 1)
        iy = np.clip(np.round(all_y).astype(np.int32), 0, size - 1)
        ord_p = np.argsort(all_z)
        ix, iy, all_z, all_c, all_m = ix[ord_p], iy[ord_p], all_z[ord_p], all_c[ord_p], all_m[ord_p]
        img[iy, ix] = all_c
        mbuf[iy, ix] = all_m
        zbuf[iy, ix] = all_z

    big_idx = np.where(~small)[0]
    if len(big_idx) > 0:
        tri_z = pz[big_idx].mean(axis=1)
        big_idx = big_idx[np.argsort(tri_z)]
        for i in big_idx:
            x0, y0, x1, y1, x2, y2 = px[i, 0], py[i, 0], px[i, 1], py[i, 1], px[i, 2], py[i, 2]
            area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(area) < 0.01:
                continue
            x_lo = max(0, int(math.floor(min(x0, x1, x2))))
            x_hi = min(size - 1, int(math.ceil(max(x0, x1, x2))))
            y_lo = max(0, int(math.floor(min(y0, y1, y2))))
            y_hi = min(size - 1, int(math.ceil(max(y0, y1, y2))))
            tz = float(pz[i].mean())
            if x_lo == x_hi and y_lo == y_hi:
                if tz >= zbuf[y_lo, x_lo]:
                    zbuf[y_lo, x_lo] = tz
                    img[y_lo, x_lo] = lit_col[i]
                    mbuf[y_lo, x_lo] = tri_mask[i]
                continue
            gx = np.arange(x_lo, x_hi + 1, dtype=np.float32)[None, :] + 0.5
            gy = np.arange(y_lo, y_hi + 1, dtype=np.float32)[:, None] + 0.5
            w0 = (x1 - x0) * (gy - y0) - (y1 - y0) * (gx - x0)
            w1 = (x2 - x1) * (gy - y1) - (y2 - y1) * (gx - x1)
            w2 = (x0 - x2) * (gy - y2) - (y0 - y2) * (gx - x2)
            mask = (
                (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
                if area > 0
                else (w0 <= 0) & (w1 <= 0) & (w2 <= 0)
            )
            inv_a = 1.0 / area
            pix_z = (w1 * inv_a) * pz[i, 0] + (w2 * inv_a) * pz[i, 1] + (w0 * inv_a) * pz[i, 2]
            sub_z = zbuf[y_lo : y_hi + 1, x_lo : x_hi + 1]
            m2 = mask & (pix_z >= sub_z)
            if m2.any():
                sub_z[m2] = pix_z[m2]
                img[y_lo : y_hi + 1, x_lo : x_hi + 1][m2] = lit_col[i]
                mbuf[y_lo : y_hi + 1, x_lo : x_hi + 1][m2] = tri_mask[i]

    write_png(out_png, (np.clip(img, 0, 1) * 255).astype(np.uint8))
    if out_mask_png is not None:
        write_gray_png(out_mask_png, mbuf)


def matches_word_keyword(lower_name: str, lower_kw: str) -> bool:
    """Exact Python mirror of ABFPVisualCatalog.cpp MatchesWordKeyword() (including -s and -es)."""
    if not lower_kw:
        return False
    nlen = len(lower_name)
    klen = len(lower_kw)
    start = 0
    while start <= nlen - klen:
        pos = lower_name.find(lower_kw, start)
        if pos == -1:
            return False
        left_ok = (pos == 0) or (not lower_name[pos - 1].isalpha())
        after = pos + klen
        right_ok = (after >= nlen) or (not lower_name[after].isalpha())
        if not right_ok and lower_name[after] == "s":
            right_ok = (after + 1 >= nlen) or (not lower_name[after + 1].isalpha())
        elif (
            not right_ok
            and lower_name[after] == "e"
            and after + 1 < nlen
            and lower_name[after + 1] == "s"
        ):
            right_ok = (after + 2 >= nlen) or (not lower_name[after + 2].isalpha())
        if left_ok and right_ok:
            return True
        start = pos + 1
    return False


def load_monster_txt(repo_root: Path) -> str:
    for candidate in (
        repo_root / "lib" / "gamedata" / "monster.txt",
        repo_root / "engine" / "upstream" / "angband" / "lib" / "gamedata" / "monster.txt",
    ):
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8", errors="replace")
    url = "https://raw.githubusercontent.com/angband/angband/f3082213b73f3e463e3d0d60bff4b00462beae6e/lib/gamedata/monster.txt"
    return (
        urllib.request.urlopen(
            urllib.request.Request(url, headers={"User-Agent": "ABFP/1.0"}), timeout=20
        )
        .read()
        .decode("utf-8", errors="replace")
    )


ANGBAND_COLORS = {
    "d": [38, 38, 44],
    "w": [238, 240, 246],
    "s": [132, 138, 148],
    "o": [255, 132, 18],
    "r": [198, 28, 24],
    "g": [28, 146, 68],
    "b": [36, 92, 235],
    "u": [136, 78, 34],
    "D": [88, 92, 102],
    "W": [196, 200, 208],
    "P": [218, 56, 224],
    "y": [246, 222, 34],
    "R": [255, 76, 68],
    "G": [56, 226, 74],
    "B": [52, 212, 244],
    "U": [194, 132, 74],
    "p": [148, 32, 162],
    "v": [144, 58, 248],
    "t": [22, 166, 166],
    "m": [116, 114, 56],
    "Y": [252, 242, 146],
    "i": [240, 38, 166],
    "T": [54, 236, 212],
    "V": [184, 168, 255],
    "I": [255, 132, 148],
    "M": [186, 180, 28],
    "z": [156, 188, 208],
    "Z": [34, 174, 255],
}


def compute_variant_scale(name: str, is_unique: bool) -> float:
    """Exact Python mirror of ABFPCreatureActor.cpp ComputeVariantScaleMul()."""
    lo = name.lower()
    def _has_word(w: str) -> bool:
        return bool(re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", lo))
    mul = 1.0
    if any(_has_word(k) for k in ("small", "baby", "little", "scruffy", "tiny")):
        mul = 0.75
    elif any(_has_word(k) for k in ("young", "novice", "apprentice", "acolyte", "filthy", "pitiful")):
        mul = 0.88
    elif any(_has_word(k) for k in ("ancient", "great", "greater", "elder", "grand master", "archlich", "wyrm")):
        mul = 1.22
    elif any(_has_word(k) for k in ("uruk", "captain", "chieftain", "chief", "king", "lord", "master")):
        mul = 1.13
    elif any(_has_word(k) for k in ("large", "mature", "cave", "veteran")):
        mul = 1.09
    if any(_has_word(k) for k in ("hobbit", "halfling", "gnome")):
        mul *= 0.78
    elif any(_has_word(k) for k in ("dwarf", "dwarven")) or "stonefoot" in lo:
        mul *= 0.86
    elif "pseudo-dragon" in lo or "pseudodragon" in lo:
        mul *= 0.84
    if is_unique:
        mul *= 1.10
    return round(max(0.62, min(1.44, mul)), 2)


def build_interactive_html(
    rows: list,
    manifest_creatures: list,
    thumbs_b64: dict,
    masks_b64: dict,
    max_depth: int,
    embedded_inline: bool,
) -> str:
    by_id = {c["id"]: c for c in manifest_creatures}

    monsters_js = []
    model_usage = {}
    n_unique = 0
    for m, cid, kw in rows:
        is_def = kw == "(default)"
        c = by_id[cid]
        flags_set = set(m.get("flags", []))
        is_u = "UNIQUE" in flags_set
        if is_u:
            n_unique += 1
        fl_str = (
            ("u" if is_u else "")
            + ("m" if "ATTR_MULTI" in flags_set else "")
            + ("c" if "ATTR_CLEAR" in flags_set else "")
            + ("f" if "ATTR_FLICKER" in flags_set else "")
            + ("i" if "INVISIBLE" in flags_set else "")
        )
        sc = compute_variant_scale(m["name"], is_u)
        eff_h = int(round(c.get("target_height_cm", 175) * sc))
        monsters_js.append(
            {
                "n": m["name"],
                "b": m["base"],
                "d": m["depth"],
                "c": cid,
                "k": kw,
                "h": eff_h,
                "sc": sc,
                "col": m.get("color", ""),
                "fl": fl_str,
                "def": 1 if is_def else 0,
            }
        )
        mu = model_usage.setdefault(cid, {"count": 0, "min_d": 999, "samples": []})
        mu["count"] += 1
        mu["min_d"] = min(mu["min_d"], m["depth"])
        if len(mu["samples"]) < 4:
            mu["samples"].append(f'{m["name"]} (DL{m["depth"]})')

    models_js = []
    for c in manifest_creatures:
        cid = c["id"]
        mu = model_usage.get(cid, {"count": 0, "min_d": 999, "samples": []})
        rot = c.get("rotation_offset", [0, -90, 0])
        models_js.append(
            {
                "id": cid,
                "h": c.get("target_height_cm", 175),
                "cnt": mu["count"],
                "min_d": mu["min_d"] if mu["count"] else -1,
                "samples": mu["samples"],
                "yaw": rot[1] if len(rot) >= 2 else -90,
            }
        )

    n_default = sum(1 for r in monsters_js if r["def"])
    n_models = len(models_js)
    scroller_css = "max-height: 760px; overflow-y: auto; padding-right: 4px;" if embedded_inline else ""
    standalone_css = (
        ""
        if embedded_inline
        else (
            ":root { --background: #10131a; --foreground: #eaeaea; --muted-foreground: #9aa0ad; "
            "--card: #161a23; --secondary: #1e2330; --border: #2c3344; --ring: #e5b567; "
            "--primary: #e5b567; --primary-foreground: #111318; --warning: #f59e0b; "
            "--destructive: #ef4444; --success: #68d391; --code-background: #121620; "
            "--radius: 7px; --font-sans: system-ui, -apple-system, sans-serif; "
            "--font-mono: ui-monospace, SFMono-Regular, Menlo, monospace; }\n"
            "body { background: var(--background); padding: 18px 22px; }\n"
        )
    )

    data_blob = json.dumps(
        {
            "monsters": monsters_js,
            "models": models_js,
            "thumbs": thumbs_b64,
            "masks": masks_b64,
            "colors": ANGBAND_COLORS,
            "maxDepth": max_depth,
            "defaultCount": n_default,
            "uniqueCount": n_unique,
        },
        separators=(",", ":"),
    ).replace("</", "<\\/")

    title_str = (
        f"Full Bestiary Visual Audit — All Depths (DL 0–{max_depth})"
        if max_depth >= 100
        else f"Bestiary Visual Audit — DL 0–{max_depth} ({max_depth * 50} ft)"
    )

    return f"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html_lib.escape(title_str)}</title>
<style>
* {{ box-sizing: border-box; }}
{standalone_css}body {{ margin: 0; font-family: var(--font-sans, system-ui, -apple-system, sans-serif); color: var(--foreground, #eaeaea); font-size: 12px; }}
.topbar {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; padding-bottom: 10px; margin-bottom: 10px; border-bottom: 1px solid var(--border, #2e3340); }}
.stats {{ font-size: 12px; color: var(--muted-foreground, #9aa0ad); }}
.stats strong {{ color: var(--foreground, #eaeaea); }}
.tabs {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
.btn {{ appearance: none; border: 1px solid var(--border, #323846); background: var(--secondary, #1c202a); color: var(--foreground, #e5e7eb); border-radius: var(--radius, 6px); padding: 5px 9px; font-size: 11.5px; cursor: pointer; font-family: inherit; transition: border-color .12s, background .12s; }}
.btn:hover {{ border-color: var(--primary, #e5b567); }}
.btn.active {{ background: var(--primary, #e5b567); color: var(--primary-foreground, #111318); border-color: var(--primary, #e5b567); font-weight: 600; }}
.btn.warn.active {{ background: var(--warning, #f59e0b); border-color: var(--warning, #f59e0b); color: var(--primary-foreground, #111318); }}
.btn.danger {{ border-color: var(--destructive, #ef4444); color: var(--destructive, #f87171); }}
.controls {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 10px; }}
.search {{ flex: 1 1 180px; min-width: 150px; background: var(--card, #141821); border: 1px solid var(--border, #323846); color: var(--foreground, #eaeaea); border-radius: var(--radius, 6px); padding: 6px 9px; font-size: 12px; font-family: inherit; outline: none; }}
.search:focus {{ border-color: var(--ring, #e5b567); }}
.markbar {{ display: none; background: var(--card, #181c26); border: 1px solid var(--warning, #f59e0b); border-radius: var(--radius, 8px); padding: 10px 12px; margin-bottom: 10px; }}
.markbar.show {{ display: block; }}
.markbar-hdr {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 6px; }}
.markbar-title {{ font-weight: 600; color: var(--warning, #f6ad55); font-size: 12px; }}
.mark-chips {{ display: flex; flex-wrap: wrap; gap: 5px; max-height: 76px; overflow-y: auto; }}
.chip {{ display: inline-flex; align-items: center; gap: 5px; background: var(--secondary, #232836); border: 1px solid var(--border, #383f52); border-radius: 999px; padding: 2px 8px; font-size: 11px; }}
.chip button {{ background: none; border: none; color: var(--muted-foreground, #9aa0ad); cursor: pointer; padding: 0; font-size: 12px; line-height: 1; }}
.chip button:hover {{ color: var(--destructive, #ef4444); }}
.export-box {{ display: none; width: 100%; margin-top: 8px; height: 74px; background: var(--code-background, #10141d); color: var(--foreground, #eaeaea); border: 1px solid var(--border, #323846); border-radius: var(--radius, 6px); padding: 6px 8px; font-family: var(--font-mono, monospace); font-size: 11px; resize: vertical; }}
.export-box.show {{ display: block; }}
.scroller {{ {scroller_css} }}
section {{ margin-bottom: 14px; }}
.depth-hdr {{ position: sticky; top: 0; z-index: 2; background: var(--background, #10131a); padding: 5px 0; margin: 0 0 8px 0; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase; color: var(--primary, #e5b567); display: flex; align-items: center; gap: 6px; border-bottom: 1px solid var(--border, #252a36); }}
.cnt {{ font-size: 10.5px; padding: 1px 6px; border-radius: 999px; background: var(--secondary, #252a36); color: var(--foreground, #ddd); }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(138px, 1fr)); gap: 8px; }}
.card {{ position: relative; background: var(--card, #161a23); border: 1.5px solid var(--border, #292f3d); border-radius: var(--radius, 8px); overflow: hidden; display: flex; flex-direction: column; cursor: pointer; transition: border-color .12s; user-select: none; }}
.card.unique {{ border-color: rgba(234, 179, 8, 0.45); }}
.card:hover {{ border-color: var(--primary, #e5b567); }}
.card.marked {{ border-color: var(--warning, #f59e0b); box-shadow: 0 0 0 1px var(--warning, #f59e0b) inset; }}
.card img {{ width: 100%; height: 110px; object-fit: contain; background: var(--code-background, #10141d); display: block; }}
.flag-pill {{ position: absolute; top: 5px; right: 5px; font-size: 9.5px; font-weight: 700; padding: 2px 6px; border-radius: 999px; background: var(--warning, #f59e0b); color: var(--primary-foreground, #111318); display: none; z-index: 2; }}
.card.marked .flag-pill {{ display: block; }}
.depth-pill {{ position: absolute; top: 5px; left: 5px; font-size: 9.5px; font-family: var(--font-mono, monospace); padding: 1px 5px; border-radius: 4px; background: var(--popover, #121620); color: var(--foreground, #d6dce8); border: 1px solid var(--border, #2f3646); opacity: 0.92; display: inline-flex; align-items: center; gap: 4px; }}
.swatch {{ width: 7px; height: 7px; border-radius: 50%; display: inline-block; border: 1px solid rgba(255,255,255,0.35); flex-shrink: 0; }}
.fx-row {{ position: absolute; top: 88px; left: 5px; right: 5px; display: flex; gap: 3px; flex-wrap: nowrap; overflow: hidden; pointer-events: none; }}
.fx {{ font-size: 8.5px; font-weight: 700; padding: 1px 4px; border-radius: 3px; letter-spacing: 0.03em; background: rgba(12,15,22,0.86); border: 1px solid rgba(255,255,255,0.16); color: #e2e8f0; }}
.fx.u {{ color: #fbbf24; border-color: rgba(251,191,36,0.55); }}
.fx.m {{ color: #f472b6; border-color: rgba(244,114,182,0.55); }}
.fx.c {{ color: #67e8f9; border-color: rgba(103,232,249,0.55); }}
.fx.f {{ color: #fb923c; border-color: rgba(251,146,60,0.55); }}
.meta {{ padding: 6px 8px; display: flex; flex-direction: column; gap: 2px; }}
.mname {{ font-size: 11.5px; font-weight: 600; line-height: 1.22; word-break: break-word; }}
.mbase {{ font-size: 10px; color: var(--muted-foreground, #9aa0ad); line-height: 1.25; }}
.badge {{ margin-top: 2px; font-size: 9.5px; font-family: var(--font-mono, monospace); color: var(--success, #68d391); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.badge.warn {{ color: var(--warning, #f6ad55); }}
.kw {{ opacity: 0.78; }}
.empty {{ padding: 24px; text-align: center; color: var(--muted-foreground, #9aa0ad); }}
.copied {{ color: var(--success, #68d391); font-size: 11px; margin-left: 6px; display: none; }}
</style></head><body>
<div class="topbar">
  <div class="stats" id="statsLine"></div>
  <div class="tabs">
    <button class="btn" id="tabModels" data-view="models">All {n_models} 3D Models</button>
    <button class="btn active" id="tabDepths" data-view="depths">All Monsters by Depth (DL 0–{max_depth})</button>
  </div>
</div>

<div class="markbar" id="markBar">
  <div class="markbar-hdr">
    <span class="markbar-title" id="markTitle">Marked for Improvement (0)</span>
    <div class="tabs">
      <button class="btn active" id="copyBtn">Copy Marked List</button>
      <button class="btn" id="toggleExportBtn">Show Text</button>
      <button class="btn danger" id="clearBtn">Clear</button>
      <span class="copied" id="copiedMsg">Copied!</span>
    </div>
  </div>
  <div class="mark-chips" id="markChips"></div>
  <textarea class="export-box" id="exportBox" readonly></textarea>
</div>

<div class="controls">
  <input class="search" id="searchBox" type="text" placeholder="Filter by monster name, species, or 3D model id..." />
  <div class="tabs" id="tierPills"></div>
</div>

<div class="scroller" id="content"></div>

<script>
const DATA = {data_blob};
const TIERS = [
  {{ id: "all", label: "All Depths" }},
  {{ id: "0-0", label: "DL 0 Town", lo: 0, hi: 0 }},
  {{ id: "1-5", label: "DL 1–5", lo: 1, hi: 5 }},
  {{ id: "6-15", label: "DL 6–15", lo: 6, hi: 15 }},
  {{ id: "16-30", label: "DL 16–30", lo: 16, hi: 30 }},
  {{ id: "31-50", label: "DL 31–50", lo: 31, hi: 50 }},
  {{ id: "51-75", label: "DL 51–75", lo: 51, hi: 75 }},
  {{ id: "76-100", label: "DL 76–100", lo: 76, hi: 100 }},
  {{ id: "unique", label: "Uniques (" + DATA.uniqueCount + ")" }},
  {{ id: "default", label: "Fallback Only (" + DATA.defaultCount + ")", warn: true }},
  {{ id: "marked", label: "Marked Only", warn: true }},
];

let currentView = "depths";
let currentTier = "all";
let query = "";
const STORE_KEY = "abfp_bestiary_marked_v1";
const marked = new Map();
try {{
  const saved = JSON.parse(localStorage.getItem(STORE_KEY) || "[]");
  if (Array.isArray(saved)) {{
    for (const pair of saved) {{
      if (Array.isArray(pair) && pair.length === 2) marked.set(pair[0], pair[1]);
    }}
  }}
}} catch (e) {{}}

function saveMarked() {{
  try {{ localStorage.setItem(STORE_KEY, JSON.stringify(Array.from(marked.entries()))); }} catch (e) {{}}
}}

function formatMarkedText() {{
  return "Marked for improvement (" + marked.size + "):\\n" +
    Array.from(marked.values()).map(v => "- " + v).join("\\n");
}}

function esc(s) {{
  return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
}}

// Selective Angband variant preview compositor (mirrors UE 5.8 M_ABFP_CreatureTexturedMaster)
const baseImgCache = new Map();
const variantUrlCache = new Map();
const workCanvas = document.createElement("canvas");
const workCtx = workCanvas.getContext("2d", {{ willReadFrequently: true }});

function loadImg(src) {{
  return new Promise(resolve => {{
    const im = new Image();
    im.onload = () => resolve(im);
    im.onerror = () => resolve(null);
    im.src = src;
  }});
}}

async function getBasePixels(cid) {{
  if (baseImgCache.has(cid)) return baseImgCache.get(cid);
  const p = (async () => {{
    const [rgbIm, maskIm] = await Promise.all([loadImg(DATA.thumbs[cid]), loadImg(DATA.masks[cid])]);
    if (!rgbIm || !maskIm) return null;
    const w = rgbIm.naturalWidth || 144, h = rgbIm.naturalHeight || 144;
    workCanvas.width = w; workCanvas.height = h;
    workCtx.drawImage(rgbIm, 0, 0, w, h);
    const rgb = new Uint8ClampedArray(workCtx.getImageData(0, 0, w, h).data);
    workCtx.clearRect(0, 0, w, h);
    workCtx.drawImage(maskIm, 0, 0, w, h);
    const mdata = workCtx.getImageData(0, 0, w, h).data;
    const mask = new Uint8Array(w * h);
    for (let i = 0; i < w * h; i++) mask[i] = mdata[i * 4];
    return {{ w, h, rgb, mask }};
  }})();
  baseImgCache.set(cid, p);
  return p;
}}

function hsvToRgb(h, s, v) {{
  const i = Math.floor(h * 6), f = h * 6 - i;
  const p = v * (1 - s), q = v * (1 - f * s), t = v * (1 - (1 - f) * s);
  const m = i % 6;
  const r = m === 0 ? v : m === 1 ? q : m === 2 ? p : m === 3 ? p : m === 4 ? t : v;
  const g = m === 0 ? t : m === 1 ? v : m === 2 ? v : m === 3 ? q : m === 4 ? p : p;
  const b = m === 0 ? p : m === 1 ? p : m === 2 ? t : m === 3 ? v : m === 4 ? v : q;
  return [r * 255, g * 255, b * 255];
}}

async function renderVariantThumb(cid, colCode, fl) {{
  const vkey = cid + "|" + colCode + "|" + fl;
  if (variantUrlCache.has(vkey)) return variantUrlCache.get(vkey);
  const target = DATA.colors[colCode];
  const isMulti = fl.includes("m");
  const isClear = fl.includes("c") || fl.includes("i");
  const isUnique = fl.includes("u");
  if (!target && !isMulti && !isClear && !isUnique) return DATA.thumbs[cid];
  const base = await getBasePixels(cid);
  if (!base) return DATA.thumbs[cid];

  const {{ w, h, rgb, mask }} = base;
  workCanvas.width = w; workCanvas.height = h;
  const out = workCtx.createImageData(w, h);
  const dst = out.data;
  const tr = target ? target[0] : 255, tg = target ? target[1] : 255, tb = target ? target[2] : 255;
  const tintAmt = isClear ? 0.54 : 0.82;

  for (let y = 0; y < h; y++) {{
    for (let x = 0; x < w; x++) {{
      const pi = y * w + x;
      const o = pi * 4;
      let r = rgb[o], g = rgb[o + 1], b = rgb[o + 2];
      const mk = mask[pi];
      if (mk > 0) {{
        // Edge detection for subtle Unique / Clear Fresnel rim preview
        const isEdge = (x > 0 && mask[pi - 1] === 0) || (x + 1 < w && mask[pi + 1] === 0) ||
                       (y > 0 && mask[pi - w] === 0) || (y + 1 < h && mask[pi + w] === 0);
        if (mk >= 200 && (target || isMulti)) {{
          const lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0;
          const k = Math.min(1.38, lum * 1.42 + 0.08);
          let rr = tr, gg = tg, bb = tb;
          if (isMulti) {{
            const c = hsvToRgb(((x + y * 0.6) / (w * 1.25)) % 1.0, 0.85, 1.0);
            rr = c[0]; gg = c[1]; bb = c[2];
          }}
          r = r * (1 - tintAmt) + rr * k * tintAmt;
          g = g * (1 - tintAmt) + gg * k * tintAmt;
          b = b * (1 - tintAmt) + bb * k * tintAmt;
        }}
        if (isClear) {{
          r = r * 0.48 + 76; g = g * 0.56 + 112; b = b * 0.64 + 132;
          if (isEdge) {{ r += 55; g += 95; b += 110; }}
        }} else if (isUnique && isEdge) {{
          r = r * 0.35 + 255 * 0.65; g = g * 0.35 + 206 * 0.65; b = b * 0.35 + 64 * 0.65;
        }}
      }}
      dst[o] = r > 255 ? 255 : (r < 0 ? 0 : r);
      dst[o + 1] = g > 255 ? 255 : (g < 0 ? 0 : g);
      dst[o + 2] = b > 255 ? 255 : (b < 0 ? 0 : b);
      dst[o + 3] = 255;
    }}
  }}
  workCtx.putImageData(out, 0, 0);
  const url = workCanvas.toDataURL("image/png");
  variantUrlCache.set(vkey, url);
  return url;
}}

let imgObserver = null;
function hydrateVariantImages() {{
  if (imgObserver) imgObserver.disconnect();
  const imgs = Array.from(document.querySelectorAll("img[data-cid]"));
  if (imgs.length === 0) return;
  const applyOne = img => {{
    const cid = img.dataset.cid, col = img.dataset.col || "", fl = img.dataset.fl || "";
    renderVariantThumb(cid, col, fl).then(url => {{
      if (img.isConnected) img.src = url;
    }});
  }};
  if ("IntersectionObserver" in window) {{
    imgObserver = new IntersectionObserver(entries => {{
      for (const en of entries) {{
        if (!en.isIntersecting) continue;
        const im = en.target;
        imgObserver.unobserve(im);
        applyOne(im);
      }}
    }}, {{ root: document.getElementById("content"), rootMargin: "220px" }});
    for (const im of imgs) imgObserver.observe(im);
  }} else {{
    for (const im of imgs) applyOne(im);
  }}
}}

function updateStats() {{
  document.getElementById("statsLine").innerHTML =
    "<strong>" + DATA.monsters.length + "</strong> monsters (DL 0–" + DATA.maxDepth + ") · " +
    "<strong>" + DATA.models.length + "</strong> unique 3D models · " +
    "<strong>" + DATA.defaultCount + "</strong> default fallback · Selective Angband palette + gear variants · Click to mark";
}}

function renderTierPills() {{
  const el = document.getElementById("tierPills");
  if (currentView === "models") {{
    const opts = [
      {{ id: "all", label: "All " + DATA.models.length + " Models" }},
      {{ id: "used", label: "Active Models" }},
      {{ id: "marked", label: "Marked Only", warn: true }},
    ];
    el.innerHTML = opts.map(t =>
      '<button class="btn ' + (t.warn ? "warn " : "") + (currentTier === t.id ? "active" : "") + '" data-tier="' + t.id + '">' + t.label + '</button>'
    ).join("");
  }} else {{
    el.innerHTML = TIERS.map(t =>
      '<button class="btn ' + (t.warn ? "warn " : "") + (currentTier === t.id ? "active" : "") + '" data-tier="' + t.id + '">' + t.label + '</button>'
    ).join("");
  }}
}}

function renderMarkBar() {{
  const bar = document.getElementById("markBar");
  const title = document.getElementById("markTitle");
  const chips = document.getElementById("markChips");
  const box = document.getElementById("exportBox");
  if (marked.size === 0) {{
    bar.classList.remove("show");
    box.classList.remove("show");
    return;
  }}
  bar.classList.add("show");
  title.textContent = "Marked for Improvement (" + marked.size + ")";
  chips.innerHTML = Array.from(marked.entries()).map(([k, label]) =>
    '<span class="chip">' + esc(label) + '<button data-unmark="' + esc(k) + '" title="Remove">×</button></span>'
  ).join("");
  box.value = formatMarkedText();
}}

function renderContent() {{
  const container = document.getElementById("content");
  const q = query.trim().toLowerCase();

  if (currentView === "models") {{
    let list = DATA.models.filter(m => {{
      const key = "model:" + m.id;
      if (currentTier === "marked" && !marked.has(key)) return false;
      if (currentTier === "used" && m.cnt === 0) return false;
      if (!q) return true;
      return m.id.toLowerCase().includes(q) || m.samples.join(" ").toLowerCase().includes(q);
    }});
    if (list.length === 0) {{
      container.innerHTML = '<div class="empty">No models match this filter.</div>';
      return;
    }}
    const cards = list.map(m => {{
      const key = "model:" + m.id;
      const isMarked = marked.has(key);
      const label = m.id + " (" + m.cnt + " monsters)";
      const dtag = m.min_d >= 0 ? "DL" + m.min_d + "+" : "unused";
      const sampleTxt = m.samples.slice(0, 2).join(", ") || "no keyword hits";
      return '<div class="card ' + (isMarked ? "marked" : "") + '" data-key="' + esc(key) + '" data-label="' + esc(label) + '">' +
        '<span class="depth-pill">' + dtag + '</span>' +
        '<span class="flag-pill">IMPROVE</span>' +
        '<img src="' + DATA.thumbs[m.id] + '" alt="' + esc(m.id) + '" loading="lazy" />' +
        '<div class="meta">' +
          '<div class="mname">' + esc(m.id) + '</div>' +
          '<div class="mbase">' + m.cnt + ' monsters · ' + m.h + 'cm · yaw ' + m.yaw + '°</div>' +
          '<div class="badge" title="' + esc(m.samples.join(", ")) + '">' + esc(sampleTxt) + '</div>' +
        '</div></div>';
    }}).join("");
    container.innerHTML = '<section><div class="depth-hdr">Master 3D Creature Catalog <span class="cnt">' + list.length + '</span></div><div class="grid">' + cards + '</div></section>';
    return;
  }}

  const tierObj = TIERS.find(t => t.id === currentTier);
  const filtered = DATA.monsters.filter(m => {{
    const key = "mon:" + m.d + ":" + m.n;
    if (currentTier === "marked" && !marked.has(key)) return false;
    if (currentTier === "default" && !m.def) return false;
    if (currentTier === "unique" && !m.fl.includes("u")) return false;
    if (tierObj && tierObj.lo !== undefined && (m.d < tierObj.lo || m.d > tierObj.hi)) return false;
    if (!q) return true;
    return m.n.toLowerCase().includes(q) || m.b.toLowerCase().includes(q) || m.c.toLowerCase().includes(q) || m.k.toLowerCase().includes(q);
  }});

  if (filtered.length === 0) {{
    container.innerHTML = '<div class="empty">No monsters match this filter.</div>';
    return;
  }}

  const byDepth = new Map();
  for (const m of filtered) {{
    if (!byDepth.has(m.d)) byDepth.set(m.d, []);
    byDepth.get(m.d).push(m);
  }}
  const depths = Array.from(byDepth.keys()).sort((a, b) => a - b);
  const sections = depths.map(d => {{
    const list = byDepth.get(d);
    const title = d === 0 ? "Depth 0 — Town" : ("Depth " + d + " (" + (d * 50) + " ft)");
    const cards = list.map(m => {{
      const key = "mon:" + m.d + ":" + m.n;
      const isMarked = marked.has(key);
      const isU = m.fl.includes("u");
      const label = m.n + " (DL" + m.d + ", model: " + m.c + ")";
      const badgeCls = m.def ? "badge warn" : "badge";
      const rgb = DATA.colors[m.col];
      const swStyle = rgb ? ('background:rgb(' + rgb[0] + ',' + rgb[1] + ',' + rgb[2] + ')') : 'background:#888';
      let fxHtml = "";
      if (isU) fxHtml += '<span class="fx u">★ UNIQUE</span>';
      if (m.fl.includes("m")) fxHtml += '<span class="fx m">MULTI</span>';
      if (m.fl.includes("c")) fxHtml += '<span class="fx c">CLEAR</span>';
      else if (m.fl.includes("i")) fxHtml += '<span class="fx c">INVIS</span>';
      if (m.fl.includes("f")) fxHtml += '<span class="fx f">FLICKER</span>';
      const scTxt = m.sc !== 1 ? (' · ' + m.sc + '×') : '';
      return '<div class="card ' + (isU ? "unique " : "") + (isMarked ? "marked" : "") + '" data-key="' + esc(key) + '" data-label="' + esc(label) + '">' +
        '<span class="depth-pill"><span class="swatch" style="' + swStyle + '"></span>DL' + m.d + '</span>' +
        '<span class="flag-pill">IMPROVE</span>' +
        (fxHtml ? '<div class="fx-row">' + fxHtml + '</div>' : '') +
        '<img src="' + DATA.thumbs[m.c] + '" data-cid="' + esc(m.c) + '" data-col="' + esc(m.col) + '" data-fl="' + esc(m.fl) + '" alt="' + esc(m.n) + '" loading="lazy" />' +
        '<div class="meta">' +
          '<div class="mname">' + esc(m.n) + '</div>' +
          '<div class="mbase">' + esc(m.b) + ' · ' + m.h + 'cm' + scTxt + '</div>' +
          '<div class="' + badgeCls + '" title="' + esc(m.c + " (" + m.k + ")") + '">' + esc(m.c) + ' <span class="kw">(' + esc(m.k) + ')</span></div>' +
        '</div></div>';
    }}).join("");
    return '<section><div class="depth-hdr">' + title + ' <span class="cnt">' + list.length + '</span></div><div class="grid">' + cards + '</div></section>';
  }}).join("");

  container.innerHTML = sections;
  hydrateVariantImages();
}}

document.getElementById("tabModels").addEventListener("click", () => {{
  currentView = "models";
  currentTier = "all";
  document.getElementById("tabModels").classList.add("active");
  document.getElementById("tabDepths").classList.remove("active");
  renderTierPills();
  renderContent();
}});
document.getElementById("tabDepths").addEventListener("click", () => {{
  currentView = "depths";
  currentTier = "all";
  document.getElementById("tabDepths").classList.add("active");
  document.getElementById("tabModels").classList.remove("active");
  renderTierPills();
  renderContent();
}});
document.getElementById("tierPills").addEventListener("click", e => {{
  const btn = e.target.closest("button[data-tier]");
  if (!btn) return;
  currentTier = btn.dataset.tier;
  renderTierPills();
  renderContent();
}});
document.getElementById("searchBox").addEventListener("input", e => {{
  query = e.target.value || "";
  renderContent();
}});
document.getElementById("content").addEventListener("click", e => {{
  const card = e.target.closest(".card[data-key]");
  if (!card) return;
  const key = card.dataset.key;
  if (marked.has(key)) {{
    marked.delete(key);
    card.classList.remove("marked");
  }} else {{
    marked.set(key, card.dataset.label);
    card.classList.add("marked");
  }}
  saveMarked();
  renderMarkBar();
}});
document.getElementById("markChips").addEventListener("click", e => {{
  const btn = e.target.closest("button[data-unmark]");
  if (!btn) return;
  marked.delete(btn.dataset.unmark);
  saveMarked();
  renderMarkBar();
  renderContent();
}});
document.getElementById("clearBtn").addEventListener("click", () => {{
  marked.clear();
  saveMarked();
  renderMarkBar();
  renderContent();
}});
document.getElementById("toggleExportBtn").addEventListener("click", () => {{
  const box = document.getElementById("exportBox");
  box.classList.toggle("show");
  if (box.classList.contains("show")) {{
    box.value = formatMarkedText();
    box.focus();
    box.select();
  }}
}});
document.getElementById("copyBtn").addEventListener("click", () => {{
  const text = formatMarkedText();
  const box = document.getElementById("exportBox");
  box.value = text;
  const finish = () => {{
    const msg = document.getElementById("copiedMsg");
    msg.style.display = "inline";
    setTimeout(() => {{ msg.style.display = "none"; }}, 1800);
  }};
  if (navigator.clipboard && navigator.clipboard.writeText) {{
    navigator.clipboard.writeText(text).then(finish).catch(() => {{
      box.classList.add("show");
      box.select();
      try {{ document.execCommand("copy"); }} catch (e) {{}}
      finish();
    }});
  }} else {{
    box.classList.add("show");
    box.select();
    try {{ document.execCommand("copy"); }} catch (e) {{}}
    finish();
  }}
}});

// Initial state: show All Monsters by Depth (DL 0–{max_depth})
document.getElementById("tabDepths").classList.add("active");
document.getElementById("tabModels").classList.remove("active");
updateStats();
renderMarkBar();
renderTierPills();
renderContent();
</script>
</body></html>"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-depth", type=int, default=100, help="Maximum dungeon depth (default: 100 = all depths)")
    parser.add_argument("--out-html", required=True, help="Output HTML path")
    parser.add_argument("--thumb-size", type=int, default=144, help="Thumbnail square resolution in px")
    parser.add_argument("--thumb-dir", default="/tmp/abfp_bestiary_thumbs", help="Cache directory for rendered PNG thumbnails")
    parser.add_argument("--reuse-thumbs", action="store_true", help="Reuse existing PNG thumbnails in --thumb-dir if present")
    parser.add_argument("--inline-mode", action="store_true", help="Bound scroll area cleanly for inline chat html_render")
    parser.add_argument("--legacy", action="store_true", help="Ignore assets/hyperreal/meshes/ and render legacy assets/raw/ meshes")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    raw_root = repo_root / "assets" / "raw"
    hyperreal_root = repo_root / "assets" / "hyperreal" / "meshes" / "creatures"
    manifest = json.loads((repo_root / "assets" / "manifest.json").read_text(encoding="utf-8"))
    merge_fn = load_merger(repo_root)

    mtxt = load_monster_txt(repo_root)
    monsters = []
    cur = {}
    for line in mtxt.splitlines():
        if line.startswith("name:"):
            if cur:
                monsters.append(cur)
            cur = {"name": line.split(":", 1)[1].strip(), "base": "", "depth": 999, "color": "", "flags": []}
        elif line.startswith("base:"):
            cur["base"] = line.split(":", 1)[1].strip()
        elif line.startswith("depth:"):
            cur["depth"] = int(line.split(":", 1)[1].strip())
        elif line.startswith("color:"):
            cur["color"] = line.split(":", 1)[1].strip()
        elif line.startswith("flags:"):
            cur["flags"].extend(x.strip() for x in line.split(":", 1)[1].split("|") if x.strip())
    if cur:
        monsters.append(cur)

    selected = [m for m in monsters if m["name"] != "<player>" and m["depth"] <= args.max_depth]
    selected.sort(key=lambda x: (x["depth"], x["name"].lower()))

    manifest_creatures = manifest["creatures"]
    by_id = {c["id"]: c for c in manifest_creatures}
    default_id = "kaykit_rogue_hooded"

    rows = []
    needed_ids = set(by_id.keys())
    for m in selected:
        lname = m["name"].lower()
        matched_id = None
        matched_kw = None
        for c in manifest_creatures:
            for kw in c.get("keywords", []):
                if matches_word_keyword(lname, kw.lower()):
                    matched_id = c["id"]
                    matched_kw = kw
                    break
            if matched_id:
                break
        if not matched_id:
            matched_id = default_id
            matched_kw = "(default)"
        needed_ids.add(matched_id)
        rows.append((m, matched_id, matched_kw))

    out_html = Path(args.out_html).resolve()
    thumb_dir = Path(args.thumb_dir).resolve()
    thumb_dir.mkdir(parents=True, exist_ok=True)
    draco_cache = Path("/tmp/abfp_draco_decoded")
    merger_mtime = (repo_root / "tools" / "merge-kaykit-glb.py").stat().st_mtime

    thumbs_b64 = {}
    masks_b64 = {}
    for cid in sorted(needed_ids):
        c = dict(by_id[cid])
        hr_path = hyperreal_root / f"{cid}.glb"
        if not args.legacy and hr_path.is_file() and hr_path.stat().st_size > 8192:
            c["_is_hyperreal"] = True
            render_src = hr_path
        else:
            src = raw_root / c["dest"]
            render_src = src
            if c.get("merge_kaykit_body"):
                merged = draco_cache / f"{cid}_unified.glb"
                draco_cache.mkdir(parents=True, exist_ok=True)
                if not merged.is_file() or merged.stat().st_mtime < max(src.stat().st_mtime, merger_mtime):
                    merge_fn(src, merged)
                render_src = merged
            else:
                render_src = maybe_decode_draco(src, draco_cache, cid)
        png_path = thumb_dir / f"{cid}.png"
        mask_path = thumb_dir / f"{cid}_mask.png"
        if not (args.reuse_thumbs and png_path.is_file() and mask_path.is_file()):
            render_mesh_thumbnail(render_src, png_path, c, size=args.thumb_size, out_mask_png=mask_path)
        thumbs_b64[cid] = "data:image/png;base64," + base64.b64encode(png_path.read_bytes()).decode("ascii")
        masks_b64[cid] = "data:image/png;base64," + base64.b64encode(mask_path.read_bytes()).decode("ascii")
        tag = "[2K]" if c.get("_is_hyperreal") else "[raw]"
        print(f"Rendered {tag} {cid:28s} -> {png_path.name}")

    html_doc = build_interactive_html(
        rows=rows,
        manifest_creatures=manifest_creatures,
        thumbs_b64=thumbs_b64,
        masks_b64=masks_b64,
        max_depth=args.max_depth,
        embedded_inline=args.inline_mode,
    )
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html_doc, encoding="utf-8")
    print(
        f"Wrote full bestiary sheet ({len(rows)} monsters across DL 0-{args.max_depth}, "
        f"{len(needed_ids)} unique meshes, {len(html_doc) // 1024} KB) to {out_html}"
    )


if __name__ == "__main__":
    main()

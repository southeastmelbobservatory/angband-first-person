#!/usr/bin/env python3
"""Generate bespoke CC0 procedural 3D GLB meshes with embedded 3-map PBR textures
(Albedo + OpenGL Normal + ORM Occlusion/Roughness/Metallic) for iconic classic
Angband dungeon creatures that lack high-detail external CC0 models:
  - Floating Eye (hovering veiny eyeball + glossy cornea/iris + 9 optic tendrils)
  - Mushroom Patch (multi-cap spotted toadstool cluster + radial gills on mossy mound)
  - Fungal Mold (spreading cluster of bumpy mold cushions & glowing spore pods)
  - Giant Ant (segmented armored carapace, compound eyes, mandibles, antennae, 6 legs)
  - Giant Centipede (S-curved 12-segment armored body + 22 jointed legs + pincers)
  - Worm Mass (tangled writhing cluster of 10 ringed segmented worms)
  - Giant Louse / Beetle (ribbed domed carapace shell + mandibles + 6 legs)
  - Dungeon Slime / Jelly (glistening organic dome + oozing pseudopods)
  - Giant Frog (crouching warty frog + protruding golden eyes + muscular hind legs)
  - Reared Cobra / Serpent (coiled base + flared hooded strike pose + fangs + forked tongue)
  - Gelatinous Cube (rippling glassy cube with suspended internal skull & bones)
  - Cave Spider (armored cephalothorax + patterned abdomen + 8 articulated legs + fangs + 8 crimson eyes)

Also generates shared seamless 256x256 organic micro-detail PBR maps
(_shared_organic_detail.png and _shared_organic_normal.png) used by Unreal's
shared M_ABFP_CreaturePBRMaster material for untextured CC0 beast meshes.

Uses Python 3 standard library ONLY (math, struct, json, zlib, random) so it runs
reliably inside Windows Python, WSL, and Unreal Engine's embedded Python interpreter.
"""

import json
import math
import random
import struct
import zlib
from pathlib import Path


def v_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def v_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_norm(a):
    l = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-8 else (0.0, 1.0, 0.0)


def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def encode_png_rgb(w: int, h: int, pixels_rgb: bytearray) -> bytes:
    raw = bytearray()
    row_bytes = w * 3
    for y in range(h):
        raw.append(0)
        start = y * row_bytes
        raw.extend(pixels_rgb[start : start + row_bytes])

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + chunk(b"IEND", b"")
    )


def _height_to_normal_rgb(heights: list[float], w: int, h: int, strength: float, wrap_x: bool = False,
                          wrap_y: bool = False, flip_y_dx: bool = False, band_width: int = 0) -> bytearray:
    """Convert a scalar heightfield into a tangent-space RGB normal map.
    glTF 2.0 expects OpenGL normals (flip_y_dx=False); UE DirectX TC_NORMALMAP expects flip_y_dx=True."""
    out = bytearray(w * h * 3)
    y_sign = -1.0 if flip_y_dx else 1.0
    for y in range(h):
        ym = (y - 1) % h if wrap_y else max(0, y - 1)
        yp = (y + 1) % h if wrap_y else min(h - 1, y + 1)
        row_m = ym * w
        row_c = y * w
        row_p = yp * w
        for x in range(w):
            if wrap_x:
                xm = (x - 1) % w
                xp = (x + 1) % w
            elif band_width > 0:
                b0 = (x // band_width) * band_width
                b1 = b0 + band_width - 1
                xm = max(b0, x - 1)
                xp = min(b1, x + 1)
            else:
                xm = max(0, x - 1)
                xp = min(w - 1, x + 1)

            dx = (heights[row_c + xp] - heights[row_c + xm]) * strength
            dy = (heights[row_p + x] - heights[row_m + x]) * strength
            nx = -dx
            ny = -dy * y_sign
            nz = 1.0
            inv = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
            idx = (row_c + x) * 3
            out[idx] = max(0, min(255, int((nx * inv * 0.5 + 0.5) * 255.0)))
            out[idx + 1] = max(0, min(255, int((ny * inv * 0.5 + 0.5) * 255.0)))
            out[idx + 2] = max(0, min(255, int((nz * inv * 0.5 + 0.5) * 255.0)))
    return out


def make_pbr_atlas_pngs(swatches: list, size: int = 192) -> tuple[bytes, bytes, bytes]:
    """Build matched N-band horizontal PBR textures (Albedo, OpenGL Normal, ORM) at width=size*N, height=size.
    Each swatch is (c_base, c_accent, pattern[, rough_base[, metallic_base[, bump_strength]]]).
    ORM packs glTF-standard channels: R = Ambient Occlusion, G = Roughness, B = Metallic."""
    n = len(swatches)
    w = size * n
    h = size
    albedo = bytearray(w * h * 3)
    orm = bytearray(w * h * 3)
    heights = [0.5] * (w * h)

    sin = math.sin
    cos = math.cos
    sqrt = math.sqrt
    atan2 = math.atan2
    pi = math.pi
    inv_sz = 1.0 / float(size - 1)

    for bi, sw in enumerate(swatches):
        c_base = sw[0]
        c_accent = sw[1]
        pattern = sw[2]
        rough_base = sw[3] if len(sw) > 3 else 0.58
        metal_base = sw[4] if len(sw) > 4 else 0.0
        bump_str = sw[5] if len(sw) > 5 else 2.4

        x0 = bi * size
        for py in range(h):
            v = py * inv_sz
            row_off = py * w + x0
            for px in range(size):
                u = px * inv_sz
                # Rich 3-octave deterministic organic noise
                n1 = sin(u * 19.0 + v * 13.0) * cos(u * 11.0 - v * 23.0)
                n2 = sin(u * 43.0 - v * 37.0) * cos(u * 29.0 + v * 41.0)
                n3 = sin(u * 89.0 + v * 73.0) * 0.5
                t = 0.5 + 0.28 * n1 + 0.14 * n2 + 0.08 * n3

                hv = t
                rough = rough_base + (0.5 - t) * 0.16
                metal = metal_base
                ao = 0.84 + 0.16 * clamp01(t)

                if pattern == "eye":
                    du = (u - 0.5) * 2.0
                    dv = (v - 0.5) * 2.0
                    r = sqrt(du * du + dv * dv)
                    ang = atan2(dv, du)
                    if r < 0.17:
                        col = (0.02, 0.015, 0.03)
                        hv = 0.72
                        rough = 0.04
                        ao = 1.0
                    elif r < 0.22:
                        col = (0.98, 0.76, 0.18)
                        hv = 0.76
                        rough = 0.06
                    elif r < 0.44:
                        striation = 0.52 + 0.48 * sin(ang * 32.0 + r * 18.0 + n1 * 0.6)
                        col = (
                            clamp01(c_accent[0] * striation + 0.14),
                            clamp01(c_accent[1] * striation + 0.02),
                            clamp01(c_accent[2] * striation),
                        )
                        hv = 0.60 + 0.22 * striation
                        rough = 0.06
                    elif r < 0.49:
                        col = (0.12, 0.025, 0.025)
                        hv = 0.42
                        rough = 0.12
                        ao = 0.75
                    else:
                        vein1 = max(0.0, sin(ang * 16.0 + sin(r * 20.0) * 1.5) - 0.70) * 3.4
                        vein2 = max(0.0, sin(ang * 29.0 - sin(r * 26.0) * 1.1) - 0.78) * 3.8
                        vein = min(1.0, (vein1 + vein2 * 0.6) * min(1.0, (r - 0.48) * 2.6))
                        col = (
                            c_base[0] * (1.0 - vein * 0.22) + 0.68 * vein,
                            c_base[1] * (1.0 - vein * 0.78),
                            c_base[2] * (1.0 - vein * 0.80),
                        )
                        hv = 0.48 + 0.36 * vein + 0.06 * n2
                        rough = 0.16 + 0.08 * vein
                elif pattern == "spots":
                    spot = 0.0
                    for su, sv, sr in (
                        (0.20, 0.26, 0.11), (0.64, 0.20, 0.12), (0.44, 0.54, 0.13),
                        (0.82, 0.60, 0.10), (0.18, 0.74, 0.11), (0.58, 0.84, 0.09),
                        (0.84, 0.22, 0.07), (0.34, 0.86, 0.07),
                    ):
                        d = sqrt((u - su) ** 2 + (v - sv) ** 2)
                        if d < sr:
                            spot = max(spot, 1.0 - (d / sr) ** 2)
                    mix = min(1.0, spot * 1.2)
                    col = tuple((c_base[k] * (1.0 - mix) + c_accent[k] * mix) * (0.86 + 0.22 * t) for k in range(3))
                    hv = 0.35 + 0.50 * mix + 0.12 * t
                    rough = rough_base - mix * 0.18
                    ao = 0.78 + 0.22 * hv
                elif pattern == "gills":
                    ridge = 0.5 + 0.5 * sin(u * pi * 44.0 + n1 * 0.35)
                    col = tuple(c_base[k] * (0.55 + 0.45 * ridge) + c_accent[k] * (0.25 * (1.0 - ridge)) for k in range(3))
                    hv = 0.20 + 0.75 * ridge
                    rough = rough_base + (1.0 - ridge) * 0.18
                    ao = 0.55 + 0.45 * ridge
                elif pattern == "rings":
                    band = 0.5 + 0.5 * sin(v * pi * 18.0 + n1 * 0.55)
                    crevice = band ** 1.6
                    col = tuple(c_base[k] * (1.0 - crevice * 0.62) + c_accent[k] * (crevice * 0.62) for k in range(3))
                    hv = 0.22 + 0.68 * (1.0 - crevice) + 0.10 * n2
                    rough = rough_base + crevice * 0.24
                    ao = 0.62 + 0.38 * (1.0 - crevice)
                elif pattern == "scales":
                    s1 = sin((u + v) * pi * 18.0)
                    s2 = sin((u - v) * pi * 18.0)
                    sc = max(0.0, s1 * s2)
                    crown = sc ** 0.7
                    col = tuple((c_base[k] * (1.0 - crown * 0.72) + c_accent[k] * (crown * 0.72)) * (0.82 + 0.26 * crown) for k in range(3))
                    hv = 0.15 + 0.80 * crown + 0.05 * n2
                    rough = rough_base - 0.14 * crown + 0.18 * (1.0 - crown)
                    ao = 0.58 + 0.42 * crown
                elif pattern == "bubbles":
                    bub = 0.0
                    for su, sv, sr in (
                        (0.24, 0.34, 0.09), (0.72, 0.46, 0.12), (0.48, 0.72, 0.08),
                        (0.62, 0.20, 0.07), (0.18, 0.68, 0.07), (0.85, 0.78, 0.06),
                        (0.38, 0.22, 0.055), (0.78, 0.18, 0.05),
                    ):
                        d = sqrt((u - su) ** 2 + (v - sv) ** 2)
                        if d < sr:
                            bub = max(bub, sqrt(max(0.0, 1.0 - (d / sr) ** 2)))
                    mix = min(1.0, bub * 0.78 + t * 0.22)
                    col = tuple(c_base[k] * (1.0 - mix) + c_accent[k] * mix for k in range(3))
                    hv = 0.40 + 0.55 * bub + 0.05 * n1
                    rough = max(0.04, rough_base - 0.06 * bub)
                    ao = 0.86 + 0.14 * bub
                elif pattern == "chitin":
                    # Gleaming armored insect/arachnid carapace with subtle micro-pitting & seam ribs
                    rib = 0.5 + 0.5 * sin(v * pi * 12.0 + sin(u * pi * 6.0) * 0.3)
                    pit = 0.5 + 0.5 * n2
                    mix = 0.35 * rib + 0.25 * pit
                    col = tuple(c_base[k] * (1.0 - mix * 0.5) + c_accent[k] * (mix * 0.5) for k in range(3))
                    hv = 0.30 + 0.45 * rib + 0.20 * pit + 0.05 * n3
                    rough = rough_base + (1.0 - rib) * 0.18
                    ao = 0.72 + 0.28 * rib
                elif pattern == "spider_belly":
                    # Dark obsidian spider abdomen with subtle crimson dorsal hourglass/chevron markings & bristles
                    du = abs(u - 0.5) * 2.0
                    dv = (v - 0.5) * 2.0
                    # Hourglass / twin diamond dorsal mark centered on back
                    diamond = max(0.0, 1.0 - (du * 3.8 + abs(abs(dv) - 0.26) * 2.6))
                    stripe = max(0.0, sin(v * pi * 14.0) * (1.0 - du * 1.4)) * 0.45
                    mark = clamp01(diamond * 1.35 + stripe * 0.55)
                    bristle = 0.5 + 0.5 * sin(u * 95.0 + n1 * 3.0) * cos(v * 85.0)
                    col = tuple(
                        (c_base[k] * (1.0 - mark) + c_accent[k] * mark) * (0.80 + 0.28 * bristle)
                        for k in range(3)
                    )
                    hv = 0.32 + 0.34 * bristle + 0.24 * mark
                    rough = rough_base - 0.12 * mark + 0.14 * (1.0 - bristle)
                    ao = 0.70 + 0.30 * bristle
                elif pattern == "fur":
                    # Layered directional mammalian fur strands with soft undercoat shading
                    strand1 = 0.5 + 0.5 * sin(u * pi * 34.0 + sin(v * pi * 9.0) * 1.4 + n1 * 1.2)
                    strand2 = 0.5 + 0.5 * sin(u * pi * 68.0 - v * pi * 14.0 + n2 * 1.8)
                    tuft = clamp01(0.55 * strand1 + 0.30 * strand2 + 0.15 * t)
                    col = tuple((c_base[k] * (1.0 - tuft * 0.55) + c_accent[k] * (tuft * 0.55)) * (0.80 + 0.30 * tuft) for k in range(3))
                    hv = 0.22 + 0.68 * tuft + 0.10 * n3
                    rough = rough_base + (0.5 - tuft) * 0.18
                    ao = 0.66 + 0.34 * tuft
                elif pattern == "feathers":
                    # Overlapping iridescent bird plumage rows with central quill barbules
                    row_v = (v * 10.0) % 1.0
                    col_u = (u * 12.0 + 0.5 * int(v * 10.0)) % 1.0
                    du = (col_u - 0.5) * 2.0
                    arch = clamp01(1.0 - du * du * 0.9 - row_v * 0.35)
                    barb = 0.5 + 0.5 * sin(abs(du) * 32.0 + row_v * 20.0)
                    sheen = clamp01(arch * 0.72 + barb * 0.28)
                    col = tuple((c_base[k] * (1.0 - sheen * 0.55) + c_accent[k] * (sheen * 0.55)) * (0.78 + 0.34 * arch) for k in range(3))
                    hv = 0.20 + 0.65 * arch + 0.15 * barb
                    rough = max(0.18, rough_base - 0.16 * sheen)
                    ao = 0.62 + 0.38 * arch
                elif pattern == "bark":
                    # Deep vertical fissured ancient tree bark with mossy crevices
                    fissure = sin(u * pi * 20.0 + sin(v * pi * 5.0) * 2.2 + n1 * 1.8)
                    ridge = clamp01(0.5 + 0.5 * fissure) ** 0.75
                    knurl = 0.5 + 0.5 * sin(u * 41.0 + v * 17.0 + n2 * 2.0)
                    col = tuple((c_base[k] * ridge + c_accent[k] * (1.0 - ridge)) * (0.72 + 0.34 * knurl) for k in range(3))
                    hv = 0.12 + 0.74 * ridge + 0.14 * knurl
                    rough = clamp01(rough_base + (1.0 - ridge) * 0.14)
                    ao = 0.48 + 0.52 * ridge
                elif pattern == "stripes":
                    # Bold high-contrast wasp/hornet abdominal warning bands
                    band = sin(v * pi * 12.0 + n1 * 0.25)
                    s = clamp01(0.5 + band * 2.4)
                    col = tuple((c_base[k] * s + c_accent[k] * (1.0 - s)) * (0.88 + 0.18 * t) for k in range(3))
                    hv = 0.38 + 0.34 * s + 0.16 * t
                    rough = rough_base + (1.0 - s) * 0.10
                    ao = 0.76 + 0.24 * s
                elif pattern == "wing":
                    # Translucent-feeling veined leathery or insect wing membrane
                    vein1 = max(0.0, sin((u * 9.0 + v * 5.0) * pi + n1 * 0.6) - 0.78) * 4.5
                    vein2 = max(0.0, sin((u * 17.0 - v * 11.0) * pi) - 0.84) * 5.2
                    vein = clamp01(vein1 + vein2 * 0.65)
                    col = tuple((c_base[k] * (1.0 - vein * 0.65) + c_accent[k] * (vein * 0.65)) * (0.88 + 0.18 * t) for k in range(3))
                    hv = 0.34 + 0.52 * vein + 0.10 * t
                    rough = max(0.10, rough_base - 0.14 * (1.0 - vein))
                    ao = 0.80 + 0.20 * (1.0 - vein * 0.4)
                else:
                    mix = clamp01(t)
                    col = tuple(c_base[k] * (1.0 - mix * 0.48) + c_accent[k] * (mix * 0.48) for k in range(3))
                    hv = mix
                    rough = rough_base + (0.5 - mix) * 0.20
                    ao = 0.78 + 0.22 * mix

                heights[row_off + px] = clamp01(hv) * (bump_str / 2.4)
                idx = (row_off + px) * 3
                albedo[idx] = max(0, min(255, int(clamp01(col[0]) * 255.0)))
                albedo[idx + 1] = max(0, min(255, int(clamp01(col[1]) * 255.0)))
                albedo[idx + 2] = max(0, min(255, int(clamp01(col[2]) * 255.0)))

                orm[idx] = max(0, min(255, int(clamp01(ao) * 255.0)))
                orm[idx + 1] = max(0, min(255, int(clamp01(rough) * 255.0)))
                orm[idx + 2] = max(0, min(255, int(clamp01(metal) * 255.0)))

    normal_rgb = _height_to_normal_rgb(heights, w, h, strength=3.4, wrap_x=False, wrap_y=False,
                                       flip_y_dx=False, band_width=size)
    return (
        encode_png_rgb(w, h, albedo),
        encode_png_rgb(w, h, normal_rgb),
        encode_png_rgb(w, h, orm),
    )


def generate_shared_organic_maps(raw_root: Path) -> None:
    """Write seamless tileable 256x256 organic hide/fur/scale detail + DirectX normal maps
    for Unreal's shared M_ABFP_CreaturePBRMaster material (works on both UV and non-UV meshes)."""
    size = 256
    detail = bytearray(size * size * 3)
    heights = [0.5] * (size * size)
    tau = 2.0 * math.pi
    sin = math.sin
    cos = math.cos
    inv = 1.0 / float(size)

    for y in range(size):
        v = y * inv * tau
        row = y * size
        for x in range(size):
            u = x * inv * tau
            # Strictly periodic multi-octave organic hide / fur / scale grain
            f1 = sin(u * 2.0 + v * 3.0) * cos(u * 3.0 - v * 2.0)
            f2 = sin(u * 5.0 - v * 4.0 + f1 * 0.9) * cos(u * 4.0 + v * 6.0)
            f3 = sin(u * 11.0 + v * 9.0) * cos(u * 9.0 - v * 13.0)
            f4 = sin(u * 21.0 - v * 19.0) * 0.5
            h_val = clamp01(0.5 + 0.24 * f1 + 0.16 * f2 + 0.11 * f3 + 0.06 * f4)
            heights[row + x] = h_val

            mottle = clamp01(0.5 + 0.34 * f1 + 0.18 * f2)
            rough_var = clamp01(0.55 - 0.32 * f2 + 0.18 * f3)
            ao = clamp01(0.68 + 0.32 * h_val)

            idx = (row + x) * 3
            detail[idx] = int(mottle * 255.0)
            detail[idx + 1] = int(rough_var * 255.0)
            detail[idx + 2] = int(ao * 255.0)

    # DirectX normal (+X right, -Y down) for direct UE TC_NORMALMAP import
    normal_dx = _height_to_normal_rgb(heights, size, size, strength=4.2, wrap_x=True, wrap_y=True, flip_y_dx=True)

    out_dir = raw_root / "creatures"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "_shared_organic_detail.png").write_bytes(encode_png_rgb(size, size, detail))
    (out_dir / "_shared_organic_normal.png").write_bytes(encode_png_rgb(size, size, normal_dx))


class MeshBuilder:
    def __init__(self, num_bands: int):
        self.num_bands = max(1, num_bands)
        self.pos = []
        self.nor = []
        self.uv = []
        self.idx = []

    def _band_uv(self, band: int, u: float, v: float):
        u_c = 0.02 + 0.96 * max(0.0, min(1.0, u))
        return ((band + u_c) / self.num_bands, max(0.02, min(0.98, v)))

    def add_ellipsoid(self, center, radii, band: int, seg_u: int = 22, seg_v: int = 16,
                      rot_xyz=(0.0, 0.0, 0.0), deform_fn=None, eye_front_uv: bool = False):
        cx, cy, cz = center
        rx, ry, rz = radii
        ax, ay, az = rot_xyz
        cxr, sxr = math.cos(ax), math.sin(ax)
        cyr, syr = math.cos(ay), math.sin(ay)
        czr, szr = math.cos(az), math.sin(az)

        def rot_p(x, y, z):
            y, z = y * cxr - z * sxr, y * sxr + z * cxr
            x, z = x * cyr + z * syr, -x * syr + z * cyr
            x, y = x * czr - y * szr, x * szr + y * czr
            return (x, y, z)

        base = len(self.pos)
        for iv in range(seg_v + 1):
            fv = iv / float(seg_v)
            phi = fv * math.pi
            sp, cp = math.sin(phi), math.cos(phi)
            for iu in range(seg_u + 1):
                fu = iu / float(seg_u)
                theta = fu * 2.0 * math.pi
                st, ct = math.sin(theta), math.cos(theta)
                nx, ny, nz = sp * st, cp, sp * ct
                x, y, z = nx * rx, ny * ry, nz * rz
                if deform_fn:
                    x, y, z = deform_fn(x, y, z, fu, fv)
                rxp, ryp, rzp = rot_p(x, y, z)
                rnx, rny, rnz = v_norm(rot_p(nx / max(rx, 1e-4), ny / max(ry, 1e-4), nz / max(rz, 1e-4)))
                self.pos.append((cx + rxp, cy + ryp, cz + rzp))
                self.nor.append((rnx, rny, rnz))
                if eye_front_uv:
                    if nz >= 0.0:
                        eu = 0.5 + nx * 0.48
                        ev = 0.5 - ny * 0.48
                    else:
                        eu = 0.04
                        ev = 0.04
                    self.uv.append(self._band_uv(band, eu, ev))
                else:
                    self.uv.append(self._band_uv(band, fu, fv))

        stride = seg_u + 1
        for iv in range(seg_v):
            for iu in range(seg_u):
                a = base + iv * stride + iu
                b = a + 1
                c = a + stride
                d = c + 1
                self.idx.extend([a, c, b, b, c, d])

    def add_tube(self, points, radii, band: int, radial_seg: int = 12, cap_ends: bool = True):
        n_pts = len(points)
        if n_pts < 2:
            return
        prev_up = (0.0, 1.0, 0.0)
        rings = []

        for i in range(n_pts):
            p = points[i]
            if i == 0:
                tang = v_norm(v_sub(points[1], points[0]))
            elif i == n_pts - 1:
                tang = v_norm(v_sub(points[-1], points[-2]))
            else:
                tang = v_norm(v_sub(points[i + 1], points[i - 1]))

            if abs(v_dot(tang, prev_up)) > 0.92:
                prev_up = (1.0, 0.0, 0.0) if abs(tang[0]) < 0.8 else (0.0, 0.0, 1.0)
            right = v_norm(v_cross(tang, prev_up))
            up = v_norm(v_cross(right, tang))
            prev_up = up

            r = radii[i] if isinstance(radii, (list, tuple)) else radii
            rx, ry = (r[0], r[1]) if isinstance(r, (list, tuple)) else (r, r)
            fv = i / float(n_pts - 1)
            ring_start = len(self.pos)
            for j in range(radial_seg + 1):
                fu = j / float(radial_seg)
                ang = fu * 2.0 * math.pi
                ca, sa = math.cos(ang), math.sin(ang)
                n_dir = v_norm(v_add(v_scale(right, ca), v_scale(up, sa)))
                offset = v_add(v_scale(right, ca * rx), v_scale(up, sa * ry))
                self.pos.append(v_add(p, offset))
                self.nor.append(n_dir)
                self.uv.append(self._band_uv(band, fu, fv))
            rings.append(ring_start)

        stride = radial_seg + 1
        for i in range(n_pts - 1):
            r0, r1 = rings[i], rings[i + 1]
            for j in range(radial_seg):
                a, b = r0 + j, r0 + j + 1
                c, d = r1 + j, r1 + j + 1
                self.idx.extend([a, c, b, b, c, d])

        if cap_ends:
            p0 = points[0]
            t0 = v_norm(v_sub(points[0], points[1]))
            c0 = len(self.pos)
            self.pos.append(p0)
            self.nor.append(t0)
            self.uv.append(self._band_uv(band, 0.5, 0.0))
            for j in range(radial_seg):
                self.idx.extend([c0, rings[0] + j, rings[0] + j + 1])
            pe = points[-1]
            te = v_norm(v_sub(points[-1], points[-2]))
            ce = len(self.pos)
            self.pos.append(pe)
            self.nor.append(te)
            self.uv.append(self._band_uv(band, 0.5, 1.0))
            for j in range(radial_seg):
                self.idx.extend([ce, rings[-1] + j + 1, rings[-1] + j])

    def add_mushroom(self, base_pos, height: float, cap_r: float, tilt_x: float, tilt_z: float,
                     stem_band: int, cap_band: int, gill_band: int):
        bx, by, bz = base_pos
        stem_pts = []
        stem_r = []
        for i in range(9):
            t = i / 8.0
            sx = bx + math.sin(t * 1.4) * tilt_x * height * 0.45
            sy = by + t * height
            sz = bz + math.sin(t * 1.4) * tilt_z * height * 0.45
            stem_pts.append((sx, sy, sz))
            r = cap_r * (0.28 * (1.0 - t * 0.35) + (0.07 if i == 0 else 0.0))
            stem_r.append(r)
        self.add_tube(stem_pts, stem_r, stem_band, radial_seg=12)

        top = stem_pts[-1]
        def cap_deform(x, y, z, fu, fv):
            if y < 0.0:
                y *= 0.22
            wave = 1.0 + 0.065 * math.sin(fu * math.pi * 10.0) * math.sin(fv * math.pi)
            return (x * wave, y, z * wave)

        self.add_ellipsoid(
            (top[0], top[1] + cap_r * 0.12, top[2]),
            (cap_r, cap_r * 0.62, cap_r),
            cap_band,
            seg_u=24,
            seg_v=16,
            rot_xyz=(tilt_z * 0.35, 0.0, -tilt_x * 0.35),
            deform_fn=cap_deform,
        )
        self.add_ellipsoid(
            (top[0], top[1] - cap_r * 0.04, top[2]),
            (cap_r * 0.88, cap_r * 0.15, cap_r * 0.88),
            gill_band,
            seg_u=20,
            seg_v=8,
            rot_xyz=(tilt_z * 0.35, 0.0, -tilt_x * 0.35),
        )

    def add_jointed_leg(self, root, mid, foot, r_base: float, band: int, radial_seg: int = 8):
        pts = [
            root,
            v_add(v_scale(root, 0.5), v_scale(mid, 0.5)),
            mid,
            v_add(v_scale(mid, 0.5), v_scale(foot, 0.5)),
            foot,
        ]
        radii = [r_base, r_base * 0.88, r_base * 0.82, r_base * 0.56, r_base * 0.26]
        self.add_tube(pts, radii, band, radial_seg=radial_seg)

    def add_wing_panel(self, grid_rows, thickness: float, band: int):
        """Build a solid, double-sided sculpted 3D wing membrane / feather panel from a
        2D grid of 3D points `grid_rows[r][c]`. Both upper and lower surfaces plus stitched
        perimeter edges are generated so the wing has real volume from every camera angle."""
        n_r = len(grid_rows)
        n_c = len(grid_rows[0]) if n_r > 0 else 0
        if n_r < 2 or n_c < 2:
            return

        # Compute smooth per-vertex surface normals across the grid
        grid_n = [[(0.0, 1.0, 0.0)] * n_c for _ in range(n_r)]
        for r in range(n_r):
            for c in range(n_c):
                r0, r1 = max(0, r - 1), min(n_r - 1, r + 1)
                c0, c1 = max(0, c - 1), min(n_c - 1, c + 1)
                dr = v_sub(grid_rows[r1][c], grid_rows[r0][c])
                dc = v_sub(grid_rows[r][c1], grid_rows[r][c0])
                n = v_norm(v_cross(dc, dr))
                grid_n[r][c] = n

        half_t = max(0.005, thickness * 0.5)
        top_base = len(self.pos)
        for r in range(n_r):
            fv = r / float(n_r - 1)
            for c in range(n_c):
                fu = c / float(n_c - 1)
                # Taper edge thickness gently toward wing tips & trailing edges
                edge_t = half_t * (0.45 + 0.55 * math.sin(fv * math.pi) * (1.0 - 0.35 * fu))
                p = grid_rows[r][c]
                n = grid_n[r][c]
                self.pos.append(v_add(p, v_scale(n, edge_t)))
                self.nor.append(n)
                self.uv.append(self._band_uv(band, fu, fv))

        bot_base = len(self.pos)
        for r in range(n_r):
            fv = r / float(n_r - 1)
            for c in range(n_c):
                fu = c / float(n_c - 1)
                edge_t = half_t * (0.45 + 0.55 * math.sin(fv * math.pi) * (1.0 - 0.35 * fu))
                p = grid_rows[r][c]
                n = grid_n[r][c]
                neg_n = (-n[0], -n[1], -n[2])
                self.pos.append(v_add(p, v_scale(neg_n, edge_t)))
                self.nor.append(neg_n)
                self.uv.append(self._band_uv(band, fu, fv))

        for r in range(n_r - 1):
            for c in range(n_c - 1):
                a = top_base + r * n_c + c
                b = a + 1
                d = a + n_c
                e = d + 1
                self.idx.extend([a, b, d, b, e, d])

                ba = bot_base + r * n_c + c
                bb = ba + 1
                bd = ba + n_c
                be = bd + 1
                self.idx.extend([ba, bd, bb, bb, bd, be])

        # Stitch outer perimeter edges so panel is watertight
        def stitch(i0, i1):
            t0, t1 = top_base + i0, top_base + i1
            b0, b1 = bot_base + i0, bot_base + i1
            self.idx.extend([t0, b0, t1, t1, b0, b1])

        for c in range(n_c - 1):
            stitch(c, c + 1)
            stitch((n_r - 1) * n_c + c + 1, (n_r - 1) * n_c + c)
        for r in range(n_r - 1):
            stitch((r + 1) * n_c, r * n_c)
            stitch(r * n_c + (n_c - 1), (r + 1) * n_c + (n_c - 1))

    def export_glb(self, out_path: Path, pbr_pngs: tuple[bytes, bytes, bytes], ground: bool = True,
                   normal_scale: float = 1.0):
        albedo_png, normal_png, orm_png = pbr_pngs
        if ground and self.pos:
            xs = [p[0] for p in self.pos]
            ys = [p[1] for p in self.pos]
            zs = [p[2] for p in self.pos]
            cx = 0.5 * (min(xs) + max(xs))
            cz = 0.5 * (min(zs) + max(zs))
            min_y = min(ys)
            self.pos = [(p[0] - cx, p[1] - min_y, p[2] - cz) for p in self.pos]

        pmin = [min(p[k] for p in self.pos) for k in range(3)]
        pmax = [max(p[k] for p in self.pos) for k in range(3)]

        buf = bytearray()

        def add_chunk(raw_bytes):
            while len(buf) % 4 != 0:
                buf.append(0)
            off = len(buf)
            buf.extend(raw_bytes)
            return off, len(raw_bytes)

        pos_raw = struct.pack(f"<{len(self.pos) * 3}f", *[v for p in self.pos for v in p])
        nor_raw = struct.pack(f"<{len(self.nor) * 3}f", *[v for n in self.nor for v in n])
        uv_raw = struct.pack(f"<{len(self.uv) * 2}f", *[v for t in self.uv for v in t])
        use_u16 = len(self.pos) < 65535
        idx_comp_type = 5123 if use_u16 else 5125
        idx_raw = struct.pack(f"<{len(self.idx)}{'H' if use_u16 else 'I'}", *self.idx)

        pos_off, pos_len = add_chunk(pos_raw)
        nor_off, nor_len = add_chunk(nor_raw)
        uv_off, uv_len = add_chunk(uv_raw)
        idx_off, idx_len = add_chunk(idx_raw)
        alb_off, alb_len = add_chunk(albedo_png)
        nrm_off, nrm_len = add_chunk(normal_png)
        orm_off, orm_len = add_chunk(orm_png)

        while len(buf) % 4 != 0:
            buf.append(0)

        gltf = {
            "asset": {"version": "2.0", "generator": "ABFP High-Fidelity PBR Bestiary"},
            "scene": 0,
            "scenes": [{"name": "Scene", "nodes": [0]}],
            "nodes": [{"name": out_path.stem, "mesh": 0}],
            "meshes": [
                {
                    "name": out_path.stem,
                    "primitives": [
                        {
                            "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2},
                            "indices": 3,
                            "material": 0,
                        }
                    ],
                }
            ],
            "materials": [
                {
                    "name": f"{out_path.stem}_Mat",
                    "pbrMetallicRoughness": {
                        "baseColorTexture": {"index": 0, "texCoord": 0},
                        "metallicRoughnessTexture": {"index": 2, "texCoord": 0},
                        "metallicFactor": 1.0,
                        "roughnessFactor": 1.0,
                    },
                    "normalTexture": {"index": 1, "texCoord": 0, "scale": float(normal_scale)},
                    "occlusionTexture": {"index": 2, "texCoord": 0, "strength": 0.65},
                }
            ],
            "textures": [
                {"source": 0},
                {"source": 1},
                {"source": 2},
            ],
            "images": [
                {"bufferView": 4, "mimeType": "image/png", "name": f"{out_path.stem}_Albedo"},
                {"bufferView": 5, "mimeType": "image/png", "name": f"{out_path.stem}_Normal"},
                {"bufferView": 6, "mimeType": "image/png", "name": f"{out_path.stem}_ORM"},
            ],
            "bufferViews": [
                {"buffer": 0, "byteOffset": pos_off, "byteLength": pos_len, "target": 34962},
                {"buffer": 0, "byteOffset": nor_off, "byteLength": nor_len, "target": 34962},
                {"buffer": 0, "byteOffset": uv_off, "byteLength": uv_len, "target": 34962},
                {"buffer": 0, "byteOffset": idx_off, "byteLength": idx_len, "target": 34963},
                {"buffer": 0, "byteOffset": alb_off, "byteLength": alb_len},
                {"buffer": 0, "byteOffset": nrm_off, "byteLength": nrm_len},
                {"buffer": 0, "byteOffset": orm_off, "byteLength": orm_len},
            ],
            "accessors": [
                {"bufferView": 0, "componentType": 5126, "count": len(self.pos), "type": "VEC3", "min": pmin, "max": pmax},
                {"bufferView": 1, "componentType": 5126, "count": len(self.nor), "type": "VEC3"},
                {"bufferView": 2, "componentType": 5126, "count": len(self.uv), "type": "VEC2"},
                {"bufferView": 3, "componentType": idx_comp_type, "count": len(self.idx), "type": "SCALAR", "min": [0], "max": [max(self.idx)]},
            ],
            "buffers": [{"byteLength": len(buf)}],
        }

        jbytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
        while len(jbytes) % 4 != 0:
            jbytes += b" "

        total_len = 12 + 8 + len(jbytes) + 8 + len(buf)
        header = struct.pack("<III", 0x46546C67, 2, total_len)
        jchunk = struct.pack("<II", len(jbytes), 0x4E4F534A) + jbytes
        bchunk = struct.pack("<II", len(buf), 0x004E4942) + bytes(buf)

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(header + jchunk + bchunk)


def gen_floating_eye(out_path: Path):
    tex = make_pbr_atlas_pngs([
        ((0.92, 0.87, 0.78), (0.88, 0.12, 0.06), "eye",    0.16, 0.0, 2.8),  # 0: Glossy veiny eyeball + iris
        ((0.46, 0.10, 0.14), (0.24, 0.04, 0.08), "rings",  0.46, 0.0, 2.6),  # 1: Fleshy optic nerve tendrils
    ])
    mb = MeshBuilder(2)

    def eye_cornea(x, y, z, fu, fv):
        # Subtle forward cornea bulge where +Z faces viewer
        if z > 0.34:
            bulge = (z - 0.34) * 0.28
            z += bulge
        return (x, y, z)

    mb.add_ellipsoid((0.0, 0.65, 0.0), (0.48, 0.48, 0.48), band=0, seg_u=36, seg_v=26,
                     deform_fn=eye_cornea, eye_front_uv=True)
    # Posterior fleshy nerve knot
    mb.add_ellipsoid((0.0, 0.56, -0.44), (0.20, 0.22, 0.18), band=1, seg_u=16, seg_v=12)
    # 9 trailing sinuous optic nerve tendrils
    for k in range(9):
        ang = (k / 9.0) * 2.0 * math.pi + 0.25
        pts = []
        rads = []
        for s in range(11):
            t = s / 10.0
            r_out = 0.10 + 0.25 * math.sin(t * 2.3 + k * 0.4) + (0.14 if k > 0 else 0.0)
            px = math.cos(ang + t * 0.95) * r_out
            py = 0.30 - t * 0.76
            pz = -0.18 - t * 0.34 + math.sin(ang + t * 1.5) * 0.11
            pts.append((px, py, pz))
            rads.append(0.056 * (1.0 - t * 0.78))
        mb.add_tube(pts, rads, band=1, radial_seg=9)
    mb.export_glb(out_path, tex)


def gen_mushroom_patch(out_path: Path):
    tex = make_pbr_atlas_pngs([
        ((0.60, 0.14, 0.10), (0.95, 0.90, 0.74), "spots",  0.56, 0.0, 3.0),  # 0: Crimson spotted toadstool cap
        ((0.80, 0.74, 0.58), (0.58, 0.50, 0.36), "mottle", 0.78, 0.0, 2.0),  # 1: Fibrous cream stem
        ((0.46, 0.34, 0.22), (0.24, 0.16, 0.10), "gills",  0.80, 0.0, 3.6),  # 2: Radial underside gills
        ((0.18, 0.26, 0.12), (0.11, 0.15, 0.07), "mottle", 0.90, 0.0, 3.0),  # 3: Mossy humus base
        ((0.74, 0.50, 0.14), (0.96, 0.88, 0.56), "spots",  0.54, 0.0, 3.0),  # 4: Ochre-spotted variant cap
    ])
    mb = MeshBuilder(5)
    mb.add_ellipsoid((0.0, 0.08, 0.0), (0.84, 0.15, 0.80), band=3, seg_u=22, seg_v=10)
    specs = [
        ((0.02, 0.10, 0.02),   0.74, 0.45,  0.10,  0.08, 0),
        ((-0.40, 0.08, 0.22),  0.50, 0.31, -0.32,  0.22, 4),
        ((0.38, 0.08, 0.18),   0.56, 0.33,  0.28,  0.18, 0),
        ((-0.24, 0.08, -0.34), 0.45, 0.27, -0.22, -0.28, 4),
        ((0.28, 0.08, -0.30),  0.38, 0.23,  0.25, -0.26, 0),
        ((-0.05, 0.08, 0.44),  0.30, 0.18, -0.10,  0.35, 4),
    ]
    for pos, h, r, tx, tz, cband in specs:
        mb.add_mushroom(pos, h, r, tx, tz, stem_band=1, cap_band=cband, gill_band=2)
    mb.export_glb(out_path, tex)


def gen_fungal_mold(out_path: Path):
    """Layered creeping subterranean fungal colony: branching mycelium roots,
    terraced shelf-fungus caps, mossy domes, and glistening golden spore pods."""
    tex = make_pbr_atlas_pngs([
        ((0.38, 0.48, 0.20), (0.64, 0.72, 0.28), "mottle",  0.80, 0.0, 3.4),  # 0: Layered olive-ochre fungal caps
        ((0.22, 0.24, 0.14), (0.12, 0.14, 0.08), "bark",    0.90, 0.0, 3.0),  # 1: Creeping dark mycelial root mat
        ((0.90, 0.78, 0.24), (1.00, 0.92, 0.48), "bubbles", 0.22, 0.0, 2.8),  # 2: Glossy amber spore pustules
    ])
    mb = MeshBuilder(3)
    rng = random.Random(42)

    def mat_deform(x, y, z, fu, fv):
        rad = math.hypot(x, z)
        wavy = 1.0 + 0.16 * math.sin(fu * math.pi * 14.0) + 0.08 * math.cos(fu * math.pi * 6.0)
        return (x * wavy, max(0.0, y), z * wavy)

    mb.add_ellipsoid((0.0, 0.05, 0.0), (0.98, 0.11, 0.96), band=1, seg_u=28, seg_v=10, deform_fn=mat_deform)
    # Branching creeping mycelial root tendrils radiating along the floor
    for t_i in range(9):
        ang = t_i * (2.0 * math.pi / 9.0) + 0.22
        pts, rads = [], []
        for s in range(6):
            ft = s / 5.0
            a = ang + 0.26 * math.sin(ft * 4.5 + t_i)
            r = 0.25 + ft * 0.88
            pts.append((math.cos(a) * r, 0.045 * (1.0 - ft * 0.5), math.sin(a) * r))
            rads.append(0.055 * (1.0 - ft * 0.68))
        mb.add_tube(pts, rads, band=1, radial_seg=7)

    # Terraced organic fungal domes & overlapping shelf-caps
    for k in range(18):
        ang = k * 2.39996
        dist = 0.06 + 0.62 * math.sqrt((k + 0.5) / 18.0)
        rx = 0.18 + rng.uniform(0.02, 0.16)
        ry = 0.16 + (0.34 if k < 4 else rng.uniform(0.04, 0.20))
        rz = 0.18 + rng.uniform(0.02, 0.16)
        px = math.cos(ang) * dist
        pz = math.sin(ang) * dist

        def cap_deform(x, y, z, fu, fv):
            flute = 1.0 + 0.10 * math.sin(fu * math.pi * 10.0)
            if y < 0.0:
                y *= 0.45
            return (x * flute, y, z * flute)

        mb.add_ellipsoid((px, ry * 0.68, pz), (rx, ry, rz), band=0, seg_u=18, seg_v=12, deform_fn=cap_deform)
        if k < 8:
            # Raised terraced fungal shelf rim
            mb.add_ellipsoid((px * 1.12, ry * 0.92, pz * 1.12), (rx * 1.18, ry * 0.24, rz * 1.18),
                             band=0, seg_u=16, seg_v=8, rot_xyz=(rng.uniform(-0.18, 0.18), 0.0, rng.uniform(-0.18, 0.18)))
        if k % 2 == 0:
            mb.add_tube(
                [(px, ry * 0.95, pz), (px * 1.04, ry * 1.38, pz * 1.04)],
                [rx * 0.24, rx * 0.14], band=1, radial_seg=7,
            )
            mb.add_ellipsoid((px * 1.04, ry * 1.44, pz * 1.04), (rx * 0.36, ry * 0.34, rz * 0.36), band=2, seg_u=12, seg_v=10)
    mb.export_glb(out_path, tex, normal_scale=1.2)


def gen_giant_ant(out_path: Path):
    tex = make_pbr_atlas_pngs([
        ((0.40, 0.16, 0.09), (0.64, 0.28, 0.15), "chitin", 0.20, 0.20, 3.0),  # 0: Glossy armored chitin carapace (readable on dark stone)
        ((0.24, 0.10, 0.06), (0.42, 0.18, 0.10), "rings",  0.30, 0.14, 2.4),  # 1: Jointed legs & mandibles
        ((0.98, 0.34, 0.08), (0.42, 0.08, 0.02), "spots",  0.06, 0.12, 2.0),  # 2: Glossy bright compound eyes
    ])
    mb = MeshBuilder(3)
    mb.add_ellipsoid((0.0, 0.46, -0.68), (0.35, 0.31, 0.50), band=0, seg_u=24, seg_v=18, rot_xyz=(-0.18, 0.0, 0.0))
    mb.add_ellipsoid((0.0, 0.40, -0.20), (0.14, 0.13, 0.18), band=0, seg_u=14, seg_v=10)
    mb.add_ellipsoid((0.0, 0.48,  0.12), (0.23, 0.22, 0.31), band=0, seg_u=22, seg_v=16)
    mb.add_ellipsoid((0.0, 0.56,  0.54), (0.25, 0.22, 0.25), band=0, seg_u=22, seg_v=16, rot_xyz=(0.22, 0.0, 0.0))
    for side in (-1.0, 1.0):
        mb.add_ellipsoid((side * 0.20, 0.62, 0.62), (0.074, 0.072, 0.084), band=2, seg_u=14, seg_v=10)
        mb.add_tube(
            [(side * 0.10, 0.48, 0.72), (side * 0.18, 0.44, 0.89), (side * 0.06, 0.41, 1.04)],
            [0.054, 0.040, 0.014], band=1, radial_seg=8,
        )
        mb.add_tube(
            [(side * 0.09, 0.64, 0.72), (side * 0.26, 0.86, 0.95), (side * 0.42, 0.74, 1.20)],
            [0.024, 0.018, 0.009], band=1, radial_seg=7,
        )
        for z_root, z_foot, x_mid, x_foot in (
            ( 0.26,  0.58, 0.54, 0.80),
            ( 0.10,  0.08, 0.64, 0.94),
            (-0.08, -0.58, 0.60, 0.88),
        ):
            mb.add_jointed_leg(
                (side * 0.16, 0.40, z_root),
                (side * x_mid, 0.54, (z_root + z_foot) * 0.5),
                (side * x_foot, 0.0, z_foot),
                0.048, band=1, radial_seg=8,
            )
    mb.export_glb(out_path, tex, normal_scale=1.15)


def gen_giant_centipede(out_path: Path):
    tex = make_pbr_atlas_pngs([
        ((0.56, 0.40, 0.18), (0.24, 0.16, 0.09), "chitin", 0.20, 0.22, 3.0),  # 0: Banded metallic-sheen carapace
        ((0.36, 0.20, 0.09), (0.16, 0.09, 0.05), "rings",  0.30, 0.14, 2.2),  # 1: Legs & mandibles
        ((0.98, 0.26, 0.08), (0.36, 0.06, 0.02), "spots",  0.06, 0.08, 1.8),  # 2: Gleaming eyes
    ])
    mb = MeshBuilder(3)
    n_seg = 12
    seg_centers = []
    for i in range(n_seg):
        t = i / float(n_seg - 1)
        z = 1.20 - t * 2.40
        x = math.sin(t * math.pi * 1.65) * 0.44
        y = 0.22 + (0.09 if i == 0 else 0.0)
        seg_centers.append((x, y, z))
        width = 0.23 * (0.78 + 0.22 * math.sin(t * math.pi))
        mb.add_ellipsoid((x, y, z), (width, 0.155, 0.195), band=0, seg_u=18, seg_v=12)
        if i > 0:
            dx = seg_centers[i - 1][0] - x
            dz = seg_centers[i - 1][2] - z
            tang = v_norm((dx, 0.0, dz))
            side_v = (-tang[2], 0.0, tang[0])
            for side in (-1.0, 1.0):
                root = (x + side_v[0] * side * width * 0.8, y - 0.02, z + side_v[2] * side * width * 0.8)
                mid = (x + side_v[0] * side * (width + 0.22), y + 0.09, z + side_v[2] * side * (width + 0.22))
                foot = (x + side_v[0] * side * (width + 0.39), 0.0, z + side_v[2] * side * (width + 0.39))
                mb.add_jointed_leg(root, mid, foot, 0.034, band=1, radial_seg=7)

    hx, hy, hz = seg_centers[0]
    for side in (-1.0, 1.0):
        mb.add_ellipsoid((hx + side * 0.14, hy + 0.08, hz + 0.13), (0.048, 0.048, 0.048), band=2, seg_u=12, seg_v=8)
        mb.add_tube(
            [(hx + side * 0.09, hy - 0.02, hz + 0.15), (hx + side * 0.19, hy - 0.03, hz + 0.33), (hx + side * 0.07, hy - 0.03, hz + 0.44)],
            [0.040, 0.030, 0.012], band=1, radial_seg=8,
        )
        mb.add_tube(
            [(hx + side * 0.08, hy + 0.06, hz + 0.16), (hx + side * 0.28, hy + 0.23, hz + 0.47), (hx + side * 0.47, hy + 0.18, hz + 0.74)],
            [0.022, 0.015, 0.008], band=1, radial_seg=7,
        )
    mb.export_glb(out_path, tex, normal_scale=1.15)


def gen_worm_mass(out_path: Path):
    """Writhing nest of segmented dungeon worms with ringed bodies, wet mucus sheen,
    organic burrow mound, and front-rearing fanged circular maws."""
    tex = make_pbr_atlas_pngs([
        ((0.82, 0.62, 0.54), (0.50, 0.30, 0.26), "rings",  0.22, 0.04, 3.4),  # 0: Wet pale-pink ringed worms
        ((0.68, 0.48, 0.38), (0.38, 0.24, 0.18), "rings",  0.26, 0.04, 3.4),  # 1: Darker russet ringed worms
        ((0.28, 0.22, 0.17), (0.14, 0.10, 0.08), "mottle", 0.68, 0.0,  3.0),  # 2: Damp organic burrow mound
        ((0.92, 0.86, 0.74), (0.28, 0.06, 0.05), "bone",   0.24, 0.05, 2.2),  # 3: Pale fang-ringed maws
    ])
    mb = MeshBuilder(4)

    def mound_deform(x, y, z, fu, fv):
        lumpy = 1.0 + 0.14 * math.sin(fu * math.pi * 10.0) * math.cos(fv * math.pi * 4.0)
        return (x * lumpy, max(0.0, y), z * lumpy)

    mb.add_ellipsoid((0.0, 0.18, 0.0), (0.76, 0.24, 0.74), band=2, seg_u=24, seg_v=14, deform_fn=mound_deform)
    # 14 coiled segmented worms: 9 low weaving base coils + 5 tall front-rearing striking heads
    for k in range(14):
        is_rearing = k < 5
        ang = (k / 5.0) * 1.9 * math.pi - 0.55 if is_rearing else ((k - 5) / 9.0) * 2.0 * math.pi + 0.25
        pts = []
        rads = []
        n_steps = 15
        for s in range(n_steps):
            t = s / float(n_steps - 1)
            if is_rearing:
                r = 0.48 * (1.0 - t * 0.55) + 0.10 * math.sin(t * 5.0 + k)
                a = ang + 0.65 * math.sin(t * 3.8 + k * 1.4)
                px = math.sin(a) * r * 0.9
                pz = math.cos(a) * r * 0.85 + t * 0.24
                py = 0.10 + t * (0.78 + (k % 3) * 0.14) + 0.08 * math.sin(t * math.pi * 2.0)
                base_r = 0.082 * (1.0 - t * 0.36)
            else:
                r = 0.68 * (1.0 - t * 0.45) + 0.12 * math.sin(t * 6.0 + k)
                a = ang + t * 2.6 + math.sin(t * 4.2 + k) * 0.30
                px = math.cos(a) * r
                pz = math.sin(a) * r
                py = 0.07 + math.sin(t * math.pi) * (0.34 + (k % 3) * 0.10) + t * 0.12
                base_r = 0.068 * (1.0 - t * 0.42)
            seg_bulge = 1.0 + 0.18 * math.sin(t * math.pi * 16.0)
            pts.append((px, py, pz))
            rads.append(base_r * seg_bulge)
        mb.add_tube(pts, rads, band=(k % 2), radial_seg=10)
        if is_rearing:
            # Open maw collar & ring of pale tooth spikes at worm tip
            tip = pts[-1]
            prev = pts[-2]
            fwd = v_norm(v_sub(tip, prev))
            up_ref = (0.0, 1.0, 0.0) if abs(fwd[1]) < 0.85 else (1.0, 0.0, 0.0)
            rgt = v_norm(v_cross(fwd, up_ref))
            upv = v_cross(rgt, fwd)
            mb.add_ellipsoid(tip, (0.068, 0.068, 0.068), band=3, seg_u=12, seg_v=8)
            for ti in range(5):
                ta = ti * (2.0 * math.pi / 5.0)
                dir_v = v_add(v_scale(rgt, math.cos(ta)), v_scale(upv, math.sin(ta)))
                t_base = v_add(tip, v_scale(dir_v, 0.044))
                t_end = v_add(v_add(tip, v_scale(fwd, 0.085)), v_scale(dir_v, 0.020))
                mb.add_tube([t_base, t_end], [0.015, 0.003], band=3, radial_seg=5)
    mb.export_glb(out_path, tex, normal_scale=1.2)


def gen_louse_beetle(out_path: Path):
    """Armored subterranean beetle / giant louse: overlapping sculpted chitin carapace,
    split wing-case elytra seam, serrated pincer mandibles, compound eyes & jointed legs."""
    tex = make_pbr_atlas_pngs([
        ((0.64, 0.56, 0.42), (0.34, 0.28, 0.20), "chitin", 0.20, 0.24, 3.2),  # 0: Armored carapace & elytra
        ((0.28, 0.22, 0.16), (0.14, 0.10, 0.07), "rings",  0.32, 0.14, 2.4),  # 1: Jointed legs, pronotum & mandibles
        ((0.98, 0.62, 0.10), (0.34, 0.12, 0.02), "eye",    0.06, 0.08, 1.8),  # 2: Amber compound eyes
    ])
    mb = MeshBuilder(3)

    def elytra_deform(x, y, z, fu, fv):
        if y < 0.0:
            y *= 0.22
        # Crisp dorsal wing-case cleft down spine + subtle transverse carapace ribs
        seam = 1.0 - 0.14 * math.exp(-((x / 0.032) ** 2))
        ribs = 1.0 + 0.045 * math.sin(z * 26.0)
        return (x * ribs, y * seam * ribs, z)

    # Rear armored abdomen / elytra shell
    mb.add_ellipsoid((0.0, 0.28, -0.18), (0.46, 0.30, 0.54), band=0, seg_u=28, seg_v=20, deform_fn=elytra_deform)
    # Overlapping thoracic shield (pronotum) with raised dorsal horn crest
    mb.add_ellipsoid((0.0, 0.29,  0.28), (0.38, 0.24, 0.24), band=0, seg_u=22, seg_v=14, rot_xyz=(0.14, 0.0, 0.0))
    mb.add_tube([(0.0, 0.42, 0.36), (0.0, 0.52, 0.54), (0.0, 0.58, 0.64)], [0.056, 0.036, 0.012], band=1, radial_seg=8)
    # Armored head capsule
    mb.add_ellipsoid((0.0, 0.24,  0.54), (0.24, 0.17, 0.20), band=1, seg_u=20, seg_v=14)
    for side in (-1.0, 1.0):
        # Gleaming lateral compound eyes
        mb.add_ellipsoid((side * 0.20, 0.29, 0.59), (0.064, 0.060, 0.072), band=2, seg_u=14, seg_v=10, eye_front_uv=True)
        # Heavy curved serrated pincer mandibles
        mb.add_tube(
            [(side * 0.11, 0.20, 0.66), (side * 0.23, 0.22, 0.84), (side * 0.12, 0.24, 0.98)],
            [0.044, 0.030, 0.010], band=1, radial_seg=8,
        )
        # Swept segmented antennae
        mb.add_tube(
            [(side * 0.12, 0.30, 0.68), (side * 0.30, 0.44, 0.86), (side * 0.48, 0.36, 1.04)],
            [0.020, 0.014, 0.007], band=1, radial_seg=6,
        )
        # 6 muscular jointed beetle legs with tarsi claws
        for zr, zf, xm, xf in ((0.30, 0.50, 0.54, 0.74), (0.02, 0.04, 0.62, 0.84), (-0.28, -0.52, 0.56, 0.78)):
            mb.add_jointed_leg((side * 0.28, 0.20, zr), (side * xm, 0.30, (zr + zf) * 0.5), (side * xf, 0.0, zf), 0.044, band=1, radial_seg=8)
    mb.export_glb(out_path, tex, normal_scale=1.2)


def gen_dungeon_slime(out_path: Path):
    """High-detail glistening dungeon ooze / jelly / icky thing: undulating translucent-look
    body dome, sweeping liquid pseudopod tendrils, shimmering blisters, and absorbed bone core."""
    tex = make_pbr_atlas_pngs([
        ((0.14, 0.62, 0.36), (0.56, 0.98, 0.70), "bubbles", 0.06, 0.06, 3.2),  # 0: Glossy wet translucent-feel gel
        ((0.06, 0.26, 0.16), (0.18, 0.50, 0.30), "mottle",  0.14, 0.02, 2.4),  # 1: Dense dark inner nucleus & drips
        ((0.88, 0.84, 0.72), (0.56, 0.50, 0.42), "bone",    0.42, 0.04, 2.2),  # 2: Half-digested skull/bones inside
    ])
    mb = MeshBuilder(3)
    rng = random.Random(77)

    def slime_deform(x, y, z, fu, fv):
        if y < -0.34:
            y = -0.34 + (y + 0.34) * 0.10
        skirt = max(0.0, (-y) / 0.54)
        lobe = (
            1.0
            + 0.24 * skirt * math.sin(fu * math.pi * 10.0)
            + 0.10 * math.cos(fu * math.pi * 6.0 + fv * 5.5)
            + 0.06 * math.sin(fv * math.pi * 7.0)
        )
        return (x * lobe, y * (1.0 + 0.05 * math.sin(fu * math.pi * 8.0)), z * lobe)

    # Main undulating gel mass + broad wet puddle base
    mb.add_ellipsoid((0.0, 0.46, 0.0), (0.58, 0.54, 0.58), band=0, seg_u=36, seg_v=26, deform_fn=slime_deform)
    mb.add_ellipsoid((0.0, 0.08, 0.0), (0.80, 0.12, 0.78), band=1, seg_u=28, seg_v=12)

    # 8 sweeping organic pseudopod tendrils creeping outward & curling up
    for k in range(8):
        ang = k * (2.0 * math.pi / 8.0) + 0.18
        reach = 0.74 + (k % 3) * 0.12
        curl_y = 0.24 if (k % 2 == 0) else 0.10
        pts = [
            (math.cos(ang) * 0.32, 0.24, math.sin(ang) * 0.32),
            (math.cos(ang + 0.12) * (reach * 0.68), 0.14, math.sin(ang + 0.12) * (reach * 0.68)),
            (math.cos(ang - 0.10) * reach, curl_y, math.sin(ang - 0.10) * reach),
        ]
        mb.add_tube(pts, [0.16, 0.11, 0.048], band=0, radial_seg=12)
        mb.add_ellipsoid(pts[-1], (0.065, 0.060, 0.065), band=0, seg_u=12, seg_v=10)

    # 12 raised shimmering surface blisters / gas bubbles across dome
    for b_i in range(12):
        ba = b_i * 2.39996
        elev = 0.28 + 0.56 * ((b_i + 0.5) / 12.0)
        r_surf = 0.54 * math.sqrt(max(0.08, 1.0 - ((elev - 0.44) / 0.54) ** 2))
        br = 0.055 + rng.uniform(0.0, 0.065)
        mb.add_ellipsoid((math.cos(ba) * r_surf, elev, math.sin(ba) * r_surf), (br, br * 0.85, br), band=0, seg_u=12, seg_v=10)

    # Partly emerged digested skull & bone peeking through upper flank for unmistakable dungeon character
    mb.add_ellipsoid((0.18, 0.64, 0.36), (0.14, 0.15, 0.14), band=2, seg_u=14, seg_v=10, rot_xyz=(0.35, 0.42, -0.20))
    mb.add_ellipsoid((0.22, 0.65, 0.46), (0.036, 0.038, 0.030), band=1, seg_u=10, seg_v=8)
    mb.add_ellipsoid((0.12, 0.66, 0.47), (0.036, 0.038, 0.030), band=1, seg_u=10, seg_v=8)
    mb.add_tube([(-0.32, 0.54, 0.24), (-0.48, 0.72, 0.34)], [0.028, 0.026], band=2, radial_seg=7)
    mb.export_glb(out_path, tex, normal_scale=1.15)


def gen_giant_frog(out_path: Path):
    tex = make_pbr_atlas_pngs([
        ((0.16, 0.44, 0.14), (0.34, 0.56, 0.20), "spots",  0.26, 0.0, 3.2),  # 0: Wet warty green frog skin
        ((0.68, 0.72, 0.46), (0.46, 0.52, 0.30), "mottle", 0.38, 0.0, 2.0),  # 1: Pale damp belly
        ((0.96, 0.76, 0.12), (0.12, 0.06, 0.03), "eye",    0.06, 0.0, 2.2),  # 2: Glossy golden frog eyes
    ])
    mb = MeshBuilder(3)
    mb.add_ellipsoid((0.0, 0.36, 0.0), (0.45, 0.31, 0.54), band=0, seg_u=26, seg_v=18, rot_xyz=(-0.38, 0.0, 0.0))
    mb.add_ellipsoid((0.0, 0.26, 0.10), (0.37, 0.21, 0.43), band=1, seg_u=20, seg_v=14, rot_xyz=(-0.38, 0.0, 0.0))
    mb.add_ellipsoid((0.0, 0.50, 0.46), (0.37, 0.21, 0.31), band=0, seg_u=22, seg_v=16)
    for side in (-1.0, 1.0):
        mb.add_ellipsoid((side * 0.20, 0.69, 0.50), (0.105, 0.105, 0.105), band=2, seg_u=18, seg_v=14, eye_front_uv=True)
        mb.add_ellipsoid((side * 0.43, 0.24, -0.26), (0.17, 0.19, 0.31), band=0, seg_u=16, seg_v=12, rot_xyz=(0.35, side * 0.25, 0.0))
        mb.add_tube(
            [(side * 0.46, 0.16, -0.34), (side * 0.53, 0.06, -0.02), (side * 0.55, 0.04, 0.20)],
            [0.092, 0.072, 0.056], band=0, radial_seg=9,
        )
        mb.add_jointed_leg((side * 0.30, 0.36, 0.32), (side * 0.38, 0.22, 0.44), (side * 0.32, 0.03, 0.56), 0.078, band=0, radial_seg=9)
    mb.export_glb(out_path, tex)


def gen_reared_cobra(out_path: Path):
    tex = make_pbr_atlas_pngs([
        ((0.18, 0.40, 0.16), (0.50, 0.64, 0.22), "scales", 0.28, 0.06, 3.6),  # 0: Raised diamond cobra scales
        ((0.78, 0.68, 0.40), (0.52, 0.42, 0.22), "rings",  0.36, 0.0,  2.8),  # 1: Ribbed hood belly plates
        ((0.96, 0.72, 0.08), (0.10, 0.04, 0.02), "eye",    0.06, 0.0,  2.0),  # 2: Slit golden eyes
        ((0.94, 0.90, 0.82), (0.76, 0.14, 0.14), "mottle", 0.16, 0.0,  1.2),  # 3: Ivory fangs & crimson tongue
    ])
    mb = MeshBuilder(4)
    pts = []
    rads = []
    for i in range(26):
        t = i / 25.0
        ang = t * math.pi * 2.65
        rad_coil = 0.60 - t * 0.30
        px = math.cos(ang) * rad_coil
        pz = math.sin(ang) * rad_coil
        py = 0.09 + t * 0.15
        pts.append((px, py, pz))
        rads.append(0.048 + t * 0.074)
    neck_pts = [
        (0.18, 0.28, -0.10),
        (0.08, 0.52, -0.18),
        (0.00, 0.78, -0.12),
        (0.00, 1.02,  0.04),
        (0.00, 1.18,  0.22),
        (0.00, 1.14,  0.44),
    ]
    neck_rads = [
        (0.11, 0.11),
        (0.13, 0.10),
        (0.27, 0.08),  # Wide sculpted flared cobra hood
        (0.29, 0.085),
        (0.14, 0.105),
        (0.065, 0.055),
    ]
    pts.extend(neck_pts)
    rads.extend(neck_rads)
    mb.add_tube(pts, rads, band=0, radial_seg=14)
    mb.add_ellipsoid((0.0, 0.90, 0.04), (0.26, 0.24, 0.075), band=1, seg_u=20, seg_v=14, rot_xyz=(-0.25, 0.0, 0.0))
    for side in (-1.0, 1.0):
        # Protruding eyes
        mb.add_ellipsoid((side * 0.095, 1.21, 0.30), (0.036, 0.036, 0.036), band=2, seg_u=12, seg_v=10, eye_front_uv=True)
        # Curved venomous ivory fangs
        mb.add_tube(
            [(side * 0.042, 1.11, 0.40), (side * 0.042, 1.05, 0.42), (side * 0.038, 1.00, 0.40)],
            [0.014, 0.010, 0.003], band=3, radial_seg=6,
        )
        # Forked tongue tips
        mb.add_tube(
            [(0.0, 1.11, 0.44), (0.0, 1.09, 0.54), (side * 0.035, 1.07, 0.62)],
            [0.009, 0.007, 0.003], band=3, radial_seg=5,
        )
    mb.export_glb(out_path, tex)


def gen_gelatinous_cube(out_path: Path):
    """Iconic D&D / Angband Gelatinous Cube: shimmering beveled aqua-emerald protoplasm cube
    with rippling gel walls, pooling ooze skirt, and clearly visible trapped dungeon remains
    (human skull, ribcage bones, rusty steel broadsword, and scattered gold coins)."""
    tex = make_pbr_atlas_pngs([
        ((0.16, 0.72, 0.64), (0.62, 0.99, 0.92), "bubbles", 0.05, 0.08, 3.0),  # 0: Glassy rippling emerald-aqua gel (tintable)
        ((0.92, 0.87, 0.75), (0.58, 0.52, 0.42), "rings",   0.52, 0.0,  2.4),  # 1: Bleached victim skull & ribcage bones
        ((0.46, 0.50, 0.56), (0.22, 0.24, 0.28), "chitin",  0.26, 0.84, 2.4),  # 2: Trapped steel broadsword & dark sockets
        ((0.96, 0.78, 0.20), (0.62, 0.44, 0.08), "mottle",  0.22, 0.88, 2.0),  # 3: Suspended gold coins & sword pommel
    ])
    mb = MeshBuilder(4)

    # Crisp beveled quivering protoplasm cube (power-10 super-cube with organic surface ripples)
    def cube_deform(x, y, z, fu, fv):
        m = (abs(x) ** 10 + abs(y) ** 10 + abs(z) ** 10) ** 0.10
        if m > 1e-5:
            s = 0.72 / m
            x, y, z = x * s, y * s, z * s
        # Slight sagging bulge near floor + glossy vertical gel ripples
        sag = 1.0 + max(0.0, -y) * 0.14
        ripple = 1.0 + 0.028 * math.sin(fu * math.pi * 10.0 + y * 5.0) * math.cos(fv * math.pi * 6.0)
        return (x * sag * ripple, y * (1.0 + 0.02 * math.sin(fu * math.pi * 8.0)), z * sag * ripple)

    mb.add_ellipsoid((0.0, 0.74, 0.0), (0.72, 0.72, 0.72), band=0, seg_u=34, seg_v=24, deform_fn=cube_deform)

    # Oozing basal puddle lobes spreading around Y=0
    for k in range(8):
        ang = (k / 8.0) * 2.0 * math.pi + 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        mb.add_ellipsoid((ca * 0.76, 0.08, sa * 0.76), (0.24, 0.085, 0.20), band=0, seg_u=14, seg_v=8, rot_xyz=(0.0, -ang, 0.0))

    # Suspended Human Skull pressed dramatically into front-right gelatinous face (+Z)
    mb.add_ellipsoid((0.16, 0.94, 0.64), (0.17, 0.19, 0.15), band=1, seg_u=18, seg_v=14, rot_xyz=(0.15, -0.22, 0.12))
    mb.add_ellipsoid((0.16, 0.77, 0.68), (0.11, 0.08, 0.10), band=1, seg_u=14, seg_v=10, rot_xyz=(0.15, -0.22, 0.12))
    for side in (-1.0, 1.0):
        mb.add_ellipsoid((0.16 + side * 0.065, 0.95, 0.76), (0.038, 0.036, 0.024), band=2, seg_u=10, seg_v=8)
    mb.add_ellipsoid((0.16, 0.87, 0.77), (0.022, 0.032, 0.020), band=2, seg_u=8, seg_v=6)  # Nasal hollow

    # Trapped Ribcage & Femur bones emerging near front-left and side faces
    for ri in range(4):
        ry = 0.44 + ri * 0.095
        mb.add_tube(
            [(-0.56, ry, 0.58), (-0.36, ry + 0.04, 0.71), (-0.16, ry - 0.01, 0.66)],
            [0.026, 0.028, 0.022], band=1, radial_seg=7,
        )
    mb.add_tube([(0.64, 0.34, -0.26), (0.71, 0.62, 0.12)], [0.038, 0.036], band=1, radial_seg=8)
    mb.add_ellipsoid((0.64, 0.33, -0.27), (0.055, 0.055, 0.055), band=1, seg_u=10, seg_v=8)
    mb.add_ellipsoid((0.71, 0.63, 0.13), (0.055, 0.055, 0.055), band=1, seg_u=10, seg_v=8)

    # Trapped Steel Broadsword skewering diagonally across upper-left corner!
    mb.add_tube([(-0.62, 1.24, 0.42), (-0.28, 1.04, 0.66), (0.04, 0.84, 0.74)], [(0.022, 0.058), (0.020, 0.052), (0.008, 0.014)], band=2, radial_seg=8)
    mb.add_tube([(-0.70, 1.14, 0.34), (-0.54, 1.34, 0.50)], [0.032, 0.032], band=3, radial_seg=8)  # Crossguard
    mb.add_tube([(-0.62, 1.24, 0.42), (-0.82, 1.36, 0.28)], [0.030, 0.028], band=2, radial_seg=8)  # Grip
    mb.add_ellipsoid((-0.84, 1.37, 0.26), (0.048, 0.048, 0.048), band=3, seg_u=10, seg_v=8)        # Gold pommel

    # Gleaming suspended gold coins embedded near all visible walls
    for cx, cy, cz, ry in (
        (-0.34, 0.24, 0.72, 0.2), (0.44, 0.46, 0.71, -0.3), (0.38, 1.22, 0.66, 0.4),
        (-0.71, 0.76, 0.18, 1.4), (0.71, 0.96, -0.14, 1.5), (0.05, 1.41, 0.20, 0.1),
    ):
        mb.add_ellipsoid((cx, cy, cz), (0.068, 0.068, 0.018), band=3, seg_u=12, seg_v=6, rot_xyz=(0.3, ry, 0.2))

    mb.export_glb(out_path, tex, normal_scale=1.15)


def gen_cave_spider(out_path: Path):
    """Sculpted high-detail Cave Spider: armored cephalothorax, hourglass-patterned
    bulbous abdomen, 8 articulated 3-joint legs, pedipalps, venomous fangs, and 8 gleaming crimson eyes."""
    tex = make_pbr_atlas_pngs([
        ((0.09, 0.06, 0.10), (0.78, 0.14, 0.08), "spider_belly", 0.32, 0.10, 3.2),  # 0: Dark obsidian abdomen + crimson mark
        ((0.12, 0.09, 0.11), (0.24, 0.17, 0.19), "chitin",       0.26, 0.14, 2.8),  # 1: Armored cephalothorax & legs
        ((0.96, 0.10, 0.06), (0.35, 0.02, 0.02), "eye",          0.04, 0.05, 1.8),  # 2: Gleaming ruby spider eyes
        ((0.16, 0.04, 0.04), (0.62, 0.08, 0.06), "rings",        0.18, 0.16, 2.2),  # 3: Venomous curved fangs
    ])
    mb = MeshBuilder(4)

    # Large bulbous patterned abdomen in back (-Z)
    def abd_deform(x, y, z, fu, fv):
        # Taper gently toward spinnerets at back
        taper = 1.0 - max(0.0, -z) * 0.25
        return (x * taper, y * (0.94 + 0.06 * math.sin(fv * math.pi * 8.0)), z)
    mb.add_ellipsoid((0.0, 0.46, -0.46), (0.42, 0.36, 0.54), band=0, seg_u=28, seg_v=20,
                     rot_xyz=(-0.14, 0.0, 0.0), deform_fn=abd_deform)
    # Spinnerets at posterior tip
    for side in (-1.0, 1.0):
        mb.add_tube([(side * 0.07, 0.36, -0.94), (side * 0.10, 0.34, -1.08)], [0.036, 0.016], band=1, radial_seg=6)

    # Narrow waist (pedicel) + armored cephalothorax forward (+Z)
    mb.add_ellipsoid((0.0, 0.36, 0.05), (0.14, 0.12, 0.14), band=1, seg_u=14, seg_v=10)
    mb.add_ellipsoid((0.0, 0.38, 0.34), (0.30, 0.22, 0.34), band=1, seg_u=24, seg_v=16, rot_xyz=(0.12, 0.0, 0.0))

    # 8 gleaming crimson eyes arranged on the front brow
    eye_specs = [
        (0.075, 0.46, 0.63, 0.048),   # Primary median pair (large)
        (0.155, 0.45, 0.58, 0.034),   # Secondary lateral pair
        (0.048, 0.53, 0.59, 0.028),   # Upper median pair
        (0.135, 0.51, 0.53, 0.026),   # Upper lateral pair
    ]
    for ex, ey, ez, er in eye_specs:
        for side in (-1.0, 1.0):
            mb.add_ellipsoid((side * ex, ey, ez), (er, er, er), band=2, seg_u=12, seg_v=10, eye_front_uv=True)

    # Chelicerae + curved venomous fangs + forward pedipalps
    for side in (-1.0, 1.0):
        # Fangs curving downward and slightly inward
        mb.add_tube(
            [
                (side * 0.09, 0.33, 0.64),
                (side * 0.11, 0.24, 0.75),
                (side * 0.06, 0.14, 0.72),
            ],
            [0.058, 0.038, 0.010], band=3, radial_seg=8,
        )
        # Sensory pedipalps flanking fangs
        mb.add_tube(
            [
                (side * 0.18, 0.34, 0.58),
                (side * 0.32, 0.38, 0.80),
                (side * 0.26, 0.16, 0.94),
            ],
            [0.042, 0.034, 0.020], band=1, radial_seg=7,
        )

        # 4 pairs of tall menacingly arched 3-joint spider legs planted firmly at Y = 0
        leg_defs = [
            # (z_root, knee_x, knee_y, knee_z, ankle_x, ankle_y, ankle_z, foot_x, foot_z)
            (0.46, 0.56, 0.78,  0.76, 0.90, 0.44,  0.96, 1.08,  1.12),  # Front leg I
            (0.36, 0.66, 0.74,  0.42, 1.02, 0.42,  0.48, 1.20,  0.52),  # Mid-front leg II
            (0.24, 0.66, 0.72, -0.02, 1.00, 0.40, -0.14, 1.18, -0.26),  # Mid-rear leg III
            (0.14, 0.58, 0.76, -0.46, 0.90, 0.44, -0.78, 1.08, -1.04),  # Rear leg IV
        ]
        for zr, kx, ky, kz, ax, ay, az, fx, fz in leg_defs:
            pts = [
                (side * 0.22, 0.34, zr),
                (side * (0.22 + kx) * 0.5, (0.34 + ky) * 0.54, (zr + kz) * 0.5),
                (side * kx, ky, kz),
                (side * ax, ay, az),
                (side * fx, 0.0, fz),
            ]
            rads = [0.056, 0.050, 0.046, 0.034, 0.014]
            mb.add_tube(pts, rads, band=1, radial_seg=8)

    mb.export_glb(out_path, tex, normal_scale=1.15)


def gen_lizard(out_path: Path):
    """Sculpted Dungeon Lizard / Salamander: scaled muscular torso, dorsal ridge spines,
    reptilian head with brow crests & golden slit eyes, 4 splayed clawed legs, S-curved tail."""
    tex = make_pbr_atlas_pngs([
        ((0.22, 0.44, 0.18), (0.48, 0.62, 0.24), "scales", 0.34, 0.04, 3.4),  # 0: Armored dorsal scales (tintable)
        ((0.72, 0.66, 0.46), (0.48, 0.44, 0.28), "rings",  0.44, 0.0,  2.4),  # 1: Ribbed pale underbelly
        ((0.96, 0.72, 0.10), (0.14, 0.05, 0.02), "eye",    0.05, 0.0,  2.0),  # 2: Slit reptilian eyes
        ((0.86, 0.80, 0.68), (0.50, 0.44, 0.36), "mottle", 0.30, 0.04, 1.8),  # 3: Claws & teeth
    ])
    mb = MeshBuilder(4)

    # Spine + sweeping S-curved tail from tail tip (-Z) to snout (+Z)
    spine_pts = [
        (-0.28, 0.07, -1.62),
        (-0.14, 0.10, -1.26),
        ( 0.08, 0.15, -0.88),
        ( 0.04, 0.22, -0.52),
        ( 0.00, 0.29, -0.18),
        ( 0.00, 0.33,  0.18),
        ( 0.00, 0.36,  0.48),
        ( 0.00, 0.43,  0.74),
    ]
    spine_rads = [
        (0.030, 0.028),
        (0.068, 0.060),
        (0.115, 0.098),
        (0.175, 0.145),
        (0.245, 0.190),
        (0.260, 0.205),
        (0.185, 0.165),
        (0.160, 0.140),
    ]
    mb.add_tube(spine_pts, spine_rads, band=0, radial_seg=16)

    # Ribbed underbelly bulge
    mb.add_ellipsoid((0.0, 0.22, 0.02), (0.23, 0.13, 0.48), band=1, seg_u=20, seg_v=14)

    # Sculpted triangular reptilian head & snout (+Z)
    mb.add_ellipsoid((0.0, 0.44, 0.84), (0.21, 0.15, 0.24), band=0, seg_u=22, seg_v=16, rot_xyz=(0.14, 0.0, 0.0))
    mb.add_ellipsoid((0.0, 0.40, 1.08), (0.14, 0.10, 0.21), band=0, seg_u=18, seg_v=12, rot_xyz=(0.08, 0.0, 0.0))
    mb.add_ellipsoid((0.0, 0.33, 1.00), (0.13, 0.06, 0.18), band=1, seg_u=16, seg_v=10)  # Lower jaw

    # Dorsal crest spikes running along neck, back, and upper tail
    for z_sp, y_sp, h_sp in (
        (0.60, 0.52, 0.08), (0.42, 0.50, 0.10), (0.22, 0.50, 0.11),
        (0.02, 0.48, 0.11), (-0.18, 0.45, 0.10), (-0.38, 0.40, 0.09),
        (-0.58, 0.33, 0.08), (-0.80, 0.26, 0.07),
    ):
        mb.add_tube([(0.0, y_sp - 0.03, z_sp), (0.0, y_sp + h_sp, z_sp - 0.05)], [0.036, 0.006], band=0, radial_seg=6)

    # Eyes, brow ridges, nostrils, teeth, and 4 splayed muscular clawed legs
    for side in (-1.0, 1.0):
        mb.add_ellipsoid((side * 0.145, 0.52, 0.90), (0.055, 0.052, 0.062), band=2, seg_u=14, seg_v=10, eye_front_uv=True)
        mb.add_ellipsoid((side * 0.155, 0.56, 0.89), (0.060, 0.026, 0.085), band=0, seg_u=10, seg_v=8)
        # Teeth along jaw margin
        for tz in (0.98, 1.07, 1.15):
            mb.add_tube([(side * 0.095, 0.36, tz), (side * 0.095, 0.31, tz + 0.01)], [0.015, 0.004], band=3, radial_seg=5)

        # Front & rear splayed reptilian limbs
        for zr, xm, ym, zm, xf, zf in (
            ( 0.34, 0.44, 0.28,  0.46, 0.54,  0.56),
            (-0.32, 0.46, 0.26, -0.34, 0.56, -0.26),
        ):
            mb.add_jointed_leg((side * 0.18, 0.27, zr), (side * xm, ym, zm), (side * xf, 0.04, zf), 0.088, band=0, radial_seg=9)
            # 3 splayed clawed toes planted at Y = 0
            for toe_ang in (-0.42, 0.0, 0.42):
                tx = side * xf + math.sin(toe_ang) * 0.09 * side
                tz = zf + math.cos(toe_ang) * 0.14
                mb.add_tube([(side * xf, 0.04, zf), (tx, 0.015, tz)], [0.028, 0.008], band=3, radial_seg=6)

    mb.export_glb(out_path, tex, normal_scale=1.15)


def gen_giant_rat(out_path: Path):
    """Sculpted Feral Giant Rat: hunched matted-fur body, pointed whiskered muzzle,
    flared ears, crimson glowing eyes, yellow incisors, clawed paws, and long scaly tail."""
    tex = make_pbr_atlas_pngs([
        ((0.36, 0.28, 0.22), (0.20, 0.14, 0.10), "fur",    0.78, 0.0, 3.2),  # 0: Shaggy rat fur (tintable)
        ((0.68, 0.52, 0.50), (0.48, 0.34, 0.34), "rings",  0.54, 0.0, 2.6),  # 1: Pink-grey scaly tail, ears & nose
        ((0.94, 0.14, 0.08), (0.30, 0.02, 0.02), "eye",    0.05, 0.0, 1.8),  # 2: Fierce red rodent eyes
        ((0.92, 0.86, 0.66), (0.64, 0.56, 0.36), "mottle", 0.26, 0.0, 1.4),  # 3: Yellow-ivory incisors & claws
    ])
    mb = MeshBuilder(4)

    # Hunched muscular haunch + arched back + chest
    mb.add_ellipsoid((0.0, 0.36, -0.26), (0.33, 0.31, 0.40), band=0, seg_u=24, seg_v=18, rot_xyz=(-0.22, 0.0, 0.0))
    mb.add_ellipsoid((0.0, 0.38,  0.14), (0.27, 0.26, 0.34), band=0, seg_u=22, seg_v=16, rot_xyz=( 0.16, 0.0, 0.0))

    # Cranium + sharp tapered rodent snout (+Z)
    mb.add_ellipsoid((0.0, 0.46, 0.48), (0.20, 0.18, 0.23), band=0, seg_u=20, seg_v=14, rot_xyz=(0.18, 0.0, 0.0))
    mb.add_tube([(0.0, 0.44, 0.58), (0.0, 0.40, 0.78), (0.0, 0.39, 0.94)], [(0.14, 0.12), (0.09, 0.08), (0.038, 0.034)], band=0, radial_seg=12)
    mb.add_ellipsoid((0.0, 0.40, 0.96), (0.042, 0.036, 0.040), band=1, seg_u=12, seg_v=8)  # Wet nose tip

    # Long sinuous ringed scaly tail (-Z)
    tail_pts = [
        (0.00, 0.24, -0.60),
        (0.08, 0.16, -0.88),
        (0.24, 0.10, -1.16),
        (0.32, 0.06, -1.44),
        (0.18, 0.05, -1.68),
    ]
    mb.add_tube(tail_pts, [0.072, 0.054, 0.040, 0.026, 0.012], band=1, radial_seg=10)

    for side in (-1.0, 1.0):
        # Rounded flared rat ears (outer fur + inner pink lobe)
        mb.add_ellipsoid((side * 0.18, 0.62, 0.44), (0.095, 0.115, 0.045), band=0, seg_u=14, seg_v=10, rot_xyz=(-0.18, side * 0.35, -side * 0.30))
        mb.add_ellipsoid((side * 0.175, 0.62, 0.465), (0.068, 0.085, 0.026), band=1, seg_u=12, seg_v=8, rot_xyz=(-0.18, side * 0.35, -side * 0.30))
        # Glowing crimson eyes
        mb.add_ellipsoid((side * 0.125, 0.50, 0.62), (0.048, 0.048, 0.048), band=2, seg_u=14, seg_v=10, eye_front_uv=True)
        # Protruding curved chisel incisors
        mb.add_tube([(side * 0.028, 0.36, 0.85), (side * 0.028, 0.29, 0.88), (side * 0.024, 0.24, 0.86)], [0.018, 0.014, 0.004], band=3, radial_seg=6)
        # Whiskers
        for wi, wy in enumerate((0.41, 0.38)):
            mb.add_tube([(side * 0.05, wy, 0.88), (side * 0.24, wy - 0.02 + wi * 0.03, 0.94)], [0.008, 0.003], band=3, radial_seg=4)
        # Hind haunch & foot + front clawed leg
        mb.add_ellipsoid((side * 0.25, 0.24, -0.28), (0.14, 0.18, 0.22), band=0, seg_u=14, seg_v=10)
        mb.add_jointed_leg((side * 0.24, 0.18, -0.32), (side * 0.28, 0.10, -0.14), (side * 0.28, 0.03, 0.04), 0.062, band=1, radial_seg=8)
        mb.add_jointed_leg((side * 0.20, 0.26,  0.30), (side * 0.24, 0.14,  0.40), (side * 0.22, 0.03, 0.50), 0.054, band=1, radial_seg=8)
        for z_paw, x_paw in ((0.04, 0.28), (0.50, 0.22)):
            for tc in (-0.03, 0.0, 0.03):
                mb.add_tube([(side * x_paw + tc, 0.03, z_paw), (side * x_paw + tc * 1.4, 0.01, z_paw + 0.09)], [0.018, 0.005], band=3, radial_seg=5)

    mb.export_glb(out_path, tex, normal_scale=1.1)


def gen_mouse(out_path: Path):
    """Sculpted Dungeon Mouse: compact plump soft-fur body, oversized round delicate ears,
    bright glossy dark eyes, dainty paws, and curving slender pink tail."""
    tex = make_pbr_atlas_pngs([
        ((0.76, 0.74, 0.72), (0.56, 0.54, 0.52), "fur",    0.76, 0.0, 2.6),  # 0: Soft sleek mouse fur (tintable)
        ((0.86, 0.64, 0.64), (0.68, 0.46, 0.48), "mottle", 0.56, 0.0, 1.8),  # 1: Pink ears, nose, paws & tail
        ((0.06, 0.05, 0.08), (0.35, 0.30, 0.40), "eye",    0.04, 0.0, 1.4),  # 2: Glossy bright eyes
    ])
    mb = MeshBuilder(3)

    # Plump pear-shaped body + round skull + tapered nose (+Z)
    mb.add_ellipsoid((0.0, 0.26, -0.06), (0.28, 0.24, 0.36), band=0, seg_u=24, seg_v=18)
    mb.add_ellipsoid((0.0, 0.30,  0.30), (0.18, 0.16, 0.20), band=0, seg_u=20, seg_v=14, rot_xyz=(0.14, 0.0, 0.0))
    mb.add_tube([(0.0, 0.28, 0.40), (0.0, 0.26, 0.58)], [(0.11, 0.10), (0.036, 0.032)], band=0, radial_seg=10)
    mb.add_ellipsoid((0.0, 0.26, 0.60), (0.036, 0.032, 0.034), band=1, seg_u=10, seg_v=8)

    # Graceful curling mouse tail (-Z)
    mb.add_tube(
        [(0.0, 0.15, -0.38), (-0.10, 0.10, -0.62), (-0.28, 0.06, -0.82), (-0.42, 0.05, -0.68)],
        [0.040, 0.030, 0.020, 0.010], band=1, radial_seg=9,
    )

    for side in (-1.0, 1.0):
        # Iconic big round mouse ears!
        mb.add_ellipsoid((side * 0.18, 0.46, 0.26), (0.125, 0.135, 0.042), band=0, seg_u=16, seg_v=12, rot_xyz=(-0.15, side * 0.28, -side * 0.25))
        mb.add_ellipsoid((side * 0.175, 0.46, 0.285), (0.095, 0.105, 0.024), band=1, seg_u=14, seg_v=10, rot_xyz=(-0.15, side * 0.28, -side * 0.25))
        mb.add_ellipsoid((side * 0.105, 0.34, 0.42), (0.044, 0.044, 0.044), band=2, seg_u=12, seg_v=10, eye_front_uv=True)
        mb.add_jointed_leg((side * 0.17, 0.14, -0.18), (side * 0.21, 0.07, -0.10), (side * 0.20, 0.02, 0.00), 0.044, band=1, radial_seg=7)
        mb.add_jointed_leg((side * 0.14, 0.16,  0.22), (side * 0.16, 0.08,  0.28), (side * 0.15, 0.02, 0.34), 0.038, band=1, radial_seg=7)

    mb.export_glb(out_path, tex, normal_scale=1.0)


def gen_bat(out_path: Path):
    """Sculpted Mid-Flight Dungeon Bat / Harpy: furred fanged torso & pointed ears,
    thick double-sided arched leathery wings with skeletal wing-ribs, crimson eyes, talons."""
    tex = make_pbr_atlas_pngs([
        ((0.24, 0.18, 0.16), (0.12, 0.09, 0.08), "fur",    0.72, 0.0,  3.0),  # 0: Fuzzy bat fur body (tintable)
        ((0.30, 0.20, 0.18), (0.14, 0.09, 0.08), "wing",   0.46, 0.04, 2.8),  # 1: Veined leathery wing membranes
        ((0.96, 0.18, 0.08), (0.34, 0.03, 0.02), "eye",    0.04, 0.0,  1.8),  # 2: Fiery crimson eyes
        ((0.92, 0.88, 0.78), (0.64, 0.58, 0.48), "mottle", 0.24, 0.0,  1.4),  # 3: Fangs & wing thumb-claws
    ])
    mb = MeshBuilder(4)

    # Hovering torso tilted gently forward (+Z)
    mb.add_ellipsoid((0.0, 0.48, 0.0), (0.20, 0.24, 0.28), band=0, seg_u=22, seg_v=16, rot_xyz=(0.35, 0.0, 0.0))
    mb.add_ellipsoid((0.0, 0.62, 0.24), (0.16, 0.15, 0.17), band=0, seg_u=20, seg_v=14)
    # Snarling upturned bat muzzle
    mb.add_ellipsoid((0.0, 0.59, 0.37), (0.09, 0.075, 0.09), band=0, seg_u=14, seg_v=10)

    for side in (-1.0, 1.0):
        # Tall pointed bat ears
        mb.add_tube([(side * 0.10, 0.70, 0.22), (side * 0.16, 0.84, 0.24), (side * 0.19, 0.96, 0.22)], [0.068, 0.046, 0.012], band=0, radial_seg=8)
        # Glowing eyes & ivory fangs
        mb.add_ellipsoid((side * 0.085, 0.65, 0.36), (0.036, 0.036, 0.036), band=2, seg_u=12, seg_v=10, eye_front_uv=True)
        mb.add_tube([(side * 0.042, 0.55, 0.43), (side * 0.040, 0.48, 0.44)], [0.014, 0.003], band=3, radial_seg=5)

        # Articulated wing arm (shoulder -> elbow -> wrist/thumb-claw -> wing tip)
        sh = (side * 0.17, 0.54, 0.08)
        el = (side * 0.44, 0.64, -0.04)
        wr = (side * 0.74, 0.84, 0.16)
        tip = (side * 1.32, 0.76, -0.06)
        mb.add_tube([sh, el, wr, tip], [0.052, 0.040, 0.034, 0.014], band=0, radial_seg=8)
        # Wing thumb claw at wrist
        mb.add_tube([wr, (wr[0] + side * 0.04, wr[1] + 0.09, wr[2] + 0.08)], [0.022, 0.006], band=3, radial_seg=6)

        # Finger ribs fanning from wrist to scalloped trailing edge
        f1 = (side * 1.12, 0.44, -0.24)
        f2 = (side * 0.78, 0.34, -0.34)
        f3 = (side * 0.42, 0.32, -0.32)
        hip = (side * 0.14, 0.30, -0.20)
        for end_pt in (f1, f2, f3):
            mb.add_tube([wr, end_pt], [0.024, 0.010], band=0, radial_seg=6)

        # Thick watertight curved wing membrane grid (4 chordwise rows x 5 spanwise cols)
        lead = [sh, el, wr, (side * 1.04, 0.84, 0.08), tip]
        trail = [hip, f3, f2, f1, (side * 1.24, 0.58, -0.18)]
        rows = []
        for ri in range(4):
            fv = ri / 3.0
            row = []
            for ci in range(5):
                lx, ly, lz = lead[ci]
                tx, ty, tz = trail[ci]
                # Arch camber upward in mid-chord
                camber = math.sin(fv * math.pi) * 0.08
                px = lx + (tx - lx) * fv
                py = ly + (ty - ly) * fv + camber
                pz = lz + (tz - lz) * fv
                row.append((px, py, pz))
            rows.append(row if side > 0 else list(reversed(row)))
        mb.add_wing_panel(rows, thickness=0.045, band=1)

        # Tucked hind legs + talons
        mb.add_tube([(side * 0.11, 0.32, -0.14), (side * 0.14, 0.16, -0.22), (side * 0.13, 0.04, -0.16)], [0.040, 0.028, 0.018], band=0, radial_seg=7)
        for tc in (-0.03, 0.0, 0.03):
            mb.add_tube([(side * 0.13 + tc, 0.05, -0.16), (side * 0.13 + tc, 0.00, -0.08)], [0.012, 0.004], band=3, radial_seg=5)

    mb.export_glb(out_path, tex, normal_scale=1.15)


def gen_raven(out_path: Path):
    """Sculpted Swooping Raven / Crow / Craban: layered iridescent plumage torso,
    wide sculpted feathered wings, fanned tail feathers, sharp curved beak, amber eyes, talons."""
    tex = make_pbr_atlas_pngs([
        ((0.16, 0.18, 0.24), (0.30, 0.34, 0.44), "feathers", 0.34, 0.12, 3.0),  # 0: Iridescent plumage (tintable)
        ((0.28, 0.24, 0.18), (0.14, 0.12, 0.09), "scales",   0.38, 0.14, 2.2),  # 1: Dark horn beak & scaled talons
        ((0.96, 0.72, 0.12), (0.14, 0.06, 0.02), "eye",      0.04, 0.0,  1.6),  # 2: Keen amber eyes
    ])
    mb = MeshBuilder(3)

    # Streamlined swooping avian torso + breast + head (+Z)
    mb.add_ellipsoid((0.0, 0.42, -0.02), (0.22, 0.20, 0.38), band=0, seg_u=24, seg_v=18, rot_xyz=(0.24, 0.0, 0.0))
    mb.add_ellipsoid((0.0, 0.56,  0.34), (0.15, 0.14, 0.18), band=0, seg_u=20, seg_v=14)
    # Sharp hooked corvid beak (+Z)
    mb.add_tube([(0.0, 0.56, 0.48), (0.0, 0.55, 0.64), (0.0, 0.49, 0.76)], [(0.064, 0.058), (0.042, 0.036), (0.008, 0.010)], band=1, radial_seg=9)
    mb.add_tube([(0.0, 0.50, 0.46), (0.0, 0.48, 0.62)], [(0.048, 0.030), (0.014, 0.012)], band=1, radial_seg=8)

    # Wide fanned tail feathers (-Z)
    tail_rows = []
    for ri in range(3):
        fv = ri / 2.0
        row = []
        for ci in range(5):
            fu = (ci / 4.0) * 2.0 - 1.0
            px = fu * (0.12 + fv * 0.26)
            py = 0.34 - fv * 0.08 + (1.0 - fu * fu) * 0.03
            pz = -0.34 - fv * 0.44 + abs(fu) * 0.08
            row.append((px, py, pz))
        tail_rows.append(row)
    mb.add_wing_panel(tail_rows, thickness=0.042, band=0)

    for side in (-1.0, 1.0):
        mb.add_ellipsoid((side * 0.105, 0.60, 0.42), (0.036, 0.036, 0.036), band=2, seg_u=12, seg_v=10, eye_front_uv=True)

        # Sweeping arched bird wings (solid feathered wing panel + sculpted primary flight-feather tips)
        lead = [
            (side * 0.16, 0.48,  0.14),
            (side * 0.46, 0.66,  0.16),
            (side * 0.80, 0.78,  0.10),
            (side * 1.12, 0.74, -0.02),
            (side * 1.36, 0.64, -0.16),
        ]
        trail = [
            (side * 0.16, 0.40, -0.26),
            (side * 0.48, 0.52, -0.32),
            (side * 0.78, 0.58, -0.34),
            (side * 1.06, 0.56, -0.32),
            (side * 1.28, 0.52, -0.28),
        ]
        rows = []
        for ri in range(4):
            fv = ri / 3.0
            row = []
            for ci in range(5):
                lx, ly, lz = lead[ci]
                tx, ty, tz = trail[ci]
                camber = math.sin(fv * math.pi) * 0.07
                row.append((lx + (tx - lx) * fv, ly + (ty - ly) * fv + camber, lz + (tz - lz) * fv))
            rows.append(row if side > 0 else list(reversed(row)))
        mb.add_wing_panel(rows, thickness=0.062, band=0)

        # Splayed primary wing-tip feathers
        for fi, (fy, fz, flen) in enumerate(((0.66, -0.10, 0.24), (0.60, -0.20, 0.22), (0.54, -0.28, 0.19))):
            mb.add_tube(
                [(side * 1.22, fy, fz), (side * (1.22 + flen), fy - 0.03, fz - 0.08)],
                [(0.034, 0.016), (0.012, 0.006)], band=0, radial_seg=6,
            )

        # Folded grasping bird talons underneath
        mb.add_tube([(side * 0.11, 0.28, -0.02), (side * 0.13, 0.14, 0.04), (side * 0.12, 0.04, 0.10)], [0.038, 0.024, 0.018], band=1, radial_seg=7)
        for ta in (-0.35, 0.0, 0.35):
            mb.add_tube([(side * 0.12, 0.04, 0.10), (side * 0.12 + math.sin(ta) * 0.07, 0.00, 0.10 + math.cos(ta) * 0.10)], [0.014, 0.004], band=1, radial_seg=5)

    mb.export_glb(out_path, tex, normal_scale=1.15)


def gen_hornet(out_path: Path):
    """Sculpted Hovering Giant Hornet / Dragon Fly / Wasp: horizontal flight posture (+Z),
    bold banded chitin abdomen + wicked stinger, armored thorax, 2 pairs of swept veined
    shimmering wings, multifaceted eyes, mandibles, antennae, and 6 tucked legs."""
    tex = make_pbr_atlas_pngs([
        ((0.92, 0.68, 0.08), (0.10, 0.08, 0.06), "stripes", 0.22, 0.14, 3.0),  # 0: Banded yellow/black carapace (tintable)
        ((0.76, 0.88, 0.94), (0.30, 0.38, 0.44), "wing",    0.08, 0.18, 2.4),  # 1: Iridescent veined insect wings
        ((0.88, 0.16, 0.06), (0.20, 0.04, 0.02), "spots",   0.06, 0.12, 2.0),  # 2: Huge glossy compound eyes
        ((0.12, 0.10, 0.09), (0.28, 0.22, 0.16), "chitin",  0.26, 0.16, 2.4),  # 3: Dark chitin thorax, legs & stinger
    ])
    mb = MeshBuilder(4)

    # Horizontal segmented armored abdomen curving gently back & down to wicked stinger (-Z)
    abd_pts = [
        (0.0, 0.56, -0.06),
        (0.0, 0.54, -0.24),
        (0.0, 0.50, -0.48),
        (0.0, 0.44, -0.76),
        (0.0, 0.36, -1.00),
    ]
    abd_rads = [(0.11, 0.10), (0.24, 0.22), (0.26, 0.24), (0.19, 0.18), (0.09, 0.09)]
    mb.add_tube(abd_pts, abd_rads, band=0, radial_seg=18)
    # Wicked barbed stinger
    mb.add_tube([(0.0, 0.36, -0.98), (0.0, 0.26, -1.24)], [0.052, 0.008], band=3, radial_seg=8)

    # Armored thorax + head facing strictly level +Z
    mb.add_ellipsoid((0.0, 0.60, 0.16), (0.24, 0.23, 0.28), band=3, seg_u=22, seg_v=16)
    mb.add_ellipsoid((0.0, 0.62, 0.52), (0.22, 0.21, 0.18), band=0, seg_u=20, seg_v=14, rot_xyz=(0.25, 0.0, 0.0))

    for side in (-1.0, 1.0):
        # Huge lateral multifaceted compound eyes
        mb.add_ellipsoid((side * 0.18, 0.64, 0.54), (0.085, 0.115, 0.105), band=2, seg_u=16, seg_v=12)
        # Forward mandibles & bent antennae
        mb.add_tube([(side * 0.08, 0.50, 0.62), (side * 0.14, 0.44, 0.74), (side * 0.04, 0.40, 0.82)], [0.036, 0.026, 0.009], band=3, radial_seg=6)
        mb.add_tube([(side * 0.07, 0.70, 0.65), (side * 0.18, 0.86, 0.82), (side * 0.30, 0.78, 1.02)], [0.022, 0.016, 0.008], band=3, radial_seg=6)

        # Forewing + Hindwing (2 distinct swept insect wings per side, angled dynamically in flight)
        for w_z, w_span, w_chord, w_lift in ((0.22, 1.18, 0.30, 0.38), (0.06, 0.86, 0.22, 0.24)):
            lead = [
                (side * 0.18, 0.72, w_z),
                (side * (0.18 + w_span * 0.40), 0.72 + w_lift * 0.65, w_z - 0.04),
                (side * (0.18 + w_span * 0.82), 0.72 + w_lift * 1.00, w_z - 0.12),
                (side * (0.18 + w_span), 0.72 + w_lift * 0.90, w_z - 0.20),
            ]
            trail = [
                (side * 0.16, 0.68, w_z - w_chord * 0.55),
                (side * (0.18 + w_span * 0.38), 0.68 + w_lift * 0.52, w_z - w_chord * 1.05),
                (side * (0.18 + w_span * 0.78), 0.68 + w_lift * 0.82, w_z - w_chord * 0.92),
                (side * (0.18 + w_span * 0.96), 0.70 + w_lift * 0.82, w_z - w_chord * 0.68),
            ]
            rows = []
            for ri in range(3):
                fv = ri / 2.0
                row = []
                for ci in range(4):
                    lx, ly, lz = lead[ci]
                    tx, ty, tz = trail[ci]
                    row.append((lx + (tx - lx) * fv, ly + (ty - ly) * fv, lz + (tz - lz) * fv))
                rows.append(row if side > 0 else list(reversed(row)))
            mb.add_wing_panel(rows, thickness=0.028, band=1)

        # 6 tucked airborne insect legs
        for zr, xm, ym, zm, xf, yf, zf in (
            (0.28, 0.34, 0.42,  0.34, 0.26, 0.14,  0.46),
            (0.14, 0.40, 0.36,  0.10, 0.34, 0.08,  0.04),
            (0.00, 0.42, 0.34, -0.18, 0.36, 0.04, -0.44),
        ):
            mb.add_tube([(side * 0.18, 0.48, zr), (side * xm, ym, zm), (side * xf, yf, zf)], [0.036, 0.026, 0.012], band=3, radial_seg=6)

    mb.export_glb(out_path, tex, normal_scale=1.1)


def gen_ape(out_path: Path):
    """Sculpted Dungeon Gorilla / Giant Ape: massive hunched knuckle-walking silverback
    silhouette with muscular furred torso, heavy browed simian head, fangs, long knuckle arms."""
    tex = make_pbr_atlas_pngs([
        ((0.20, 0.18, 0.17), (0.44, 0.42, 0.42), "fur",    0.82, 0.0, 3.4),  # 0: Thick shaggy ape coat (tintable)
        ((0.16, 0.13, 0.12), (0.28, 0.22, 0.20), "mottle", 0.56, 0.0, 2.4),  # 1: Bare leathery face, chest & hands
        ((0.92, 0.62, 0.14), (0.14, 0.06, 0.02), "eye",    0.05, 0.0, 1.8),  # 2: Fierce amber eyes
        ((0.94, 0.90, 0.80), (0.68, 0.62, 0.50), "mottle", 0.22, 0.0, 1.2),  # 3: Bared canine fangs
    ])
    mb = MeshBuilder(4)

    # Massive barrel chest & sloping muscular shoulders + compact pelvis
    mb.add_ellipsoid((0.0, 0.88,  0.10), (0.48, 0.42, 0.40), band=0, seg_u=26, seg_v=20, rot_xyz=(0.42, 0.0, 0.0))
    mb.add_ellipsoid((0.0, 0.82,  0.34), (0.34, 0.26, 0.18), band=1, seg_u=18, seg_v=14, rot_xyz=(0.35, 0.0, 0.0))  # Bare pectorals
    mb.add_ellipsoid((0.0, 0.52, -0.26), (0.38, 0.32, 0.34), band=0, seg_u=22, seg_v=16)

    # Heavy gorilla cranium + sagittal crest + pronounced brow ridge + jaw (+Z)
    mb.add_ellipsoid((0.0, 1.24, 0.34), (0.24, 0.25, 0.24), band=0, seg_u=22, seg_v=16)
    mb.add_ellipsoid((0.0, 1.42, 0.28), (0.14, 0.11, 0.18), band=0, seg_u=14, seg_v=10)  # Sagittal crest
    mb.add_ellipsoid((0.0, 1.26, 0.50), (0.20, 0.07, 0.10), band=1, seg_u=16, seg_v=10)  # Heavy brow ridge
    mb.add_ellipsoid((0.0, 1.12, 0.52), (0.16, 0.14, 0.15), band=1, seg_u=18, seg_v=12)  # Broad muzzle & jaw

    for side in (-1.0, 1.0):
        # Ears, eyes, bared canine fangs
        mb.add_ellipsoid((side * 0.23, 1.22, 0.34), (0.045, 0.068, 0.055), band=1, seg_u=10, seg_v=8)
        mb.add_ellipsoid((side * 0.088, 1.21, 0.54), (0.038, 0.036, 0.036), band=2, seg_u=12, seg_v=10, eye_front_uv=True)
        mb.add_tube([(side * 0.068, 1.09, 0.62), (side * 0.064, 1.01, 0.63)], [0.020, 0.005], band=3, radial_seg=6)

        # Massive long knuckle-walking forelimbs planted solidly at Y = 0
        mb.add_ellipsoid((side * 0.48, 1.04, 0.16), (0.22, 0.22, 0.22), band=0, seg_u=16, seg_v=12)
        mb.add_tube(
            [(side * 0.48, 1.00, 0.16), (side * 0.56, 0.56, 0.30), (side * 0.50, 0.14, 0.42)],
            [0.18, 0.16, 0.13], band=0, radial_seg=12,
        )
        mb.add_ellipsoid((side * 0.50, 0.09, 0.44), (0.14, 0.09, 0.14), band=1, seg_u=14, seg_v=10)  # Knuckle fist

        # Stocky muscular hind legs planted firmly at Y = 0
        mb.add_tube(
            [(side * 0.28, 0.50, -0.26), (side * 0.34, 0.28, -0.14), (side * 0.30, 0.06, -0.24)],
            [0.17, 0.14, 0.11], band=0, radial_seg=12,
        )
        mb.add_ellipsoid((side * 0.30, 0.05, -0.14), (0.11, 0.055, 0.16), band=1, seg_u=12, seg_v=8)

    mb.export_glb(out_path, tex, normal_scale=1.15)


def gen_minotaur(out_path: Path):
    """Sculpted Towering Minotaur / Baphomet Labyrinth Warrior: hulking shaggy-maned bipedal bull-brute
    with riveted leather chest harness, spiked war-belt, wide ridged bone war-horns, brass nose-ring,
    burning ember eyes, cloven hooves, and a colossal double-bladed bronze-iron Labrys greataxe."""
    tex = make_pbr_atlas_pngs([
        ((0.46, 0.25, 0.14), (0.24, 0.12, 0.06), "fur",    0.74, 0.0,  3.4),  # 0: Shaggy muscular bull hide (tintable)
        ((0.20, 0.13, 0.10), (0.38, 0.26, 0.18), "mottle", 0.54, 0.12, 2.4),  # 1: Leather harness, snout, hooves & kilt
        ((0.98, 0.42, 0.06), (0.26, 0.04, 0.02), "eye",    0.05, 0.0,  1.8),  # 2: Burning ember eyes
        ((0.94, 0.88, 0.72), (0.64, 0.54, 0.38), "rings",  0.28, 0.12, 2.4),  # 3: Curved ivory war-horns & brass trim
        ((0.56, 0.52, 0.48), (0.26, 0.24, 0.22), "chitin", 0.24, 0.86, 2.8),  # 4: Forged Labrys axe blades & shoulder plate
    ])
    mb = MeshBuilder(5)

    # Broad V-taper muscular bull torso + shaggy dorsal mane ridge + riveted war-belt & battle-kilt
    mb.add_ellipsoid((0.0, 1.42, 0.02), (0.50, 0.46, 0.36), band=0, seg_u=26, seg_v=20)
    mb.add_ellipsoid((0.0, 1.74, -0.06), (0.38, 0.26, 0.30), band=0, seg_u=20, seg_v=14)  # Shaggy neck hump
    mb.add_ellipsoid((0.0, 0.96, 0.00), (0.36, 0.22, 0.30), band=1, seg_u=20, seg_v=14)   # Armored waist belt
    # Leather battle-kilt panels + brass belt buckle + diagonal chest baldric strap
    mb.add_ellipsoid((0.0, 0.98, 0.29), (0.11, 0.10, 0.05), band=3, seg_u=12, seg_v=8)
    for k in (-2, -1, 0, 1, 2):
        kx = k * 0.14
        mb.add_tube([(kx, 0.94, 0.24), (kx * 1.1, 0.62, 0.28)], [(0.075, 0.028), (0.065, 0.022)], band=1, radial_seg=7)
    mb.add_tube([(-0.44, 1.72, 0.18), (0.0, 1.36, 0.36), (0.34, 0.98, 0.24)], [0.068, 0.072, 0.064], band=1, radial_seg=8)
    # Asymmetrical spiked iron gladiator pauldron on right shoulder (-X)
    mb.add_ellipsoid((-0.56, 1.66, 0.02), (0.24, 0.20, 0.26), band=4, seg_u=16, seg_v=12)
    mb.add_tube([(-0.62, 1.78, 0.02), (-0.82, 2.02, -0.02)], [0.065, 0.014], band=3, radial_seg=7)

    # Massive raging bull head & broad flared bovine muzzle (+Z)
    mb.add_ellipsoid((0.0, 1.80, 0.26), (0.26, 0.25, 0.28), band=0, seg_u=22, seg_v=16, rot_xyz=(0.24, 0.0, 0.0))
    mb.add_tube([(0.0, 1.74, 0.38), (0.0, 1.64, 0.60), (0.0, 1.58, 0.76)], [(0.19, 0.18), (0.17, 0.15), (0.16, 0.12)], band=1, radial_seg=14)
    # Heavy furrowed brow ridge
    mb.add_ellipsoid((0.0, 1.88, 0.44), (0.22, 0.07, 0.10), band=0, seg_u=16, seg_v=8)
    # Thick gleaming brass nose ring hanging beneath flared nostrils
    ring_pts = []
    for k in range(13):
        ang = (k / 12.0) * 2.0 * math.pi
        ring_pts.append((math.cos(ang) * 0.085, 1.49 + math.sin(ang) * 0.085, 0.78))
    mb.add_tube(ring_pts, 0.020, band=3, radial_seg=6, cap_ends=False)

    # Tufted bull tail (-Z)
    mb.add_tube([(0.0, 0.90, -0.28), (0.08, 0.62, -0.48), (0.16, 0.36, -0.56)], [0.052, 0.034, 0.022], band=0, radial_seg=7)
    mb.add_ellipsoid((0.17, 0.32, -0.58), (0.062, 0.095, 0.062), band=1, seg_u=10, seg_v=8)

    for side in (-1.0, 1.0):
        # Huge sweeping ridged bone war-horns curving out, forward, and high!
        horn_pts = [
            (side * 0.20, 1.92, 0.24),
            (side * 0.48, 2.02, 0.28),
            (side * 0.70, 2.18, 0.46),
            (side * 0.62, 2.44, 0.66),
        ]
        mb.add_tube(horn_pts, [0.098, 0.078, 0.052, 0.012], band=3, radial_seg=12)
        mb.add_ellipsoid((side * 0.28, 1.80, 0.18), (0.12, 0.055, 0.058), band=0, seg_u=12, seg_v=8, rot_xyz=(0.0, 0.0, side * 0.22))
        mb.add_ellipsoid((side * 0.165, 1.80, 0.44), (0.044, 0.040, 0.040), band=2, seg_u=12, seg_v=10, eye_front_uv=True)

        # Hulking muscular arms & iron bracers
        mb.add_ellipsoid((side * 0.52, 1.60, 0.02), (0.21, 0.21, 0.21), band=0, seg_u=16, seg_v=12)
        hand_pt = (-0.54, 1.02, 0.48) if side < 0 else (0.56, 0.92, 0.40)
        mb.add_tube([(side * 0.52, 1.54, 0.02), (side * 0.64, 1.22, 0.16), hand_pt], [0.165, 0.145, 0.125], band=0, radial_seg=12)
        mb.add_ellipsoid((hand_pt[0], hand_pt[1], hand_pt[2] + 0.04), (0.12, 0.12, 0.13), band=1, seg_u=12, seg_v=10)

        # Digitigrade muscular bull legs & cloven hooves planted solidly at Y = 0
        mb.add_tube(
            [(side * 0.24, 0.90, 0.0), (side * 0.28, 0.54, 0.12), (side * 0.26, 0.24, -0.06), (side * 0.26, 0.06, 0.04)],
            [0.19, 0.15, 0.105, 0.11], band=0, radial_seg=12,
        )
        mb.add_ellipsoid((side * 0.26, 0.05, 0.08), (0.12, 0.065, 0.14), band=1, seg_u=12, seg_v=8)

    # Colossal Double-Bladed Labrys Greataxe gripped in right hand (-X)!
    mb.add_tube([(-0.56, 0.12, 0.40), (-0.52, 2.28, 0.58)], [0.048, 0.054], band=1, radial_seg=10)
    mb.add_ellipsoid((-0.52, 2.02, 0.56), (0.11, 0.18, 0.11), band=3, seg_u=12, seg_v=8)  # Brass socket collar
    for bside in (-1.0, 1.0):
        # Sweeping crescent double-axe cheek blades in YZ/XZ plane
        blade_rows = []
        for ir in range(4):
            fr = ir / 3.0
            row = []
            for ic in range(4):
                fc = ic / 3.0
                bz = 0.56 + bside * (0.10 + fc * 0.44)
                by = 2.02 + (fr - 0.5) * (0.28 + fc * 0.42)
                bx = -0.52 + math.sin(fr * math.pi) * 0.02
                row.append((bx, by, bz))
            blade_rows.append(row if bside > 0 else list(reversed(row)))
        mb.add_wing_panel(blade_rows, thickness=0.048, band=4)
    mb.add_tube([(-0.52, 2.18, 0.57), (-0.52, 2.52, 0.60)], [0.055, 0.010], band=4, radial_seg=7)  # Top finial spike

    mb.export_glb(out_path, tex, normal_scale=1.18)


def gen_ent(out_path: Path):
    """Sculpted Ancient Tolkien Oak-Ent / Huorn / Old Man Willow: wide splayed knotted roots,
    deeply fissured twisting oak trunk with bark face hollows, mossy beard, blazing deep-set
    woodland eyes, gnarled crooked branch-arms, and multi-forked leafy oak crown."""
    tex = make_pbr_atlas_pngs([
        ((0.34, 0.23, 0.13), (0.15, 0.10, 0.06), "bark",   0.88, 0.0, 4.0),  # 0: Deep fissured ancient oak bark (tintable)
        ((0.18, 0.44, 0.13), (0.38, 0.62, 0.18), "spots",  0.76, 0.0, 3.2),  # 1: Layered forest foliage & draping moss
        ((0.98, 0.80, 0.18), (0.48, 0.94, 0.22), "eye",    0.06, 0.0, 1.8),  # 2: Deep-set ancient woodland amber eyes
        ((0.14, 0.10, 0.06), (0.22, 0.16, 0.10), "bark",   0.92, 0.0, 3.4),  # 3: Dark gnarled bark hollows & heartwood
    ])
    mb = MeshBuilder(4)

    # Fluted twisted gnarled trunk (thick main bole + twisting bark ribs)
    trunk_pts = [
        ( 0.00, 0.24,  0.00),
        ( 0.06, 0.72, -0.04),
        (-0.04, 1.24,  0.03),
        ( 0.03, 1.74,  0.05),
        (-0.02, 2.18, -0.03),
    ]
    trunk_rads = [(0.48, 0.44), (0.36, 0.34), (0.42, 0.36), (0.46, 0.38), (0.32, 0.28)]
    mb.add_tube(trunk_pts, trunk_rads, band=0, radial_seg=18)
    # 5 spiraling vertical bark buttresses wrapping the trunk for craggy silhouette
    for k in range(5):
        a0 = (k / 5.0) * 2.0 * math.pi + 0.2
        rib_pts = []
        for si in range(5):
            ft = si / 4.0
            ang = a0 + ft * 0.65
            rad = 0.38 - ft * 0.06 + (0.08 if si == 0 else 0.0)
            rib_pts.append((math.cos(ang) * rad, 0.22 + ft * 1.82, math.sin(ang) * rad))
        mb.add_tube(rib_pts, [0.16, 0.12, 0.11, 0.10, 0.05], band=0, radial_seg=7)

    # 7 heavy gnarled splayed root-legs clutching the floor at Y = 0
    for k in range(7):
        ang = (k / 7.0) * 2.0 * math.pi + 0.18
        ca, sa = math.cos(ang), math.sin(ang)
        mb.add_tube(
            [(ca * 0.24, 0.56, sa * 0.24), (ca * 0.58, 0.28, sa * 0.58), (ca * 0.92, 0.03, sa * 0.92)],
            [0.20, 0.14, 0.055], band=0, radial_seg=9,
        )

    # Craggy bark face: heavy overhanging gnarled brows, dark hollow sockets, long tangled moss beard (+Z)
    mb.add_ellipsoid((0.0, 1.72, 0.38), (0.34, 0.095, 0.16), band=0, seg_u=16, seg_v=10)
    mb.add_ellipsoid((0.0, 1.56, 0.34), (0.26, 0.11, 0.12), band=3, seg_u=14, seg_v=8)   # Dark eye hollow
    mb.add_ellipsoid((0.0, 1.36, 0.37), (0.16, 0.065, 0.10), band=3, seg_u=12, seg_v=8)  # Bark mouth hollow
    for bi in (-2, -1, 0, 1, 2):
        bx = bi * 0.085
        mb.add_tube([(bx, 1.32, 0.36), (bx * 1.15, 1.06, 0.42), (bx * 1.05, 0.80 - (2 - abs(bi)) * 0.08, 0.38)], [0.065, 0.048, 0.016], band=1, radial_seg=7)

    for side in (-1.0, 1.0):
        mb.add_ellipsoid((side * 0.14, 1.58, 0.42), (0.056, 0.046, 0.044), band=2, seg_u=14, seg_v=10, eye_front_uv=True)

        # Asymmetric gnarled crooked oak-bough arms reaching powerfully forward + forked twig fingers
        arm_pts = [
            (side * 0.38, 1.76, 0.02),
            (side * 0.80, 1.92 if side > 0 else 1.74, 0.16),
            (side * 1.08, 1.62 if side > 0 else 1.44, 0.48),
            (side * 0.94, 1.44 if side > 0 else 1.24, 0.82),
        ]
        mb.add_tube(arm_pts, [0.18, 0.135, 0.105, 0.070], band=0, radial_seg=10)
        tip = arm_pts[-1]
        for dx, dy, dz in ((0.18, 0.22, 0.28), (0.04, 0.04, 0.34), (-0.12, -0.14, 0.26), (-0.16, 0.16, 0.22)):
            mb.add_tube([tip, (tip[0] + side * dx, tip[1] + dy, tip[2] + dz)], [0.045, 0.010], band=0, radial_seg=6)

        # Exposed twisted bough antlers shooting high out of crown & shoulders
        for ba, bh, bz in ((0.62, 2.78, 0.10), (0.94, 2.54, -0.14), (0.42, 2.94, -0.22)):
            mb.add_tube(
                [(side * 0.18, 2.02, -0.02), (side * (ba * 0.65), 2.38, bz * 0.5), (side * ba, bh, bz)],
                [0.12, 0.075, 0.024], band=0, radial_seg=8,
            )

    # Organic uneven wind-sculpted oak foliage boughs (flattened layered leaf clouds, NOT round lollipop balls!)
    foliage_clusters = [
        ( 0.00, 2.52,  0.04, 0.58, 0.24, 0.48),
        (-0.62, 2.44,  0.14, 0.46, 0.22, 0.38),
        ( 0.68, 2.40, -0.08, 0.48, 0.22, 0.40),
        ( 0.14, 2.78, -0.16, 0.42, 0.20, 0.38),
        (-0.34, 2.72,  0.18, 0.36, 0.18, 0.34),
        (-0.76, 1.98,  0.04, 0.34, 0.16, 0.28),
        ( 0.78, 2.02,  0.12, 0.32, 0.16, 0.28),
    ]
    def leaf_deform(x, y, z, fu, fv):
        n = 1.0 + 0.16 * math.sin(fu * math.pi * 10.0) * math.cos(fv * math.pi * 6.0)
        return (x * n, y * (0.9 + 0.15 * math.sin(fu * math.pi * 6.0)), z * n)
    for fx, fy, fz, rx, ry, rz in foliage_clusters:
        mb.add_ellipsoid((fx, fy, fz), (rx, ry, rz), band=1, seg_u=18, seg_v=12, deform_fn=leaf_deform)

    mb.export_glb(out_path, tex, normal_scale=1.25)


def gen_naga(out_path: Path):
    """Sculpted Serpentine Naga Warrior: thick coiled scaly serpent lower body rising
    into an upright humanoid torso with bronze shoulder armor, crested cobra hood,
    glowing slit eyes, outstretched clawed arm, and raised curved ritual blade."""
    tex = make_pbr_atlas_pngs([
        ((0.20, 0.44, 0.24), (0.46, 0.68, 0.30), "scales", 0.30, 0.06, 3.6),  # 0: Scaled serpent tail & skin (tintable)
        ((0.78, 0.70, 0.48), (0.50, 0.42, 0.26), "rings",  0.38, 0.0,  2.6),  # 1: Ribbed ventral belly plates
        ((0.98, 0.74, 0.08), (0.14, 0.05, 0.02), "eye",    0.05, 0.0,  1.8),  # 2: Fierce golden slit eyes
        ((0.78, 0.62, 0.26), (0.42, 0.46, 0.54), "chitin", 0.22, 0.82, 2.2),  # 3: Forged bronze bracers & steel blade
    ])
    mb = MeshBuilder(4)

    # Thick muscular coiled serpent tail base resting on Y = 0
    tail_pts, tail_rads = [], []
    for i in range(24):
        t = i / 23.0
        ang = t * math.pi * 2.35 - 0.5
        rad = 0.66 - t * 0.40
        px = math.cos(ang) * rad
        pz = math.sin(ang) * rad - 0.08
        py = 0.11 + t * 0.22
        tail_pts.append((px, py, pz))
        tail_rads.append(0.055 + t * 0.145)
    # Rise cleanly into upright lower waist & torso
    tail_pts.extend([
        (0.08, 0.46, -0.06),
        (0.02, 0.78,  0.00),
        (0.00, 1.12,  0.04),
    ])
    tail_rads.extend([(0.22, 0.19), (0.20, 0.17), (0.26, 0.20)])
    mb.add_tube(tail_pts, tail_rads, band=0, radial_seg=16)

    # Muscular upper chest, ribbed ventral chest plates & armored shoulder pauldrons
    mb.add_ellipsoid((0.0, 1.24, 0.06), (0.31, 0.27, 0.22), band=0, seg_u=24, seg_v=18)
    mb.add_ellipsoid((0.0, 1.16, 0.18), (0.21, 0.28, 0.12), band=1, seg_u=18, seg_v=14)
    # Armored belt & bronze gorget
    mb.add_ellipsoid((0.0, 0.88, 0.02), (0.24, 0.09, 0.22), band=3, seg_u=18, seg_v=10)
    mb.add_ellipsoid((0.0, 1.48, 0.08), (0.22, 0.07, 0.18), band=3, seg_u=16, seg_v=10)

    # Reptilian naga neck, flared cobra crest hood & head facing +Z
    mb.add_tube([(0.0, 1.44, 0.06), (0.0, 1.66, 0.12)], [(0.13, 0.12), (0.12, 0.11)], band=0, radial_seg=12)
    mb.add_ellipsoid((0.0, 1.72, 0.04), (0.32, 0.26, 0.075), band=0, seg_u=22, seg_v=14, rot_xyz=(-0.18, 0.0, 0.0))  # Hood
    mb.add_ellipsoid((0.0, 1.76, 0.20), (0.16, 0.15, 0.21), band=0, seg_u=20, seg_v=14, rot_xyz=(0.12, 0.0, 0.0))   # Skull
    mb.add_ellipsoid((0.0, 1.72, 0.36), (0.11, 0.09, 0.13), band=0, seg_u=16, seg_v=12)                             # Snout

    for side in (-1.0, 1.0):
        mb.add_ellipsoid((side * 0.10, 1.81, 0.32), (0.040, 0.038, 0.038), band=2, seg_u=12, seg_v=10, eye_front_uv=True)
        # Bronze shoulder pauldron
        mb.add_ellipsoid((side * 0.34, 1.40, 0.06), (0.15, 0.13, 0.15), band=3, seg_u=14, seg_v=10)

    # Left arm reaching menacingly forward (+Z) with clawed hand
    mb.add_tube([(0.34, 1.36, 0.06), (0.50, 1.14, 0.26), (0.38, 1.16, 0.56)], [0.095, 0.080, 0.062], band=0, radial_seg=10)
    mb.add_ellipsoid((0.37, 1.16, 0.60), (0.070, 0.062, 0.078), band=3, seg_u=10, seg_v=8)  # Bracer/hand

    # Right arm raised wielding a curved ritual scimitar blade!
    mb.add_tube([(-0.34, 1.36, 0.06), (-0.54, 1.24, 0.22), (-0.46, 1.48, 0.48)], [0.095, 0.080, 0.064], band=0, radial_seg=10)
    mb.add_ellipsoid((-0.46, 1.48, 0.50), (0.068, 0.068, 0.072), band=3, seg_u=10, seg_v=8)
    # Hilt + curved gleaming scimitar blade sweeping upward & forward
    mb.add_tube([(-0.46, 1.36, 0.48), (-0.46, 1.56, 0.52)], [0.028, 0.030], band=3, radial_seg=8)
    mb.add_tube(
        [(-0.46, 1.56, 0.52), (-0.44, 1.82, 0.64), (-0.38, 2.08, 0.78), (-0.32, 2.26, 0.72)],
        [(0.020, 0.070), (0.018, 0.082), (0.014, 0.064), (0.005, 0.016)],
        band=3, radial_seg=8,
    )

    mb.export_glb(out_path, tex, normal_scale=1.15)


def gen_spirit(out_path: Path):
    """Sculpted Haunting Spectral Wraith / Banshee / Ghost / Dread: gaunt flowing tattered burial
    shroud trailing into wind-whipped ectoplasmic ribbons, deep dark pointed hood over a wailing
    gaunt spectral visage with burning pale eye-pinpricks, and outstretched skeletal spectral claws."""
    tex = make_pbr_atlas_pngs([
        ((0.62, 0.84, 0.98), (0.24, 0.44, 0.68), "mottle", 0.30, 0.06, 2.8),  # 0: Tattered spectral shroud (tintable)
        ((0.04, 0.05, 0.09), (0.12, 0.16, 0.26), "mottle", 0.72, 0.0,  2.0),  # 1: Abyssal hood void & wailing mouth
        ((0.90, 0.98, 1.00), (0.36, 0.92, 1.00), "bubbles", 0.04, 0.08, 1.2), # 2: Piercing icy spectral eyes & pale visage
        ((0.76, 0.86, 0.94), (0.42, 0.56, 0.70), "rings",  0.42, 0.0,  2.4),  # 3: Gaunt skeletal hands & ribcage wisps
    ])
    mb = MeshBuilder(4)

    # Tall gaunt S-curved spectral torso tapering gracefully into a curling wispy tail (no stubby blob!)
    body_pts = [
        ( 0.10, 0.08, -0.58),
        (-0.08, 0.32, -0.34),
        ( 0.04, 0.72, -0.14),
        ( 0.00, 1.18, -0.02),
        ( 0.00, 1.56,  0.06),
        ( 0.00, 1.82,  0.10),
    ]
    body_rads = [
        (0.025, 0.025),
        (0.11, 0.10),
        (0.24, 0.20),
        (0.26, 0.20),
        (0.32, 0.22),
        (0.18, 0.16),
    ]
    mb.add_tube(body_pts, body_rads, band=0, radial_seg=20)

    # Sweeping double-sided wind-whipped tattered burial shroud billowing backward
    shroud_rows = []
    for ir in range(5):
        fr = ir / 4.0
        row = []
        for ic in range(7):
            fc = (ic / 6.0) * 2.0 - 1.0
            sx = fc * (0.34 + fr * 0.42)
            tatter = math.sin(ic * 2.4) * 0.14 * fr
            sy = 1.66 - fr * 1.48 + tatter
            sz = -0.10 - fr * 0.56 - (1.0 - fc * fc) * 0.12 * fr
            row.append((sx, sy, sz))
        shroud_rows.append(row)
    mb.add_wing_panel(shroud_rows, thickness=0.032, band=0)

    # Additional flowing tattered veil ribbons & wispy hair trails
    for ox, oy, oz, dx, dy, dz in (
        (-0.28, 1.24, -0.10, -0.16, -0.82, -0.44),
        ( 0.28, 1.26, -0.10,  0.18, -0.86, -0.42),
        (-0.16, 1.68, -0.12, -0.22, -0.44, -0.48),
        ( 0.16, 1.68, -0.12,  0.22, -0.46, -0.46),
        ( 0.00, 1.72, -0.16,  0.04, -0.58, -0.52),
    ):
        mb.add_tube([(ox, oy, oz), (ox + dx * 0.5, oy + dy * 0.5, oz + dz * 0.5), (ox + dx, oy + dy, oz + dz)], [0.068, 0.042, 0.008], band=0, radial_seg=7)

    # Deep pointed hooded cowl framing a shadowy hollow face with gaunt spectral brow & wailing mouth (+Z)
    mb.add_ellipsoid((0.0, 1.94, 0.06), (0.24, 0.28, 0.28), band=0, seg_u=22, seg_v=16)
    mb.add_tube([(0.0, 2.08, -0.06), (0.0, 2.22, -0.28), (0.0, 2.06, -0.52)], [0.15, 0.09, 0.016], band=0, radial_seg=10)
    mb.add_ellipsoid((0.0, 1.91, 0.20), (0.18, 0.22, 0.14), band=1, seg_u=18, seg_v=12)  # Deep shadow cowl interior
    # Gaunt shadowed narrow spectral cheekbones & haunting hollow wail
    mb.add_ellipsoid((0.0, 1.94, 0.27), (0.095, 0.145, 0.075), band=3, seg_u=16, seg_v=12)
    mb.add_ellipsoid((0.0, 1.83, 0.33), (0.034, 0.058, 0.028), band=1, seg_u=12, seg_v=8)  # Narrow wailing mouth

    # Subtle skeletal spectral ribs visible on gaunt chest
    for ri in (-1, 0, 1):
        ry = 1.38 + ri * 0.10
        mb.add_tube([(-0.18, ry, 0.14), (0.0, ry - 0.02, 0.23), (0.18, ry, 0.14)], [0.020, 0.022, 0.020], band=3, radial_seg=6)

    for side in (-1.0, 1.0):
        # Recessed dark hollows with piercing icy-cyan glowing slit eyes
        mb.add_ellipsoid((side * 0.048, 1.97, 0.325), (0.032, 0.024, 0.018), band=1, seg_u=10, seg_v=8)
        mb.add_ellipsoid((side * 0.048, 1.97, 0.342), (0.022, 0.011, 0.012), band=2, seg_u=10, seg_v=8)

        # Long draped tattered sleeves reaching hauntingly forward with skeletal outstretched claws
        mb.add_tube(
            [(side * 0.28, 1.58, 0.04), (side * 0.44, 1.40, 0.30), (side * 0.30, 1.44, 0.68)],
            [(0.10, 0.16), (0.09, 0.20), (0.045, 0.055)], band=0, radial_seg=10,
        )
        # Hanging torn sleeve drapes
        mb.add_tube([(side * 0.42, 1.34, 0.32), (side * 0.46, 0.96, 0.24)], [0.065, 0.012], band=0, radial_seg=6)
        mb.add_ellipsoid((side * 0.30, 1.44, 0.70), (0.048, 0.042, 0.060), band=3, seg_u=10, seg_v=8)
        for fi in (-1, 0, 1):
            mb.add_tube(
                [(side * 0.30 + fi * 0.026, 1.44, 0.74), (side * 0.30 + fi * 0.048, 1.42 - abs(fi) * 0.03, 0.94)],
                [0.016, 0.004], band=3, radial_seg=5,
            )

    mb.export_glb(out_path, tex, normal_scale=1.12)


def gen_beholder(out_path: Path):
    """Sculpted Iconic Beholder / Eye Tyrant (DL 25-80): gnarled pebbled floating sphere,
    giant glossy sapphire central eye beneath a heavy brow ridge, cavernous fanged maw,
    and 10 sinuous arching eyestalks crowned with gleaming stalk-eyes."""
    tex = make_pbr_atlas_pngs([
        ((0.36, 0.20, 0.44), (0.58, 0.34, 0.62), "spots",  0.50, 0.04, 3.6),  # 0: Gnarled pebbled hide (tintable)
        ((0.18, 0.72, 0.96), (0.04, 0.14, 0.28), "eye",    0.05, 0.0,  2.2),  # 1: Giant glossy central & stalk eyes
        ((0.46, 0.10, 0.14), (0.20, 0.04, 0.06), "mottle", 0.28, 0.0,  2.4),  # 2: Wet crimson maw & tongue
        ((0.92, 0.88, 0.76), (0.64, 0.56, 0.44), "rings",  0.22, 0.05, 2.2),  # 3: Curved ivory fangs & chin spines
    ])
    mb = MeshBuilder(4)

    def tyrant_deform(x, y, z, fu, fv):
        bump = 1.0 + 0.055 * math.sin(fu * math.pi * 12.0) * math.sin(fv * math.pi * 8.0)
        # Flatten lower jaw slightly so fanged mouth reads boldly
        if y < -0.22 and z > 0.12:
            z *= 0.92
        return (x * bump, y * bump, z * bump)

    # Hovering bulbous armored body
    mb.add_ellipsoid((0.0, 1.18, 0.0), (0.60, 0.58, 0.60), band=0, seg_u=30, seg_v=22, deform_fn=tyrant_deform)
    # Heavy overhanging brow ridge & cheek plates framing the central eye
    mb.add_ellipsoid((0.0, 1.50, 0.42), (0.40, 0.13, 0.24), band=0, seg_u=20, seg_v=12, rot_xyz=(0.24, 0.0, 0.0))
    mb.add_ellipsoid((0.0, 1.06, 0.44), (0.34, 0.08, 0.20), band=0, seg_u=18, seg_v=10)
    # Giant forward-staring glossy central eye (+Z)
    mb.add_ellipsoid((0.0, 1.28, 0.48), (0.26, 0.25, 0.22), band=1, seg_u=26, seg_v=20, eye_front_uv=True)

    # Cavernous grinning maw & coiled tongue beneath central eye
    mb.add_ellipsoid((0.0, 0.88, 0.42), (0.35, 0.15, 0.22), band=2, seg_u=20, seg_v=12)
    mb.add_tube([(0.0, 0.83, 0.44), (0.04, 0.81, 0.62), (-0.02, 0.78, 0.72)], [0.095, 0.070, 0.028], band=2, radial_seg=8)
    # Upper & lower arcs of razor ivory fangs
    for i in range(9):
        t = (i / 8.0) * 2.0 - 1.0
        ang = t * 0.95
        fx = math.sin(ang) * 0.31
        fz = 0.44 + math.cos(ang) * 0.16
        f_len = 0.14 - abs(t) * 0.04
        mb.add_tube([(fx, 0.99, fz), (fx * 1.03, 0.99 - f_len, fz + 0.03)], [0.028, 0.005], band=3, radial_seg=6)
        if i % 2 == 0:
            mb.add_tube([(fx * 0.94, 0.75, fz - 0.01), (fx * 0.96, 0.75 + f_len * 0.78, fz + 0.02)], [0.024, 0.005], band=3, radial_seg=6)

    # 10 sinuous arching eyestalks radiating from upper crown with gleaming stalk-eyes
    stalk_specs = [
        (-0.82, 0.38, 0.86, 0.30), (-0.54, 0.56, 1.06, 0.26), (-0.22, 0.64, 1.18, 0.22),
        ( 0.22, 0.64, 1.18, 0.22), ( 0.54, 0.56, 1.06, 0.26), ( 0.82, 0.38, 0.86, 0.30),
        (-0.76, -0.22, 0.92, -0.24), (-0.32, -0.44, 1.14, -0.34),
        ( 0.32, -0.44, 1.14, -0.34), ( 0.76, -0.22, 0.92, -0.24),
    ]
    for si, (sx, sz_b, top_dy, fwd_z) in enumerate(stalk_specs):
        base_x = sx * 0.48
        base_y = 1.56 + (0.08 if abs(sx) < 0.4 else -0.04)
        base_z = sz_b * 0.42
        mid_x = sx * 0.88
        mid_y = 1.66 + top_dy * 0.45
        mid_z = base_z + fwd_z * 0.45
        tip_x = sx * 1.02
        tip_y = 1.38 + top_dy * 0.78
        tip_z = base_z + fwd_z * 1.15 + 0.22
        mb.add_tube(
            [(base_x, base_y, base_z), (mid_x, mid_y, mid_z), (tip_x, tip_y, tip_z)],
            [0.075, 0.052, 0.044], band=0, radial_seg=9,
        )
        # Eyelid cuff & gleaming stalk-eye facing forward (+Z)
        mb.add_ellipsoid((tip_x, tip_y, tip_z), (0.095, 0.092, 0.088), band=0, seg_u=14, seg_v=10)
        mb.add_ellipsoid((tip_x, tip_y, tip_z + 0.055), (0.072, 0.072, 0.064), band=1, seg_u=14, seg_v=10, eye_front_uv=True)

    # Armored organic chin carapace nodules instead of thin dangling pins
    for side in (-1.0, 1.0):
        for k in range(2):
            cx = side * (0.16 + k * 0.16)
            mb.add_tube([(cx, 0.72, 0.16 - k * 0.10), (cx * 1.15, 0.56, 0.24 - k * 0.10)], [0.070, 0.016], band=0, radial_seg=7)

    mb.export_glb(out_path, tex, normal_scale=1.18)


def gen_balrog(out_path: Path):
    """Sculpted Balrog / Flame Demon Lord (DL 45-95): towering horned shadow-and-flame fiend
    with glowing magma chest core, huge ribbed bat-wings, blazing jagged greatsword, and
    curling flame-lash whip."""
    tex = make_pbr_atlas_pngs([
        ((0.12, 0.09, 0.10), (0.28, 0.12, 0.08), "scales", 0.52, 0.14, 3.6),  # 0: Charred obsidian demon hide (tintable)
        ((1.00, 0.40, 0.04), (1.00, 0.88, 0.24), "mottle", 0.14, 0.0,  2.4),  # 1: Molten magma core, eyes & fire weapons
        ((0.16, 0.06, 0.05), (0.58, 0.16, 0.05), "wing",   0.46, 0.0,  2.8),  # 2: Shadow-flame tattered bat wings
        ((0.26, 0.22, 0.19), (0.54, 0.44, 0.34), "rings",  0.34, 0.26, 3.0),  # 3: Swept demon horns, hooves & iron hilt
    ])
    mb = MeshBuilder(4)

    # Heavy digitigrade demonic legs & cloven hooves planted on Y=0
    for side in (-1.0, 1.0):
        mb.add_tube(
            [
                (side * 0.30, 1.02, -0.02),
                (side * 0.38, 0.66,  0.14),
                (side * 0.36, 0.34, -0.10),
                (side * 0.34, 0.06,  0.04),
            ],
            [0.20, 0.16, 0.115, 0.12], band=0, radial_seg=12,
        )
        mb.add_ellipsoid((side * 0.34, 0.05, 0.10), (0.14, 0.07, 0.17), band=3, seg_u=14, seg_v=10)

    # Towering muscular torso with glowing molten chest core & shoulder mane of flames
    mb.add_ellipsoid((0.0, 1.12, 0.00), (0.42, 0.28, 0.32), band=0, seg_u=22, seg_v=16)  # Pelvis
    mb.add_ellipsoid((0.0, 1.62, 0.04), (0.56, 0.46, 0.38), band=0, seg_u=26, seg_v=18)  # Broad chest
    mb.add_ellipsoid((0.0, 1.64, 0.28), (0.34, 0.28, 0.18), band=1, seg_u=20, seg_v=14)  # Molten chest core
    # Fire-rib armor plates framing the molten chest fissures
    mb.add_tube([(0.0, 1.38, 0.42), (0.0, 1.92, 0.40)], [0.068, 0.082], band=0, radial_seg=8)
    for ri in (-1, 0, 1):
        ry = 1.48 + ri * 0.15
        mb.add_tube([(-0.38, ry + 0.05, 0.28), (0.0, ry - 0.05, 0.46), (0.38, ry + 0.05, 0.28)], [0.058, 0.068, 0.058], band=0, radial_seg=8)
    # Sweeping barbed demon tail
    mb.add_tube(
        [(0.0, 1.04, -0.26), (0.14, 0.72, -0.66), (-0.10, 0.44, -1.04), (0.12, 0.56, -1.36)],
        [0.13, 0.095, 0.065, 0.020], band=0, radial_seg=10,
    )

    # Horned demonic head facing +Z with fiery eyes & sweeping curved ram-bull horns
    mb.add_tube([(0.0, 1.98, 0.04), (0.0, 2.22, 0.14)], [0.22, 0.18], band=0, radial_seg=12)
    mb.add_ellipsoid((0.0, 2.34, 0.22), (0.24, 0.25, 0.27), band=0, seg_u=22, seg_v=16)
    mb.add_ellipsoid((0.0, 2.22, 0.40), (0.17, 0.12, 0.18), band=0, seg_u=16, seg_v=12)  # Jaw
    for side in (-1.0, 1.0):
        mb.add_ellipsoid((side * 0.11, 2.38, 0.43), (0.048, 0.036, 0.036), band=1, seg_u=12, seg_v=8)
        # Sweeping corrugated great horns curling out, back, and upward
        mb.add_tube(
            [
                (side * 0.18, 2.48, 0.20),
                (side * 0.46, 2.68, 0.06),
                (side * 0.66, 2.66, -0.18),
                (side * 0.56, 2.94, -0.02),
            ],
            [0.095, 0.076, 0.048, 0.012], band=3, radial_seg=10,
        )
        # Blazing flame mane crests along shoulders & nape
        mb.add_tube(
            [(side * 0.34, 2.04, -0.06), (side * 0.46, 2.26, -0.18), (side * 0.54, 2.48, -0.26)],
            [0.085, 0.052, 0.014], band=1, radial_seg=7,
        )

    # Huge double-sided sculpted shadow-fire bat wings spanning wide behind shoulders
    for side in (-1.0, 1.0):
        root = (side * 0.28, 1.88, -0.20)
        elbow = (side * 0.86, 2.48, -0.44)
        tip = (side * 1.68, 2.34, -0.58)
        # Wing bone arm + 3 membrane finger ribs
        mb.add_tube([root, elbow, tip], [0.080, 0.062, 0.022], band=0, radial_seg=8)
        ribs = [
            [elbow, (side * 1.54, 1.72, -0.48)],
            [elbow, (side * 1.24, 1.22, -0.36)],
            [elbow, (side * 0.82, 0.96, -0.28)],
        ]
        for r_pts in ribs:
            mb.add_tube(r_pts, [0.040, 0.014], band=0, radial_seg=6)

        # Build smooth 4x5 curved wing membrane grid
        grid_rows = []
        for ir in range(4):
            fr = ir / 3.0  # 0=leading edge, 1=scalloped trailing edge
            row = []
            for ic in range(5):
                fc = ic / 4.0  # 0=spine, 1=outer wingtip
                lx = side * (0.28 + fc * 1.38)
                ly_top = 1.88 + math.sin(fc * math.pi * 0.82) * 0.64 + fc * 0.42
                scallop = math.sin(fc * math.pi * 3.0) * 0.14 * fr
                ly = ly_top - fr * (0.85 + 0.38 * fc) + scallop
                lz = -0.20 - fc * 0.38 + fr * 0.10
                row.append((lx, ly, lz))
            grid_rows.append(row)
        mb.add_wing_panel(grid_rows, thickness=0.045, band=2)

    # Right arm (-X) wielding a towering blazing jagged flame greatsword!
    mb.add_tube([(-0.54, 1.82, 0.04), (-0.82, 1.48, 0.24), (-0.70, 1.46, 0.60)], [0.16, 0.13, 0.105], band=0, radial_seg=10)
    mb.add_tube([(-0.70, 1.28, 0.56), (-0.70, 1.62, 0.64)], [0.040, 0.042], band=3, radial_seg=8)  # Hilt
    mb.add_ellipsoid((-0.70, 1.62, 0.64), (0.16, 0.045, 0.065), band=3, seg_u=12, seg_v=8)        # Crossguard
    mb.add_tube(
        [(-0.70, 1.64, 0.65), (-0.66, 2.02, 0.78), (-0.74, 2.40, 0.90), (-0.64, 2.74, 1.00), (-0.68, 2.98, 1.06)],
        [(0.028, 0.105), (0.026, 0.095), (0.024, 0.088), (0.018, 0.064), (0.006, 0.012)],
        band=1, radial_seg=8,
    )

    # Left arm (+X) cracking a curling fiery many-thonged flame whip forward!
    mb.add_tube([(0.54, 1.82, 0.04), (0.84, 1.56, 0.22), (0.76, 1.38, 0.58)], [0.16, 0.13, 0.105], band=0, radial_seg=10)
    mb.add_tube([(0.76, 1.32, 0.54), (0.78, 1.44, 0.68)], [0.038, 0.034], band=3, radial_seg=8)
    whip_pts = [
        (0.78, 1.44, 0.68), (0.94, 1.18, 0.96), (0.64, 0.86, 1.22),
        (0.96, 0.58, 1.38), (1.16, 0.82, 1.14), (0.92, 1.04, 1.46),
    ]
    mb.add_tube(whip_pts, [0.036, 0.032, 0.026, 0.022, 0.016, 0.008], band=1, radial_seg=7)

    mb.export_glb(out_path, tex, normal_scale=1.22)


def gen_hydra(out_path: Path):
    """Sculpted 5-Headed Multi-Headed Hydra / Kavlax (DL 25-70): heavy four-legged scaled
    reptilian body, armored belly plates, barbed tail, and 5 arching sinuous serpentine necks
    fanning radially forward with horned draconic heads, open jaws, and ivory fangs."""
    tex = make_pbr_atlas_pngs([
        ((0.15, 0.38, 0.16), (0.40, 0.62, 0.22), "scales", 0.30, 0.08, 3.8),  # 0: Emerald diamond scales (tintable)
        ((0.64, 0.54, 0.30), (0.38, 0.32, 0.16), "rings",  0.40, 0.0,  2.8),  # 1: Ribbed armored belly plates
        ((0.98, 0.74, 0.08), (0.12, 0.04, 0.02), "eye",    0.05, 0.0,  2.0),  # 2: Slit amber-gold dragon eyes
        ((0.92, 0.88, 0.78), (0.52, 0.44, 0.34), "rings",  0.24, 0.04, 2.2),  # 3: Ivory fangs, claws & crest horns
    ])
    mb = MeshBuilder(4)

    # Massive four-legged reptilian barrel torso + ventral armored belly
    mb.add_ellipsoid((0.0, 0.74, -0.18), (0.56, 0.44, 0.76), band=0, seg_u=26, seg_v=18)
    mb.add_ellipsoid((0.0, 0.52, -0.14), (0.44, 0.24, 0.66), band=1, seg_u=20, seg_v=12)
    # 4 splayed muscular dragon legs planted firmly on Y=0 with ivory talons
    for side in (-1.0, 1.0):
        for (rz, mz, fz, rad) in ((0.30, 0.40, 0.52, 0.155), (-0.56, -0.68, -0.74, 0.165)):
            mb.add_jointed_leg(
                (side * 0.44, 0.66, rz),
                (side * 0.70, 0.40, mz),
                (side * 0.68, 0.04, fz),
                rad, band=0, radial_seg=10,
            )
            for ci in (-1, 0, 1):
                mb.add_tube(
                    [(side * 0.68 + ci * 0.055, 0.06, fz + 0.05), (side * 0.70 + ci * 0.08, 0.02, fz + 0.20)],
                    [0.032, 0.008], band=3, radial_seg=6,
                )

    # Heavy sinuous spiked tail sweeping behind (-Z)
    mb.add_tube(
        [(0.0, 0.68, -0.82), (0.18, 0.44, -1.24), (-0.16, 0.24, -1.66), (0.06, 0.18, -2.02)],
        [0.24, 0.16, 0.10, 0.030], band=0, radial_seg=12,
    )
    # Dorsal ridge spines along back
    for k in range(5):
        sz = 0.24 - k * 0.26
        mb.add_tube([(0.0, 1.12 - k * 0.04, sz), (0.0, 1.32 - k * 0.04, sz - 0.10)], [0.052, 0.010], band=3, radial_seg=6)

    # 5 distinct arching serpentine necks fanning radially forward (+Z)
    neck_configs = [
        # (yaw_deg, top_y, reach_z, sway_x, head_scale)
        (-48.0, 1.44, 0.86, -0.74, 0.88),
        (-24.0, 1.84, 0.94, -0.40, 0.96),
        (  0.0, 2.08, 1.04,  0.00, 1.08),
        ( 24.0, 1.84, 0.94,  0.40, 0.96),
        ( 48.0, 1.44, 0.86,  0.74, 0.88),
    ]
    for yaw_deg, top_y, reach_z, sway_x, hs in neck_configs:
        yr = math.radians(yaw_deg)
        s_y, c_y = math.sin(yr), math.cos(yr)
        bx = s_y * 0.26
        bz = 0.38 + c_y * 0.14
        p1 = (bx + sway_x * 0.42, 1.04 + (top_y - 1.44) * 0.30, bz + 0.18)
        p2 = (sway_x * 0.92, top_y * 0.88, bz + reach_z * 0.42)
        p3 = (sway_x, top_y, bz + reach_z * 0.72)
        mb.add_tube(
            [(bx, 0.88, bz), p1, p2, p3],
            [0.145 * hs, 0.125 * hs, 0.110 * hs, 0.105 * hs],
            band=0, radial_seg=12,
        )
        # Horned draconic head, upper snout, hinged open lower jaw, golden eyes & fangs
        hx, hy, hz = p3
        fwd_x, fwd_z = s_y * 0.45, c_y * 0.45
        mb.add_ellipsoid((hx, hy, hz), (0.145 * hs, 0.13 * hs, 0.19 * hs), band=0, seg_u=18, seg_v=12, rot_xyz=(0.0, yr, 0.0))
        mb.add_ellipsoid((hx + fwd_x * 0.42, hy + 0.02 * hs, hz + fwd_z * 0.42),
                         (0.105 * hs, 0.075 * hs, 0.16 * hs), band=0, seg_u=14, seg_v=10, rot_xyz=(0.0, yr, 0.0))
        mb.add_ellipsoid((hx + fwd_x * 0.36, hy - 0.10 * hs, hz + fwd_z * 0.36),
                         (0.088 * hs, 0.048 * hs, 0.14 * hs), band=1, seg_u=12, seg_v=8, rot_xyz=(0.34, yr, 0.0))
        for side in (-1.0, 1.0):
            # Side offset perpendicular to head yaw
            rx = c_y * side
            rz = -s_y * side
            # Blazing golden eyes
            mb.add_ellipsoid(
                (hx + rx * 0.105 * hs + fwd_x * 0.22, hy + 0.06 * hs, hz + rz * 0.105 * hs + fwd_z * 0.22),
                (0.036 * hs, 0.034 * hs, 0.034 * hs), band=2, seg_u=10, seg_v=8, eye_front_uv=True,
            )
            # Twin swept back-horns
            mb.add_tube(
                [
                    (hx + rx * 0.09 * hs, hy + 0.08 * hs, hz + rz * 0.09 * hs),
                    (hx + rx * 0.18 * hs - fwd_x * 0.36, hy + 0.24 * hs, hz + rz * 0.18 * hs - fwd_z * 0.36),
                ],
                [0.032 * hs, 0.008 * hs], band=3, radial_seg=6,
            )
            # Upper curved fangs
            mb.add_tube(
                [
                    (hx + rx * 0.065 * hs + fwd_x * 0.58, hy - 0.01 * hs, hz + rz * 0.065 * hs + fwd_z * 0.58),
                    (hx + rx * 0.065 * hs + fwd_x * 0.62, hy - 0.11 * hs, hz + rz * 0.065 * hs + fwd_z * 0.62),
                ],
                [0.016 * hs, 0.004 * hs], band=3, radial_seg=5,
            )

    mb.export_glb(out_path, tex, normal_scale=1.22)


def gen_archlich(out_path: Path):
    """Sculpted Tolkien Nazgul / Witch-King / Archlich Sovereign (DL 40-90): dramatic flared
    tattered sovereign war-robes, gothic spiked blackened-iron pauldrons, tall 7-spired Witch-King
    crown over deep shadowed hood & blazing spectral eye-slits, skull-topped necro-staff, and
    wicked jagged Morgul longsword."""
    tex = make_pbr_atlas_pngs([
        ((0.20, 0.12, 0.28), (0.08, 0.05, 0.12), "mottle", 0.70, 0.06, 3.2),  # 0: Flared tattered Nazgul robes (tintable)
        ((0.88, 0.84, 0.74), (0.52, 0.46, 0.38), "rings",  0.42, 0.0,  2.6),  # 1: Bleached skull jaw, ribs & skeletal claws
        ((0.36, 0.38, 0.44), (0.14, 0.15, 0.18), "chitin", 0.24, 0.86, 2.8),  # 2: Blackened gothic iron crown, armor & Morgul blade
        ((0.22, 0.98, 0.80), (0.78, 1.00, 0.95), "bubbles", 0.04, 0.08, 1.4),  # 3: Blazing necromantic soul-fire
    ])
    mb = MeshBuilder(4)

    # Flared gothic war-robe silhouette (wide sweeping hem, cinched armored waist, broad chest)
    robe_pts = [
        (0.00, 0.06, -0.06),
        (0.00, 0.56, -0.02),
        (0.00, 1.06,  0.00),
        (0.00, 1.46,  0.02),
        (0.00, 1.76,  0.02),
    ]
    robe_rads = [(0.56, 0.44), (0.44, 0.34), (0.30, 0.24), (0.44, 0.30), (0.28, 0.24)]
    mb.add_tube(robe_pts, robe_rads, band=0, radial_seg=22)

    # Sculpted vertical fabric folds & tattered strips around the flared hem
    for k in range(8):
        ang = (k / 8.0) * 2.0 * math.pi + 0.2
        ca, sa = math.cos(ang), math.sin(ang)
        mb.add_tube(
            [(ca * 0.28, 1.04, sa * 0.22), (ca * 0.46, 0.50, sa * 0.36 - 0.04), (ca * 0.58, 0.04, sa * 0.46 - 0.08)],
            [0.09, 0.095, 0.04], band=0, radial_seg=7,
        )

    # Sweeping double-sided tattered outer mantle billowing behind shoulders
    cloak_rows = []
    for ir in range(5):
        fr = ir / 4.0
        row = []
        for ic in range(7):
            fc = (ic / 6.0) * 2.0 - 1.0
            cx = fc * (0.46 + fr * 0.44)
            cy = 1.78 - fr * 1.66 + math.sin(ic * 2.2) * 0.08 * fr
            cz = -0.22 - fr * 0.34 - (1.0 - fc * fc) * 0.12 * fr
            row.append((cx, cy, cz))
        cloak_rows.append(row)
    mb.add_wing_panel(cloak_rows, thickness=0.036, band=0)

    # Armored gothic iron gorget, waist girdle & exposed bleached sternum ribs
    mb.add_ellipsoid((0.0, 1.08, 0.00), (0.33, 0.12, 0.26), band=2, seg_u=18, seg_v=10)
    mb.add_ellipsoid((0.0, 1.54, 0.16), (0.22, 0.24, 0.13), band=2, seg_u=16, seg_v=12)
    for ri in (-1, 0, 1):
        ry = 1.44 + ri * 0.10
        mb.add_tube([(-0.18, ry, 0.22), (0.0, ry - 0.02, 0.30), (0.18, ry, 0.22)], [0.022, 0.026, 0.022], band=1, radial_seg=6)

    # Sharp twin-tiered gothic spiked iron shoulder pauldrons
    for side in (-1.0, 1.0):
        mb.add_ellipsoid((side * 0.48, 1.72, 0.02), (0.24, 0.18, 0.24), band=2, seg_u=16, seg_v=12, rot_xyz=(0.0, 0.0, -side * 0.28))
        mb.add_tube([(side * 0.54, 1.82, 0.02), (side * 0.76, 2.12, -0.04)], [0.072, 0.012], band=2, radial_seg=7)

    # Deep pointed Nazgul hood, shadowed face void, skeletal jaw & blazing cyan eyes (+Z)
    mb.add_ellipsoid((0.0, 1.98, 0.00), (0.28, 0.32, 0.30), band=0, seg_u=22, seg_v=16)
    mb.add_tube([(0.0, 2.14, -0.14), (0.0, 2.26, -0.38), (0.0, 2.08, -0.58)], [0.16, 0.095, 0.018], band=0, radial_seg=10)
    mb.add_ellipsoid((0.0, 1.96, 0.15), (0.165, 0.20, 0.18), band=1, seg_u=18, seg_v=14)
    mb.add_ellipsoid((0.0, 1.78, 0.21), (0.105, 0.075, 0.115), band=1, seg_u=14, seg_v=10)
    for side in (-1.0, 1.0):
        mb.add_ellipsoid((side * 0.068, 1.99, 0.31), (0.040, 0.028, 0.026), band=3, seg_u=12, seg_v=8, eye_front_uv=True)

    # Tall 7-spired Witch-King Blackened Iron Crown framing the hooded brow!
    crown_pts = []
    for k in range(17):
        ang = (k / 16.0) * 2.0 * math.pi
        crown_pts.append((math.cos(ang) * 0.24, 2.20, math.sin(ang) * 0.24 + 0.06))
    mb.add_tube(crown_pts, 0.036, band=2, radial_seg=8, cap_ends=False)
    for k in range(7):
        ang = (k / 7.0) * 2.0 * math.pi - math.pi * 0.5
        sx = math.cos(ang) * 0.24
        sz = math.sin(ang) * 0.24 + 0.06
        sh = 0.42 if k == 0 else (0.34 if k in (1, 6) else 0.24)
        mb.add_tube([(sx, 2.21, sz), (sx * 1.08, 2.21 + sh, sz * 1.04)], [0.036, 0.007], band=2, radial_seg=6)

    # Right arm (-X) wielding a towering Runic Soul-Orb Necro-Staff
    mb.add_tube([(-0.46, 1.64, 0.04), (-0.70, 1.38, 0.26), (-0.64, 1.48, 0.56)], [(0.11, 0.15), (0.10, 0.16), (0.055, 0.065)], band=0, radial_seg=10)
    mb.add_ellipsoid((-0.64, 1.48, 0.58), (0.068, 0.062, 0.078), band=1, seg_u=10, seg_v=8)
    mb.add_tube([(-0.64, 0.14, 0.52), (-0.64, 2.22, 0.62)], [0.036, 0.040], band=2, radial_seg=10)
    mb.add_ellipsoid((-0.64, 2.40, 0.63), (0.13, 0.15, 0.13), band=3, seg_u=16, seg_v=12)
    for k in range(4):
        ang = k * (math.pi * 0.5) + 0.4
        px, pz = math.cos(ang) * 0.16, math.sin(ang) * 0.16
        mb.add_tube([(-0.64, 2.20, 0.62), (-0.64 + px, 2.38, 0.63 + pz), (-0.64 + px * 0.65, 2.58, 0.63 + pz * 0.65)], [0.026, 0.020, 0.007], band=2, radial_seg=6)

    # Left arm (+X) wielding a jagged wicked Morgul Longsword forward!
    mb.add_tube([(0.46, 1.64, 0.04), (0.72, 1.40, 0.28), (0.58, 1.44, 0.62)], [(0.11, 0.15), (0.10, 0.16), (0.055, 0.065)], band=0, radial_seg=10)
    mb.add_ellipsoid((0.58, 1.44, 0.64), (0.066, 0.060, 0.075), band=1, seg_u=10, seg_v=8)
    mb.add_tube([(0.58, 1.32, 0.62), (0.58, 1.56, 0.66)], [0.028, 0.030], band=2, radial_seg=8)
    mb.add_ellipsoid((0.58, 1.56, 0.67), (0.14, 0.036, 0.045), band=2, seg_u=12, seg_v=6)  # Spiked guard
    mb.add_tube(
        [(0.58, 1.58, 0.68), (0.56, 1.94, 0.86), (0.58, 2.32, 1.02), (0.58, 2.62, 1.14)],
        [(0.018, 0.062), (0.016, 0.054), (0.012, 0.036), (0.004, 0.008)], band=2, radial_seg=8,
    )
    # Glowing necromantic rune core along sword fuller
    mb.add_tube([(0.58, 1.66, 0.72), (0.58, 2.18, 0.96)], [0.014, 0.008], band=3, radial_seg=6)

    mb.export_glb(out_path, tex, normal_scale=1.18)


def gen_morgoth(out_path: Path):
    """Sculpted Morgoth, Lord of Darkness / Sauron Dark Lord Titan (DL 95-100): colossal
    spiked obsidian-iron armored overlord with crimson-lined sovereign war cloak, the Iron
    Crown of Angband blazing with 3 radiant Silmarils, and Grond, Hammer of the Underworld."""
    tex = make_pbr_atlas_pngs([
        ((0.10, 0.10, 0.13), (0.28, 0.26, 0.34), "chitin", 0.26, 0.84, 3.2),  # 0: Obsidian black plate armor (tintable)
        ((0.48, 0.06, 0.08), (0.18, 0.03, 0.04), "mottle", 0.72, 0.0,  2.8),  # 1: Sovereign crimson war cloak
        ((0.24, 0.24, 0.28), (0.50, 0.48, 0.54), "rings",  0.28, 0.88, 3.0),  # 2: Spiked dark iron crown & Grond maul
        ((1.00, 0.97, 0.76), (0.72, 0.94, 1.00), "bubbles", 0.04, 0.12, 1.2),  # 3: 3 Blazing Silmarils, eyes & Grond runes
    ])
    mb = MeshBuilder(4)

    # Colossal armored legs, sabatons & iron greaves planted solidly on Y=0
    for side in (-1.0, 1.0):
        mb.add_tube(
            [(side * 0.32, 1.12, 0.0), (side * 0.36, 0.60, 0.04), (side * 0.36, 0.08, 0.02)],
            [0.21, 0.18, 0.15], band=0, radial_seg=12,
        )
        mb.add_ellipsoid((side * 0.36, 0.07, 0.12), (0.16, 0.09, 0.22), band=2, seg_u=14, seg_v=10)
        # Knee & greave spike guards
        mb.add_ellipsoid((side * 0.36, 0.62, 0.18), (0.12, 0.14, 0.10), band=2, seg_u=12, seg_v=8)

    # Armored waist faulds & broad jagged obsidian breastplate
    mb.add_ellipsoid((0.0, 1.16, 0.00), (0.48, 0.24, 0.34), band=2, seg_u=20, seg_v=12)
    mb.add_ellipsoid((0.0, 1.70, 0.04), (0.60, 0.52, 0.40), band=0, seg_u=26, seg_v=18)
    # Raised chest breastplate ridge & jagged steel belt plates
    mb.add_ellipsoid((0.0, 1.76, 0.30), (0.36, 0.32, 0.18), band=2, seg_u=18, seg_v=14)
    for k in (-2, -1, 0, 1, 2):
        fx = k * 0.18
        mb.add_tube([(fx, 1.14, 0.26), (fx * 1.08, 0.72, 0.30)], [(0.085, 0.032), (0.060, 0.020)], band=0, radial_seg=8)

    # Towering twin-bladed jagged shoulder pauldrons
    for side in (-1.0, 1.0):
        mb.add_ellipsoid((side * 0.68, 2.04, 0.04), (0.28, 0.22, 0.28), band=0, seg_u=18, seg_v=12)
        mb.add_tube([(side * 0.68, 2.16, 0.04), (side * 0.96, 2.52, -0.04)], [0.095, 0.016], band=2, radial_seg=8)
        mb.add_tube([(side * 0.56, 2.14, 0.08), (side * 0.74, 2.46, 0.12)], [0.068, 0.014], band=2, radial_seg=7)

    # Sweeping double-sided tattered sovereign crimson war cloak billowing behind shoulders
    cloak_rows = []
    for ir in range(5):
        fr = ir / 4.0  # 0=shoulders, 1=tattered hem
        row = []
        for ic in range(7):
            fc = (ic / 6.0) * 2.0 - 1.0  # -1..+1 left-to-right
            cx = fc * (0.56 + fr * 0.44)
            cy = 2.06 - fr * 1.94 + math.sin(ic * 1.9) * 0.06 * fr
            cz = -0.26 - fr * 0.34 - (1.0 - fc * fc) * 0.14 * fr
            row.append((cx, cy, cz))
        cloak_rows.append(row)
    mb.add_wing_panel(cloak_rows, thickness=0.045, band=1)

    # Dread Black Iron Helm, molten-gold eyes & the Iron Crown of Angband with 3 blazing Silmarils!
    mb.add_tube([(0.0, 2.08, 0.04), (0.0, 2.34, 0.08)], [0.22, 0.20], band=0, radial_seg=12)
    mb.add_ellipsoid((0.0, 2.48, 0.12), (0.24, 0.28, 0.26), band=0, seg_u=22, seg_v=16)
    # Angular black-iron visor plate & cheek guards
    mb.add_ellipsoid((0.0, 2.42, 0.28), (0.18, 0.18, 0.12), band=2, seg_u=16, seg_v=10)
    for side in (-1.0, 1.0):
        mb.add_ellipsoid((side * 0.082, 2.50, 0.36), (0.044, 0.026, 0.028), band=3, seg_u=12, seg_v=8)

    # Iron Crown of Angband: heavy spiked circlet + 5 tall jagged iron spires
    crown_ring = []
    for k in range(17):
        ang = (k / 16.0) * 2.0 * math.pi
        crown_ring.append((math.cos(ang) * 0.26, 2.66, math.sin(ang) * 0.26 + 0.12))
    mb.add_tube(crown_ring, 0.044, band=2, radial_seg=8, cap_ends=False)
    for sp_deg, sp_h in ((-72.0, 0.28), (-34.0, 0.38), (0.0, 0.48), (34.0, 0.38), (72.0, 0.28)):
        rad_a = math.radians(sp_deg)
        sx = math.sin(rad_a) * 0.26
        sz = math.cos(rad_a) * 0.26 + 0.12
        mb.add_tube([(sx, 2.66, sz), (sx * 1.12, 2.66 + sp_h, sz + math.cos(rad_a) * 0.04)], [0.046, 0.010], band=2, radial_seg=6)
    # The 3 radiant Silmarils inset unmistakably across the front of the Iron Crown!
    for s_deg, s_y, s_r in ((-28.0, 2.74, 0.062), (0.0, 2.78, 0.074), (28.0, 2.74, 0.062)):
        ra = math.radians(s_deg)
        gx = math.sin(ra) * 0.28
        gz = math.cos(ra) * 0.28 + 0.13
        mb.add_ellipsoid((gx, s_y, gz), (s_r, s_r * 1.25, s_r * 0.72), band=3, seg_u=14, seg_v=10)

    # Right armored arm (-X) wielding GROND, Hammer of the Underworld!
    mb.add_tube([(-0.62, 1.94, 0.04), (-0.88, 1.56, 0.24), (-0.76, 1.48, 0.62)], [0.17, 0.145, 0.12], band=0, radial_seg=10)
    mb.add_ellipsoid((-0.76, 1.48, 0.64), (0.12, 0.12, 0.13), band=2, seg_u=12, seg_v=8)  # Iron gauntlet
    # Massive iron war-maul haft spanning from floor to towering head
    mb.add_tube([(-0.76, 0.14, 0.56), (-0.74, 2.54, 0.72)], [0.052, 0.060], band=2, radial_seg=10)
    # Colossal hexagonal-feel hammer head of Grond + blazing central rune bands + crushing spikes
    mb.add_tube([(-0.74, 2.48, 0.36), (-0.74, 2.48, 1.12)], [0.22, 0.24], band=2, radial_seg=12)
    mb.add_ellipsoid((-0.74, 2.48, 0.74), (0.25, 0.25, 0.12), band=3, seg_u=16, seg_v=10)  # Incandescent rune band
    mb.add_tube([(-0.74, 2.48, 1.10), (-0.74, 2.48, 1.34)], [0.14, 0.018], band=2, radial_seg=8)  # Front spike
    mb.add_tube([(-0.74, 2.48, 0.38), (-0.74, 2.48, 0.18)], [0.12, 0.018], band=2, radial_seg=8)  # Rear spike
    mb.add_tube([(-0.74, 2.66, 0.74), (-0.74, 2.94, 0.74)], [0.085, 0.016], band=2, radial_seg=8)  # Top finial spike

    # Left armored arm (+X) reaching imperiously forward with glowing dark-star sigil
    mb.add_tube([(0.62, 1.94, 0.04), (0.88, 1.62, 0.26), (0.72, 1.56, 0.64)], [0.17, 0.145, 0.12], band=0, radial_seg=10)
    mb.add_ellipsoid((0.72, 1.56, 0.68), (0.12, 0.11, 0.14), band=2, seg_u=12, seg_v=8)
    for fi in (-1, 0, 1):
        mb.add_tube([(0.72 + fi * 0.045, 1.58, 0.76), (0.72 + fi * 0.070, 1.52, 0.94)], [0.026, 0.008], band=2, radial_seg=6)

    mb.export_glb(out_path, tex, normal_scale=1.22)


def gen_scorpion(out_path: Path):
    """Armored Giant Scorpion: segmented chitin carapace, twin massive lobster pincer claws,
    8 jointed arachnid legs, glowing compound eyes, and towering arching venomous stinger tail."""
    tex = make_pbr_atlas_pngs([
        ((0.52, 0.24, 0.14), (0.78, 0.36, 0.20), "chitin", 0.20, 0.22, 3.2),  # 0: Glossy ribbed scorpion carapace (tintable)
        ((0.28, 0.12, 0.08), (0.16, 0.07, 0.04), "rings",  0.30, 0.14, 2.4),  # 1: Dark legs, joints & pincer rims
        ((0.98, 0.72, 0.12), (0.42, 0.08, 0.02), "eye",    0.05, 0.08, 1.8),  # 2: Gleaming venomous stinger & eyes
    ])
    mb = MeshBuilder(3)

    # Segmented cephalothorax + overlapping mesosoma plates (+Z forward)
    mb.add_ellipsoid((0.0, 0.34,  0.26), (0.34, 0.18, 0.36), band=0, seg_u=24, seg_v=14)
    for idx, (pz, rx, ry) in enumerate(((0.02, 0.36, 0.19), (-0.18, 0.34, 0.18), (-0.36, 0.29, 0.16), (-0.52, 0.23, 0.14))):
        mb.add_ellipsoid((0.0, 0.34 + idx * 0.015, pz), (rx, ry, 0.16), band=0, seg_u=20, seg_v=12)

    # Towering 6-segment arching metasoma tail curling forward over back + venomous telson stinger
    tail_segs = [
        (0.0, 0.42, -0.68, 0.14, 0.12),
        (0.0, 0.62, -0.84, 0.12, 0.11),
        (0.0, 0.90, -0.88, 0.11, 0.10),
        (0.0, 1.18, -0.74, 0.10, 0.095),
        (0.0, 1.36, -0.46, 0.095, 0.09),
        (0.0, 1.42, -0.14, 0.090, 0.085),
    ]
    tail_pts = [(p[0], p[1], p[2]) for p in tail_segs]
    tail_rads = [(p[3], p[4]) for p in tail_segs]
    mb.add_tube(tail_pts, tail_rads, band=0, radial_seg=12)
    for tx, ty, tz, rx, ry in tail_segs:
        mb.add_ellipsoid((tx, ty, tz), (rx * 1.18, ry * 1.18, rx * 1.12), band=1, seg_u=14, seg_v=10)
    # Bulbous venom sac + razor-sharp downward-curved stinger tip pointing forward (+Z)
    mb.add_ellipsoid((0.0, 1.40, 0.02), (0.125, 0.105, 0.145), band=2, seg_u=16, seg_v=12)
    mb.add_tube(
        [(0.0, 1.38, 0.14), (0.0, 1.30, 0.30), (0.0, 1.14, 0.39)],
        [0.056, 0.032, 0.008], band=1, radial_seg=9,
    )

    for side in (-1.0, 1.0):
        # Cluster of gleaming compound eyes + front chelicerae fangs
        mb.add_ellipsoid((side * 0.11, 0.44, 0.52), (0.046, 0.044, 0.052), band=2, seg_u=12, seg_v=8, eye_front_uv=True)
        mb.add_ellipsoid((side * 0.21, 0.41, 0.46), (0.030, 0.030, 0.034), band=2, seg_u=10, seg_v=8)
        mb.add_tube([(side * 0.06, 0.29, 0.56), (side * 0.10, 0.27, 0.70)], [0.036, 0.014], band=1, radial_seg=7)

        # Muscular pedipalp arms sweeping forward + huge dual-jaw lobster pincer claws!
        mb.add_tube(
            [(side * 0.26, 0.34, 0.42), (side * 0.56, 0.42, 0.62), (side * 0.58, 0.52, 0.88)],
            [0.088, 0.095, 0.110], band=0, radial_seg=10,
        )
        # Broad bulbous claw palm
        mb.add_ellipsoid((side * 0.54, 0.55, 0.98), (0.165, 0.135, 0.22), band=0, seg_u=18, seg_v=14, rot_xyz=(-0.15, -side * 0.30, 0.0))
        # Outer fixed pincer blade (curved inward)
        mb.add_tube(
            [(side * 0.60, 0.56, 1.12), (side * 0.62, 0.58, 1.34), (side * 0.42, 0.57, 1.48)],
            [0.068, 0.044, 0.012], band=0, radial_seg=9,
        )
        # Inner movable pincer jaw (snapping inward)
        mb.add_tube(
            [(side * 0.44, 0.52, 1.08), (side * 0.34, 0.51, 1.28), (side * 0.38, 0.53, 1.42)],
            [0.056, 0.036, 0.010], band=1, radial_seg=9,
        )

        # 8 splayed jointed arachnid legs (4 per side)
        for zr, zf, xm, xf in (
            ( 0.28,  0.48, 0.62, 0.92),
            ( 0.08,  0.14, 0.70, 1.02),
            (-0.14, -0.22, 0.68, 1.00),
            (-0.36, -0.58, 0.60, 0.90),
        ):
            mb.add_jointed_leg(
                (side * 0.26, 0.28, zr),
                (side * xm, 0.44, (zr + zf) * 0.5),
                (side * xf, 0.0, zf),
                0.048, band=1, radial_seg=8,
            )

    mb.export_glb(out_path, tex, normal_scale=1.25)


def gen_harpy(out_path: Path):
    """Mythological / D&D Winged Harpy (White Harpy, Black Harpy, Siren, Erinys):
    sculpted fierce feminine head with tousled dark hair & brow, slender humanoid upper torso,
    majestic arched eagle-vulture wings built with overlapping curved primary & secondary feathers,
    fanned feathered tail, feathered avian hips, and curved golden bird-of-prey talons."""
    tex = make_pbr_atlas_pngs([
        ((0.84, 0.85, 0.88), (0.52, 0.54, 0.60), "feathers", 0.34, 0.06, 3.4),  # 0: Feathered avian wings, plumes & tail (tintable)
        ((0.86, 0.72, 0.62), (0.66, 0.52, 0.44), "mottle",   0.46, 0.0,  1.8),  # 1: Humanoid pale skin (face, neck, torso, arms)
        ((0.14, 0.10, 0.12), (0.06, 0.04, 0.06), "fur",      0.52, 0.06, 2.8),  # 2: Wild wind-swept dark hair & brows
        ((0.88, 0.66, 0.18), (0.46, 0.32, 0.08), "scales",   0.26, 0.20, 2.4),  # 3: Golden scaled raptor legs, talons & eyes
    ])
    mb = MeshBuilder(4)

    # Slender sculpted predatory feminine upper torso leaning forward in hover (+Z)
    mb.add_ellipsoid((0.0, 1.10, 0.04), (0.19, 0.21, 0.14), band=1, seg_u=22, seg_v=16, rot_xyz=(0.16, 0.0, 0.0))
    mb.add_ellipsoid((0.0, 0.88, 0.01), (0.145, 0.15, 0.12), band=1, seg_u=20, seg_v=14)
    # Feathered vulture-shawl collar wrapping shoulders & feathered lower hips transitioning smoothly to avian rump
    mb.add_ellipsoid((0.0, 1.24, -0.02), (0.24, 0.085, 0.17), band=0, seg_u=20, seg_v=12)
    mb.add_ellipsoid((0.0, 0.68, -0.04), (0.19, 0.19, 0.22), band=0, seg_u=22, seg_v=16, rot_xyz=(-0.24, 0.0, 0.0))

    # Graceful neck & expressive fierce sculpted face (forehead, nose, cheekbones, chin, brows)
    mb.add_tube([(0.0, 1.26, 0.06), (0.0, 1.40, 0.10)], [0.068, 0.062], band=1, radial_seg=12)
    mb.add_ellipsoid((0.0, 1.54, 0.12), (0.135, 0.165, 0.150), band=1, seg_u=22, seg_v=16)
    mb.add_ellipsoid((0.0, 1.41, 0.19), (0.062, 0.062, 0.068), band=1, seg_u=14, seg_v=10)  # Sculpted chin
    mb.add_ellipsoid((0.0, 1.52, 0.265), (0.022, 0.036, 0.026), band=1, seg_u=10, seg_v=8)  # Nose bridge
    mb.add_ellipsoid((0.0, 1.44, 0.242), (0.042, 0.016, 0.018), band=2, seg_u=10, seg_v=6)  # Fierce open snarl
    # Voluminous wind-swept tousled dark hair streaming dramatically backward
    mb.add_ellipsoid((0.0, 1.62, 0.06), (0.165, 0.14, 0.17), band=2, seg_u=20, seg_v=14)
    for hi in range(9):
        ha = (hi - 4) * 0.26
        hx = math.sin(ha) * 0.15
        hy_off = -abs(hi - 4) * 0.025
        mb.add_tube(
            [(hx, 1.62 + hy_off, 0.04), (hx * 1.45, 1.52 + hy_off, -0.18), (hx * 1.9, 1.26 + hy_off, -0.44)],
            [0.052, 0.040, 0.012], band=2, radial_seg=7,
        )

    # Layered fanned avian tail feathers curving gracefully behind (-Z)
    for ti in range(7):
        ft = (ti - 3) / 3.0
        mb.add_tube(
            [(ft * 0.08, 0.62, -0.20), (ft * 0.24, 0.50, -0.46), (ft * 0.36, 0.36, -0.74)],
            [(0.046, 0.014), (0.056, 0.012), (0.024, 0.006)], band=0, radial_seg=6,
        )

    for side in (-1.0, 1.0):
        # Fierce slanted brow ridge + keen predatory golden eyes (recessed, realistic scale!)
        mb.add_tube([(side * 0.028, 1.56, 0.255), (side * 0.095, 1.585, 0.235)], [0.014, 0.011], band=2, radial_seg=6)
        mb.add_ellipsoid((side * 0.058, 1.55, 0.248), (0.022, 0.016, 0.018), band=3, seg_u=12, seg_v=8, eye_front_uv=True)

        # Majestic sweeping eagle-vulture feathered wings (arched carpal wrist + layered primary/secondary blades!)
        lead = [
            (side * 0.16, 1.24,  0.00),
            (side * 0.52, 1.58,  0.10),
            (side * 0.96, 1.82,  0.02),
            (side * 1.38, 1.72, -0.16),
            (side * 1.72, 1.46, -0.34),
        ]
        trail = [
            (side * 0.14, 0.80, -0.18),
            (side * 0.50, 0.96, -0.30),
            (side * 0.90, 1.12, -0.38),
            (side * 1.26, 1.16, -0.40),
            (side * 1.54, 1.10, -0.38),
        ]
        # Sculpted leading wing-arm bone ridge
        mb.add_tube(lead, [0.072, 0.060, 0.048, 0.036, 0.020], band=0, radial_seg=8)
        rows = []
        for ri in range(5):
            fv = ri / 4.0
            row = []
            for ci in range(5):
                lx, ly, lz = lead[ci]
                tx, ty, tz = trail[ci]
                camber = math.sin(fv * math.pi) * 0.11
                row.append((lx + (tx - lx) * fv, ly + (ty - ly) * fv + camber, lz + (tz - lz) * fv))
            rows.append(row if side > 0 else list(reversed(row)))
        mb.add_wing_panel(rows, thickness=0.058, band=0)

        # 8 broad curved overlapping primary & secondary flight-feather blades fanning cleanly off trailing edge
        for fi in range(8):
            ff = fi / 7.0  # 0=inner secondary, 1=outer wingtip primary
            bx = side * (0.34 + ff * 1.28)
            by = 1.00 + math.sin(ff * math.pi * 0.85) * 0.36 + ff * 0.24
            bz = -0.22 - ff * 0.18
            flen = 0.28 + ff * 0.22
            out_dx = side * (0.06 + ff * 0.34)
            out_dy = -0.22 + ff * 0.12
            out_dz = -0.20 - (1.0 - ff) * 0.08
            mb.add_tube(
                [(bx, by, bz), (bx + out_dx * 0.6, by + out_dy * 0.55, bz + out_dz * 0.6), (bx + out_dx, by + out_dy, bz + out_dz)],
                [(0.062, 0.018), (0.052, 0.014), (0.016, 0.005)], band=0, radial_seg=6,
            )

        # Slender clawed harpy arms reaching menacingly forward (+Z)
        mb.add_tube(
            [(side * 0.19, 1.16, 0.06), (side * 0.34, 0.98, 0.24), (side * 0.26, 0.92, 0.44)],
            [0.058, 0.046, 0.036], band=1, radial_seg=10,
        )
        for ci in (-1, 0, 1):
            mb.add_tube(
                [(side * 0.26 + ci * 0.022, 0.92, 0.44), (side * 0.26 + ci * 0.034, 0.84, 0.56)],
                [0.014, 0.004], band=3, radial_seg=5,
            )

        # Tapered feathered raptor thighs + golden scaled bird legs & 4 curved grasping talons
        mb.add_tube([(side * 0.13, 0.62, -0.02), (side * 0.15, 0.42, -0.04)], [0.095, 0.062], band=0, radial_seg=10)
        mb.add_tube(
            [(side * 0.15, 0.42, -0.04), (side * 0.17, 0.22, -0.10), (side * 0.15, 0.07, 0.03)],
            [0.050, 0.034, 0.030], band=3, radial_seg=9,
        )
        for ta in (-0.45, 0.0, 0.45):
            mb.add_tube(
                [
                    (side * 0.15, 0.07, 0.03),
                    (side * 0.15 + math.sin(ta) * 0.07, 0.04, 0.03 + math.cos(ta) * 0.11),
                    (side * 0.15 + math.sin(ta) * 0.09, -0.01, 0.03 + math.cos(ta) * 0.17),
                ],
                [0.020, 0.014, 0.004], band=3, radial_seg=6,
            )
        # Rear raptor dewclaw
        mb.add_tube([(side * 0.15, 0.07, 0.02), (side * 0.15, 0.01, -0.10)], [0.018, 0.004], band=3, radial_seg=5)

    mb.export_glb(out_path, tex, normal_scale=1.20)


def gen_umber_hulk(out_path: Path):
    """Authentic D&D Monster Manual Umber Hulk / Xorn / Xaren: massive dark-chitin beetle-armored
    subterranean brute with high cranial crest, twitching antennae, 4 glowing eyes (2 large outer
    pale-blue compound eyes + 2 inner emerald eyes), massive serrated curved ivory pincer-mandibles,
    layered carapace back plates, and colossal triple-clawed tunneling arms."""
    tex = make_pbr_atlas_pngs([
        ((0.30, 0.20, 0.14), (0.14, 0.09, 0.06), "chitin", 0.28, 0.20, 3.8),  # 0: Dark glossy umber chitin armor (tintable)
        ((0.52, 0.42, 0.30), (0.34, 0.26, 0.18), "scales", 0.56, 0.06, 2.8),  # 1: Lighter yellowish-tan chest & underhide
        ((0.44, 0.88, 1.00), (0.18, 0.96, 0.52), "eye",    0.04, 0.08, 1.8),  # 2: Quadruple glowing pale-blue/green eyes
        ((0.92, 0.86, 0.72), (0.58, 0.50, 0.38), "rings",  0.26, 0.12, 2.4),  # 3: Huge serrated ivory mandibles & digging claws
    ])
    mb = MeshBuilder(4)

    # Massive hunched armored torso with distinct lighter scaled chest & overlapping dark dorsal carapace shells
    mb.add_ellipsoid((0.0, 1.08, 0.04), (0.56, 0.52, 0.44), band=1, seg_u=26, seg_v=18)
    mb.add_ellipsoid((0.0, 0.64, -0.02), (0.44, 0.32, 0.38), band=1, seg_u=22, seg_v=14)
    # 4 tiered curved overlapping beetle-carapace plates wrapping back & shoulders
    for py, pz, rx, ry, rz in (
        (1.58, -0.06, 0.56, 0.22, 0.34),
        (1.30, -0.22, 0.66, 0.26, 0.36),
        (0.98, -0.28, 0.60, 0.24, 0.34),
        (0.68, -0.26, 0.48, 0.20, 0.30),
    ):
        mb.add_ellipsoid((0.0, py, pz), (rx, ry, rz), band=0, seg_u=24, seg_v=12, rot_xyz=(0.28, 0.0, 0.0))

    # Heavy crested armored head jutting forward (+Z) with high cranial ridge & gaping dark maw
    mb.add_ellipsoid((0.0, 1.52, 0.32), (0.34, 0.27, 0.34), band=0, seg_u=24, seg_v=16)
    mb.add_ellipsoid((0.0, 1.76, 0.28), (0.14, 0.13, 0.28), band=0, seg_u=16, seg_v=10)  # Iconic cranial crest ridge
    mb.add_ellipsoid((0.0, 1.32, 0.46), (0.26, 0.15, 0.24), band=1, seg_u=20, seg_v=12)

    for side in (-1.0, 1.0):
        # 4 glowing confusion-gaze eyes: large outer compound eyes + smaller inner central eyes!
        mb.add_ellipsoid((side * 0.22, 1.54, 0.55), (0.072, 0.062, 0.056), band=2, seg_u=14, seg_v=10, eye_front_uv=True)
        mb.add_ellipsoid((side * 0.085, 1.58, 0.62), (0.044, 0.040, 0.036), band=2, seg_u=12, seg_v=8, eye_front_uv=True)

        # Twitching segmented feeler antennae arching out from temples
        mb.add_tube(
            [(side * 0.24, 1.66, 0.44), (side * 0.46, 1.84, 0.60), (side * 0.62, 1.90, 0.78)],
            [0.028, 0.018, 0.006], band=0, radial_seg=6,
        )

        # Massive curved serrated ivory pincer-mandibles with inner biting teeth!
        mb.add_tube(
            [(side * 0.20, 1.28, 0.50), (side * 0.40, 1.22, 0.78), (side * 0.32, 1.24, 1.02), (side * 0.10, 1.28, 1.12)],
            [0.098, 0.082, 0.052, 0.014], band=3, radial_seg=10,
        )
        # Inner jagged serration teeth on each mandible
        for tz, tr in ((0.76, 0.036), (0.92, 0.030)):
            mb.add_tube([(side * 0.34, 1.24, tz), (side * 0.20, 1.24, tz + 0.04)], [tr, 0.008], band=3, radial_seg=5)

        # Layered spiked carapace shoulder shields
        mb.add_ellipsoid((side * 0.64, 1.44, 0.04), (0.30, 0.24, 0.34), band=0, seg_u=18, seg_v=14, rot_xyz=(0.0, 0.0, -side * 0.34))
        mb.add_tube([(side * 0.70, 1.56, 0.04), (side * 0.96, 1.84, -0.06)], [0.095, 0.018], band=3, radial_seg=8)
        mb.add_tube([(side * 0.62, 1.52, -0.14), (side * 0.86, 1.72, -0.26)], [0.070, 0.014], band=3, radial_seg=7)

        # Heavy bowed gorilla-like armored arms & colossal triple iron-chitin tunneling claws
        mb.add_tube(
            [(side * 0.60, 1.28, 0.06), (side * 0.86, 0.90, 0.26), (side * 0.72, 0.54, 0.54)],
            [0.22, 0.19, 0.17], band=0, radial_seg=12,
        )
        mb.add_ellipsoid((side * 0.70, 0.52, 0.58), (0.18, 0.15, 0.20), band=0, seg_u=14, seg_v=10)
        for ci in (-1, 0, 1):
            mb.add_tube(
                [
                    (side * 0.70 + ci * 0.082, 0.52, 0.70),
                    (side * 0.68 + ci * 0.092, 0.44, 0.94),
                    (side * 0.64 + ci * 0.086, 0.28, 1.06),
                ],
                [0.048, 0.032, 0.008], band=3, radial_seg=7,
            )

        # Thick armored pillar legs planted solidly at Y = 0
        mb.add_tube(
            [(side * 0.34, 0.56, -0.02), (side * 0.42, 0.28, 0.06), (side * 0.44, 0.05, 0.10)],
            [0.21, 0.18, 0.17], band=0, radial_seg=12,
        )
        mb.add_ellipsoid((side * 0.44, 0.08, 0.15), (0.20, 0.09, 0.25), band=0, seg_u=14, seg_v=10)

    mb.export_glb(out_path, tex, normal_scale=1.28)


def gen_troll(out_path: Path):
    """Sculpted Tolkien Cave / Stone / Forest / Olog-hai Troll (17 species): towering hunched
    thick-hided muscular brute with scaly osteoderm back ridge, heavy jutting tusked jaw,
    long ape-like scarred arms with iron wrist shackles, ragged leather loincloth, and a
    massive stone-headed iron-banded war-club."""
    tex = make_pbr_atlas_pngs([
        ((0.40, 0.44, 0.34), (0.20, 0.24, 0.16), "scales", 0.72, 0.04, 3.8),  # 0: Craggy thick troll hide (tintable)
        ((0.28, 0.20, 0.14), (0.16, 0.11, 0.08), "fur",    0.78, 0.0,  2.8),  # 1: Ragged leather loincloth, belt & club haft
        ((0.44, 0.44, 0.46), (0.24, 0.24, 0.26), "bark",   0.64, 0.22, 3.6),  # 2: Cracked boulder club-head & iron shackles
        ((0.96, 0.88, 0.68), (0.72, 0.32, 0.06), "rings",  0.24, 0.06, 2.2),  # 3: Jutting lower tusks, fingernails & fierce eyes
    ])
    mb = MeshBuilder(4)

    # Heavy ape-like hunched barrel torso & broad sloping shoulders
    mb.add_ellipsoid((0.0, 1.18, 0.02), (0.56, 0.50, 0.44), band=0, seg_u=26, seg_v=18, rot_xyz=(0.18, 0.0, 0.0))
    mb.add_ellipsoid((0.0, 1.56, -0.06), (0.48, 0.30, 0.36), band=0, seg_u=22, seg_v=14)  # Massive hunched back
    mb.add_ellipsoid((0.0, 0.78, 0.00), (0.44, 0.26, 0.36), band=1, seg_u=20, seg_v=12)   # Crude hide waist-wrap
    # Hanging ragged leather loincloth strips
    for k in (-2, -1, 0, 1, 2):
        lx = k * 0.15
        mb.add_tube([(lx, 0.76, 0.30), (lx * 1.08, 0.38, 0.32)], [(0.085, 0.03), (0.065, 0.02)], band=1, radial_seg=7)
    # Craggy dorsal osteoderm bumps running down hunched spine
    for dy, dz, sr in ((1.74, -0.22, 0.11), (1.50, -0.36, 0.13), (1.22, -0.40, 0.12), (0.94, -0.36, 0.10)):
        mb.add_ellipsoid((0.0, dy, dz), (sr * 0.8, sr, sr * 1.1), band=0, seg_u=12, seg_v=8)

    # Low brutal troll head sunk forward into shoulders: heavy beetled brow, broad flat nose, huge underbite jaw
    mb.add_ellipsoid((0.0, 1.72, 0.28), (0.27, 0.26, 0.28), band=0, seg_u=22, seg_v=16)
    mb.add_ellipsoid((0.0, 1.82, 0.44), (0.24, 0.08, 0.12), band=0, seg_u=16, seg_v=8)   # Heavy brow ridge
    mb.add_ellipsoid((0.0, 1.55, 0.44), (0.23, 0.12, 0.19), band=0, seg_u=18, seg_v=12)  # Jutting underbite jaw
    mb.add_ellipsoid((0.0, 1.69, 0.54), (0.09, 0.065, 0.07), band=0, seg_u=12, seg_v=8)  # Flat troll nose

    for side in (-1.0, 1.0):
        # Small deep-set fierce glowing eyes + big crooked pointed troll ears + jutting tusks
        mb.add_ellipsoid((side * 0.105, 1.75, 0.51), (0.036, 0.028, 0.026), band=3, seg_u=12, seg_v=8)
        mb.add_tube([(side * 0.24, 1.74, 0.26), (side * 0.40, 1.82, 0.18)], [0.065, 0.016], band=0, radial_seg=7)
        mb.add_tube([(side * 0.11, 1.58, 0.57), (side * 0.13, 1.70, 0.62)], [0.036, 0.008], band=3, radial_seg=6)

        # Long ape-like scarred muscular arms with iron wrist shackles
        mb.add_ellipsoid((side * 0.58, 1.44, 0.02), (0.22, 0.22, 0.22), band=0, seg_u=16, seg_v=12)
        hand_pt = (-0.64, 0.84, 0.52) if side < 0 else (0.64, 0.62, 0.36)
        mb.add_tube([(side * 0.58, 1.38, 0.02), (side * 0.74, 1.00, 0.18), hand_pt], [0.18, 0.16, 0.14], band=0, radial_seg=12)
        mb.add_ellipsoid((hand_pt[0], hand_pt[1] + 0.08, hand_pt[2] - 0.04), (0.155, 0.065, 0.155), band=2, seg_u=14, seg_v=8)  # Iron shackle
        mb.add_ellipsoid((hand_pt[0], hand_pt[1], hand_pt[2] + 0.04), (0.14, 0.14, 0.15), band=0, seg_u=12, seg_v=10)

        # Thick squat pillar legs & broad clawed troll feet planted on Y=0
        mb.add_tube(
            [(side * 0.28, 0.74, 0.0), (side * 0.34, 0.40, 0.08), (side * 0.34, 0.08, 0.06)],
            [0.21, 0.18, 0.16], band=0, radial_seg=12,
        )
        mb.add_ellipsoid((side * 0.34, 0.07, 0.14), (0.18, 0.085, 0.24), band=0, seg_u=14, seg_v=8)

    # Massive Moria Stone-Headed Iron-Banded War-Club gripped in right hand (-X)!
    mb.add_tube([(-0.64, 0.44, 0.44), (-0.68, 1.72, 0.72)], [0.058, 0.074], band=1, radial_seg=10)
    def rock_deform(x, y, z, fu, fv):
        n = 1.0 + 0.12 * math.sin(fu * math.pi * 8.0 + fv * math.pi * 5.0)
        return (x * n, y * n, z * n)
    mb.add_ellipsoid((-0.70, 1.94, 0.78), (0.26, 0.36, 0.26), band=2, seg_u=18, seg_v=14, deform_fn=rock_deform)
    # Iron binding straps & heavy stone spikes around club head
    mb.add_ellipsoid((-0.70, 1.94, 0.78), (0.28, 0.06, 0.28), band=2, seg_u=16, seg_v=8)
    for k in range(5):
        ang = (k / 5.0) * 2.0 * math.pi
        mb.add_tube([(-0.70 + math.cos(ang) * 0.22, 1.96, 0.78 + math.sin(ang) * 0.22), (-0.70 + math.cos(ang) * 0.38, 1.98, 0.78 + math.sin(ang) * 0.38)], [0.052, 0.012], band=2, radial_seg=6)

    mb.export_glb(out_path, tex, normal_scale=1.24)


def gen_giant(out_path: Path):
    """Sculpted Towering Norse / D&D Armored Giant & Titan (Hill, Fire, Stone, Cloud, Storm Giants):
    colossal broad-shouldered bearded warrior clad in riveted bronze-iron plate armor, horned war-helm,
    thick fur mantle, banded battle-skirt, and wielding a colossal forged two-handed greatsword."""
    tex = make_pbr_atlas_pngs([
        ((0.46, 0.34, 0.26), (0.28, 0.19, 0.14), "mottle", 0.62, 0.04, 2.8),  # 0: Giant rugged skin & tunic (tintable)
        ((0.36, 0.38, 0.44), (0.18, 0.19, 0.22), "chitin", 0.26, 0.84, 3.0),  # 1: Forged iron war-helm, pauldrons & greatsword
        ((0.30, 0.20, 0.12), (0.16, 0.10, 0.06), "fur",    0.78, 0.0,  3.2),  # 2: Braided beard, shaggy fur mantle & boots
        ((0.84, 0.64, 0.24), (0.46, 0.32, 0.10), "rings",  0.24, 0.82, 2.4),  # 3: Bronze rivets, belt clasp, sword hilt & horns
    ])
    mb = MeshBuilder(4)

    # Colossal broad armored warrior torso + fur shoulder mantle + banded war-kilt
    mb.add_ellipsoid((0.0, 1.56, 0.02), (0.56, 0.48, 0.36), band=1, seg_u=26, seg_v=18)  # Iron cuirass
    mb.add_ellipsoid((0.0, 1.88, -0.04), (0.62, 0.18, 0.36), band=2, seg_u=22, seg_v=12) # Thick shaggy fur mantle
    mb.add_ellipsoid((0.0, 1.08, 0.00), (0.44, 0.22, 0.32), band=2, seg_u=20, seg_v=12)  # Heavy leather war-belt
    mb.add_ellipsoid((0.0, 1.10, 0.32), (0.13, 0.11, 0.05), band=3, seg_u=14, seg_v=8)   # Bronze belt medallion
    for k in (-2, -1, 0, 1, 2):
        kx = k * 0.17
        mb.add_tube([(kx, 1.04, 0.26), (kx * 1.10, 0.64, 0.30)], [(0.088, 0.032), (0.072, 0.024)], band=1, radial_seg=7)

    # Stern giant head, heavy brow, long twin-braided warrior beard & horned Norse war-helm (+Z)
    mb.add_tube([(0.0, 1.94, 0.04), (0.0, 2.16, 0.08)], [0.20, 0.18], band=0, radial_seg=12)
    mb.add_ellipsoid((0.0, 2.28, 0.14), (0.22, 0.25, 0.24), band=0, seg_u=22, seg_v=16)  # Head
    mb.add_ellipsoid((0.0, 2.38, 0.12), (0.24, 0.17, 0.26), band=1, seg_u=22, seg_v=14)  # Iron war-helm dome
    mb.add_ellipsoid((0.0, 2.28, 0.37), (0.045, 0.095, 0.045), band=1, seg_u=10, seg_v=8) # Nasal guard
    # Full braided beard cascading over chest
    mb.add_ellipsoid((0.0, 2.08, 0.32), (0.19, 0.16, 0.14), band=2, seg_u=16, seg_v=12)
    for bside in (-1.0, 1.0):
        mb.add_tube([(bside * 0.09, 2.02, 0.36), (bside * 0.11, 1.74, 0.40), (bside * 0.08, 1.48, 0.38)], [0.080, 0.062, 0.028], band=2, radial_seg=8)
        mb.add_ellipsoid((bside * 0.09, 1.62, 0.39), (0.068, 0.032, 0.068), band=3, seg_u=10, seg_v=6)  # Beard clasp

    for side in (-1.0, 1.0):
        # Sweeping curved iron-bronze helmet horns
        mb.add_tube(
            [(side * 0.22, 2.40, 0.14), (side * 0.44, 2.54, 0.16), (side * 0.50, 2.78, 0.24)],
            [0.070, 0.052, 0.012], band=3, radial_seg=10,
        )
        # Riveted layered shoulder pauldrons + muscular arms & armored gauntlets
        mb.add_ellipsoid((side * 0.62, 1.84, 0.02), (0.26, 0.20, 0.26), band=1, seg_u=18, seg_v=12)
        mb.add_ellipsoid((side * 0.64, 1.88, 0.04), (0.22, 0.06, 0.22), band=3, seg_u=14, seg_v=8)
        hand_pt = (-0.64, 1.24, 0.54) if side < 0 else (0.68, 1.18, 0.44)
        mb.add_tube([(side * 0.62, 1.74, 0.02), (side * 0.80, 1.40, 0.20), hand_pt], [0.17, 0.15, 0.13], band=0, radial_seg=12)
        mb.add_ellipsoid((hand_pt[0], hand_pt[1], hand_pt[2] + 0.04), (0.13, 0.13, 0.14), band=1, seg_u=12, seg_v=10)

        # Heavy armored pillar legs & fur-topped iron boots planted solidly at Y = 0
        mb.add_tube(
            [(side * 0.28, 1.00, 0.0), (side * 0.32, 0.54, 0.04), (side * 0.32, 0.08, 0.02)],
            [0.21, 0.18, 0.15], band=1, radial_seg=12,
        )
        mb.add_ellipsoid((side * 0.32, 0.46, 0.04), (0.20, 0.09, 0.20), band=2, seg_u=14, seg_v=8)  # Fur boot cuff
        mb.add_ellipsoid((side * 0.32, 0.07, 0.12), (0.16, 0.09, 0.24), band=2, seg_u=14, seg_v=8)

    # Colossal Forged Two-Handed Greatsword held high in right hand (-X)!
    mb.add_tube([(-0.64, 0.94, 0.50), (-0.64, 1.44, 0.58)], [0.046, 0.048], band=2, radial_seg=8)     # Leather grip
    mb.add_ellipsoid((-0.64, 0.92, 0.49), (0.088, 0.088, 0.088), band=3, seg_u=12, seg_v=8)           # Bronze pommel
    mb.add_tube([(-0.92, 1.44, 0.58), (-0.36, 1.44, 0.58)], [0.048, 0.048], band=3, radial_seg=8)     # Broad crossguard
    mb.add_tube(
        [(-0.64, 1.46, 0.58), (-0.64, 2.08, 0.66), (-0.64, 2.66, 0.72), (-0.64, 3.04, 0.76)],
        [(0.036, 0.135), (0.032, 0.125), (0.024, 0.092), (0.008, 0.014)], band=1, radial_seg=8,
    )

    mb.export_glb(out_path, tex, normal_scale=1.20)


def gen_ogre(out_path: Path):
    """Sculpted Hulking Pot-Bellied Ogre (Ogre, Black Ogre, Cave Ogre, Ogre Mage):
    heavy slouching pot-bellied brute with protruding lower tusks, thick neck & brow,
    ragged fur shoulder-pelt, skull-buckled belt, and a massive iron-spiked oak club."""
    tex = make_pbr_atlas_pngs([
        ((0.46, 0.38, 0.28), (0.28, 0.22, 0.16), "mottle", 0.68, 0.0,  3.2),  # 0: Tough scarred ogre hide (tintable)
        ((0.32, 0.21, 0.12), (0.16, 0.10, 0.06), "fur",    0.80, 0.0,  3.2),  # 1: Shaggy beast pelt, loincloth & oak club
        ((0.92, 0.86, 0.72), (0.58, 0.50, 0.38), "rings",  0.34, 0.04, 2.4),  # 2: Tusks, belt skull & club bone-spikes
        ((0.32, 0.34, 0.38), (0.14, 0.15, 0.18), "chitin", 0.30, 0.80, 2.6),  # 3: Iron club bands & heavy wrist guards
    ])
    mb = MeshBuilder(4)

    # Heavy pot-bellied barrel torso with broad slouching shoulders
    mb.add_ellipsoid((0.0, 1.06, 0.08), (0.56, 0.48, 0.50), band=0, seg_u=26, seg_v=18)  # Huge protruding belly
    mb.add_ellipsoid((0.0, 1.48, -0.02), (0.50, 0.34, 0.38), band=0, seg_u=24, seg_v=16) # Broad upper chest
    # Diagonal shaggy beast-pelt draped over left shoulder + heavy waist belt with trophy skull
    mb.add_tube([(0.44, 1.72, 0.04), (0.04, 1.24, 0.44), (-0.42, 0.78, 0.24)], [0.16, 0.14, 0.12], band=1, radial_seg=9)
    mb.add_ellipsoid((0.0, 0.74, 0.04), (0.52, 0.16, 0.46), band=1, seg_u=22, seg_v=10)
    mb.add_ellipsoid((0.0, 0.76, 0.50), (0.13, 0.14, 0.10), band=2, seg_u=14, seg_v=10)  # Belt skull buckle
    for k in (-2, -1, 0, 1, 2):
        lx = k * 0.16
        mb.add_tube([(lx, 0.70, 0.38), (lx * 1.08, 0.36, 0.40)], [(0.09, 0.03), (0.07, 0.02)], band=1, radial_seg=7)

    # Brutal square ogre head, heavy sloping forehead, bulbous nose & huge tusked underbite (+Z)
    mb.add_ellipsoid((0.0, 1.82, 0.16), (0.26, 0.27, 0.27), band=0, seg_u=22, seg_v=16)
    mb.add_ellipsoid((0.0, 1.92, 0.32), (0.22, 0.075, 0.11), band=0, seg_u=16, seg_v=8)
    mb.add_ellipsoid((0.0, 1.64, 0.32), (0.22, 0.12, 0.18), band=0, seg_u=18, seg_v=12)
    mb.add_ellipsoid((0.0, 1.79, 0.42), (0.08, 0.065, 0.07), band=0, seg_u=12, seg_v=8)

    for side in (-1.0, 1.0):
        mb.add_ellipsoid((side * 0.095, 1.85, 0.39), (0.034, 0.026, 0.024), band=2, seg_u=10, seg_v=8)
        mb.add_tube([(side * 0.11, 1.66, 0.44), (side * 0.13, 1.79, 0.49)], [0.038, 0.008], band=2, radial_seg=6)  # Lower tusks
        mb.add_ellipsoid((side * 0.27, 1.82, 0.14), (0.07, 0.09, 0.05), band=0, seg_u=10, seg_v=8)                # Ears

        # Thick club-wielding arms
        mb.add_ellipsoid((side * 0.56, 1.48, 0.00), (0.22, 0.22, 0.22), band=0, seg_u=16, seg_v=12)
        hand_pt = (-0.62, 0.94, 0.52) if side < 0 else (0.62, 0.78, 0.36)
        mb.add_tube([(side * 0.56, 1.42, 0.00), (side * 0.74, 1.08, 0.18), hand_pt], [0.18, 0.155, 0.135], band=0, radial_seg=12)
        mb.add_ellipsoid((hand_pt[0], hand_pt[1], hand_pt[2] + 0.04), (0.14, 0.14, 0.15), band=0, seg_u=12, seg_v=10)

        # Heavy trunk-like legs & fur boots
        mb.add_tube([(side * 0.30, 0.68, 0.0), (side * 0.34, 0.36, 0.06), (side * 0.34, 0.07, 0.06)], [0.22, 0.18, 0.16], band=0, radial_seg=12)
        mb.add_ellipsoid((side * 0.34, 0.07, 0.14), (0.18, 0.09, 0.24), band=1, seg_u=14, seg_v=8)

    # Massive Iron-Spiked Oak Tree-Trunk Club in right hand (-X)!
    mb.add_tube([(-0.62, 0.60, 0.44), (-0.64, 1.40, 0.60), (-0.70, 2.22, 0.78)], [0.062, 0.11, 0.21], band=1, radial_seg=12)
    mb.add_ellipsoid((-0.68, 1.94, 0.72), (0.21, 0.06, 0.21), band=3, seg_u=14, seg_v=8)
    for k in range(6):
        ang = (k / 6.0) * 2.0 * math.pi
        cy = 1.82 + (k % 2) * 0.24
        mb.add_tube([(-0.68 + math.cos(ang) * 0.17, cy, 0.74 + math.sin(ang) * 0.17), (-0.68 + math.cos(ang) * 0.34, cy + 0.04, 0.74 + math.sin(ang) * 0.34)], [0.042, 0.008], band=3, radial_seg=6)

    mb.export_glb(out_path, tex, normal_scale=1.22)


def gen_greater_demon(out_path: Path):
    """Sculpted D&D Pit Fiend / Arch-Demon / Vrock / Glabrezu / Pazuzu (12 Major Demons):
    towering crimson-ebony horned muscular fiend with sweeping ridged bull horns, fanged demonic
    visage & blazing amber eyes, wide veined leathery demon wings, hooved digitigrade legs,
    barbed whipping tail, and a jagged serrated obsidian-flame hellblade."""
    tex = make_pbr_atlas_pngs([
        ((0.62, 0.11, 0.09), (0.26, 0.04, 0.04), "scales", 0.44, 0.08, 3.4),  # 0: Muscular crimson demon hide (tintable)
        ((0.20, 0.06, 0.07), (0.48, 0.10, 0.08), "wing",   0.42, 0.0,  2.8),  # 1: Sweeping veined leathery demon wings
        ((0.18, 0.16, 0.18), (0.44, 0.38, 0.32), "rings",  0.28, 0.46, 3.0),  # 2: Dark ridged horns, hooves & serrated hellblade
        ((1.00, 0.68, 0.10), (0.98, 0.28, 0.04), "eye",    0.04, 0.06, 1.8),  # 3: Blazing furnace eyes, fangs & hellblade runes
    ])
    mb = MeshBuilder(4)

    # Broad V-taper muscular fiend torso + ribbed demon sternum + spiked dark-iron waist belt
    mb.add_ellipsoid((0.0, 1.54, 0.04), (0.50, 0.44, 0.34), band=0, seg_u=26, seg_v=18)
    mb.add_ellipsoid((0.0, 1.08, 0.00), (0.36, 0.24, 0.28), band=0, seg_u=20, seg_v=14)
    mb.add_ellipsoid((0.0, 1.06, 0.00), (0.39, 0.10, 0.31), band=2, seg_u=18, seg_v=8)
    # Barbed whipping demon tail curling menacingly behind (-Z)
    mb.add_tube(
        [(0.0, 1.02, -0.24), (0.18, 0.72, -0.62), (-0.12, 0.50, -0.98), (0.14, 0.66, -1.26)],
        [0.11, 0.075, 0.048, 0.014], band=0, radial_seg=9,
    )
    mb.add_ellipsoid((0.15, 0.68, -1.30), (0.095, 0.04, 0.12), band=2, seg_u=10, seg_v=6)  # Arrowhead tail barb

    # Fierce fanged demonic skull-head (+Z) with jutting brow, fangs & sweeping bull horns
    mb.add_tube([(0.0, 1.88, 0.04), (0.0, 2.08, 0.12)], [0.18, 0.15], band=0, radial_seg=12)
    mb.add_ellipsoid((0.0, 2.20, 0.18), (0.21, 0.23, 0.24), band=0, seg_u=22, seg_v=16)
    mb.add_ellipsoid((0.0, 2.08, 0.34), (0.15, 0.10, 0.16), band=0, seg_u=16, seg_v=10)  # Fanged demonic jaw

    for side in (-1.0, 1.0):
        # Blazing amber eyes + fangs + massive curved bull horns
        mb.add_ellipsoid((side * 0.09, 2.24, 0.38), (0.044, 0.030, 0.030), band=3, seg_u=12, seg_v=8, eye_front_uv=True)
        mb.add_tube([(side * 0.08, 2.12, 0.44), (side * 0.08, 2.02, 0.46)], [0.022, 0.005], band=3, radial_seg=5)
        mb.add_tube(
            [(side * 0.15, 2.34, 0.16), (side * 0.42, 2.54, 0.10), (side * 0.56, 2.74, 0.24), (side * 0.44, 2.94, 0.36)],
            [0.082, 0.064, 0.042, 0.010], band=2, radial_seg=10,
        )

        # Huge sweeping ribbed bat-like Pit Fiend wings spanning wide!
        root = (side * 0.24, 1.76, -0.18)
        elbow = (side * 0.80, 2.34, -0.40)
        tip = (side * 1.56, 2.18, -0.54)
        mb.add_tube([root, elbow, tip], [0.072, 0.056, 0.018], band=0, radial_seg=8)
        for end_pt in ((side * 1.44, 1.60, -0.44), (side * 1.16, 1.14, -0.34), (side * 0.76, 0.92, -0.26)):
            mb.add_tube([elbow, end_pt], [0.036, 0.012], band=0, radial_seg=6)
        grid_rows = []
        for ir in range(4):
            fr = ir / 3.0
            row = []
            for ic in range(5):
                fc = ic / 4.0
                lx = side * (0.24 + fc * 1.30)
                ly_top = 1.76 + math.sin(fc * math.pi * 0.82) * 0.60 + fc * 0.38
                scallop = math.sin(fc * math.pi * 3.0) * 0.13 * fr
                ly = ly_top - fr * (0.80 + 0.34 * fc) + scallop
                lz = -0.18 - fc * 0.36 + fr * 0.09
                row.append((lx, ly, lz))
            grid_rows.append(row if side > 0 else list(reversed(row)))
        mb.add_wing_panel(grid_rows, thickness=0.040, band=1)

        # Muscular clawed arms & spiked vambraces
        mb.add_ellipsoid((side * 0.50, 1.72, 0.04), (0.18, 0.18, 0.18), band=0, seg_u=14, seg_v=10)
        hand_pt = (-0.64, 1.36, 0.56) if side < 0 else (0.62, 1.32, 0.58)
        mb.add_tube([(side * 0.50, 1.66, 0.04), (side * 0.72, 1.36, 0.24), hand_pt], [0.145, 0.125, 0.105], band=0, radial_seg=10)
        if side > 0:
            for ci in (-1, 0, 1):
                mb.add_tube([(hand_pt[0] + ci * 0.04, hand_pt[1], hand_pt[2] + 0.04), (hand_pt[0] + ci * 0.06, hand_pt[1] - 0.08, hand_pt[2] + 0.24)], [0.026, 0.005], band=2, radial_seg=6)

        # Powerful digitigrade demon legs & cloven hooves at Y = 0
        mb.add_tube(
            [(side * 0.26, 1.00, 0.0), (side * 0.34, 0.62, 0.14), (side * 0.32, 0.30, -0.08), (side * 0.30, 0.06, 0.04)],
            [0.18, 0.145, 0.10, 0.105], band=0, radial_seg=12,
        )
        mb.add_ellipsoid((side * 0.30, 0.05, 0.09), (0.125, 0.065, 0.16), band=2, seg_u=12, seg_v=8)

    # Jagged Serrated Hellblade gripped in right hand (-X)!
    mb.add_tube([(-0.64, 1.18, 0.52), (-0.64, 1.54, 0.60)], [0.036, 0.038], band=2, radial_seg=8)
    mb.add_ellipsoid((-0.64, 1.54, 0.60), (0.16, 0.042, 0.060), band=2, seg_u=12, seg_v=8)
    mb.add_tube(
        [(-0.64, 1.56, 0.61), (-0.62, 1.98, 0.76), (-0.66, 2.38, 0.90), (-0.62, 2.74, 1.02)],
        [(0.024, 0.10), (0.022, 0.092), (0.018, 0.072), (0.006, 0.010)], band=2, radial_seg=8,
    )
    mb.add_tube([(-0.64, 1.66, 0.65), (-0.64, 2.32, 0.88)], [0.020, 0.010], band=3, radial_seg=6)  # Glowing magma fuller

    mb.export_glb(out_path, tex, normal_scale=1.20)


def gen_kobold(out_path: Path):
    """Authentic Angband Dog-Headed Kobold (Small Kobold, Kobold, Large Kobold, Mughash):
    lean hunched canine-snouted cave scavenger with tall pointed jackal ears, piercing yellow eyes,
    wiry snouted tail, ragged leather vest & pouch, jagged rusty dagger, and wooden buckler."""
    tex = make_pbr_atlas_pngs([
        ((0.46, 0.54, 0.32), (0.26, 0.32, 0.18), "fur",    0.72, 0.0,  3.0),  # 0: Wiry dog-faced kobold hide/fur (tintable)
        ((0.36, 0.24, 0.14), (0.20, 0.13, 0.07), "mottle", 0.78, 0.0,  2.6),  # 1: Ragged leather vest, loincloth & wood buckler
        ((0.98, 0.84, 0.16), (0.24, 0.12, 0.02), "eye",    0.06, 0.0,  1.6),  # 2: Bright cunning yellow eyes & fangs
        ((0.52, 0.50, 0.48), (0.28, 0.22, 0.18), "chitin", 0.32, 0.78, 2.4),  # 3: Rusty iron dagger blade & buckler boss
    ])
    mb = MeshBuilder(4)

    # Lean hunched predatory posture (+Z lean) with ragged leather jerkin
    mb.add_ellipsoid((0.0, 0.78, 0.04), (0.22, 0.26, 0.19), band=1, seg_u=20, seg_v=14, rot_xyz=(0.28, 0.0, 0.0))
    mb.add_ellipsoid((0.0, 0.52, -0.02), (0.19, 0.15, 0.17), band=1, seg_u=18, seg_v=12)
    # Wiry tufted canine tail curving behind (-Z)
    mb.add_tube([(0.0, 0.52, -0.18), (0.04, 0.44, -0.44), (0.10, 0.56, -0.64)], [0.052, 0.036, 0.016], band=0, radial_seg=8)

    # Distinct Dog-Headed / Jackal Snout Head!
    mb.add_tube([(0.0, 0.98, 0.08), (0.0, 1.12, 0.16)], [0.10, 0.09], band=0, radial_seg=10)
    mb.add_ellipsoid((0.0, 1.22, 0.18), (0.16, 0.16, 0.18), band=0, seg_u=20, seg_v=14)
    # Long tapered canine muzzle + dark wet nose tip + snarling lower jaw
    mb.add_tube([(0.0, 1.18, 0.28), (0.0, 1.14, 0.44), (0.0, 1.13, 0.56)], [(0.11, 0.095), (0.085, 0.072), (0.055, 0.048)], band=0, radial_seg=12)
    mb.add_ellipsoid((0.0, 1.14, 0.57), (0.044, 0.036, 0.034), band=1, seg_u=10, seg_v=8)  # Canine nose
    mb.add_tube([(0.0, 1.10, 0.30), (0.0, 1.07, 0.48)], [(0.08, 0.04), (0.05, 0.03)], band=0, radial_seg=8)  # Snarling jaw

    for side in (-1.0, 1.0):
        # Tall pointed jackal ears swept upward & slightly back (unmistakable dog-kobold silhouette!)
        mb.add_tube([(side * 0.11, 1.32, 0.14), (side * 0.19, 1.54, 0.06), (side * 0.22, 1.68, 0.02)], [(0.058, 0.032), (0.044, 0.022), (0.010, 0.008)], band=0, radial_seg=8)
        # Keen cunning yellow eyes + small fangs
        mb.add_ellipsoid((side * 0.085, 1.25, 0.32), (0.034, 0.030, 0.028), band=2, seg_u=12, seg_v=8, eye_front_uv=True)
        mb.add_tube([(side * 0.048, 1.12, 0.48), (side * 0.048, 1.06, 0.49)], [0.014, 0.004], band=2, radial_seg=5)

        # Wiry crouched arms
        hand_pt = (-0.30, 0.68, 0.36) if side < 0 else (0.32, 0.72, 0.32)
        mb.add_tube([(side * 0.22, 0.90, 0.08), (side * 0.34, 0.74, 0.18), hand_pt], [0.072, 0.058, 0.048], band=0, radial_seg=9)

        # Agile digitigrade canine-hind legs planted solidly at Y = 0
        mb.add_tube(
            [(side * 0.13, 0.50, 0.0), (side * 0.15, 0.32, 0.10), (side * 0.15, 0.15, -0.05), (side * 0.15, 0.03, 0.04)],
            [0.095, 0.075, 0.055, 0.058], band=0, radial_seg=10,
        )
        mb.add_ellipsoid((side * 0.15, 0.03, 0.08), (0.065, 0.035, 0.095), band=0, seg_u=10, seg_v=6)

    # Jagged Rusty Cave Dagger in right hand (-X)
    mb.add_tube([(-0.30, 0.64, 0.34), (-0.30, 0.76, 0.42)], [0.022, 0.024], band=1, radial_seg=7)
    mb.add_ellipsoid((-0.30, 0.76, 0.42), (0.072, 0.022, 0.024), band=3, seg_u=10, seg_v=6)
    mb.add_tube([(-0.30, 0.77, 0.43), (-0.28, 0.88, 0.66), (-0.30, 0.96, 0.84)], [(0.014, 0.046), (0.012, 0.038), (0.004, 0.008)], band=3, radial_seg=7)

    # Crude Round Wooden Buckler on left forearm (+X)
    mb.add_ellipsoid((0.36, 0.74, 0.38), (0.055, 0.22, 0.22), band=1, seg_u=16, seg_v=12, rot_xyz=(0.0, 0.38, 0.0))
    mb.add_ellipsoid((0.39, 0.74, 0.42), (0.052, 0.075, 0.075), band=3, seg_u=12, seg_v=8, rot_xyz=(0.0, 0.38, 0.0))

    mb.export_glb(out_path, tex, normal_scale=1.18)


def gen_yeek(out_path: Path):
    """Authentic Angband Timid Cave Yeek (Blue Yeek, Master Yeek, Boldor, Orfax):
    diminutive strange furry hunchbacked humanoid with oversized nervous drooping ears,
    pointed mole/shrew-like snout, wide anxious eyes, tattered hooded cave rags, and gnarled stick."""
    tex = make_pbr_atlas_pngs([
        ((0.40, 0.56, 0.74), (0.20, 0.32, 0.48), "fur",    0.78, 0.0,  3.2),  # 0: Shaggy yeek pelt (tintable: blue/brown/black)
        ((0.42, 0.34, 0.24), (0.24, 0.18, 0.12), "mottle", 0.84, 0.0,  2.8),  # 1: Patched tattered cave rags & gnarled stick
        ((0.98, 0.94, 0.58), (0.14, 0.12, 0.08), "eye",    0.05, 0.0,  1.6),  # 2: Wide anxious nocturnal eyes
        ((0.72, 0.54, 0.50), (0.48, 0.34, 0.32), "mottle", 0.62, 0.0,  2.0),  # 3: Pinkish twitchy snout tip & paw pads
    ])
    mb = MeshBuilder(4)

    # Small timid hunched furry body wrapped in tattered cave poncho/rags
    mb.add_ellipsoid((0.0, 0.62, 0.02), (0.24, 0.26, 0.22), band=1, seg_u=20, seg_v=14, rot_xyz=(0.30, 0.0, 0.0))
    mb.add_ellipsoid((0.0, 0.42, -0.02), (0.22, 0.16, 0.20), band=1, seg_u=18, seg_v=12)
    # Tattered poncho hem flaps
    for k in range(6):
        ang = (k / 6.0) * 2.0 * math.pi + 0.3
        ca, sa = math.cos(ang), math.sin(ang)
        mb.add_tube([(ca * 0.20, 0.52, sa * 0.18), (ca * 0.24, 0.28, sa * 0.22)], [(0.075, 0.025), (0.045, 0.015)], band=1, radial_seg=6)

    # Expressive furry Yeek head with pointed shrew-like twitching nose (+Z)
    mb.add_ellipsoid((0.0, 0.96, 0.12), (0.19, 0.18, 0.19), band=0, seg_u=22, seg_v=16)
    mb.add_tube([(0.0, 0.92, 0.24), (0.0, 0.89, 0.38), (0.0, 0.88, 0.47)], [0.095, 0.062, 0.032], band=0, radial_seg=10)
    mb.add_ellipsoid((0.0, 0.88, 0.48), (0.036, 0.032, 0.032), band=3, seg_u=10, seg_v=8)  # Twitchy pink nose

    for side in (-1.0, 1.0):
        # Iconic huge oversized bat/goblin-like drooping twitchy Yeek ears!
        mb.add_tube(
            [(side * 0.16, 1.00, 0.10), (side * 0.36, 1.04, 0.04), (side * 0.50, 0.92, -0.02)],
            [(0.068, 0.030), (0.056, 0.022), (0.014, 0.008)], band=0, radial_seg=8,
        )
        # Wide nervous nocturnal eyes
        mb.add_ellipsoid((side * 0.088, 1.00, 0.27), (0.046, 0.044, 0.036), band=2, seg_u=14, seg_v=10, eye_front_uv=True)

        # Skinny hunched arms clutching a gnarled cave-stick
        hand_pt = (-0.28, 0.54, 0.34) if side < 0 else (0.26, 0.58, 0.30)
        mb.add_tube([(side * 0.22, 0.72, 0.06), (side * 0.32, 0.60, 0.18), hand_pt], [0.065, 0.052, 0.044], band=0, radial_seg=9)
        mb.add_ellipsoid((hand_pt[0], hand_pt[1], hand_pt[2] + 0.02), (0.048, 0.044, 0.054), band=3, seg_u=10, seg_v=8)

        # Small bowed furry legs & oversized webbed cave feet at Y = 0
        mb.add_tube([(side * 0.12, 0.38, 0.0), (side * 0.15, 0.20, 0.04), (side * 0.14, 0.03, 0.04)], [0.085, 0.068, 0.055], band=0, radial_seg=10)
        mb.add_ellipsoid((side * 0.14, 0.03, 0.10), (0.072, 0.036, 0.115), band=3, seg_u=10, seg_v=6)

    # Knobby gnarled cave-stick / club in right hand (-X)
    mb.add_tube([(-0.28, 0.04, 0.30), (-0.28, 0.56, 0.35), (-0.32, 1.08, 0.42), (-0.26, 1.24, 0.46)], [0.026, 0.030, 0.036, 0.048], band=1, radial_seg=8)

    mb.export_glb(out_path, tex, normal_scale=1.18)


def gen_vampire(out_path: Path):
    """Sculpted Aristocratic Gothic Vampire Lord (Vampire, Master/Elder/Lord Vampire, Thuringwethil):
    tall regal pale-skinned undead noble with swept-back dark hair, burning crimson eyes & white
    fangs, tailored dark gothic longcoat with silver trim, dramatic high-collared billowing
    black-and-crimson velvet cloak, raised predatory claw hand, and slender silver rapier."""
    tex = make_pbr_atlas_pngs([
        ((0.14, 0.12, 0.18), (0.36, 0.06, 0.10), "mottle", 0.58, 0.10, 2.8),  # 0: Gothic coat & outer cloak (tintable)
        ((0.56, 0.05, 0.08), (0.24, 0.02, 0.04), "mottle", 0.62, 0.04, 2.4),  # 1: Deep crimson velvet cloak lining & high collar
        ((0.88, 0.85, 0.84), (0.64, 0.60, 0.62), "mottle", 0.44, 0.0,  1.8),  # 2: Aristocratic deathly-pale skin & fangs
        ((0.98, 0.10, 0.10), (0.58, 0.02, 0.04), "eye",    0.05, 0.06, 1.6),  # 3: Burning crimson predator eyes
        ((0.78, 0.82, 0.88), (0.42, 0.46, 0.54), "chitin", 0.18, 0.90, 2.2),  # 4: Polished silver rapier & gothic clasps
    ])
    mb = MeshBuilder(5)

    # Tall regal slender gothic silhouette: tailored longcoat, belted waist & high boots
    for side in (-1.0, 1.0):
        mb.add_tube([(side * 0.14, 0.94, 0.0), (side * 0.15, 0.48, 0.02), (side * 0.15, 0.06, 0.02)], [0.115, 0.095, 0.082], band=0, radial_seg=10)
        mb.add_ellipsoid((side * 0.15, 0.05, 0.09), (0.082, 0.055, 0.15), band=0, seg_u=12, seg_v=8)

    # Tailored gothic longcoat torso + crimson waistcoat cravat + flared coat-tails
    mb.add_ellipsoid((0.0, 1.38, 0.02), (0.28, 0.34, 0.20), band=0, seg_u=22, seg_v=16)
    mb.add_ellipsoid((0.0, 1.40, 0.18), (0.13, 0.24, 0.07), band=1, seg_u=16, seg_v=12)  # Crimson waistcoat
    mb.add_ellipsoid((0.0, 1.56, 0.21), (0.065, 0.09, 0.04), band=2, seg_u=12, seg_v=8)  # Pale silk cravat
    mb.add_ellipsoid((0.0, 1.02, 0.00), (0.24, 0.12, 0.18), band=0, seg_u=18, seg_v=10)  # Belted waist
    # Flared aristocratic longcoat panels
    for side in (-1.0, 1.0):
        mb.add_tube([(side * 0.18, 1.00, 0.06), (side * 0.24, 0.64, 0.04), (side * 0.28, 0.30, -0.02)], [(0.14, 0.06), (0.17, 0.06), (0.19, 0.04)], band=0, radial_seg=8)

    # Iconic Dramatic High-Collared Billowing Vampire Cloak!
    # Sweeping upturned bat-wing collar flaring high behind the pale head
    collar_rows = []
    for ir in range(4):
        fr = ir / 3.0
        row = []
        for ic in range(7):
            fc = (ic / 6.0) * 2.0 - 1.0
            ang = fc * math.pi * 0.62
            rad = 0.20 + fr * 0.16
            cx = math.sin(ang) * rad
            cz = -math.cos(ang) * rad * 0.85 + 0.04
            cy = 1.62 + fr * (0.40 - abs(fc) * 0.12)
            row.append((cx, cy, cz))
        collar_rows.append(row)
    mb.add_wing_panel(collar_rows, thickness=0.036, band=1)

    # Wide billowing floor-length gothic cloak sweeping dramatically out behind shoulders
    cloak_rows = []
    for ir in range(5):
        fr = ir / 4.0
        row = []
        for ic in range(7):
            fc = (ic / 6.0) * 2.0 - 1.0
            cx = fc * (0.36 + fr * 0.54)
            cy = 1.66 - fr * 1.56 + math.sin(ic * 1.8) * 0.05 * fr
            cz = -0.18 - fr * 0.42 - (1.0 - fc * fc) * 0.14 * fr
            row.append((cx, cy, cz))
        cloak_rows.append(row)
    mb.add_wing_panel(cloak_rows, thickness=0.040, band=0)

    # Pale chiseled noble head, swept-back widow's-peak dark hair, burning crimson eyes & fangs (+Z)
    mb.add_tube([(0.0, 1.66, 0.04), (0.0, 1.78, 0.06)], [0.085, 0.078], band=2, radial_seg=12)
    mb.add_ellipsoid((0.0, 1.90, 0.08), (0.145, 0.185, 0.160), band=2, seg_u=22, seg_v=16)
    mb.add_ellipsoid((0.0, 1.76, 0.16), (0.075, 0.070, 0.080), band=2, seg_u=14, seg_v=10)  # Angular chin
    mb.add_ellipsoid((0.0, 1.98, 0.04), (0.160, 0.135, 0.175), band=0, seg_u=20, seg_v=14)  # Swept-back dark hair
    mb.add_tube([(0.0, 2.00, 0.18), (0.0, 1.95, 0.22)], [0.05, 0.015], band=0, radial_seg=6) # Widow's peak

    for side in (-1.0, 1.0):
        # Burning crimson predator eyes + sharp white vampire fangs + pointed aristocratic ears
        mb.add_ellipsoid((side * 0.058, 1.92, 0.225), (0.026, 0.018, 0.018), band=3, seg_u=10, seg_v=8)
        mb.add_tube([(side * 0.036, 1.81, 0.228), (side * 0.036, 1.76, 0.232)], [0.010, 0.003], band=2, radial_seg=5)
        mb.add_tube([(side * 0.14, 1.90, 0.08), (side * 0.20, 1.95, 0.04)], [0.028, 0.008], band=2, radial_seg=6)
        # Silver cloak shoulder clasps
        mb.add_ellipsoid((side * 0.24, 1.62, 0.16), (0.055, 0.055, 0.035), band=4, seg_u=10, seg_v=8)

        # Tailored sleeves: left hand (+X) raised in predatory claw gesture, right (-X) gripping rapier
        if side > 0:
            mb.add_tube([(0.30, 1.56, 0.02), (0.46, 1.38, 0.24), (0.36, 1.50, 0.52)], [0.095, 0.082, 0.065], band=0, radial_seg=10)
            mb.add_ellipsoid((0.36, 1.50, 0.55), (0.055, 0.050, 0.068), band=2, seg_u=10, seg_v=8)
            for ci in (-1, 0, 1):
                mb.add_tube([(0.36 + ci * 0.025, 1.50, 0.60), (0.36 + ci * 0.042, 1.46, 0.72)], [0.014, 0.003], band=2, radial_seg=5)
        else:
            mb.add_tube([(-0.30, 1.56, 0.02), (-0.48, 1.28, 0.18), (-0.42, 1.22, 0.48)], [0.095, 0.082, 0.065], band=0, radial_seg=10)
            mb.add_ellipsoid((-0.42, 1.22, 0.50), (0.056, 0.052, 0.066), band=2, seg_u=10, seg_v=8)

    # Slender Ornate Silver Rapier extended menacingly forward in right hand (-X)!
    mb.add_tube([(-0.42, 1.20, 0.42), (-0.42, 1.24, 0.56)], [0.022, 0.024], band=1, radial_seg=8)
    mb.add_ellipsoid((-0.42, 1.24, 0.58), (0.085, 0.085, 0.055), band=4, seg_u=12, seg_v=8)  # Swept cup-hilt guard
    mb.add_tube([(-0.42, 1.24, 0.60), (-0.40, 1.34, 1.18), (-0.38, 1.42, 1.62)], [0.024, 0.015, 0.005], band=4, radial_seg=7)

    mb.export_glb(out_path, tex, normal_scale=1.16)


def gen_mind_flayer(out_path: Path):
    """Iconic D&D Mind Flayer / Illithid: tall slender psionic aberration in high-collared ornate
    dark-violet robes, glistening mauve-purple bulbous octopus head, milky-white pupil-less glowing
    eyes, 4 sinuous curling facial tentacles draping over chest, and spindly psionic hands."""
    tex = make_pbr_atlas_pngs([
        ((0.48, 0.30, 0.56), (0.28, 0.15, 0.36), "bubbles", 0.24, 0.04, 3.0),  # 0: Slimy mauve-purple Illithid skin & tentacles (tintable)
        ((0.16, 0.10, 0.26), (0.07, 0.04, 0.13), "mottle",  0.64, 0.10, 2.8),  # 1: High-collared ornate deep-violet robes
        ((0.96, 0.98, 1.00), (0.72, 0.88, 1.00), "bubbles", 0.04, 0.10, 1.2),  # 2: Glowing pupil-less milky-white eyes
        ((0.66, 0.52, 0.78), (0.34, 0.22, 0.48), "rings",   0.26, 0.76, 2.4),  # 3: Silver-violet eldritch robe trim & sash
    ])
    mb = MeshBuilder(4)

    # Tall sleek flared Illithid sorcerer robes reaching floor
    robe_pts = [
        (0.00, 0.04, -0.04),
        (0.00, 0.54, -0.02),
        (0.00, 1.04,  0.00),
        (0.00, 1.44,  0.02),
        (0.00, 1.72,  0.02),
    ]
    robe_rads = [(0.42, 0.34), (0.32, 0.26), (0.22, 0.19), (0.32, 0.22), (0.20, 0.18)]
    mb.add_tube(robe_pts, robe_rads, band=1, radial_seg=22)
    # Ornate eldritch vertical sash & waist girdle
    mb.add_tube([(0.0, 1.56, 0.22), (0.0, 1.02, 0.20), (0.0, 0.20, 0.30)], [(0.08, 0.024), (0.085, 0.024), (0.10, 0.020)], band=3, radial_seg=8)
    mb.add_ellipsoid((0.0, 1.04, 0.00), (0.25, 0.08, 0.22), band=3, seg_u=18, seg_v=8)

    # Dramatic High Flared Alien Collar framing the octopus head!
    collar_rows = []
    for ir in range(4):
        fr = ir / 3.0
        row = []
        for ic in range(7):
            fc = (ic / 6.0) * 2.0 - 1.0
            ang = fc * math.pi * 0.65
            rad = 0.22 + fr * 0.22
            cx = math.sin(ang) * rad
            cz = -math.cos(ang) * rad * 0.85 + 0.02
            cy = 1.66 + fr * (0.48 - abs(fc) * 0.14)
            row.append((cx, cy, cz))
        collar_rows.append(row)
    mb.add_wing_panel(collar_rows, thickness=0.040, band=1)

    # Iconic Bulbous Smooth Cephalopod / Octopus Head (+Z)
    mb.add_tube([(0.0, 1.70, 0.04), (0.0, 1.84, 0.08)], [0.095, 0.088], band=0, radial_seg=12)
    mb.add_ellipsoid((0.0, 2.00, 0.08), (0.22, 0.24, 0.26), band=0, seg_u=24, seg_v=18)   # Bulbous cranial dome
    mb.add_ellipsoid((0.0, 2.08, -0.08), (0.20, 0.19, 0.22), band=0, seg_u=20, seg_v=14)  # Elongated rear octopus mantle
    mb.add_ellipsoid((0.0, 1.84, 0.20), (0.14, 0.13, 0.15), band=0, seg_u=18, seg_v=12)   # Lower face & beak base

    # 4 Unmistakable Long Sinuous Curling Facial Tentacles hanging & writhing forward!
    tentacle_specs = [
        (-0.085, 0.30, (-0.12, 1.72, 0.36), (-0.20, 1.50, 0.44), (-0.16, 1.24, 0.40), (-0.26, 1.12, 0.54)),
        (-0.032, 0.32, (-0.05, 1.70, 0.39), (-0.08, 1.44, 0.50), (-0.02, 1.18, 0.46), (-0.10, 1.04, 0.58)),
        ( 0.032, 0.32, ( 0.05, 1.70, 0.39), ( 0.10, 1.46, 0.48), ( 0.04, 1.20, 0.44), ( 0.12, 1.06, 0.56)),
        ( 0.085, 0.30, ( 0.13, 1.72, 0.36), ( 0.22, 1.52, 0.42), ( 0.18, 1.26, 0.38), ( 0.28, 1.14, 0.52)),
    ]
    for tx, tz, p1, p2, p3, p4 in tentacle_specs:
        mb.add_tube([(tx, 1.82, tz), p1, p2, p3, p4], [0.048, 0.042, 0.034, 0.024, 0.010], band=0, radial_seg=9)

    for side in (-1.0, 1.0):
        # Solid Glowing Milky-White Pupil-less Alien Eyes!
        mb.add_ellipsoid((side * 0.11, 1.97, 0.29), (0.048, 0.036, 0.034), band=2, seg_u=14, seg_v=10)
        # Sharp flared alien robe shoulder fins
        mb.add_ellipsoid((side * 0.36, 1.66, 0.02), (0.18, 0.10, 0.20), band=3, seg_u=14, seg_v=8, rot_xyz=(0.0, 0.0, side * 0.32))
        # Wide flowing sleeves + spindly long 3-fingered mauve psionic hands raised forward!
        mb.add_tube(
            [(side * 0.32, 1.56, 0.04), (side * 0.48, 1.38, 0.28), (side * 0.32, 1.46, 0.62)],
            [(0.095, 0.14), (0.085, 0.18), (0.048, 0.055)], band=1, radial_seg=10,
        )
        mb.add_ellipsoid((side * 0.32, 1.46, 0.65), (0.050, 0.044, 0.068), band=0, seg_u=10, seg_v=8)
        for fi in (-1, 0, 1):
            mb.add_tube(
                [(side * 0.32 + fi * 0.024, 1.46, 0.70), (side * 0.32 + fi * 0.045, 1.44 + (0.03 if fi == 0 else -0.02), 0.90)],
                [0.015, 0.004], band=0, radial_seg=6,
            )

    mb.export_glb(out_path, tex, normal_scale=1.18)


def gen_quylthulg(out_path: Path):
    """Authentic Angband Quylthulg (10 species: Quylthulg, Nexus/Rotting/Demonic/Draconic/Emperor):
    'a huge seething mass of flesh with rudimentary intelligence' — wide, undulating, stationary
    bulbous fleshy eldritch mound covered in tumorous pulsing lobes, 3 toothy gaping maws,
    writhing meaty summoning tendrils, and glowing arcane rift-orbs."""
    tex = make_pbr_atlas_pngs([
        ((0.76, 0.46, 0.48), (0.44, 0.18, 0.24), "bubbles", 0.26, 0.04, 3.8),  # 0: Seething pulsing fleshy mass (tintable)
        ((0.26, 0.06, 0.10), (0.56, 0.12, 0.18), "mottle",  0.34, 0.0,  2.8),  # 1: Gaping dark crimson maws & flesh crevices
        ((0.94, 0.88, 0.72), (0.64, 0.56, 0.42), "rings",   0.28, 0.04, 2.2),  # 2: Jagged bone fangs ringing the maws
        ((0.88, 0.38, 1.00), (0.32, 0.94, 1.00), "bubbles", 0.04, 0.12, 1.4),  # 3: Glowing arcane summoning rift-orbs
    ])
    mb = MeshBuilder(4)

    # Undulating wide seething fleshy base dome resting heavily on Y=0
    def flesh_deform(x, y, z, fu, fv):
        lobe = 1.0 + 0.14 * math.sin(fu * math.pi * 8.0 + fv * math.pi * 4.0) + 0.08 * math.cos(fu * math.pi * 14.0 - fv * math.pi * 6.0)
        flat_bot = y * 0.42 if y < 0.0 else y
        return (x * lobe, flat_bot, z * lobe)

    mb.add_ellipsoid((0.0, 0.52, 0.0), (0.84, 0.72, 0.82), band=0, seg_u=32, seg_v=22, deform_fn=flesh_deform)

    # Tumorous clustered organic flesh lobes boiling across the mound
    lobes = [
        (-0.46, 0.44,  0.42, 0.34, 0.30, 0.32),
        ( 0.48, 0.42,  0.38, 0.36, 0.28, 0.34),
        (-0.52, 0.36, -0.34, 0.38, 0.28, 0.36),
        ( 0.46, 0.40, -0.40, 0.36, 0.32, 0.34),
        ( 0.04, 0.96, -0.10, 0.42, 0.34, 0.40),
        (-0.30, 0.84,  0.20, 0.28, 0.24, 0.26),
        ( 0.32, 0.82,  0.18, 0.26, 0.24, 0.26),
        ( 0.00, 0.30,  0.66, 0.32, 0.22, 0.26),
    ]
    for lx, ly, lz, rx, ry, rz in lobes:
        mb.add_ellipsoid((lx, ly, lz), (rx, ry, rz), band=0, seg_u=18, seg_v=14)

    # 3 Gaping Toothy Maws (central front + two side-upper maws) ringed with jagged ivory teeth
    for mx, my, mz, mr in ((0.0, 0.58, 0.74, 0.22), (-0.48, 0.68, 0.44, 0.15), (0.48, 0.66, 0.44, 0.15)):
        mb.add_ellipsoid((mx, my, mz), (mr, mr * 0.78, mr * 0.48), band=1, seg_u=16, seg_v=10)
        for ti in range(8):
            ang = (ti / 8.0) * 2.0 * math.pi
            tx = mx + math.cos(ang) * mr * 0.85
            ty = my + math.sin(ang) * mr * 0.65
            mb.add_tube([(tx, ty, mz + 0.04), (mx + math.cos(ang) * mr * 0.35, my + math.sin(ang) * mr * 0.25, mz + 0.10)], [0.026, 0.006], band=2, radial_seg=5)

    # 8 Writhing Meaty Summoning Tendrils & Pulsing Arcane Rift-Orbs bursting from the flesh
    for k in range(8):
        ang = (k / 8.0) * 2.0 * math.pi + 0.35
        ca, sa = math.cos(ang), math.sin(ang)
        h_tip = 1.24 + (k % 3) * 0.22
        mb.add_tube(
            [
                (ca * 0.46, 0.68, sa * 0.46),
                (ca * 0.72, 0.96, sa * 0.72),
                (ca * 0.88, h_tip, sa * 0.88),
            ],
            [0.095, 0.064, 0.022], band=0, radial_seg=8,
        )
        if k % 2 == 0:
            mb.add_ellipsoid((ca * 0.52, 0.86 + (k % 3) * 0.10, sa * 0.52), (0.095, 0.095, 0.095), band=3, seg_u=12, seg_v=10)

    mb.export_glb(out_path, tex, normal_scale=1.24)


def gen_basilisk(out_path: Path):
    """Authentic D&D Monster Manual 8-Legged Basilisk (Basilisk, Greater Basilisk):
    heavy low-slung dark-scaled reptilian horror with bristling crest of sharp dorsal bone-spines,
    powerful stone-crushing jaws, glowing toxic-emerald petrifying eyes, thick sweeping tail,
    and 8 splayed clawed climbing legs."""
    tex = make_pbr_atlas_pngs([
        ((0.30, 0.36, 0.28), (0.14, 0.18, 0.13), "scales", 0.42, 0.10, 3.8),  # 0: Heavy dark pebbled basilisk scales (tintable)
        ((0.46, 0.48, 0.36), (0.28, 0.30, 0.22), "rings",  0.54, 0.04, 2.6),  # 1: Armored belly scutes
        ((0.86, 0.80, 0.64), (0.48, 0.42, 0.32), "rings",  0.30, 0.10, 2.4),  # 2: Bristling dorsal bone spines, fangs & claws
        ((0.32, 1.00, 0.22), (0.94, 1.00, 0.32), "eye",    0.04, 0.08, 1.6),  # 3: Glowing toxic-green petrifying gaze eyes!
    ])
    mb = MeshBuilder(4)

    # Heavy low-slung sprawling reptilian torso + sweeping curved tail (-Z curving +X)
    spine_pts = [
        ( 0.00, 0.56,  0.72),  # Neck base
        ( 0.00, 0.54,  0.30),  # Fore-torso
        ( 0.00, 0.52, -0.14),  # Mid-torso
        ( 0.00, 0.44, -0.56),  # Haunches
        ( 0.22, 0.34, -0.94),  # Sweeping tail base
        ( 0.54, 0.26, -1.16),  # Sweeping tail mid
        ( 0.72, 0.20, -1.04),  # Curled tail tip
    ]
    spine_rads = [(0.28, 0.24), (0.40, 0.32), (0.42, 0.34), (0.34, 0.28), (0.24, 0.20), (0.14, 0.12), (0.045, 0.045)]
    mb.add_tube(spine_pts, spine_rads, band=0, radial_seg=16)
    mb.add_ellipsoid((0.0, 0.36, 0.08), (0.34, 0.16, 0.60), band=1, seg_u=18, seg_v=10)  # Belly armor

    # Heavy armored broad stone-crushing crocodilian head & snout (+Z)
    mb.add_ellipsoid((0.0, 0.64, 0.94), (0.30, 0.24, 0.32), band=0, seg_u=20, seg_v=14)
    mb.add_tube([(0.0, 0.62, 1.10), (0.0, 0.58, 1.44)], [(0.24, 0.16), (0.16, 0.11)], band=0, radial_seg=12)  # Upper jaw
    mb.add_tube([(0.0, 0.48, 1.08), (0.0, 0.44, 1.38)], [(0.20, 0.09), (0.13, 0.07)], band=1, radial_seg=10)  # Lower jaw

    # Iconic Bristling Dorsal Crest of 10 Bold Bone Spines running from head down the curved tail!
    for si in range(10):
        fs = si / 9.0
        sz = 0.98 - fs * 1.98
        sx = max(0.0, (fs - 0.65) * 1.4) * 0.4
        sy = 0.82 - fs * 0.46
        sh = 0.34 if si < 4 else (0.26 - fs * 0.10)
        mb.add_tube([(sx, sy, sz), (sx, sy + sh, sz - 0.10)], [(0.048, 0.068), (0.010, 0.012)], band=2, radial_seg=6)

    for side in (-1.0, 1.0):
        # Blazing toxic-green petrifying gaze eyes + heavy brow horn + fangs
        mb.add_ellipsoid((side * 0.21, 0.72, 1.08), (0.068, 0.056, 0.056), band=3, seg_u=14, seg_v=10, eye_front_uv=True)
        mb.add_tube([(side * 0.21, 0.78, 0.98), (side * 0.34, 0.92, 0.84)], [0.054, 0.012], band=2, radial_seg=6)
        mb.add_tube([(side * 0.12, 0.54, 1.36), (side * 0.12, 0.45, 1.37)], [0.024, 0.005], band=2, radial_seg=5)

        # Iconic 8 Splayed Muscular Climbing Legs (4 per side!) planted solidly on Y = 0
        for li, lz in enumerate((0.52, 0.16, -0.20, -0.54)):
            knee_x = side * (0.60 + (0.05 if li in (1, 2) else 0.0))
            foot_x = side * 0.68
            mb.add_jointed_leg((side * 0.30, 0.44, lz), (knee_x, 0.38, lz + 0.06), (foot_x, 0.04, lz + 0.10), r_base=0.11, band=0, radial_seg=9)
            for ci in (-1, 0, 1):
                mb.add_tube([(foot_x, 0.04, lz + 0.10), (foot_x + side * 0.13, 0.01, lz + 0.16 + ci * 0.062)], [0.026, 0.006], band=2, radial_seg=5)

    mb.export_glb(out_path, tex, normal_scale=1.24)


def gen_vortex(out_path: Path):
    """Sculpted Dynamic Elemental Storm Vortex (28 species: Fire/Water/Cold/Energy/Plasma/Chaos
    Vortices & Elementals): multi-ribbon helical tornado funnel built from 4 interleaved twisting
    tapered wind-spirals around an incandescent spinning core + orbiting crystalline elemental shards."""
    tex = make_pbr_atlas_pngs([
        ((0.76, 0.86, 0.96), (0.34, 0.50, 0.68), "rings",   0.22, 0.14, 3.0),  # 0: Swirling helical storm ribbons (tintable)
        ((0.96, 0.98, 1.00), (0.48, 0.80, 1.00), "bubbles", 0.06, 0.20, 1.8),  # 1: Incandescent turbulent inner core & shards
    ])
    mb = MeshBuilder(2)

    # Central slender twisting energy core funnel
    core_pts = []
    core_rads = []
    for i in range(13):
        ft = i / 12.0
        ang = ft * math.pi * 3.0
        wob = 0.06 * math.sin(ft * math.pi)
        core_pts.append((math.cos(ang) * wob, 0.06 + ft * 1.98, math.sin(ang) * wob))
        r = 0.04 + (ft ** 1.25) * 0.54
        core_rads.append((r, r))
    mb.add_tube(core_pts, core_rads, band=1, radial_seg=16)

    # 4 Interleaved Dramatic Helical Swirling Wind-Ribbons spiraling upward from tip to flaring crown!
    for s_idx in range(4):
        base_ang = s_idx * (math.pi * 0.5)
        pts = []
        rads = []
        for i in range(21):
            ft = i / 20.0
            ang = base_ang + ft * math.pi * 4.4
            rad = 0.10 + (ft ** 1.15) * 0.78 + 0.06 * math.sin(ft * math.pi * 5.0)
            y = 0.10 + ft * 2.02
            pts.append((math.cos(ang) * rad, y, math.sin(ang) * rad))
            thick = (0.045 + 0.095 * math.sin(ft * math.pi * 0.88)) * (0.75 + 0.35 * ft)
            rads.append((thick, thick * 0.45))
        mb.add_tube(pts, rads, band=0, radial_seg=9)

    # Flaring swirling horizontal cloud-crown rings at top of cyclone
    for ry, rrad, rthick in ((1.92, 0.76, 0.10), (2.10, 0.88, 0.085)):
        ring = []
        for k in range(21):
            ang = (k / 20.0) * 2.0 * math.pi
            w = 1.0 + 0.09 * math.sin(ang * 5.0)
            ring.append((math.cos(ang) * rrad * w, ry + math.sin(ang * 3.0) * 0.05, math.sin(ang) * rrad * w))
        mb.add_tube(ring, rthick, band=0, radial_seg=8, cap_ends=False)

    # 10 Orbiting Sharp Crystalline / Elemental Debris Shards spinning around the funnel
    for k in range(10):
        ft = (k + 0.5) / 10.0
        ang = k * 1.95
        rad = 0.34 + ft * 0.78
        y = 0.36 + ft * 1.68
        sx, sz = math.cos(ang) * rad, math.sin(ang) * rad
        mb.add_ellipsoid((sx, y, sz), (0.055, 0.13, 0.055), band=1, seg_u=8, seg_v=6, rot_xyz=(0.5, ang, 0.7))

    mb.export_glb(out_path, tex, normal_scale=1.12)


GENERATORS = {
    "creatures/abfp_floating_eye.glb": gen_floating_eye,
    "creatures/abfp_mushroom_patch.glb": gen_mushroom_patch,
    "creatures/abfp_mold.glb": gen_fungal_mold,
    "creatures/abfp_ant.glb": gen_giant_ant,
    "creatures/abfp_centipede.glb": gen_giant_centipede,
    "creatures/abfp_worm_mass.glb": gen_worm_mass,
    "creatures/abfp_louse_beetle.glb": gen_louse_beetle,
    "creatures/abfp_slime_jelly.glb": gen_dungeon_slime,
    "creatures/abfp_frog.glb": gen_giant_frog,
    "creatures/abfp_cobra.glb": gen_reared_cobra,
    "creatures/abfp_gelatinous_cube.glb": gen_gelatinous_cube,
    "creatures/abfp_cave_spider.glb": gen_cave_spider,
    "creatures/abfp_scorpion.glb": gen_scorpion,
    "creatures/abfp_harpy.glb": gen_harpy,
    "creatures/abfp_umber_hulk.glb": gen_umber_hulk,
    "creatures/abfp_lizard.glb": gen_lizard,
    "creatures/abfp_giant_rat.glb": gen_giant_rat,
    "creatures/abfp_mouse.glb": gen_mouse,
    "creatures/abfp_bat.glb": gen_bat,
    "creatures/abfp_raven.glb": gen_raven,
    "creatures/abfp_hornet.glb": gen_hornet,
    "creatures/abfp_ape.glb": gen_ape,
    "creatures/abfp_minotaur.glb": gen_minotaur,
    "creatures/abfp_ent.glb": gen_ent,
    "creatures/abfp_naga.glb": gen_naga,
    "creatures/abfp_spirit.glb": gen_spirit,
    "creatures/abfp_beholder.glb": gen_beholder,
    "creatures/abfp_balrog.glb": gen_balrog,
    "creatures/abfp_hydra.glb": gen_hydra,
    "creatures/abfp_archlich.glb": gen_archlich,
    "creatures/abfp_morgoth.glb": gen_morgoth,
    "creatures/abfp_troll.glb": gen_troll,
    "creatures/abfp_giant.glb": gen_giant,
    "creatures/abfp_ogre.glb": gen_ogre,
    "creatures/abfp_greater_demon.glb": gen_greater_demon,
    "creatures/abfp_kobold.glb": gen_kobold,
    "creatures/abfp_yeek.glb": gen_yeek,
    "creatures/abfp_vampire.glb": gen_vampire,
    "creatures/abfp_mind_flayer.glb": gen_mind_flayer,
    "creatures/abfp_quylthulg.glb": gen_quylthulg,
    "creatures/abfp_basilisk.glb": gen_basilisk,
    "creatures/abfp_vortex.glb": gen_vortex,
}


def generate_all(raw_root: Path) -> int:
    generate_shared_organic_maps(raw_root)
    count = 0
    for rel, fn in GENERATORS.items():
        dst = raw_root / rel
        fn(dst)
        count += 1
    return count


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parent.parent
    n = generate_all(repo_root / "assets" / "raw")
    print(f"Generated {n} high-fidelity PBR Angband dungeon creature GLBs + shared organic detail maps in {repo_root / 'assets' / 'raw' / 'creatures'}")

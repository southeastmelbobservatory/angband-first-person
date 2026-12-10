#!/usr/bin/env python3
"""Generate 42 bespoke smooth-shaded full-PBR (Albedo + ORM + Normal) medieval 3D item
& first-person viewmodel GLBs covering every Angband 4.2.6 object category plus hero
wielded weapons and light sources (dagger, axe, staff, torch, phial, mace, spear,
pickaxe, bow, crossbow, sling, shield, quiver of arrows, treasure coins).

Uses Python 3 standard library only (zero external dependencies).
Output GLBs follow UE 5.8 Interchange-verified glTF 2.0 binary layout with crease-aware
smooth vertex normals and embedded 512x512 Albedo, MetallicRoughness (ORM), and
tangent-space Normal maps.
"""

import array
import json
import math
import struct
import zlib
from pathlib import Path


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def encode_rgb_png(width: int, height: int, rgb_buf: bytearray) -> bytes:
    raw = bytearray(height * (1 + width * 3))
    stride = width * 3
    dst = 0
    src = 0
    for _ in range(height):
        raw[dst] = 0
        raw[dst + 1 : dst + 1 + stride] = rgb_buf[src : src + stride]
        dst += 1 + stride
        src += stride
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=6)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )


def _hash2(x: int, y: int) -> float:
    h = math.sin(x * 127.1 + y * 311.7) * 43758.5453123
    return h - math.floor(h)


def _noise(x: float, y: float) -> float:
    ix = math.floor(x)
    iy = math.floor(y)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash2(ix, iy)
    b = _hash2(ix + 1, iy)
    c = _hash2(ix, iy + 1)
    d = _hash2(ix + 1, iy + 1)
    return (a * (1.0 - ux) + b * ux) * (1.0 - uy) + (c * (1.0 - ux) + d * ux) * uy


def _fbm(x: float, y: float) -> float:
    return (
        0.58 * _noise(x, y)
        + 0.29 * _noise(x * 2.17 + 5.1, y * 2.17 + 3.7)
        + 0.13 * _noise(x * 4.43 + 1.3, y * 4.43 + 9.2)
    )


def _clamp_u8(val: float) -> int:
    iv = int(val)
    if iv < 0:
        return 0
    if iv > 255:
        return 255
    return iv


# 4x4 = 16-swatch procedural medieval PBR atlas (512x512 Albedo + ORM + Normal)
def make_item_pbr_atlases(size: int = 512):
    """Build synchronized (albedo_png, orm_png, normal_png) bytes in a single fast pass."""
    albedo = bytearray(size * size * 3)
    orm = bytearray(size * size * 3)
    heights = array.array("f", [0.5]) * (size * size)

    inv_s = 1.0 / max(1, size - 1)
    sin = math.sin
    pi = math.pi

    for y in range(size):
        v = y * inv_s
        v4 = v * 4.0
        row = 3 if v4 >= 3.0 else int(v4)
        lv = v4 - row
        row_base = y * size
        for x in range(size):
            u = x * inv_s
            u4 = u * 4.0
            col = 3 if u4 >= 3.0 else int(u4)
            lu = u4 - col
            idx = row * 4 + col

            n = _fbm(lu * 11.0 + col * 7.3, lv * 11.0 + row * 11.1)
            d = (n - 0.5) * 26.0

            # Defaults
            r = g = b = 128.0
            ao = 0.94
            rough = 0.65
            metal = 0.0
            h = n

            # Row 0: Woods & Leathers (warm, rich, crisp directional grain — zero grey mud or blotches)
            if idx == 0:  # Rich warm chestnut / seasoned oak wood grain
                w_fib = sin((lu * 38.0 + sin(lv * 9.0 + n * 2.2) * 1.35) * pi)
                pore = sin((lu * 84.0 + n * 4.0) * pi) * 0.35
                streak = (_noise(lu * 24.0 + 1.1, lv * 5.5 + 2.3) - 0.5) * 18.0
                r = 128.0 + streak + w_fib * 16.0 + pore * 6.0
                g = 76.0 + streak * 0.65 + w_fib * 10.5 + pore * 4.0
                b = 36.0 + streak * 0.40 + w_fib * 5.5 + pore * 2.5
                rough = 0.56 - w_fib * 0.05 + (n - 0.5) * 0.05
                ao = 0.90 + w_fib * 0.06
                h = 0.5 + w_fib * 0.26 + pore * 0.14
            elif idx == 1:  # Golden amber-honey yew / hickory wood
                w_fib = sin((lu * 34.0 + sin(lv * 7.0 + n * 1.8) * 1.1) * pi)
                streak = (_noise(lu * 20.0 + 4.2, lv * 5.0 + 8.1) - 0.5) * 16.0
                r = 168.0 + streak + w_fib * 14.0
                g = 108.0 + streak * 0.72 + w_fib * 9.5
                b = 52.0 + streak * 0.45 + w_fib * 5.0
                rough = 0.54 - w_fib * 0.05
                ao = 0.92 + w_fib * 0.05
                h = 0.5 + w_fib * 0.22 + (n - 0.5) * 0.10
            elif idx == 2:  # Warm cognac-russet stitched saddle leather
                pebble = _noise(lu * 54.0 + 3.1, lv * 54.0 + 9.4)
                stitch = 1.0 if (abs(lu - 0.12) < 0.016 or abs(lu - 0.88) < 0.016) and (int(lv * 28) % 2 == 0) else 0.0
                r = 136.0 + (n - 0.5) * 12.0 + (pebble - 0.5) * 14.0 + stitch * 68.0
                g = 70.0 + (n - 0.5) * 8.0 + (pebble - 0.5) * 9.0 + stitch * 60.0
                b = 32.0 + (n - 0.5) * 5.0 + (pebble - 0.5) * 5.0 + stitch * 44.0
                rough = 0.54 + (pebble - 0.5) * 0.12
                ao = 0.90 + pebble * 0.08
                h = 0.46 + pebble * 0.24 + stitch * 0.26
            elif idx == 3:  # Deep warm mahogany cord-wrapped grip leather
                rib = sin((lu * 12.0 + lv * 16.0) * pi)
                pebble = _noise(lu * 48.0 + 1.7, lv * 48.0 + 6.2)
                r = 76.0 + (n - 0.5) * 8.0 + rib * 10.0 + (pebble - 0.5) * 8.0
                g = 44.0 + (n - 0.5) * 6.0 + rib * 6.5 + (pebble - 0.5) * 5.5
                b = 24.0 + (n - 0.5) * 4.0 + rib * 4.0 + (pebble - 0.5) * 4.0
                rough = 0.58 - rib * 0.08 + (pebble - 0.5) * 0.08
                ao = 0.86 + rib * 0.10
                h = 0.5 + rib * 0.30 + (pebble - 0.5) * 0.14

            # Row 1: Metals (sleek hand-forged linear luster — smooth specular flow, zero zebra normal ripples)
            elif idx == 4:  # Hand-forged polished weapon steel / armor plate
                grain = (_noise(lu * 14.0 + 2.0, lv * 4.5 + 4.0) - 0.5) * 11.0
                micro = (_noise(lu * 28.0 + 7.1, lv * 9.0 + 1.3) - 0.5) * 5.0
                r = 188.0 + grain + micro
                g = 196.0 + grain + micro
                b = 210.0 + grain + micro
                rough = 0.22 + (n - 0.5) * 0.06
                metal = 0.94
                ao = 0.96 + (n - 0.5) * 0.04
                h = 0.5 + (n - 0.5) * 0.016 + micro * 0.0012
            elif idx == 5:  # Cool oil-quenched dark wrought iron
                hammer = (_noise(lu * 18.0 + 6.0, lv * 18.0 + 1.5) - 0.5) * 14.0
                r = 76.0 + hammer * 0.55 + (n - 0.5) * 8.0
                g = 82.0 + hammer * 0.55 + (n - 0.5) * 8.0
                b = 94.0 + hammer * 0.60 + (n - 0.5) * 8.0
                rough = 0.36 + (n - 0.5) * 0.09
                metal = 0.88
                ao = 0.92 + (n - 0.5) * 0.06
                h = 0.5 + hammer * 0.0032 + (n - 0.5) * 0.018
            elif idx == 6:  # Royal burnished antique brass / gold
                sheen = (_noise(lu * 10.0 + 3.2, lv * 6.0 + 5.7) - 0.5) * 12.0
                r = 224.0 + (n - 0.5) * 8.0 + sheen
                g = 174.0 + (n - 0.5) * 7.0 + sheen * 0.72
                b = 64.0 + (n - 0.5) * 5.0 + sheen * 0.28
                rough = 0.21 + (n - 0.5) * 0.06
                metal = 0.94
                ao = 0.96 + (n - 0.5) * 0.04
                h = 0.5 + (n - 0.5) * 0.012
            elif idx == 7:  # Mirror-polished elven silver / mithril
                polish = (_noise(lu * 12.0 + 8.4, lv * 5.0 + 2.1) - 0.5) * 9.0
                r = 216.0 + (n - 0.5) * 6.0 + polish
                g = 228.0 + (n - 0.5) * 6.0 + polish
                b = 244.0 + (n - 0.5) * 5.0 + polish
                rough = 0.14 + (n - 0.5) * 0.04
                metal = 0.97
                ao = 0.98
                h = 0.5 + (n - 0.5) * 0.009

            # Row 2: Fabrics, Scales & Aged Parchment
            elif idx == 8:  # Woven forest-emerald wool cloak cloth
                weave = 1.0 if ((int(lu * 44) + int(lv * 44)) % 2 == 0) else -1.0
                r = 34.0 + d * 0.55 + weave * 5.0
                g = 68.0 + d * 0.65 + weave * 6.0
                b = 42.0 + d * 0.50 + weave * 4.0
                rough = 0.88 + weave * 0.03
                ao = 0.90 + weave * 0.04
                h = 0.5 + weave * 0.16 + (n - 0.5) * 0.15
            elif idx == 9:  # Crimson cap / oxblood cloth with organic cream spots
                spots = (
                    (lu - 0.30) ** 2 + (lv - 0.35) ** 2 < 0.014
                    or (lu - 0.70) ** 2 + (lv - 0.65) ** 2 < 0.017
                    or (lu - 0.65) ** 2 + (lv - 0.25) ** 2 < 0.011
                )
                if spots:
                    r, g, b = 208.0 + d * 0.4, 194.0 + d * 0.4, 166.0 + d * 0.3
                    rough = 0.76
                    h = 0.68
                else:
                    r = 148.0 + d * 0.85
                    g = 28.0 + d * 0.35
                    b = 24.0 + d * 0.35
                    rough = 0.72
                    h = 0.48 + (n - 0.5) * 0.18
            elif idx == 10:  # Interlocking crimson-bronze dragon scale mail
                srow = int(lv * 7.0)
                sx = (lu * 7.0 + (0.5 if (srow & 1) else 0.0)) % 1.0
                sy = (lv * 7.0) % 1.0
                dist2 = (sx - 0.5) ** 2 + (sy - 0.22) ** 2
                edge = 1.0 if dist2 > 0.36 else 0.0
                sc = 0.58 if edge else 1.0
                r = (142.0 + d * 0.8) * sc
                g = (32.0 + d * 0.35) * sc
                b = (24.0 + d * 0.30) * sc
                rough = 0.34 + edge * 0.24
                metal = 0.52 * (1.0 - edge * 0.5)
                ao = 0.62 if edge else 0.96
                h = 0.22 if edge else (0.78 - dist2 * 0.6)
            elif idx == 11:  # Aged warm parchment / hemp cord / mushroom stem (non-blowout)
                fiber = sin((lu * 30.0 + n * 4.0) * pi) * 4.0
                r = 184.0 + d * 0.6 + fiber
                g = 166.0 + d * 0.55 + fiber * 0.85
                b = 132.0 + d * 0.45 + fiber * 0.65
                rough = 0.84 + (n - 0.5) * 0.08
                ao = 0.92
                h = 0.5 + fiber * 0.02 + (n - 0.5) * 0.18

            # Row 3: Embers & Deep Faceted Gems / Alchemical Glass
            elif idx == 12:  # Glowing charcoal-orange brazier coal bed (smoldering embers)
                crack = 1.0 if n > 0.54 else 0.0
                if crack:
                    glow = (n - 0.54) / 0.46
                    r = 215.0 + glow * 40.0
                    g = 72.0 + glow * 110.0
                    b = 14.0 + glow * 26.0
                else:
                    r = 38.0 + n * 34.0
                    g = 24.0 + n * 18.0
                    b = 20.0 + n * 12.0
                rough = 0.86
                h = 0.35 + n * 0.45
            elif idx == 13:  # Deep faceted starlight sapphire crystal
                facet = sin((lu * 12.0 + lv * 10.0) * pi) * 14.0
                r = 76.0 + d * 0.5 + facet * 0.6
                g = 152.0 + d * 0.55 + facet * 0.8
                b = 232.0 + d * 0.35 + facet * 0.5
                rough = 0.11
                metal = 0.14
                h = 0.5 + facet * 0.012
            elif idx == 14:  # Deep translucent alchemical emerald glass/elixir
                facet = sin((lu * 10.0 - lv * 12.0) * pi) * 12.0
                r = 26.0 + d * 0.4 + facet * 0.4
                g = 156.0 + d * 0.7 + facet * 0.8
                b = 76.0 + d * 0.5 + facet * 0.5
                rough = 0.10
                metal = 0.10
                h = 0.5 + facet * 0.010
            else:  # idx == 15: Deep crimson ruby / garnet gem
                facet = sin((lu * 12.0 + lv * 12.0) * pi) * 14.0
                r = 178.0 + d * 0.65 + facet * 0.8
                g = 24.0 + d * 0.30 + facet * 0.25
                b = 38.0 + d * 0.35 + facet * 0.35
                rough = 0.10
                metal = 0.14
                h = 0.5 + facet * 0.012

            pidx = (row_base + x) * 3
            albedo[pidx] = _clamp_u8(r)
            albedo[pidx + 1] = _clamp_u8(g)
            albedo[pidx + 2] = _clamp_u8(b)

            orm[pidx] = _clamp_u8(ao * 255.0)
            orm[pidx + 1] = _clamp_u8(rough * 255.0)
            orm[pidx + 2] = _clamp_u8(metal * 255.0)

            heights[row_base + x] = h

    # Compute tangent-space OpenGL normal map via Sobel gradients (respecting 4x4 swatch borders)
    normal = bytearray(size * size * 3)
    cell_px = size // 4
    strength = 2.6
    for y in range(size):
        row_cell = y // cell_px
        y0 = max(row_cell * cell_px, y - 1)
        y1 = min((row_cell + 1) * cell_px - 1, y + 1)
        r0 = y0 * size
        rm = y * size
        r1 = y1 * size
        for x in range(size):
            col_cell = x // cell_px
            x0 = max(col_cell * cell_px, x - 1)
            x1 = min((col_cell + 1) * cell_px - 1, x + 1)
            h_l = heights[rm + x0]
            h_r = heights[rm + x1]
            h_u = heights[r0 + x]
            h_d = heights[r1 + x]
            dx = (h_l - h_r) * strength
            dy = (h_u - h_d) * strength
            dz = 1.0
            inv_len = 1.0 / math.sqrt(dx * dx + dy * dy + dz * dz)
            pidx = (rm + x) * 3
            normal[pidx] = _clamp_u8((dx * inv_len * 0.5 + 0.5) * 255.0)
            normal[pidx + 1] = _clamp_u8((dy * inv_len * 0.5 + 0.5) * 255.0)
            normal[pidx + 2] = _clamp_u8((dz * inv_len * 0.5 + 0.5) * 255.0)

    return (
        encode_rgb_png(size, size, albedo),
        encode_rgb_png(size, size, orm),
        encode_rgb_png(size, size, normal),
    )


def uv_cell(idx: int):
    col = idx % 4
    row = idx // 4
    pad = 0.025
    return (col * 0.25 + pad, row * 0.25 + pad, (col + 1) * 0.25 - pad, (row + 1) * 0.25 - pad)


UV_OAK = uv_cell(0)
UV_YEW = uv_cell(1)
UV_LEATHER = uv_cell(2)
UV_DARK_LEATHER = uv_cell(3)
UV_STEEL = uv_cell(4)
UV_IRON = uv_cell(5)
UV_GOLD = uv_cell(6)
UV_MITHRIL = uv_cell(7)
UV_CLOAK = uv_cell(8)
UV_MUSH_CAP = uv_cell(9)
UV_DRAGON = uv_cell(10)
UV_CREAM = uv_cell(11)
UV_FLAME = uv_cell(12)
UV_STARLIGHT = uv_cell(13)
UV_EMERALD = uv_cell(14)
UV_RUBY = uv_cell(15)


class ItemMeshBuilder:
    def __init__(self):
        self.pos = []
        self.nor = []
        self.uv = []
        self.idx = []

    def add_tri(self, p0, p1, p2, uv0, uv1, uv2):
        ax, ay, az = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        bx, by, bz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx = ay * bz - az * by
        ny = az * bx - ax * bz
        nz = ax * by - ay * bx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        if ln < 1e-9:
            return
        n = (nx / ln, ny / ln, nz / ln)
        base = len(self.pos)
        self.pos.extend([p0, p1, p2])
        self.nor.extend([n, n, n])
        self.uv.extend([uv0, uv1, uv2])
        self.idx.extend([base, base + 1, base + 2])

    def add_quad(self, p0, p1, p2, p3, uv_rect):
        u0, v0, u1, v1 = uv_rect
        self.add_tri(p0, p1, p2, (u0, v0), (u1, v0), (u1, v1))
        self.add_tri(p0, p2, p3, (u0, v0), (u1, v1), (u0, v1))

    def add_box(self, x0, y0, z0, x1, y1, z1, uv_rect):
        self.add_quad((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), uv_rect)
        self.add_quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), uv_rect)
        self.add_quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), uv_rect)
        self.add_quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), uv_rect)
        self.add_quad((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), uv_rect)
        self.add_quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), uv_rect)

    def add_loft(self, rings, uv_rect, closed_u=True, cap_start=False, cap_end=False):
        """Loft a smooth surface through a sequence of cross-section point rings."""
        u0, v0, u1, v1 = uv_rect
        du = u1 - u0
        dv = v1 - v0
        nr = len(rings)
        if nr < 2:
            return
        ns = len(rings[0])
        u_steps = ns if closed_u else (ns - 1)
        for i in range(nr - 1):
            va = v0 + dv * (i / float(nr - 1))
            vb = v0 + dv * ((i + 1) / float(nr - 1))
            r_a = rings[i]
            r_b = rings[i + 1]
            for s in range(u_steps):
                ns_idx = (s + 1) % ns
                ua = u0 + du * (s / float(max(1, u_steps)))
                ub = u0 + du * ((s + 1) / float(max(1, u_steps)))
                p00, p10 = r_a[s], r_a[ns_idx]
                p01, p11 = r_b[s], r_b[ns_idx]
                self.add_tri(p00, p10, p11, (ua, va), (ub, va), (ub, vb))
                self.add_tri(p00, p11, p01, (ua, va), (ub, vb), (ua, vb))
        um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        if cap_start and ns >= 3:
            r0 = rings[0]
            c = (
                sum(p[0] for p in r0) / ns,
                sum(p[1] for p in r0) / ns,
                sum(p[2] for p in r0) / ns,
            )
            for s in range(ns):
                ns_idx = (s + 1) % ns
                self.add_tri(c, r0[ns_idx], r0[s], (um, vm), (u1, v0), (u0, v0))
        if cap_end and ns >= 3:
            rn = rings[-1]
            c = (
                sum(p[0] for p in rn) / ns,
                sum(p[1] for p in rn) / ns,
                sum(p[2] for p in rn) / ns,
            )
            for s in range(ns):
                ns_idx = (s + 1) % ns
                self.add_tri(c, rn[s], rn[ns_idx], (um, vm), (u0, v1), (u1, v1))

    def add_frustum_y(self, cx, cz, y0, y1, r0, r1, uv_rect, segs=18, cap_bot=True, cap_top=True):
        u0, v0, u1, v1 = uv_rect
        um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        du = u1 - u0
        b_ring = []
        t_ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ca, sa = math.cos(a), math.sin(a)
            b_ring.append((cx + ca * r0, y0, cz + sa * r0))
            t_ring.append((cx + ca * r1, y1, cz + sa * r1))
        for s in range(segs):
            ns = (s + 1) % segs
            ua = u0 + du * (s / float(segs))
            ub = u0 + du * ((s + 1) / float(segs))
            if r0 > 1e-5 and r1 > 1e-5:
                self.add_tri(b_ring[ns], b_ring[s], t_ring[s], (ub, v0), (ua, v0), (ua, v1))
                self.add_tri(b_ring[ns], t_ring[s], t_ring[ns], (ub, v0), (ua, v1), (ub, v1))
            elif r1 <= 1e-5:
                self.add_tri(b_ring[ns], b_ring[s], (cx, y1, cz), (ub, v0), (ua, v0), (um, v1))
            else:
                self.add_tri((cx, y0, cz), t_ring[s], t_ring[ns], (um, v0), (ua, v1), (ub, v1))
        if cap_bot and r0 > 1e-5:
            cb = (cx, y0, cz)
            for s in range(segs):
                ns = (s + 1) % segs
                self.add_tri(cb, b_ring[s], b_ring[ns], (um, vm), (u1, v0), (u1, v1))
        if cap_top and r1 > 1e-5:
            ct = (cx, y1, cz)
            for s in range(segs):
                ns = (s + 1) % segs
                self.add_tri(ct, t_ring[ns], t_ring[s], (um, vm), (u1, v0), (u1, v1))

    def add_sphere(self, cx, cy, cz, rx, ry, rz, uv_rect, rings=10, segs=18):
        u0, v0, u1, v1 = uv_rect
        du, dv = u1 - u0, v1 - v0
        pts = []
        for r in range(rings + 1):
            phi = math.pi * r / rings
            sp, cp = math.sin(phi), math.cos(phi)
            row = []
            for s in range(segs):
                th = 2.0 * math.pi * s / segs
                row.append((cx + rx * sp * math.cos(th), cy + ry * cp, cz + rz * sp * math.sin(th)))
            pts.append(row)
        for r in range(rings):
            va = v0 + dv * (r / float(rings))
            vb = v0 + dv * ((r + 1) / float(rings))
            for s in range(segs):
                ns = (s + 1) % segs
                ua = u0 + du * (s / float(segs))
                ub = u0 + du * ((s + 1) / float(segs))
                p00, p01 = pts[r][s], pts[r][ns]
                p10, p11 = pts[r + 1][s], pts[r + 1][ns]
                if r > 0:
                    self.add_tri(p00, p01, p10, (ua, va), (ub, va), (ua, vb))
                if r < rings - 1:
                    self.add_tri(p01, p11, p10, (ub, va), (ub, vb), (ua, vb))

    def add_torus(self, cx, cy, cz, major_r, minor_r, uv_rect, major_segs=22, minor_segs=10, tilt_x=0.0, tilt_z=0.0):
        ctx, stx = math.cos(tilt_x), math.sin(tilt_x)
        ctz, stz = math.cos(tilt_z), math.sin(tilt_z)

        def xform(x, y, z):
            ry = y * ctx - z * stx
            rz = y * stx + z * ctx
            rx2 = x * ctz - ry * stz
            ry2 = x * stz + ry * ctz
            return (cx + rx2, cy + ry2, cz + rz)

        u0, v0, u1, v1 = uv_rect
        du, dv = u1 - u0, v1 - v0
        grid = []
        for i in range(major_segs):
            a = 2.0 * math.pi * i / major_segs
            ca, sa = math.cos(a), math.sin(a)
            ring = []
            for j in range(minor_segs):
                b = 2.0 * math.pi * j / minor_segs
                cb, sb = math.cos(b), math.sin(b)
                rr = major_r + minor_r * cb
                ring.append(xform(rr * ca, minor_r * sb, rr * sa))
            grid.append(ring)
        for i in range(major_segs):
            ni = (i + 1) % major_segs
            ua = u0 + du * (i / float(major_segs))
            ub = u0 + du * ((i + 1) / float(major_segs))
            for j in range(minor_segs):
                nj = (j + 1) % minor_segs
                va = v0 + dv * (j / float(minor_segs))
                vb = v0 + dv * ((j + 1) / float(minor_segs))
                self.add_tri(grid[i][j], grid[ni][j], grid[ni][nj], (ua, va), (ub, va), (ub, vb))
                self.add_tri(grid[i][j], grid[ni][nj], grid[i][nj], (ua, va), (ub, vb), (ua, vb))

    def add_tube(self, points, radii, uv_rect, segs=12, cap_start=False, cap_end=False):
        """Swept smooth circular tube along a 3D polyline."""
        rings = []
        n = len(points)
        prev_u = None
        for i, p in enumerate(points):
            if i == 0:
                tx, ty, tz = points[1][0] - p[0], points[1][1] - p[1], points[1][2] - p[2]
            elif i == n - 1:
                tx, ty, tz = p[0] - points[i - 1][0], p[1] - points[i - 1][1], p[2] - points[i - 1][2]
            else:
                tx, ty, tz = points[i + 1][0] - points[i - 1][0], points[i + 1][1] - points[i - 1][1], points[i + 1][2] - points[i - 1][2]
            tl = max(1e-6, math.sqrt(tx * tx + ty * ty + tz * tz))
            tx, ty, tz = tx / tl, ty / tl, tz / tl
            if prev_u is None:
                up = (0.0, 0.0, 1.0) if abs(tz) < 0.85 else (1.0, 0.0, 0.0)
                ux = ty * up[2] - tz * up[1]
                uy = tz * up[0] - tx * up[2]
                uz = tx * up[1] - ty * up[0]
            else:
                dot = prev_u[0] * tx + prev_u[1] * ty + prev_u[2] * tz
                ux = prev_u[0] - dot * tx
                uy = prev_u[1] - dot * ty
                uz = prev_u[2] - dot * tz
            ul = max(1e-6, math.sqrt(ux * ux + uy * uy + uz * uz))
            ux, uy, uz = ux / ul, uy / ul, uz / ul
            prev_u = (ux, uy, uz)
            vx = ty * uz - tz * uy
            vy = tz * ux - tx * uz
            vz = tx * uy - ty * ux
            rad = radii[i]
            ring = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                ca, sa = math.cos(a), math.sin(a)
                ring.append((
                    p[0] + rad * (ca * ux + sa * vx),
                    p[1] + rad * (ca * uy + sa * vy),
                    p[2] + rad * (ca * uz + sa * vz),
                ))
            rings.append(ring)
        u0, v0, u1, v1 = uv_rect
        du, dv = u1 - u0, v1 - v0
        for i in range(n - 1):
            va = v0 + dv * (i / float(max(1, n - 1)))
            vb = v0 + dv * ((i + 1) / float(max(1, n - 1)))
            for s in range(segs):
                ns = (s + 1) % segs
                ua = u0 + du * (s / float(segs))
                ub = u0 + du * ((s + 1) / float(segs))
                self.add_tri(rings[i][s], rings[i + 1][s], rings[i + 1][ns], (ua, va), (ua, vb), (ub, vb))
                self.add_tri(rings[i][s], rings[i + 1][ns], rings[i][ns], (ua, va), (ub, vb), (ub, va))
        um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        if cap_start and radii[0] > 1e-5:
            p0 = points[0]
            for s in range(segs):
                ns = (s + 1) % segs
                self.add_tri(p0, rings[0][s], rings[0][ns], (um, vm), (u0, v0), (u1, v0))
        if cap_end and radii[-1] > 1e-5:
            pn = points[-1]
            for s in range(segs):
                ns = (s + 1) % segs
                self.add_tri(pn, rings[-1][ns], rings[-1][s], (um, vm), (u1, v1), (u0, v1))

    def smooth_normals(self, crease_deg: float = 52.0):
        """Crease-angle-aware smooth vertex normal averaging so curved surfaces shade silky-smooth
        while hard blade bevels & edges stay crisp."""
        cos_thresh = math.cos(math.radians(crease_deg))
        buckets = {}
        n_verts = len(self.pos)
        for vi in range(n_verts):
            p = self.pos[vi]
            key = (int(round(p[0] * 10000.0)), int(round(p[1] * 10000.0)), int(round(p[2] * 10000.0)))
            buckets.setdefault(key, []).append(vi)

        new_nor = list(self.nor)
        for verts in buckets.values():
            if len(verts) < 2:
                continue
            for vi in verts:
                nx0, ny0, nz0 = self.nor[vi]
                sx = sy = sz = 0.0
                for vj in verts:
                    nx1, ny1, nz1 = self.nor[vj]
                    if nx0 * nx1 + ny0 * ny1 + nz0 * nz1 >= cos_thresh:
                        sx += nx1
                        sy += ny1
                        sz += nz1
                ln = math.sqrt(sx * sx + sy * sy + sz * sz)
                if ln > 1e-8:
                    new_nor[vi] = (sx / ln, sy / ln, sz / ln)
        self.nor = new_nor

    def write_glb(self, out_path: Path, atlases, roughness=1.0, metallic=1.0, crease_deg=52.0):
        self.smooth_normals(crease_deg=crease_deg)
        albedo_png, orm_png, normal_png = atlases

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
        idx_comp = 5123 if use_u16 else 5125
        idx_raw = struct.pack(f"<{len(self.idx)}{'H' if use_u16 else 'I'}", *self.idx)

        pos_off, pos_len = add_chunk(pos_raw)
        nor_off, nor_len = add_chunk(nor_raw)
        uv_off, uv_len = add_chunk(uv_raw)
        idx_off, idx_len = add_chunk(idx_raw)
        alb_off, alb_len = add_chunk(albedo_png)
        orm_off, orm_len = add_chunk(orm_png)
        nrm_off, nrm_len = add_chunk(normal_png)
        while len(buf) % 4 != 0:
            buf.append(0)

        gltf = {
            "asset": {"version": "2.0", "generator": "ABFP High-Fidelity PBR Armory"},
            "scene": 0,
            "scenes": [{"name": "Scene", "nodes": [0]}],
            "nodes": [{"name": out_path.stem, "mesh": 0}],
            "meshes": [{
                "name": out_path.stem,
                "primitives": [{
                    "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2},
                    "indices": 3,
                    "material": 0,
                }],
            }],
            "materials": [{
                "name": f"{out_path.stem}_Mat",
                "pbrMetallicRoughness": {
                    "baseColorTexture": {"index": 0, "texCoord": 0},
                    "metallicRoughnessTexture": {"index": 1, "texCoord": 0},
                    "metallicFactor": metallic,
                    "roughnessFactor": roughness,
                },
                "normalTexture": {"index": 2, "texCoord": 0, "scale": 0.65},
                "occlusionTexture": {"index": 1, "texCoord": 0, "strength": 0.75},
            }],
            "textures": [{"source": 0}, {"source": 1}, {"source": 2}],
            "images": [
                {"bufferView": 4, "mimeType": "image/png", "name": f"{out_path.stem}_Albedo"},
                {"bufferView": 5, "mimeType": "image/png", "name": f"{out_path.stem}_ORM"},
                {"bufferView": 6, "mimeType": "image/png", "name": f"{out_path.stem}_Normal"},
            ],
            "bufferViews": [
                {"buffer": 0, "byteOffset": pos_off, "byteLength": pos_len, "target": 34962},
                {"buffer": 0, "byteOffset": nor_off, "byteLength": nor_len, "target": 34962},
                {"buffer": 0, "byteOffset": uv_off, "byteLength": uv_len, "target": 34962},
                {"buffer": 0, "byteOffset": idx_off, "byteLength": idx_len, "target": 34963},
                {"buffer": 0, "byteOffset": alb_off, "byteLength": alb_len},
                {"buffer": 0, "byteOffset": orm_off, "byteLength": orm_len},
                {"buffer": 0, "byteOffset": nrm_off, "byteLength": nrm_len},
            ],
            "accessors": [
                {"bufferView": 0, "componentType": 5126, "count": len(self.pos), "type": "VEC3", "min": pmin, "max": pmax},
                {"bufferView": 1, "componentType": 5126, "count": len(self.nor), "type": "VEC3"},
                {"bufferView": 2, "componentType": 5126, "count": len(self.uv), "type": "VEC2"},
                {"bufferView": 3, "componentType": idx_comp, "count": len(self.idx), "type": "SCALAR", "min": [0], "max": [max(self.idx)]},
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


# ---------------------------------------------------------------------------
# HERO FIRST-PERSON WEAPONS & LIGHT SOURCES (High-Fidelity Sculpted PBR)
# ---------------------------------------------------------------------------

def build_dagger(out_path: Path, atlases):
    """Hero sculpted medieval quillon dagger (upright +Y, grip Y=0.04..0.18, diamond-beveled
    fullered steel blade, scrolled antique-brass S-crossguard, wire-wrapped leather grip, ruby pommel)."""
    mb = ItemMeshBuilder()

    # Fluted pear-shaped brass pommel + ruby finial cabochon
    mb.add_sphere(0.0, 0.014, 0.0, 0.012, 0.010, 0.012, UV_RUBY, rings=8, segs=14)
    pommel_rings = []
    for y, rx, rz in [
        (0.016, 0.013, 0.012),
        (0.026, 0.025, 0.021),
        (0.038, 0.027, 0.022),
        (0.050, 0.020, 0.017),
        (0.058, 0.015, 0.013),
    ]:
        ring = []
        for s in range(16):
            a = 2.0 * math.pi * s / 16
            flute = 1.0 + 0.06 * math.cos(a * 8.0)
            ring.append((math.cos(a) * rx * flute, y, math.sin(a) * rz * flute))
        pommel_rings.append(ring)
    mb.add_loft(pommel_rings, UV_GOLD, closed_u=True, cap_start=True, cap_end=False)

    # Ergonomic waisted dark-leather grip (oval cross-section) + 6 spiral brass wire wraps
    grip_rings = []
    for i in range(9):
        t = i / 8.0
        y = 0.056 + t * 0.118
        swell = 1.0 + 0.18 * math.sin(t * math.pi)
        rx = 0.0145 * swell
        rz = 0.0115 * swell
        ring = [(math.cos(2.0 * math.pi * s / 16) * rx, y, math.sin(2.0 * math.pi * s / 16) * rz) for s in range(16)]
        grip_rings.append(ring)
    mb.add_loft(grip_rings, UV_DARK_LEATHER, closed_u=True)
    for b in range(6):
        by = 0.068 + b * 0.0185
        t = (by - 0.056) / 0.118
        rad = 0.015 * (1.0 + 0.17 * math.sin(t * math.pi))
        mb.add_torus(0.0, by, 0.0, rad, 0.0024, UV_GOLD, major_segs=18, minor_segs=6, tilt_x=0.14)

    # Brass bolster ferrule + scrolled swept antique-brass S-crossguard + central langet shield
    mb.add_frustum_y(0.0, 0.0, 0.168, 0.182, 0.017, 0.022, UV_GOLD, segs=16)
    guard_pts = [
        (-0.082, 0.198, 0.0),
        (-0.064, 0.184, 0.0),
        (-0.036, 0.178, 0.0),
        (0.000, 0.180, 0.0),
        (0.036, 0.178, 0.0),
        (0.064, 0.184, 0.0),
        (0.082, 0.198, 0.0),
    ]
    guard_rads = [0.0085, 0.0075, 0.0095, 0.0135, 0.0095, 0.0075, 0.0085]
    mb.add_tube(guard_pts, guard_rads, UV_GOLD, segs=12, cap_start=True, cap_end=True)
    mb.add_sphere(-0.084, 0.200, 0.0, 0.011, 0.011, 0.011, UV_GOLD, rings=8, segs=12)
    mb.add_sphere(0.084, 0.200, 0.0, 0.011, 0.011, 0.011, UV_GOLD, rings=8, segs=12)
    # Central decorative brass ecusson / langet overlapping the blade ricasso
    mb.add_sphere(0.0, 0.186, 0.0, 0.022, 0.018, 0.014, UV_GOLD, rings=8, segs=14)

    # Sculpted double-edged hollow-ground diamond-section forged steel blade (14 profile slices)
    # 8-vertex cross-section: razor edges (+/-X), bevel shoulders, central fuller spine (+/-Z)
    blade_rings = []
    blade_steps = 14
    for i in range(blade_steps):
        t = i / float(blade_steps - 1)
        y = 0.184 + t * 0.346  # Y = 0.184 .. 0.530
        if t < 0.08:
            # Ricasso shoulder
            w = 0.028 * (1.0 - t * 0.4)
            thick = 0.0082
            fuller = 0.0068
        elif t < 0.96:
            u = (t - 0.08) / 0.88
            w = 0.027 * ((1.0 - u) ** 0.72)
            thick = 0.0078 * (1.0 - u * 0.76)
            fuller = thick * (0.68 if u < 0.62 else 0.94)
        else:
            w = 0.0006
            thick = 0.0005
            fuller = 0.0005
        ring = [
            (w, y, 0.0),
            (w * 0.44, y, thick),
            (0.0, y, fuller),
            (-w * 0.44, y, thick),
            (-w, y, 0.0),
            (-w * 0.44, y, -thick),
            (0.0, y, -fuller),
            (w * 0.44, y, -thick),
        ]
        blade_rings.append(ring)
    mb.add_loft(blade_rings, UV_STEEL, closed_u=True, cap_start=True, cap_end=True)

    # Darkened central fuller inlay strip along lower half of blade for crisp high-contrast specular read
    fuller_rings = []
    for i in range(7):
        t = i / 6.0
        y = 0.205 + t * 0.175
        fw = 0.0052 * (1.0 - t * 0.72)
        fz = 0.0064 * (1.0 - t * 0.42)
        fuller_rings.append([(fw, y, 0.0), (0.0, y, fz), (-fw, y, 0.0), (0.0, y, -fz)])
    mb.add_loft(fuller_rings, UV_IRON, closed_u=True, cap_start=True, cap_end=True)

    mb.write_glb(out_path, atlases, crease_deg=38.0)


def build_axe(out_path: Path, atlases):
    """Hero sculpted bearded medieval war-axe (upright +Y, cutting blade faces +X, rear spike -X)."""
    mb = ItemMeshBuilder()

    # Brass butt cap + subtle martial curved oiled-ash haft
    haft_pts = [
        (0.000, 0.020, 0.0),
        (-0.006, 0.140, 0.0),
        (-0.002, 0.280, 0.0),
        (0.010, 0.440, 0.0),
        (0.014, 0.590, 0.0),
        (0.006, 0.720, 0.0),
    ]
    haft_rads = [0.022, 0.021, 0.020, 0.022, 0.025, 0.024]
    mb.add_tube(haft_pts, haft_rads, UV_OAK, segs=16, cap_start=True, cap_end=True)

    # Forged iron butt-cap with lanyard ring & pommel spike
    mb.add_frustum_y(0.0, 0.0, 0.004, 0.036, 0.025, 0.023, UV_GOLD, segs=16)
    mb.add_frustum_y(0.0, 0.0, -0.016, 0.006, 0.004, 0.018, UV_IRON, segs=12, cap_bot=False)
    mb.add_frustum_y(0.006, 0.0, 0.715, 0.768, 0.024, 0.003, UV_STEEL, segs=12, cap_top=False)

    # Stitched dark-leather lower handgrip wrap + brass bolster bands
    for b in range(7):
        by = 0.065 + b * 0.026
        t = (by - 0.020) / 0.26
        bx = -0.006 * math.sin(min(1.0, t) * math.pi)
        mb.add_torus(bx, by, 0.0, 0.0225, 0.0052, UV_DARK_LEATHER, major_segs=18, minor_segs=6, tilt_x=0.14)
    mb.add_torus(-0.004, 0.052, 0.0, 0.024, 0.0055, UV_GOLD, major_segs=18, minor_segs=6)
    mb.add_torus(-0.001, 0.242, 0.0, 0.0235, 0.0055, UV_GOLD, major_segs=18, minor_segs=6)
    mb.add_torus(0.013, 0.545, 0.0, 0.0275, 0.006, UV_GOLD, major_segs=18, minor_segs=6)

    # Riveted forged-iron langet cheek straps + eye-socket collar around upper haft
    mb.add_box(-0.026, 0.565, -0.034, 0.044, 0.705, 0.034, UV_IRON)
    for ry in (0.585, 0.635, 0.685):
        mb.add_sphere(0.009, ry, 0.035, 0.006, 0.006, 0.005, UV_GOLD, rings=6, segs=8)
        mb.add_sphere(0.009, ry, -0.035, 0.006, 0.006, 0.005, UV_GOLD, rings=6, segs=8)

    # Sculpted bearded crescent forged-steel axe blade lofted outward along +X (6 radial slices)
    # Each slice is a closed cross-section along Y (top horn -> lower beard) and +/-Z thickness
    blade_slices = [
        # (x_pos, y_bot, y_top, half_thick, uv_swatch)
        (0.036, 0.585, 0.692, 0.024),
        (0.075, 0.565, 0.706, 0.017),
        (0.118, 0.525, 0.728, 0.012),
        (0.160, 0.485, 0.752, 0.0095),
        (0.194, 0.468, 0.768, 0.0055),
        (0.218, 0.478, 0.762, 0.0010),  # razor cutting edge
    ]
    axe_rings = []
    y_samples = 9
    for sx, yb, yt, hz in blade_slices:
        ring = []
        # Front face (+Z) bottom -> top
        for k in range(y_samples):
            tk = k / float(y_samples - 1)
            yy = yb + (yt - yb) * tk
            # Graceful curved crescent forward bulge near mid-blade
            arc_x = sx + math.sin(tk * math.pi) * 0.022 * ((sx - 0.036) / 0.182)
            # Slightly thinner toward top/bottom horns
            zz = hz * (0.78 + 0.22 * math.sin(tk * math.pi))
            ring.append((arc_x, yy, zz))
        # Back face (-Z) top -> bottom
        for k in range(y_samples - 1, -1, -1):
            tk = k / float(y_samples - 1)
            yy = yb + (yt - yb) * tk
            arc_x = sx + math.sin(tk * math.pi) * 0.022 * ((sx - 0.036) / 0.182)
            zz = -hz * (0.78 + 0.22 * math.sin(tk * math.pi))
            ring.append((arc_x, yy, zz))
        axe_rings.append(ring)
    mb.add_loft(axe_rings, UV_STEEL, closed_u=True, cap_start=True, cap_end=True)

    # Subtle gleaming mithril edge-bevel strip along crescent cutting lip
    edge_pts = []
    edge_rads = []
    for k in range(y_samples):
        tk = k / float(y_samples - 1)
        yy = 0.478 + (0.762 - 0.478) * tk
        arc_x = 0.214 + math.sin(tk * math.pi) * 0.022
        edge_pts.append((arc_x, yy, 0.0))
        edge_rads.append(0.0028 if 0 < k < y_samples - 1 else 0.0012)
    mb.add_tube(edge_pts, edge_rads, UV_MITHRIL, segs=6)

    # Rear armor-piercing forged-steel war-pick spike (-X)
    mb.add_tube(
        [(-0.020, 0.640, 0.0), (-0.068, 0.635, 0.0), (-0.118, 0.618, 0.0)],
        [0.018, 0.011, 0.002],
        UV_IRON,
        segs=8,
        cap_start=True,
        cap_end=True,
    )

    mb.write_glb(out_path, atlases, crease_deg=42.0)


def build_staff(out_path: Path, atlases):
    """Hero sculpted wizard's quarterstaff (upright +Y): gnarled seasoned dark oak stave,
    stitched leather grip, hammered brass rune bands & twin-branch cradle with sapphire crystal."""
    mb = ItemMeshBuilder()

    # Iron butt-ferrule spike
    mb.add_frustum_y(0.0, 0.0, 0.00, 0.055, 0.007, 0.019, UV_IRON, segs=12)
    mb.add_torus(0.0, 0.058, 0.0, 0.0205, 0.0045, UV_GOLD, major_segs=16, minor_segs=6)

    # Organically curved dark-oak stave (12 smooth stations)
    stave_pts = []
    stave_rads = []
    for i in range(13):
        t = i / 12.0
        y = 0.052 + t * 1.12
        ox = math.sin(t * math.pi * 1.4) * 0.018
        oz = math.sin(t * math.pi * 2.1) * 0.012
        r = 0.019 + 0.005 * (t ** 1.4)
        stave_pts.append((ox, y, oz))
        stave_rads.append(r)
    mb.add_tube(stave_pts, stave_rads, UV_OAK, segs=16, cap_start=True, cap_end=True)

    # Stitched leather central grip wrap + 3 gilded rune collar rings
    for b in range(7):
        by = 0.44 + b * 0.026
        t = (by - 0.052) / 1.12
        ox = math.sin(t * math.pi * 1.4) * 0.018
        oz = math.sin(t * math.pi * 2.1) * 0.012
        mb.add_torus(ox, by, oz, 0.0235, 0.0048, UV_DARK_LEATHER, major_segs=18, minor_segs=6, tilt_x=0.12)
    for ry in (0.415, 0.625, 1.135):
        t = (ry - 0.052) / 1.12
        ox = math.sin(t * math.pi * 1.4) * 0.018
        oz = math.sin(t * math.pi * 2.1) * 0.012
        mb.add_torus(ox, ry, oz, 0.0265, 0.006, UV_GOLD, major_segs=18, minor_segs=6)

    # Sculpted forked gnarled wooden crown prongs cradling a faceted arcane crystal
    top_x, top_y, top_z = stave_pts[-1]
    for s in range(3):
        a = s * (2.0 * math.pi / 3.0) + 0.35
        ca, sa = math.cos(a), math.sin(a)
        prongs = [
            (top_x + ca * 0.016, top_y - 0.01, top_z + sa * 0.016),
            (top_x + ca * 0.056, top_y + 0.075, top_z + sa * 0.056),
            (top_x + ca * 0.068, top_y + 0.165, top_z + sa * 0.068),
            (top_x + ca * 0.032, top_y + 0.235, top_z + sa * 0.032),
        ]
        mb.add_tube(prongs, [0.014, 0.012, 0.009, 0.004], UV_OAK, segs=10, cap_end=True)

    # Orbiting inclined antique-brass astrolabe ring + suspended double-pointed sapphire crystal
    cy = top_y + 0.135
    mb.add_torus(top_x, cy, top_z, 0.066, 0.0065, UV_GOLD, major_segs=24, minor_segs=8, tilt_x=1.18, tilt_z=0.35)
    mb.add_frustum_y(top_x, top_z, cy - 0.075, cy, 0.003, 0.036, UV_STARLIGHT, segs=6, cap_bot=False, cap_top=False)
    mb.add_frustum_y(top_x, top_z, cy, cy + 0.088, 0.036, 0.003, UV_STARLIGHT, segs=6, cap_bot=False, cap_top=False)

    mb.write_glb(out_path, atlases, crease_deg=48.0)


def build_torch_hand(out_path: Path, atlases):
    """High-fidelity sculpted medieval handheld torch (upright +Y, handle Y=0..0.34,
    riveted wrought-iron tulip brazier cage & smoldering coal bed — no boxy baked flame cone)."""
    mb = ItemMeshBuilder()

    # Turned antique-brass pommel cap & forged iron collar
    mb.add_sphere(0.0, 0.014, 0.0, 0.025, 0.019, 0.025, UV_GOLD, rings=10, segs=18)
    mb.add_frustum_y(0.0, 0.0, 0.018, 0.042, 0.025, 0.020, UV_IRON, segs=18)

    # Smooth tapered seasoned-oak shaft (warm chestnut wood!)
    mb.add_frustum_y(0.0, 0.0, 0.038, 0.292, 0.0195, 0.0285, UV_OAK, segs=22)

    # Tight flush spiral mahogany-leather grip wrap + gleaming antique-brass bolster guard rings
    for b in range(6):
        by = 0.056 + b * 0.021
        mb.add_torus(0.0, by, 0.0, 0.0206 + b * 0.0008, 0.0038, UV_DARK_LEATHER, major_segs=22, minor_segs=8, tilt_x=0.14)
    mb.add_torus(0.0, 0.192, 0.0, 0.0268, 0.0052, UV_GOLD, major_segs=22, minor_segs=8)
    mb.add_torus(0.0, 0.278, 0.0, 0.0308, 0.0062, UV_GOLD, major_segs=22, minor_segs=8)

    # Smooth flared forged-iron tulip sconce bowl (lofted bell profile)
    cup_rings = []
    for y, r in [
        (0.280, 0.029),
        (0.298, 0.034),
        (0.318, 0.045),
        (0.338, 0.055),
        (0.354, 0.058),
    ]:
        cup_rings.append([(math.cos(2.0 * math.pi * s / 20) * r, y, math.sin(2.0 * math.pi * s / 20) * r) for s in range(20)])
    mb.add_loft(cup_rings, UV_IRON, closed_u=True, cap_start=True, cap_end=True)
    mb.add_torus(0.0, 0.354, 0.0, 0.058, 0.0075, UV_IRON, major_segs=22, minor_segs=8)
    mb.add_torus(0.0, 0.408, 0.0, 0.056, 0.0055, UV_IRON, major_segs=22, minor_segs=8)

    # 8 graceful curved wrought-iron brazier cage bars + decorative brass rivets
    for s in range(8):
        a = s * (math.pi * 0.25) + 0.19
        ca, sa = math.cos(a), math.sin(a)
        mb.add_tube(
            [
                (ca * 0.048, 0.340, sa * 0.048),
                (ca * 0.062, 0.378, sa * 0.062),
                (ca * 0.059, 0.415, sa * 0.059),
                (ca * 0.046, 0.440, sa * 0.046),
            ],
            [0.0068, 0.0060, 0.0052, 0.0040],
            UV_IRON,
            segs=8,
            cap_end=True,
        )
        mb.add_sphere(ca * 0.058, 0.354, sa * 0.058, 0.0055, 0.0055, 0.0055, UV_GOLD, rings=5, segs=8)

    # Pitch-soaked charred cloth bundle + smoldering glowing ember coal crown inside cage
    mb.add_sphere(0.0, 0.382, 0.0, 0.046, 0.042, 0.046, UV_DARK_LEATHER, rings=10, segs=18)
    mb.add_sphere(0.0, 0.412, 0.0, 0.040, 0.026, 0.040, UV_FLAME, rings=10, segs=18)

    mb.write_glb(out_path, atlases, crease_deg=48.0)


def build_phial(out_path: Path, atlases):
    """Radiant silver-filigree crystal Phial / Starlight artifact light."""
    mb = ItemMeshBuilder()
    mb.add_frustum_y(0, 0, 0.0, 0.036, 0.058, 0.044, UV_MITHRIL, segs=18)
    mb.add_torus(0, 0.036, 0, 0.048, 0.008, UV_GOLD, major_segs=20, minor_segs=8)
    mb.add_sphere(0, 0.132, 0, 0.080, 0.098, 0.080, UV_STARLIGHT, rings=12, segs=22)
    mb.add_torus(0, 0.132, 0, 0.084, 0.009, UV_GOLD, major_segs=22, minor_segs=8)
    # 4 vertical silver filigree ribs cradling the starlight orb
    for s in range(4):
        a = s * math.pi * 0.5
        ca, sa = math.cos(a), math.sin(a)
        rib = []
        for k in range(9):
            phi = -0.75 + (k / 8.0) * 1.50
            rr = 0.085 * math.cos(phi)
            yy = 0.132 + 0.098 * math.sin(phi)
            rib.append((ca * rr, yy, sa * rr))
        mb.add_tube(rib, [0.0055] * 9, UV_MITHRIL, segs=6)
    mb.add_frustum_y(0, 0, 0.215, 0.275, 0.028, 0.038, UV_MITHRIL, segs=16)
    mb.add_torus(0, 0.275, 0, 0.039, 0.008, UV_GOLD, major_segs=18, minor_segs=8)
    mb.add_sphere(0, 0.292, 0, 0.025, 0.028, 0.025, UV_GOLD, rings=8, segs=14)
    mb.write_glb(out_path, atlases)


def build_mace(out_path: Path, atlases):
    """Sculpted Gothic 6-flange steel war-mace (upright +Y, curved beveled crescent flanges)."""
    mb = ItemMeshBuilder()
    # Faceted spiked brass pommel + leather-ribbed steel grip + oak/iron shaft
    mb.add_frustum_y(0, 0, 0.00, 0.024, 0.008, 0.032, UV_GOLD, segs=12)
    mb.add_sphere(0, 0.032, 0, 0.033, 0.024, 0.033, UV_GOLD, rings=8, segs=14)
    mb.add_frustum_y(0, 0, 0.045, 0.255, 0.019, 0.021, UV_DARK_LEATHER, segs=16)
    for b in range(6):
        mb.add_torus(0, 0.070 + b * 0.031, 0, 0.022, 0.0045, UV_GOLD, major_segs=16, minor_segs=6, tilt_x=0.14)
    mb.add_torus(0, 0.255, 0, 0.028, 0.007, UV_GOLD, major_segs=18, minor_segs=8)
    mb.add_frustum_y(0, 0, 0.255, 0.585, 0.019, 0.024, UV_OAK, segs=16)
    mb.add_torus(0, 0.560, 0, 0.034, 0.008, UV_GOLD, major_segs=18, minor_segs=8)
    mb.add_frustum_y(0, 0, 0.560, 0.785, 0.032, 0.036, UV_STEEL, segs=16)

    # 6 sculpted double-beveled Gothic peaked steel flanges around the mace head
    for s in range(6):
        a = s * (math.pi / 3.0)
        ca, sa = math.cos(a), math.sin(a)
        tx, tz = -sa, ca  # tangent vector
        flange_rings = []
        for r_off, yb, ymid, yt, half_t in [
            (0.028, 0.568, 0.692, 0.780, 0.0105),
            (0.062, 0.592, 0.698, 0.768, 0.0072),
            (0.092, 0.635, 0.704, 0.746, 0.0036),
            (0.114, 0.684, 0.706, 0.722, 0.0009),
        ]:
            ring = [
                (ca * r_off + tx * half_t, yb, sa * r_off + tz * half_t),
                (ca * r_off + tx * half_t, ymid, sa * r_off + tz * half_t),
                (ca * r_off + tx * half_t, yt, sa * r_off + tz * half_t),
                (ca * r_off - tx * half_t, yt, sa * r_off - tz * half_t),
                (ca * r_off - tx * half_t, ymid, sa * r_off - tz * half_t),
                (ca * r_off - tx * half_t, yb, sa * r_off - tz * half_t),
            ]
            flange_rings.append(ring)
        mb.add_loft(flange_rings, UV_STEEL, closed_u=True, cap_start=True, cap_end=True)

    mb.add_torus(0, 0.785, 0, 0.035, 0.007, UV_GOLD, major_segs=18, minor_segs=8)
    mb.add_frustum_y(0, 0, 0.785, 0.895, 0.028, 0.002, UV_MITHRIL, segs=6, cap_top=False)
    mb.write_glb(out_path, atlases, crease_deg=40.0)


def build_spear(out_path: Path, atlases):
    """Sculpted winged leaf-blade forged steel boar-spear (upright +Y)."""
    mb = ItemMeshBuilder()
    # Forged iron butt-spike + ash haft + leather grip bands + brass socket rings
    mb.add_frustum_y(0, 0, 0.0, 0.075, 0.005, 0.021, UV_IRON, segs=12)
    mb.add_frustum_y(0, 0, 0.075, 0.90, 0.020, 0.021, UV_OAK, segs=16)
    for b in range(6):
        mb.add_torus(0, 0.34 + b * 0.032, 0, 0.0225, 0.0045, UV_DARK_LEATHER, major_segs=16, minor_segs=6, tilt_x=0.14)
    mb.add_frustum_y(0, 0, 0.86, 0.96, 0.024, 0.027, UV_IRON, segs=16)
    mb.add_torus(0, 0.865, 0, 0.027, 0.0055, UV_GOLD, major_segs=18, minor_segs=6)
    mb.add_torus(0, 0.955, 0, 0.029, 0.0055, UV_GOLD, major_segs=18, minor_segs=6)

    # Forged winged parrying lugs flanking the socket
    mb.add_tube(
        [(-0.092, 0.950, 0.0), (-0.045, 0.942, 0.0), (0.045, 0.942, 0.0), (0.092, 0.950, 0.0)],
        [0.006, 0.013, 0.013, 0.006],
        UV_IRON,
        segs=8,
        cap_start=True,
        cap_end=True,
    )

    # Lofted leaf-shaped double-edged diamond steel spearhead (12 smooth slices)
    spear_rings = []
    for i in range(12):
        t = i / 11.0
        y = 0.96 + t * 0.36
        # Leaf swell peaks at t=0.28 then tapers smoothly to needle point
        if t < 0.28:
            w = 0.022 + 0.036 * math.sin((t / 0.28) * (math.pi * 0.5))
        else:
            u = (t - 0.28) / 0.72
            w = 0.058 * ((1.0 - u) ** 0.82)
        w = max(0.0008, w)
        thick = max(0.0006, 0.013 * (1.0 - t * 0.88))
        ring = [
            (w, y, 0.0),
            (w * 0.42, y, thick * 0.78),
            (0.0, y, thick),
            (-w * 0.42, y, thick * 0.78),
            (-w, y, 0.0),
            (-w * 0.42, y, -thick * 0.78),
            (0.0, y, -thick),
            (w * 0.42, y, -thick * 0.78),
        ]
        spear_rings.append(ring)
    mb.add_loft(spear_rings, UV_STEEL, closed_u=True, cap_start=True, cap_end=True)
    mb.write_glb(out_path, atlases, crease_deg=38.0)


def build_pickaxe(out_path: Path, atlases):
    """Heavy forged miner's pickaxe with faceted steel pick & flat rear mattock adze (upright +Y)."""
    mb = ItemMeshBuilder()
    # Curved hickory shaft + leather lower grip + brass collar
    mb.add_tube(
        [(0.0, 0.0, 0.0), (-0.008, 0.24, 0.0), (0.005, 0.52, 0.0), (0.0, 0.76, 0.0)],
        [0.023, 0.022, 0.024, 0.027],
        UV_OAK,
        segs=16,
        cap_start=True,
        cap_end=True,
    )
    for b in range(5):
        mb.add_torus(-0.004, 0.06 + b * 0.028, 0.0, 0.024, 0.005, UV_DARK_LEATHER, major_segs=16, minor_segs=6, tilt_x=0.14)
    # Riveted forged iron eye-socket
    mb.add_box(-0.048, 0.655, -0.044, 0.048, 0.755, 0.044, UV_IRON)
    mb.add_torus(0.0, 0.655, 0.0, 0.032, 0.006, UV_GOLD, major_segs=16, minor_segs=6)
    # Curved forged steel mining pick (+X)
    mb.add_tube(
        [(0.03, 0.715, 0.0), (0.14, 0.705, 0.0), (0.24, 0.665, 0.0), (0.34, 0.595, 0.0)],
        [0.032, 0.024, 0.015, 0.003],
        UV_STEEL,
        segs=8,
        cap_end=True,
    )
    # Rear curved flat mattock / adze blade (-X)
    adze_rings = []
    for x, y, hy, hz in [
        (-0.03, 0.715, 0.030, 0.024),
        (-0.12, 0.702, 0.020, 0.030),
        (-0.21, 0.665, 0.011, 0.038),
        (-0.27, 0.625, 0.002, 0.042),
    ]:
        adze_rings.append([(x, y - hy, -hz), (x, y - hy, hz), (x, y + hy, hz), (x, y + hy, -hz)])
    mb.add_loft(adze_rings, UV_STEEL, closed_u=True, cap_start=True, cap_end=True)
    mb.write_glb(out_path, atlases, crease_deg=42.0)


def build_bow(out_path: Path, atlases):
    """Curved laminated recurve yew longbow with horn limb-tips, leather grip & hemp bowstring."""
    mb = ItemMeshBuilder()
    pts = []
    rads = []
    for i in range(19):
        t = (i / 18.0) * 2.0 - 1.0  # -1..+1
        x = t * 0.54
        # Classic recurve S-profile
        recurve = 0.032 * (t ** 4)
        z = -0.19 * (1.0 - t * t) + recurve
        pts.append((x, 0.05, z))
        rads.append(0.023 - 0.0125 * abs(t))
    mb.add_tube(pts, rads, UV_YEW, segs=14, cap_start=True, cap_end=True)
    # Horn tip nocks at both ends
    mb.add_sphere(-0.54, 0.05, 0.032, 0.013, 0.013, 0.016, UV_DARK_LEATHER, rings=7, segs=12)
    mb.add_sphere(0.54, 0.05, 0.032, 0.013, 0.013, 0.016, UV_DARK_LEATHER, rings=7, segs=12)
    # Stitched leather handle wrap + brass arrow-rest bands
    mb.add_tube([(-0.075, 0.05, -0.186), (0.0, 0.05, -0.190), (0.075, 0.05, -0.186)], [0.025, 0.027, 0.025], UV_DARK_LEATHER, segs=14)
    mb.add_torus(-0.075, 0.05, -0.186, 0.026, 0.0045, UV_GOLD, major_segs=16, minor_segs=6, tilt_z=1.57)
    mb.add_torus(0.075, 0.05, -0.186, 0.026, 0.0045, UV_GOLD, major_segs=16, minor_segs=6, tilt_z=1.57)
    # Taut hemp bowstring
    mb.add_tube([(-0.535, 0.05, 0.028), (0.535, 0.05, 0.028)], [0.0045, 0.0045], UV_CREAM, segs=8)
    mb.write_glb(out_path, atlases)


def build_crossbow(out_path: Path, atlases):
    """Detailed medieval steel-prod arbalest crossbow with walnut stock, brass lock, stirrup & loaded bolt."""
    mb = ItemMeshBuilder()
    # Contoured walnut tiller stock along X
    stock_rings = []
    for x, y0, y1, hz in [
        (-0.44, 0.006, 0.074, 0.026),
        (-0.28, 0.024, 0.096, 0.032),
        (-0.08, 0.034, 0.108, 0.036),
        (0.18, 0.040, 0.106, 0.035),
        (0.32, 0.050, 0.100, 0.030),
    ]:
        stock_rings.append([(x, y0, -hz), (x, y0, hz), (x, y1, hz), (x, y1, -hz)])
    mb.add_loft(stock_rings, UV_OAK, closed_u=True, cap_start=True, cap_end=True)

    # Iron bolt flight groove, brass rolling nut & steel trigger tickler
    mb.add_box(-0.14, 0.104, -0.018, 0.31, 0.122, 0.018, UV_IRON)
    mb.add_frustum_y(-0.06, 0.0, 0.106, 0.128, 0.016, 0.016, UV_GOLD, segs=12)
    mb.add_tube([(-0.18, 0.010, 0.0), (-0.08, 0.028, 0.0), (-0.04, 0.046, 0.0)], [0.007, 0.008, 0.009], UV_STEEL, segs=8)

    # Heavy curved forged-steel prod bow across Z + iron lashing collar
    prod_pts = [
        (0.08, 0.086, -0.45),
        (0.21, 0.086, -0.29),
        (0.28, 0.086, -0.11),
        (0.295, 0.086, 0.0),
        (0.28, 0.086, 0.11),
        (0.21, 0.086, 0.29),
        (0.08, 0.086, 0.45),
    ]
    mb.add_tube(prod_pts, [0.013, 0.020, 0.026, 0.029, 0.026, 0.020, 0.013], UV_STEEL, segs=12, cap_start=True, cap_end=True)
    mb.add_box(0.255, 0.042, -0.044, 0.318, 0.118, 0.044, UV_GOLD)

    # Drawn hemp bowstring + loaded steel-tipped quarrel bolt resting in rail
    mb.add_tube([(0.08, 0.086, -0.44), (-0.06, 0.116, 0.0), (0.08, 0.086, 0.44)], [0.0055, 0.0055, 0.0055], UV_CREAM, segs=8)
    mb.add_tube([(-0.05, 0.126, 0.0), (0.31, 0.126, 0.0)], [0.008, 0.008], UV_YEW, segs=8)
    mb.add_tube([(0.30, 0.126, 0.0), (0.39, 0.126, 0.0)], [0.016, 0.002], UV_MITHRIL, segs=4)

    # Front forged-iron foot stirrup
    mb.add_torus(0.38, 0.086, 0.0, 0.056, 0.010, UV_IRON, major_segs=18, minor_segs=8)
    mb.write_glb(out_path, atlases, crease_deg=46.0)


def build_sling(out_path: Path, atlases):
    """Braided oiled-leather sling with cupped bullet cradle, brass grommets & river stone."""
    mb = ItemMeshBuilder()
    mb.add_sphere(0.0, 0.042, 0.0, 0.115, 0.028, 0.068, UV_LEATHER, rings=10, segs=16)
    mb.add_torus(-0.095, 0.045, 0.0, 0.016, 0.005, UV_GOLD, major_segs=12, minor_segs=6)
    mb.add_torus(0.095, 0.045, 0.0, 0.016, 0.005, UV_GOLD, major_segs=12, minor_segs=6)
    mb.add_tube(
        [(0.095, 0.045, 0.012), (0.22, 0.055, 0.095), (0.34, 0.045, 0.03), (0.28, 0.035, -0.07)],
        [0.013, 0.012, 0.012, 0.013],
        UV_DARK_LEATHER,
        segs=10,
        cap_end=True,
    )
    mb.add_tube(
        [(-0.095, 0.045, -0.012), (-0.23, 0.055, -0.09), (-0.34, 0.045, -0.02), (-0.27, 0.040, 0.08)],
        [0.013, 0.012, 0.012, 0.013],
        UV_LEATHER,
        segs=10,
        cap_end=True,
    )
    mb.add_sphere(0.0, 0.068, 0.0, 0.038, 0.033, 0.038, UV_IRON, rings=8, segs=14)
    mb.write_glb(out_path, atlases)


# ---------------------------------------------------------------------------
# NEW HERO FLOOR PROPS (Replacing Low-Poly KayKit Shield / Arrows / Coins)
# ---------------------------------------------------------------------------

def build_shield(out_path: Path, atlases):
    """Curved medieval kite/heater shield resting cleanly on the ground with steel rim,
    oak plank face, gilded cross trim & domed iron boss."""
    mb = ItemMeshBuilder()
    # Curved shield body resting almost flat (slight natural lean on floor)
    rings = []
    for r_idx in range(6):
        t = r_idx / 5.0
        z_pos = -0.34 + t * 0.68
        # Heater outline: broad top, tapered pointed base (+Z)
        if t < 0.35:
            half_w = 0.26 * (0.94 + 0.06 * math.sin((t / 0.35) * math.pi * 0.5))
        else:
            u = (t - 0.35) / 0.65
            half_w = max(0.018, 0.26 * ((1.0 - u * u) ** 0.78))
        # Subtle convex dome across X
        ring = []
        nx = 7
        for ix in range(nx):
            fx = (ix / float(nx - 1)) * 2.0 - 1.0
            xx = fx * half_w
            arch = (1.0 - fx * fx) * 0.058 + (1.0 - abs(t - 0.4)) * 0.020
            ring.append((xx, 0.042 + arch, z_pos))
        for ix in range(nx - 1, -1, -1):
            fx = (ix / float(nx - 1)) * 2.0 - 1.0
            xx = fx * half_w
            arch = (1.0 - fx * fx) * 0.058 + (1.0 - abs(t - 0.4)) * 0.020
            ring.append((xx, 0.018 + arch, z_pos))
        rings.append(ring)
    mb.add_loft(rings, UV_OAK, closed_u=True, cap_start=True, cap_end=True)

    # Forged steel perimeter border rim tracing the heater silhouette
    rim_pts = []
    for k in range(13):
        t = k / 12.0
        z_pos = -0.34 + t * 0.68
        hw = 0.262 if t < 0.35 else max(0.018, 0.262 * ((1.0 - ((t - 0.35) / 0.65) ** 2) ** 0.78))
        rim_pts.append((hw, 0.032 + (1.0 - abs(t - 0.4)) * 0.020, z_pos))
    for k in range(12, -1, -1):
        t = k / 12.0
        z_pos = -0.34 + t * 0.68
        hw = 0.262 if t < 0.35 else max(0.018, 0.262 * ((1.0 - ((t - 0.35) / 0.65) ** 2) ** 0.78))
        rim_pts.append((-hw, 0.032 + (1.0 - abs(t - 0.4)) * 0.020, z_pos))
    rim_pts.append(rim_pts[0])
    mb.add_tube(rim_pts, [0.016] * len(rim_pts), UV_STEEL, segs=8)

    # Gilded heraldic cross straps + raised steel umbo boss with brass rivet collar
    mb.add_tube([(0.0, 0.112, -0.31), (0.0, 0.118, 0.0), (0.0, 0.100, 0.30)], [0.016, 0.018, 0.014], UV_GOLD, segs=8)
    mb.add_tube([(-0.24, 0.068, -0.05), (0.0, 0.118, -0.05), (0.24, 0.068, -0.05)], [0.014, 0.018, 0.014], UV_GOLD, segs=8)
    mb.add_sphere(0.0, 0.122, -0.05, 0.072, 0.044, 0.072, UV_STEEL, rings=10, segs=18)
    mb.add_torus(0.0, 0.122, -0.05, 0.074, 0.010, UV_GOLD, major_segs=20, minor_segs=6)
    mb.write_glb(out_path, atlases, crease_deg=48.0)


def build_arrows(out_path: Path, atlases):
    """Embossed stitched-leather quiver with brass buckles holding 7 fletched steel-broadhead arrows."""
    mb = ItemMeshBuilder()
    # Slightly reclined leather quiver body resting naturally on stone floor
    mb.add_tube(
        [(-0.22, 0.065, 0.0), (0.14, 0.115, 0.0)],
        [0.064, 0.078],
        UV_LEATHER,
        segs=18,
        cap_start=True,
        cap_end=False,
    )
    # Dark leather mouth cuff + riveted brass straps
    mb.add_tube([(0.10, 0.110, 0.0), (0.16, 0.118, 0.0)], [0.084, 0.086], UV_DARK_LEATHER, segs=18)
    for rx, ry, rr in [(-0.16, 0.073, 0.070), (-0.02, 0.093, 0.076), (0.10, 0.110, 0.087)]:
        mb.add_tube([(rx - 0.014, ry, 0.0), (rx + 0.014, ry, 0.0)], [rr, rr], UV_GOLD, segs=18)

    # 7 protruding wooden arrows with cream fletching feathers & broadhead tips
    offsets = [
        (0.00, 0.00), (0.032, 0.022), (-0.030, 0.024),
        (0.028, -0.026), (-0.028, -0.024), (0.002, 0.038), (-0.004, -0.036),
    ]
    for oy, oz in offsets:
        mb.add_tube(
            [(0.06, 0.105 + oy, oz), (0.34, 0.144 + oy * 1.15, oz * 1.15)],
            [0.0085, 0.0085],
            UV_YEW,
            segs=8,
        )
        # Cream feather fletching vanes at protruding rear end
        mb.add_box(0.24, 0.130 + oy * 1.1 - 0.004, oz * 1.1 - 0.026, 0.34, 0.144 + oy * 1.1 + 0.004, oz * 1.1 + 0.026, UV_CREAM)
        mb.add_box(0.24, 0.130 + oy * 1.1 - 0.026, oz * 1.1 - 0.004, 0.34, 0.144 + oy * 1.1 + 0.026, oz * 1.1 + 0.004, UV_CREAM)
    # 1 loose broadhead arrow lying beside the quiver for unmistakable silhouette
    mb.add_tube([(-0.24, 0.020, 0.12), (0.24, 0.020, 0.16)], [0.008, 0.008], UV_YEW, segs=8)
    mb.add_tube([(0.23, 0.020, 0.16), (0.32, 0.020, 0.168)], [0.020, 0.002], UV_MITHRIL, segs=4)
    mb.write_glb(out_path, atlases)


def build_gold_coins(out_path: Path, atlases):
    """Open cinched leather treasure pouch overflowing with gleaming stacks & scattered gold sovereigns."""
    mb = ItemMeshBuilder()
    # Plump leather pouch sitting slightly back (-Z)
    mb.add_sphere(-0.04, 0.072, -0.07, 0.125, 0.074, 0.110, UV_LEATHER, rings=10, segs=18)
    mb.add_frustum_y(-0.04, -0.07, 0.115, 0.175, 0.056, 0.086, UV_DARK_LEATHER, segs=16, cap_top=False)
    mb.add_torus(-0.04, 0.125, -0.07, 0.062, 0.011, UV_GOLD, major_segs=18, minor_segs=6)
    # Gold coins brimming inside the open pouch mouth
    mb.add_sphere(-0.04, 0.135, -0.07, 0.056, 0.026, 0.056, UV_GOLD, rings=7, segs=14)

    # Stacked columns & scattered individual gold sovereign coins spilling onto the floor
    stacks = [
        (0.08, 0.04, 7),
        (0.14, -0.02, 5),
        (0.02, 0.09, 6),
        (-0.09, 0.08, 4),
        (0.11, 0.11, 3),
        (-0.15, 0.02, 3),
    ]
    for sx, sz, count in stacks:
        for k in range(count):
            jitter_x = math.sin(k * 2.1 + sx * 17.0) * 0.004
            jitter_z = math.cos(k * 1.7 + sz * 19.0) * 0.004
            y0 = k * 0.0115
            mb.add_frustum_y(sx + jitter_x, sz + jitter_z, y0, y0 + 0.0105, 0.032, 0.031, UV_GOLD, segs=14)
    # Scattered loose coins + 2 gleaming silver mithril pieces
    loose = [
        (0.18, 0.07, UV_GOLD), (0.04, 0.16, UV_GOLD), (-0.04, 0.15, UV_MITHRIL),
        (-0.16, 0.10, UV_GOLD), (0.19, -0.08, UV_MITHRIL), (0.01, -0.17, UV_GOLD),
    ]
    for lx, lz, uv_c in loose:
        mb.add_frustum_y(lx, lz, 0.0, 0.010, 0.032, 0.031, uv_c, segs=14)
    mb.write_glb(out_path, atlases, crease_deg=44.0)


# ---------------------------------------------------------------------------
# HIGH-FIDELITY DROPPED DUNGEON ITEMS (Smooth-Shaded Full PBR)
# ---------------------------------------------------------------------------

def build_shot_pouch(out_path: Path, atlases):
    """Leather sling-shot pouch with gleaming iron shot pellets."""
    mb = ItemMeshBuilder()
    mb.add_sphere(0.0, 0.11, 0.0, 0.12, 0.11, 0.12, UV_LEATHER, rings=10, segs=18)
    mb.add_frustum_y(0.0, 0.0, 0.18, 0.25, 0.045, 0.075, UV_LEATHER, segs=16)
    mb.add_torus(0.0, 0.19, 0.0, 0.052, 0.011, UV_GOLD, major_segs=18, minor_segs=6)
    for px, pz in ((0.16, 0.06), (0.21, -0.02), (0.14, -0.08), (-0.16, 0.05)):
        mb.add_sphere(px, 0.032, pz, 0.032, 0.032, 0.032, UV_IRON, rings=8, segs=12)
    mb.write_glb(out_path, atlases)


def build_boots(out_path: Path, atlases):
    """Pair of cuffed medieval leather & iron-shod boots."""
    mb = ItemMeshBuilder()
    for _side, sx, yaw_off in ((-1, -0.12, 0.0), (1, 0.12, 0.04)):
        mb.add_box(sx - 0.065, 0.0, -0.14 + yaw_off, sx + 0.065, 0.035, 0.16 + yaw_off, UV_DARK_LEATHER)
        mb.add_sphere(sx, 0.068, 0.08 + yaw_off, 0.062, 0.050, 0.095, UV_LEATHER, rings=8, segs=14)
        mb.add_frustum_y(sx, -0.03 + yaw_off, 0.06, 0.34, 0.064, 0.074, UV_LEATHER, segs=16)
        mb.add_frustum_y(sx, -0.03 + yaw_off, 0.30, 0.365, 0.082, 0.088, UV_DARK_LEATHER, segs=16)
        mb.add_torus(sx, 0.24, -0.03 + yaw_off, 0.074, 0.009, UV_GOLD, major_segs=16, minor_segs=6)
    mb.write_glb(out_path, atlases)


def build_gloves(out_path: Path, atlases):
    """Pair of articulated steel-and-leather medieval gauntlets with flared brass-trimmed cuffs,
    raised knuckle guard, and naturally curved segmented fingers."""
    mb = ItemMeshBuilder()
    for side, sx in ((-1.0, -0.14), (1.0, 0.14)):
        # Flared armored wrist cuff (lofted tapered oval tube)
        cuff_rings = []
        for z, rx, ry, cy in [(-0.18, 0.088, 0.056, 0.058), (-0.12, 0.074, 0.048, 0.052), (-0.05, 0.068, 0.042, 0.046)]:
            ring = []
            for s in range(16):
                a = 2.0 * math.pi * s / 16
                ring.append((sx + math.cos(a) * rx, cy + math.sin(a) * ry, z))
            cuff_rings.append(ring)
        mb.add_loft(cuff_rings, UV_DARK_LEATHER, closed_u=True, cap_start=True, cap_end=True)
        # Ornate gold cuff trim band + riveted steel wrist lame
        mb.add_torus(sx, 0.056, -0.165, 0.072, 0.012, UV_GOLD, major_segs=18, minor_segs=7, tilt_x=math.pi * 0.5)
        mb.add_sphere(sx, 0.056, -0.08, 0.074, 0.036, 0.046, UV_STEEL, rings=8, segs=16)

        # Leather palm + domed steel metacarpal backplate
        mb.add_box(sx - 0.062, 0.008, -0.05, sx + 0.062, 0.048, 0.045, UV_LEATHER)
        mb.add_sphere(sx, 0.058, 0.00, 0.072, 0.038, 0.066, UV_STEEL, rings=10, segs=16)
        # Raised riveted knuckle ridge bar
        mb.add_tube([(sx - 0.066, 0.066, 0.046), (sx + 0.066, 0.066, 0.046)], [0.018, 0.018], UV_GOLD, segs=10)

        # 4 naturally curled, segmented armored fingers
        for f in range(4):
            fx = sx + (-0.046 + f * 0.031)
            flen = 0.092 if f in (1, 2) else 0.076
            mb.add_tube(
                [(fx, 0.054, 0.045), (fx, 0.050, 0.045 + flen * 0.52), (fx, 0.026, 0.045 + flen)],
                [0.015, 0.013, 0.010], UV_STEEL, segs=8, cap_end=True,
            )
            mb.add_sphere(fx, 0.053, 0.045 + flen * 0.50, 0.015, 0.013, 0.015, UV_MITHRIL, rings=6, segs=8)

        # Articulated inner thumb plate
        tx_in = sx - side * 0.066
        mb.add_tube(
            [(tx_in, 0.038, -0.01), (tx_in - side * 0.024, 0.036, 0.045), (tx_in - side * 0.018, 0.024, 0.088)],
            [0.018, 0.015, 0.011], UV_STEEL, segs=8, cap_end=True,
        )
    mb.write_glb(out_path, atlases)


def build_helm(out_path: Path, atlases):
    """Sculpted medieval knight spangenhelm / barbute with domed steel skull, riveted gold bands,
    protective cheek guards, nasal bar, brow ridge, and swept crimson-gold crest."""
    mb = ItemMeshBuilder()
    # Domed ogival steel skull (slight pointed medieval crown)
    helm_rings = []
    for y, rx, rz in [
        (0.02, 0.172, 0.186),
        (0.11, 0.176, 0.194),
        (0.19, 0.178, 0.196),
        (0.27, 0.152, 0.168),
        (0.34, 0.095, 0.106),
        (0.385, 0.022, 0.024),
    ]:
        ring = []
        for s in range(24):
            a = 2.0 * math.pi * s / 24
            # Slight brow cutout at front (+Z) below y=0.14
            ca, sa = math.cos(a), math.sin(a)
            r_mod = 1.04 if (sa > 0.45 and y < 0.15) else 1.0
            ring.append((ca * rx * r_mod, y, sa * rz * r_mod))
        helm_rings.append(ring)
    mb.add_loft(helm_rings, UV_STEEL, closed_u=True, cap_start=False, cap_end=True)

    # Flared neck guard skirt (-Z) & protective cheek plates (+-X)
    mb.add_frustum_y(0, -0.03, 0.0, 0.075, 0.184, 0.174, UV_IRON, segs=22, cap_top=False)
    for side in (-1.0, 1.0):
        mb.add_sphere(side * 0.155, 0.068, 0.068, 0.042, 0.088, 0.092, UV_STEEL, rings=8, segs=14)
        mb.add_sphere(side * 0.168, 0.120, 0.075, 0.014, 0.014, 0.014, UV_GOLD, rings=6, segs=8)

    # Riveted golden brow circlet + cross-ribs + sculpted nasal guard
    mb.add_torus(0, 0.152, 0, 0.184, 0.016, UV_GOLD, major_segs=26, minor_segs=8)
    for ri in range(8):
        ra = ri * (2.0 * math.pi / 8.0)
        mb.add_sphere(math.cos(ra) * 0.195, 0.152, math.sin(ra) * 0.204, 0.010, 0.010, 0.010, UV_MITHRIL, rings=5, segs=8)
    # Prominent T-visor brow + reinforced nasal guard (+Z)
    mb.add_tube([(-0.11, 0.150, 0.182), (0.0, 0.162, 0.206), (0.11, 0.150, 0.182)], [0.018, 0.022, 0.018], UV_GOLD, segs=8)
    mb.add_tube([(0.0, 0.168, 0.202), (0.0, 0.095, 0.214), (0.0, 0.022, 0.200)], [0.019, 0.016, 0.012], UV_MITHRIL, segs=8)

    # Sweeping curved crest & flowing crimson plume along spine (-Z to +Z)
    crest_pts = [(0.0, 0.34, 0.12), (0.0, 0.41, 0.02), (0.0, 0.40, -0.10), (0.0, 0.30, -0.21), (0.0, 0.14, -0.25)]
    mb.add_tube(crest_pts, [0.028, 0.038, 0.040, 0.032, 0.015], UV_RUBY, segs=10)
    mb.add_tube([(0.0, 0.31, 0.13), (0.0, 0.38, 0.01), (0.0, 0.34, -0.13)], [0.016, 0.018, 0.015], UV_GOLD, segs=8)
    mb.write_glb(out_path, atlases)


def build_crown(out_path: Path, atlases):
    """Royal golden jeweled crown with 6 spires and ruby/emerald/sapphire gems."""
    mb = ItemMeshBuilder()
    mb.add_torus(0, 0.055, 0, 0.16, 0.032, UV_GOLD, major_segs=24, minor_segs=10)
    mb.add_frustum_y(0, 0, 0.035, 0.15, 0.166, 0.176, UV_GOLD, segs=22, cap_bot=False, cap_top=False)
    gems = (UV_RUBY, UV_STARLIGHT, UV_EMERALD)
    for s in range(6):
        a = 2.0 * math.pi * s / 6.0
        px, pz = math.cos(a) * 0.166, math.sin(a) * 0.166
        mb.add_frustum_y(px, pz, 0.14, 0.26, 0.036, 0.005, UV_GOLD, segs=8, cap_top=False)
        mb.add_sphere(px, 0.265, pz, 0.013, 0.013, 0.013, UV_GOLD, rings=6, segs=10)
        mb.add_sphere(px * 1.07, 0.10, pz * 1.07, 0.024, 0.028, 0.024, gems[s % 3], rings=8, segs=10)
    mb.write_glb(out_path, atlases)


def build_cloak(out_path: Path, atlases):
    """Naturally folded & draped hooded traveler's cloak with layered rippled cloth waves,
    gold border hem, stitched hood, and ornate jeweled fibula brooch clasp."""
    mb = ItemMeshBuilder()
    # Draped rectangular folded cloth pile with natural soft pleats (no hat dome!)
    for layer_i, (ly, w, d, rot_y) in enumerate(((0.028, 0.28, 0.21, 0.08), (0.068, 0.24, 0.18, -0.10), (0.104, 0.19, 0.15, 0.04))):
        rings = []
        for s_row in range(5):
            ft = (s_row / 4.0) * 2.0 - 1.0
            ring = []
            for s_col in range(18):
                a = 2.0 * math.pi * s_col / 18
                pleat = 1.0 + 0.08 * math.sin(a * 5.0 + layer_i * 1.3)
                # Rounded folded cloth rectangle profile
                ca, sa = math.cos(a), math.sin(a)
                rx = math.copysign(abs(ca) ** 0.72, ca) * w * pleat
                rz = math.copysign(abs(sa) ** 0.72, sa) * d * pleat
                px = rx * math.cos(rot_y) - rz * math.sin(rot_y)
                pz = rx * math.sin(rot_y) + rz * math.cos(rot_y)
                py = ly + ft * 0.022 + 0.010 * math.cos(a * 3.0 + layer_i) * (1.0 - abs(ft))
                ring.append((px, max(0.002, py), pz))
            rings.append(ring)
        mb.add_loft(rings, UV_CLOAK, closed_u=True, cap_start=True, cap_end=True)

    # Draped open cowl / collar fold resting atop the bundle
    mb.add_tube(
        [(-0.18, 0.105, 0.06), (-0.11, 0.145, -0.06), (0.0, 0.155, -0.10), (0.11, 0.145, -0.06), (0.18, 0.105, 0.06)],
        [0.036, 0.044, 0.048, 0.044, 0.036], UV_CLOAK, segs=10,
    )
    # Subtle braided gold trim piping along front fold edge
    mb.add_tube(
        [(-0.22, 0.072, 0.14), (-0.08, 0.095, 0.16), (0.08, 0.095, 0.15), (0.21, 0.068, 0.12)],
        [0.012, 0.014, 0.014, 0.012], UV_GOLD, segs=8,
    )
    # Ornate bronze-and-emerald fibula cloak brooch resting prominently on top
    mb.add_torus(0.0, 0.142, 0.065, 0.048, 0.012, UV_GOLD, major_segs=20, minor_segs=8)
    mb.add_tube([(-0.056, 0.148, 0.065), (0.058, 0.148, 0.065)], [0.007, 0.005], UV_GOLD, segs=6)
    mb.add_sphere(0.0, 0.152, 0.065, 0.025, 0.018, 0.025, UV_EMERALD, rings=8, segs=12)
    mb.write_glb(out_path, atlases)


def build_armor(out_path: Path, atlases, body_uv, trim_uv, pauldron_uv):
    """Anatomically sculpted medieval cuirass with median chest keel, segmented waist faulds/tassets,
    multi-lame curved pauldrons, gorget collar, leather belt & buckle, and dragon-scale plates."""
    mb = ItemMeshBuilder()
    # Sculpted cuirass breastplate + flared waist fauld loft
    cuirass_rings = []
    for y, rx, rz, keel_amt in [
        (0.00, 0.218, 0.158, 0.05),
        (0.08, 0.200, 0.146, 0.06),
        (0.16, 0.172, 0.132, 0.08),
        (0.28, 0.204, 0.168, 0.14),
        (0.40, 0.232, 0.174, 0.16),
        (0.49, 0.184, 0.138, 0.08),
    ]:
        ring = []
        for s in range(24):
            a = 2.0 * math.pi * s / 24
            ca, sa = math.cos(a), math.sin(a)
            keel = 1.0 + (keel_amt if sa > 0 else 0.0) * (sa ** 3)
            pect = 1.0 + (0.04 if (y > 0.26 and y < 0.44 and sa > 0.2) else 0.0) * math.sin(ca * math.pi) ** 2
            ring.append((ca * rx * pect, y, sa * rz * keel))
        cuirass_rings.append(ring)
    mb.add_loft(cuirass_rings, body_uv, closed_u=True, cap_start=True, cap_end=True)

    # Segmented armored waist faulds / hip tassets (3 overlapping bands)
    for fi, fy in enumerate((0.12, 0.07, 0.02)):
        mb.add_torus(0.0, fy, 0.0, 0.178 + fi * 0.016, 0.018, trim_uv if fi == 0 else body_uv, major_segs=22, minor_segs=7)

    # Crossed chest baldric strap hugging cleanly outside the breastplate keel + ornate belt buckle
    mb.add_tube([(-0.155, 0.47, 0.155), (0.0, 0.31, 0.215), (0.145, 0.165, 0.165)], [0.022, 0.024, 0.022], UV_DARK_LEATHER, segs=8)
    mb.add_torus(0, 0.162, 0, 0.180, 0.022, UV_DARK_LEATHER, major_segs=24, minor_segs=8)
    mb.add_box(-0.048, 0.122, 0.162, 0.048, 0.200, 0.206, UV_GOLD)
    mb.add_box(-0.026, 0.140, 0.198, 0.026, 0.182, 0.214, UV_IRON)

    # Multi-lame sculpted curved pauldrons (3 layered overlapping plates per shoulder, not round balls!)
    for side in (-1.0, 1.0):
        for li, (dx, dy, sr, lr) in enumerate(((0.225, 0.455, 0.118, 0.068), (0.262, 0.398, 0.108, 0.058), (0.285, 0.345, 0.095, 0.048))):
            mb.add_sphere(side * dx, dy, 0.0, sr, lr, sr * 1.15, pauldron_uv if li == 0 else body_uv, rings=8, segs=16)
            mb.add_torus(side * dx, dy - lr * 0.42, 0.0, sr * 0.92, 0.011, UV_GOLD, major_segs=18, minor_segs=6, tilt_z=side * 0.32)

    # High riveted gorget collar + shoulder clasps
    mb.add_torus(0, 0.495, 0, 0.140, 0.028, trim_uv, major_segs=22, minor_segs=8)
    mb.add_torus(0, 0.515, 0, 0.132, 0.012, UV_GOLD, major_segs=22, minor_segs=6)

    # Overlapping sculpted dragon-scale plates & dorsal ridge when Dragon Scale Mail
    if body_uv == UV_RUBY:
        for row_i, sy in enumerate((0.21, 0.28, 0.35, 0.42)):
            for col_i in range(-2, 3):
                sa = col_i * 0.38 + (0.19 if row_i % 2 else 0.0)
                sx = math.sin(sa) * 0.210
                sz = math.cos(sa) * 0.205
                mb.add_sphere(sx, sy, sz, 0.036, 0.032, 0.018, UV_GOLD if (row_i + col_i) % 2 == 0 else UV_RUBY, rings=6, segs=10)
    mb.write_glb(out_path, atlases)


def build_amulet(out_path: Path, atlases):
    """Ornate medieval talisman: draped linked gold chain, filigree oval medallion & faceted emerald."""
    mb = ItemMeshBuilder()
    chain_pts = []
    chain_rads = []
    for i in range(21):
        t = (i / 20.0) * 2.0 * math.pi
        cx = math.sin(t) * (0.145 - 0.03 * math.cos(t))
        cz = -0.055 + math.cos(t) * 0.165
        cy = 0.022 + 0.008 * math.sin(t * 6.0)
        chain_pts.append((cx, cy, cz))
        chain_rads.append(0.011 + 0.003 * (i % 2))
    mb.add_tube(chain_pts, chain_rads, UV_GOLD, segs=10)
    mb.add_torus(0.0, 0.042, 0.095, 0.024, 0.008, UV_GOLD, major_segs=16, minor_segs=6, tilt_x=1.2)
    mb.add_sphere(0.0, 0.036, 0.170, 0.072, 0.022, 0.088, UV_GOLD, rings=9, segs=18)
    mb.add_torus(0.0, 0.044, 0.170, 0.074, 0.013, UV_GOLD, major_segs=22, minor_segs=8)
    for s in range(6):
        a = s * (math.pi / 3.0)
        mb.add_sphere(math.cos(a) * 0.074, 0.048, 0.170 + math.sin(a) * 0.082, 0.013, 0.013, 0.013, UV_MITHRIL, rings=6, segs=10)
    mb.add_frustum_y(0.0, 0.170, 0.048, 0.080, 0.046, 0.026, UV_EMERALD, segs=8)
    mb.write_glb(out_path, atlases, crease_deg=42.0)


def build_ring(out_path: Path, atlases):
    """Crafted medieval jeweled signet ring with chamfered gold shank, 4 crown prongs & faceted gem."""
    mb = ItemMeshBuilder()
    mb.add_torus(0, 0.105, 0, 0.102, 0.024, UV_GOLD, major_segs=28, minor_segs=12, tilt_x=0.92)
    mb.add_torus(0, 0.105, 0, 0.104, 0.009, UV_MITHRIL, major_segs=26, minor_segs=8, tilt_x=0.92)
    mb.add_frustum_y(0.0, 0.068, 0.155, 0.198, 0.046, 0.054, UV_GOLD, segs=8)
    for s in range(4):
        a = s * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        mb.add_tube(
            [(ca * 0.046, 0.185, 0.068 + sa * 0.046), (ca * 0.050, 0.228, 0.068 + sa * 0.050), (ca * 0.036, 0.244, 0.068 + sa * 0.036)],
            [0.009, 0.008, 0.006],
            UV_GOLD,
            segs=8,
        )
    mb.add_frustum_y(0.0, 0.068, 0.190, 0.220, 0.010, 0.044, UV_STARLIGHT, segs=8)
    mb.add_frustum_y(0.0, 0.068, 0.220, 0.246, 0.044, 0.024, UV_STARLIGHT, segs=8)
    mb.write_glb(out_path, atlases, crease_deg=40.0)


def build_rod(out_path: Path, atlases):
    """Runed silver-mithril arcane rod with collared gold bands, 4-claw emitter cage & faceted crystal."""
    mb = ItemMeshBuilder()
    mb.add_tube([(-0.42, 0.055, 0.0), (-0.34, 0.055, 0.0)], [0.004, 0.024], UV_GOLD, segs=12)
    mb.add_tube([(-0.34, 0.055, 0.0), (0.24, 0.055, 0.0)], [0.022, 0.027], UV_MITHRIL, segs=18)
    for rx, rr in ((-0.31, 0.030), (-0.12, 0.029), (0.06, 0.030), (0.21, 0.035)):
        mb.add_tube([(rx - 0.014, 0.055, 0.0), (rx + 0.014, 0.055, 0.0)], [rr, rr], UV_GOLD, segs=16)
    for s in range(4):
        a = s * math.pi * 0.5 + 0.4
        cy, cz = math.cos(a), math.sin(a)
        mb.add_tube(
            [(0.23, 0.055 + cy * 0.028, cz * 0.028), (0.31, 0.055 + cy * 0.058, cz * 0.058), (0.40, 0.055 + cy * 0.034, cz * 0.034)],
            [0.008, 0.007, 0.005],
            UV_GOLD,
            segs=8,
        )
    mb.add_tube([(0.25, 0.055, 0.0), (0.33, 0.055, 0.0), (0.43, 0.055, 0.0)], [0.006, 0.044, 0.004], UV_STARLIGHT, segs=6)
    mb.write_glb(out_path, atlases, crease_deg=44.0)


def build_item_mushroom(out_path: Path, atlases):
    """Organic cluster of 4 curved-stem spotted fantasy dungeon mushrooms with pleated gill skirts."""
    mb = ItemMeshBuilder()
    mb.add_sphere(0.0, 0.016, 0.0, 0.20, 0.024, 0.18, UV_CLOAK, rings=7, segs=16)
    specs = [
        (0.00, 0.00, 0.27, 0.145, 0.03, 0.01),
        (-0.14, 0.08, 0.18, 0.100, -0.04, 0.02),
        (0.13, -0.07, 0.16, 0.092, 0.03, -0.03),
        (-0.04, -0.12, 0.11, 0.064, -0.02, -0.02),
    ]
    for cx, cz, h, cap_r, lean_x, lean_z in specs:
        mb.add_tube(
            [(cx, 0.01, cz), (cx + lean_x * 0.4, h * 0.38, cz + lean_z * 0.4), (cx + lean_x, h * 0.76, cz + lean_z)],
            [cap_r * 0.34, cap_r * 0.24, cap_r * 0.22],
            UV_CREAM,
            segs=12,
        )
        tx, tz = cx + lean_x, cz + lean_z
        mb.add_torus(tx, h * 0.56, tz, cap_r * 0.28, cap_r * 0.07, UV_CREAM, major_segs=14, minor_segs=6)
        mb.add_frustum_y(tx, tz, h * 0.68, h * 0.76, cap_r * 0.92, cap_r * 0.35, UV_CREAM, segs=18)
        mb.add_sphere(tx, h * 0.76, tz, cap_r, cap_r * 0.56, cap_r, UV_MUSH_CAP, rings=10, segs=18)
    mb.write_glb(out_path, atlases)


def build_potion(out_path: Path, atlases):
    """High-fidelity sculpted alchemical glass potion flask with brass filigree, cork, twine & parchment tag."""
    mb = ItemMeshBuilder()
    mb.add_frustum_y(0, 0, 0.00, 0.026, 0.082, 0.070, UV_MITHRIL, segs=18)
    # Smooth turned alchemical belly loft
    belly_rings = []
    for y, r in [(0.024, 0.068), (0.065, 0.118), (0.125, 0.132), (0.180, 0.114), (0.232, 0.046)]:
        belly_rings.append([(math.cos(2.0 * math.pi * s / 18) * r, y, math.sin(2.0 * math.pi * s / 18) * r) for s in range(18)])
    mb.add_loft(belly_rings, UV_EMERALD, closed_u=True, cap_start=True, cap_end=False)
    mb.add_torus(0, 0.130, 0, 0.133, 0.009, UV_GOLD, major_segs=22, minor_segs=8)
    mb.add_frustum_y(0, 0, 0.230, 0.320, 0.045, 0.036, UV_MITHRIL, segs=18)
    mb.add_torus(0, 0.320, 0, 0.044, 0.011, UV_MITHRIL, major_segs=18, minor_segs=8)
    mb.add_frustum_y(0, 0, 0.315, 0.378, 0.030, 0.038, UV_YEW, segs=16)
    mb.add_torus(0, 0.255, 0, 0.047, 0.008, UV_CREAM, major_segs=18, minor_segs=6)
    mb.add_box(0.056, 0.165, -0.026, 0.122, 0.226, 0.026, UV_CREAM)
    mb.write_glb(out_path, atlases)


def build_flask(out_path: Path, atlases):
    """Leather-bound brass-mounted medieval oil flask with stitched collar & chained stopper."""
    mb = ItemMeshBuilder()
    mb.add_frustum_y(0, 0, 0.00, 0.030, 0.105, 0.112, UV_GOLD, segs=18)
    mb.add_frustum_y(0, 0, 0.028, 0.205, 0.112, 0.108, UV_LEATHER, segs=18)
    mb.add_frustum_y(0, 0, 0.202, 0.265, 0.108, 0.044, UV_GOLD, segs=18)
    mb.add_frustum_y(0, 0, 0.262, 0.328, 0.042, 0.036, UV_GOLD, segs=16)
    mb.add_frustum_y(0, 0, 0.325, 0.368, 0.028, 0.034, UV_DARK_LEATHER, segs=14)
    mb.add_torus(-0.116, 0.165, 0.0, 0.022, 0.007, UV_GOLD, major_segs=14, minor_segs=6, tilt_x=1.57)
    mb.add_torus(0.116, 0.165, 0.0, 0.022, 0.007, UV_GOLD, major_segs=14, minor_segs=6, tilt_x=1.57)
    mb.add_box(-0.114, 0.095, -0.022, 0.114, 0.128, 0.022, UV_DARK_LEATHER)
    mb.write_glb(out_path, atlases)


def build_spellbook(out_path: Path, atlases):
    """Ornate leather-bound medieval grimoire with raised 5-band spine, gilded pages, brass corners & gem."""
    mb = ItemMeshBuilder()
    mb.add_box(-0.175, 0.000, -0.225, 0.175, 0.024, 0.225, UV_CLOAK)
    mb.add_box(-0.175, 0.096, -0.225, 0.175, 0.122, 0.225, UV_CLOAK)
    mb.add_box(-0.155, 0.024, -0.205, 0.162, 0.096, 0.205, UV_CREAM)
    mb.add_tube([(-0.175, 0.061, -0.222), (-0.175, 0.061, 0.222)], [0.062, 0.062], UV_DARK_LEATHER, segs=16)
    for rz in (-0.16, -0.08, 0.0, 0.08, 0.16):
        mb.add_tube([(-0.178, 0.061, rz - 0.012), (-0.178, 0.061, rz + 0.012)], [0.068, 0.068], UV_GOLD, segs=14)
    for sx in (-1, 1):
        for sz in (-1, 1):
            cx0 = 0.105 if sx > 0 else -0.178
            cx1 = 0.178 if sx > 0 else -0.105
            cz0 = 0.155 if sz > 0 else -0.228
            cz1 = 0.228 if sz > 0 else -0.155
            mb.add_box(cx0, 0.114, cz0, cx1, 0.132, cz1, UV_GOLD)
    mb.add_box(0.158, 0.018, -0.036, 0.186, 0.126, 0.036, UV_GOLD)
    mb.add_torus(0.01, 0.124, 0.0, 0.068, 0.012, UV_GOLD, major_segs=22, minor_segs=8)
    mb.add_frustum_y(0.01, 0.0, 0.120, 0.148, 0.044, 0.020, UV_STARLIGHT, segs=8)
    mb.write_glb(out_path, atlases, crease_deg=44.0)


def build_wand(out_path: Path, atlases):
    """Runic dark-wood arcane wand with helical gold wire wrap, turned pommel & crystal emitter."""
    mb = ItemMeshBuilder()
    mb.add_sphere(-0.32, 0.045, 0.0, 0.026, 0.026, 0.026, UV_GOLD, rings=8, segs=14)
    mb.add_tube([(-0.30, 0.045, 0.0), (0.28, 0.045, 0.0)], [0.020, 0.011], UV_DARK_LEATHER, segs=16)
    helix_pts = []
    helix_rads = []
    for i in range(29):
        t = i / 28.0
        hx = -0.24 + t * 0.44
        r = 0.022 - t * 0.008
        ang = t * 5.0 * 2.0 * math.pi
        helix_pts.append((hx, 0.045 + math.cos(ang) * r, math.sin(ang) * r))
        helix_rads.append(0.0045)
    mb.add_tube(helix_pts, helix_rads, UV_GOLD, segs=8)
    for s in range(3):
        a = s * (2.0 * math.pi / 3.0)
        cy, cz = math.cos(a), math.sin(a)
        mb.add_tube(
            [(0.25, 0.045 + cy * 0.012, cz * 0.012), (0.31, 0.045 + cy * 0.032, cz * 0.032), (0.35, 0.045 + cy * 0.018, cz * 0.018)],
            [0.0055, 0.0045, 0.0035],
            UV_GOLD,
            segs=6,
        )
    mb.add_tube([(0.28, 0.045, 0.0), (0.33, 0.045, 0.0), (0.38, 0.045, 0.0)], [0.005, 0.028, 0.003], UV_STARLIGHT, segs=6)
    mb.write_glb(out_path, atlases)


def build_chest(out_path: Path, atlases):
    """Sturdy oak & riveted forged-iron medieval dungeon treasure chest with smooth barrel lid & brass lock."""
    mb = ItemMeshBuilder()
    mb.add_box(-0.34, 0.00, -0.21, 0.34, 0.28, 0.21, UV_OAK)
    mb.add_box(-0.36, 0.00, -0.225, 0.36, 0.045, 0.225, UV_IRON)
    # Smooth curved barrel-vaulted oak lid
    lid_rings = []
    for x in (-0.345, 0.345):
        ring = []
        for k in range(13):
            a = (k / 12.0) * math.pi
            ring.append((x, 0.275 + math.sin(a) * 0.148, -math.cos(a) * 0.215))
        ring.append((x, 0.275, -0.215))
        lid_rings.append(ring)
    mb.add_loft(lid_rings, UV_OAK, closed_u=True, cap_start=True, cap_end=True)

    for bx in (-0.31, 0.0, 0.31):
        mb.add_box(bx - 0.028, 0.00, -0.226, bx + 0.028, 0.29, 0.226, UV_IRON)
        band_pts = [(bx, 0.278 + math.sin((k / 10.0) * math.pi) * 0.154, -math.cos((k / 10.0) * math.pi) * 0.224) for k in range(11)]
        mb.add_tube(band_pts, [0.016] * 11, UV_IRON, segs=8)
    mb.add_box(-0.36, 0.255, -0.228, 0.36, 0.295, 0.228, UV_IRON)
    mb.add_box(-0.068, 0.185, 0.212, 0.068, 0.315, 0.242, UV_GOLD)
    mb.add_box(-0.016, 0.215, 0.236, 0.016, 0.265, 0.248, UV_IRON)
    mb.add_torus(-0.365, 0.17, 0.0, 0.052, 0.011, UV_IRON, major_segs=16, minor_segs=6, tilt_x=1.57)
    mb.add_torus(0.365, 0.17, 0.0, 0.052, 0.011, UV_IRON, major_segs=16, minor_segs=6, tilt_x=1.57)
    mb.write_glb(out_path, atlases, crease_deg=44.0)


def build_food_ration(out_path: Path, atlases):
    """Adventurer's travel ration pack: scored hearth bread loaf, cheese wedge, wrapped parcel & canteen."""
    mb = ItemMeshBuilder()
    mb.add_box(-0.24, 0.00, -0.19, 0.24, 0.014, 0.19, UV_DARK_LEATHER)
    mb.add_sphere(-0.08, 0.058, 0.02, 0.135, 0.058, 0.082, UV_YEW, rings=10, segs=18)
    for sx in (-0.13, -0.08, -0.03):
        mb.add_box(sx - 0.008, 0.104, -0.04, sx + 0.008, 0.118, 0.06, UV_CREAM)
    mb.add_frustum_y(0.11, 0.06, 0.014, 0.088, 0.076, 0.072, UV_GOLD, segs=3)
    mb.add_box(-0.04, 0.014, -0.155, 0.16, 0.078, -0.045, UV_CREAM)
    mb.add_box(-0.044, 0.012, -0.108, 0.164, 0.082, -0.092, UV_LEATHER)
    mb.add_box(0.052, 0.012, -0.159, 0.068, 0.082, -0.041, UV_LEATHER)
    mb.add_sphere(-0.14, 0.072, -0.11, 0.062, 0.064, 0.044, UV_LEATHER, rings=9, segs=14)
    mb.add_frustum_y(-0.14, -0.11, 0.125, 0.165, 0.018, 0.016, UV_YEW, segs=12)
    mb.write_glb(out_path, atlases)


def build_bolts(out_path: Path, atlases):
    """Bundle of short, heavy steel-headed crossbow bolts in a strapped leather case."""
    mb = ItemMeshBuilder()
    mb.add_frustum_y(0.0, 0.0, 0.0, 0.24, 0.075, 0.088, UV_DARK_LEATHER, segs=16)
    mb.add_frustum_y(0.0, 0.0, 0.05, 0.08, 0.084, 0.086, UV_GOLD, segs=16)
    mb.add_frustum_y(0.0, 0.0, 0.17, 0.20, 0.089, 0.091, UV_GOLD, segs=16)
    offsets = [(0.0, 0.0), (0.036, 0.02), (-0.036, 0.02), (0.024, -0.034), (-0.026, -0.032)]
    for ox, oz in offsets:
        mb.add_frustum_y(ox, oz, 0.20, 0.36, 0.011, 0.011, UV_YEW, segs=10)
        mb.add_frustum_y(ox, oz, 0.36, 0.44, 0.020, 0.0, UV_STEEL, segs=4)
    mb.write_glb(out_path, atlases)


def build_whip(out_path: Path, atlases):
    """Coiled dark braided leather whip with wrapped wooden handle and bronze ferrule."""
    mb = ItemMeshBuilder()
    mb.add_tube([(-0.26, 0.04, 0.12), (-0.06, 0.04, 0.16)], [0.024, 0.020], UV_OAK, segs=14)
    mb.add_sphere(-0.27, 0.04, 0.118, 0.028, 0.028, 0.028, UV_GOLD, rings=8, segs=12)
    coil_pts = []
    coil_rad = []
    steps = 30
    for i in range(steps):
        t = i / float(steps - 1)
        ang = t * math.pi * 3.8
        r = 0.20 - t * 0.10
        y = 0.035 + 0.022 * (t * 1.4)
        coil_pts.append((math.cos(ang) * r, y, math.sin(ang) * r))
        coil_rad.append(0.017 * (1.0 - 0.65 * t))
    mb.add_tube(coil_pts, coil_rad, UV_DARK_LEATHER, segs=10)
    mb.write_glb(out_path, atlases)


def build_flail(out_path: Path, atlases):
    """Medieval spiked ball-and-chain flail with iron-banded oak haft and heavy spiked morningstar head."""
    mb = ItemMeshBuilder()
    mb.add_tube([(-0.36, 0.050, 0.0), (0.04, 0.050, 0.0)], [0.026, 0.032], UV_OAK, segs=16)
    mb.add_torus(-0.33, 0.050, 0.0, 0.030, 0.010, UV_GOLD, major_segs=16, minor_segs=7, tilt_z=math.pi * 0.5)
    mb.add_torus(-0.16, 0.050, 0.0, 0.030, 0.008, UV_DARK_LEATHER, major_segs=16, minor_segs=6, tilt_z=math.pi * 0.5)
    mb.add_torus(0.03, 0.050, 0.0, 0.035, 0.012, UV_STEEL, major_segs=16, minor_segs=7, tilt_z=math.pi * 0.5)
    for i, (cx, cz) in enumerate([(0.095, 0.01), (0.145, 0.03), (0.195, 0.045)]):
        mb.add_torus(cx, 0.055, cz, 0.026, 0.008, UV_STEEL, major_segs=14, minor_segs=6, tilt_x=(1.2 if i % 2 else 0.2))
    bx, by, bz = 0.295, 0.102, 0.055
    mb.add_sphere(bx, by, bz, 0.084, 0.084, 0.084, UV_IRON, rings=12, segs=18)
    mb.add_torus(bx, by, bz, 0.085, 0.010, UV_GOLD, major_segs=20, minor_segs=6)
    for sx, sy, sz in [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1), (0.7, 0.7, 0), (-0.7, 0.7, 0), (0.7, 0.5, 0.5), (-0.7, 0.5, -0.5)]:
        nrm = math.sqrt(sx * sx + sy * sy + sz * sz)
        sx, sy, sz = sx / nrm, sy / nrm, sz / nrm
        mb.add_tube(
            [(bx + sx * 0.070, by + sy * 0.070, bz + sz * 0.070), (bx + sx * 0.148, by + sy * 0.148, bz + sz * 0.148)],
            [0.019, 0.002],
            UV_MITHRIL,
            segs=8,
        )
    mb.write_glb(out_path, atlases)


def build_robe(out_path: Path, atlases):
    """Draped hooded archmage robe with pleated flowing skirt, wide gold-trimmed sleeves,
    folded V-lapels, embroidered sash, and arcane medallion clasp."""
    mb = ItemMeshBuilder()
    # Pleated flowing skirt & tapered waist/bodice loft
    robe_rings = []
    for y, rx, rz, pleat_amp in [
        (0.00, 0.265, 0.215, 0.12),
        (0.14, 0.215, 0.175, 0.09),
        (0.29, 0.155, 0.128, 0.05),
        (0.36, 0.148, 0.122, 0.03),
        (0.49, 0.188, 0.144, 0.04),
        (0.56, 0.155, 0.125, 0.03),
    ]:
        ring = []
        for s in range(24):
            a = 2.0 * math.pi * s / 24
            pleat = 1.0 + pleat_amp * math.sin(a * 7.0)
            ring.append((math.cos(a) * rx * pleat, y, math.sin(a) * rz * pleat))
        robe_rings.append(ring)
    mb.add_loft(robe_rings, UV_CLOAK, closed_u=True, cap_start=True, cap_end=True)

    # Gold-hemmed flared wide wizard sleeves
    for side in (-1.0, 1.0):
        mb.add_tube(
            [(side * 0.16, 0.50, 0.0), (side * 0.25, 0.40, 0.02), (side * 0.31, 0.28, 0.05)],
            [0.068, 0.078, 0.096], UV_CLOAK, segs=14,
        )
        mb.add_torus(side * 0.31, 0.28, 0.05, 0.092, 0.012, UV_GOLD, major_segs=16, minor_segs=6, tilt_z=side * 0.45)

    # Embroidered gold hem trim + vertical front stole + leather sash & arcane sapphire clasp
    mb.add_torus(0.0, 0.018, 0.0, 0.242, 0.014, UV_GOLD, major_segs=26, minor_segs=6)
    mb.add_box(-0.038, 0.02, 0.122, 0.038, 0.48, 0.156, UV_GOLD)
    mb.add_torus(0.0, 0.34, 0.0, 0.154, 0.022, UV_DARK_LEATHER, major_segs=22, minor_segs=8)
    mb.add_torus(0.0, 0.34, 0.154, 0.034, 0.009, UV_GOLD, major_segs=16, minor_segs=6, tilt_x=math.pi * 0.5)
    mb.add_sphere(0.0, 0.34, 0.162, 0.022, 0.022, 0.014, UV_STARLIGHT, rings=8, segs=12)

    # Folded hood & tall mystic collar draped over back
    mb.add_torus(0.0, 0.56, -0.01, 0.118, 0.034, UV_CLOAK, major_segs=20, minor_segs=8, tilt_x=0.22)
    mb.add_sphere(0.0, 0.54, -0.105, 0.115, 0.088, 0.095, UV_CLOAK, rings=10, segs=16)
    mb.write_glb(out_path, atlases)


def build_gems(out_path: Path, atlases):
    """Brilliant-cut cluster of multi-faceted rubies, emeralds, sapphires & diamonds
    set into a dark gilt treasure matrix with scattered cut jewels."""
    mb = ItemMeshBuilder()
    # Dark gold-flecked rocky ore matrix base so gems catch specular highlights cleanly
    mb.add_sphere(0.0, 0.030, 0.0, 0.21, 0.038, 0.19, UV_IRON, rings=8, segs=18)
    mb.add_sphere(0.03, 0.042, -0.02, 0.14, 0.030, 0.13, UV_GOLD, rings=7, segs=14)

    def _add_brilliant_crystal(cx: float, cy: float, cz: float, r: float, h: float, tilt_x: float, tilt_z: float, uv_rect):
        # Razor-sharp 6-sided hexagonal gemstone spire (straight prism shaft + crisp pyramidal point)
        segs = 6
        prof = [
            (0.00, r * 0.92),
            (0.68, r * 0.96),
            (1.00, 0.002),
        ]
        rings = []
        ct_x, st_x = math.cos(tilt_x), math.sin(tilt_x)
        ct_z, st_z = math.cos(tilt_z), math.sin(tilt_z)
        for ft, rad in prof:
            ring = []
            ly = ft * h
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                lx = math.cos(a) * rad
                lz = math.sin(a) * rad
                x1 = lx * ct_z - ly * st_z
                y1 = lx * st_z + ly * ct_z
                y2 = y1 * ct_x - lz * st_x
                z2 = y1 * st_x + lz * ct_x
                ring.append((cx + x1, cy + y2, cz + z2))
            rings.append(ring)
        mb.add_loft(rings, uv_rect, closed_u=True, cap_start=True, cap_end=False)

    _add_brilliant_crystal(0.00, 0.028,  0.00, 0.064, 0.28,  0.06, -0.05, UV_RUBY)
    _add_brilliant_crystal(-0.09, 0.024, 0.06, 0.052, 0.22,  0.26,  0.34, UV_EMERALD)
    _add_brilliant_crystal(0.09, 0.024,  0.05, 0.056, 0.24,  0.22, -0.32, UV_STARLIGHT)
    _add_brilliant_crystal(0.01, 0.022, -0.09, 0.048, 0.20, -0.30,  0.12, UV_GOLD)
    _add_brilliant_crystal(-0.09, 0.018, -0.07, 0.040, 0.16, -0.28,  0.40, UV_STARLIGHT)
    _add_brilliant_crystal(0.10, 0.018, -0.06, 0.038, 0.15, -0.26, -0.38, UV_RUBY)
    # 3 sharp brilliant-cut octahedron jewels resting beside the crystal cluster
    for gx, gz, guv in ((0.17, 0.11, UV_EMERALD), (-0.16, 0.10, UV_RUBY), (0.04, 0.16, UV_STARLIGHT)):
        mb.add_frustum_y(gx, gz, 0.002, 0.034, 0.004, 0.048, guv, segs=6, cap_bot=False, cap_top=False)
        mb.add_frustum_y(gx, gz, 0.034, 0.068, 0.048, 0.004, guv, segs=6, cap_bot=False, cap_top=False)
    mb.write_glb(out_path, atlases, crease_deg=12.0)


def build_bottle_drink(out_path: Path, atlases):
    """Hand-blown curved emerald tavern wine bottle with cork, crimson wax seal & parchment label,
    paired with a turned brass drinking goblet."""
    mb = ItemMeshBuilder()
    # Smoothly lofted hand-blown wine bottle profile (left of center)
    bx = -0.065
    bottle_rings = []
    for y, r in [
        (0.00, 0.088), (0.02, 0.095), (0.14, 0.098), (0.21, 0.092),
        (0.25, 0.070), (0.29, 0.042), (0.36, 0.033), (0.40, 0.036), (0.415, 0.032),
    ]:
        ring = [(bx + math.cos(2.0 * math.pi * s / 22) * r, y, math.sin(2.0 * math.pi * s / 22) * r) for s in range(22)]
        bottle_rings.append(ring)
    mb.add_loft(bottle_rings, UV_EMERALD, closed_u=True, cap_start=True, cap_end=True)
    # Glass lip ring, tapered cork & crimson wax seal collar
    mb.add_torus(bx, 0.398, 0.0, 0.036, 0.007, UV_EMERALD, major_segs=18, minor_segs=6)
    mb.add_frustum_y(bx, 0.0, 0.41, 0.46, 0.026, 0.029, UV_YEW, segs=16)
    mb.add_frustum_y(bx, 0.0, 0.37, 0.415, 0.038, 0.035, UV_RUBY, segs=16, cap_bot=False, cap_top=False)
    # Embossed parchment tavern label with red wax emblem
    mb.add_frustum_y(bx, 0.0, 0.085, 0.195, 0.101, 0.100, UV_CREAM, segs=22, cap_bot=False, cap_top=False)
    mb.add_sphere(bx, 0.14, 0.101, 0.022, 0.022, 0.008, UV_RUBY, rings=6, segs=10)

    # Turned brass tavern goblet resting beside the bottle
    gx, gz = 0.115, 0.035
    gob_rings = []
    for y, r in [
        (0.00, 0.056), (0.018, 0.048), (0.035, 0.018), (0.095, 0.016),
        (0.115, 0.028), (0.145, 0.062), (0.205, 0.072), (0.220, 0.075),
    ]:
        ring = [(gx + math.cos(2.0 * math.pi * s / 20) * r, y, gz + math.sin(2.0 * math.pi * s / 20) * r) for s in range(20)]
        gob_rings.append(ring)
    mb.add_loft(gob_rings, UV_GOLD, closed_u=True, cap_start=True, cap_end=True)
    mb.add_torus(gx, 0.068, gz, 0.022, 0.007, UV_GOLD, major_segs=14, minor_segs=6)
    mb.add_frustum_y(gx, gz, 0.19, 0.212, 0.064, 0.064, UV_RUBY, segs=18)
    mb.write_glb(out_path, atlases)


def build_slime_mold(out_path: Path, atlases):
    """Lush organic bioluminescent dungeon slime-mold cluster with velvety green cushions,
    glistening amber spore pearls, and damp mossy mat."""
    mb = ItemMeshBuilder()
    # Damp mossy base pad
    mb.add_sphere(0.0, 0.024, 0.0, 0.24, 0.028, 0.22, UV_CLOAK, rings=8, segs=20)
    # 7 sculpted organic undulating mold lobes
    lobes = [
        (0.00, 0.088,  0.00, 0.145, 0.095, 0.140, UV_EMERALD),
        (0.12, 0.062,  0.06, 0.096, 0.068, 0.092, UV_EMERALD),
        (-0.11, 0.064, 0.07, 0.092, 0.066, 0.088, UV_EMERALD),
        (-0.08, 0.058, -0.10, 0.088, 0.062, 0.086, UV_CLOAK),
        (0.09, 0.056, -0.09, 0.084, 0.060, 0.082, UV_EMERALD),
        (0.02, 0.155,  0.01, 0.068, 0.056, 0.066, UV_GOLD),
        (-0.06, 0.122, 0.04, 0.052, 0.046, 0.050, UV_GOLD),
    ]
    for lx, ly, lz, rx, ry, rz, uv in lobes:
        mb.add_sphere(lx, ly, lz, rx, ry, rz, uv, rings=10, segs=16)
    # Glowing amber spore pearls on tiny raised stalks
    for si in range(7):
        sa = si * (2.0 * math.pi / 7.0) + 0.3
        sr = 0.09 + (si % 2) * 0.045
        sx, sz = math.cos(sa) * sr, math.sin(sa) * sr
        sy = 0.11 + (0.04 if si % 2 == 0 else 0.01)
        mb.add_tube([(sx, sy - 0.04, sz), (sx * 1.08, sy + 0.045, sz * 1.08)], [0.012, 0.008], UV_CLOAK, segs=6)
        mb.add_sphere(sx * 1.08, sy + 0.055, sz * 1.08, 0.022, 0.020, 0.022, UV_FLAME if si % 2 == 0 else UV_GOLD, rings=7, segs=10)
    mb.write_glb(out_path, atlases)


def build_scythe(out_path: Path, atlases):
    """War scythe / Scythe of Slicing: long slightly curved dark oak snath (Y-axis),
    mid-shaft hand-grip peg, iron collar socket, and sweeping crescent forged-steel
    reaping blade curving broadly in the YZ plane so its silhouette reads unmistakably."""
    mb = ItemMeshBuilder()
    # Slightly S-curved dark oak polearm shaft (snath) along Y, curved slightly in Z
    shaft_pts = [
        (0.0, -0.58, 0.0),
        (0.0, -0.25, -0.03),
        (0.0, 0.12, 0.02),
        (0.0, 0.48, 0.05),
        (0.0, 0.64, 0.06),
    ]
    mb.add_tube(shaft_pts, [0.028, 0.030, 0.030, 0.032, 0.034], UV_OAK, segs=12)
    # Brass pommel & mid-shaft grip wrap + side handle peg
    mb.add_tube([(0.0, -0.63, 0.0), (0.0, -0.55, 0.0)], [0.020, 0.034], UV_GOLD, segs=12)
    mb.add_tube([(0.0, -0.18, -0.02), (0.0, -0.02, 0.004)], [0.034, 0.034], UV_LEATHER, segs=12)
    mb.add_tube([(0.0, 0.08, 0.01), (0.04, 0.14, -0.12)], [0.022, 0.016], UV_YEW, segs=10)
    mb.add_sphere(0.042, 0.145, -0.125, 0.024, 0.024, 0.024, UV_GOLD, rings=6, segs=10)
    # Forged iron collar socket + dorsal mounting spike
    mb.add_tube([(0.0, 0.54, 0.052), (0.0, 0.68, 0.062)], [0.042, 0.046], UV_IRON, segs=12)
    mb.add_tube([(0.0, 0.66, 0.062), (0.0, 0.77, 0.062)], [0.024, 0.004], UV_STEEL, segs=8)
    # Sweeping crescent reaping blade extending out along +Z and arcing down into a wicked point
    blade_n = 14
    blade_verts_spine = []
    blade_verts_edge = []
    for i in range(blade_n + 1):
        t = i / blade_n
        bz = 0.06 + 0.68 * math.sin(t * math.pi * 0.56)
        by = 0.65 + 0.08 * math.sin(t * math.pi) - 0.36 * (t ** 2.0)
        chord = 0.145 * (1.0 - 0.88 * (t ** 1.6))
        thick = 0.016 * (1.0 - 0.70 * t)
        ez = bz - 0.03 * t
        ey = by - chord
        blade_verts_spine.append((by, bz, thick))
        blade_verts_edge.append((ey, ez, 0.003))
    # Build faceted double-sided beveled crescent blade with thick iron spine and gleaming steel edge
    for i in range(blade_n):
        sy0, sz0, st0 = blade_verts_spine[i]
        sy1, sz1, st1 = blade_verts_spine[i + 1]
        ey0, ez0, et0 = blade_verts_edge[i]
        ey1, ez1, et1 = blade_verts_edge[i + 1]
        my0, mz0, mt0 = 0.62 * sy0 + 0.38 * ey0, 0.62 * sz0 + 0.38 * ez0, st0 * 0.78
        my1, mz1, mt1 = 0.62 * sy1 + 0.38 * ey1, 0.62 * sz1 + 0.38 * ez1, st1 * 0.78
        for side in (1.0, -1.0):
            q1 = [(side * st0, sy0, sz0), (side * st1, sy1, sz1), (side * mt1, my1, mz1), (side * mt0, my0, mz0)]
            if side < 0:
                q1 = list(reversed(q1))
            mb.add_quad(q1[0], q1[1], q1[2], q1[3], UV_IRON)
            q2 = [(side * mt0, my0, mz0), (side * mt1, my1, mz1), (side * et1, ey1, ez1), (side * et0, ey0, ez0)]
            if side < 0:
                q2 = list(reversed(q2))
            mb.add_quad(q2[0], q2[1], q2[2], q2[3], UV_MITHRIL)
        mb.add_quad((-st0, sy0, sz0), (-st1, sy1, sz1), (st1, sy1, sz1), (st0, sy0, sz0), UV_IRON)
        mb.add_quad((et0, ey0, ez0), (et1, ey1, ez1), (-et1, ey1, ez1), (-et0, ey0, ez0), UV_MITHRIL)
    mb.write_glb(out_path, atlases)


def build_projectile_arrow(out_path: Path, atlases):
    """Sleek fletched steel-tipped arrow/bolt oriented along +X (UE forward axis)."""
    mb = ItemMeshBuilder()
    mb.add_tube([(-0.42, 0.0, 0.0), (0.34, 0.0, 0.0)], [0.014, 0.015], UV_YEW, segs=10)
    mb.add_tube([(0.32, 0.0, 0.0), (0.52, 0.0, 0.0)], [0.036, 0.002], UV_MITHRIL, segs=4)
    mb.add_box(-0.42, -0.005, -0.055, -0.24, 0.005, 0.055, UV_CREAM)
    mb.add_box(-0.42, -0.055, -0.005, -0.24, 0.055, 0.005, UV_CREAM)
    mb.write_glb(out_path, atlases)


def build_projectile_bolt(out_path: Path, atlases):
    """Faceted crystalline arcane energy bolt/orb with trailing shards along +X."""
    mb = ItemMeshBuilder()
    mb.add_sphere(0.08, 0.0, 0.0, 0.22, 0.14, 0.14, UV_STARLIGHT, rings=9, segs=14)
    mb.add_tube([(0.22, 0.0, 0.0), (0.44, 0.0, 0.0)], [0.10, 0.002], UV_STARLIGHT, segs=6)
    mb.add_tube([(-0.42, 0.0, 0.0), (0.04, 0.0, 0.0)], [0.015, 0.11], UV_FLAME, segs=8)
    for dy, dz in [(0.11, 0.08), (-0.11, 0.08), (0.08, -0.11), (-0.08, -0.11)]:
        mb.add_tube([(-0.30, dy, dz), (0.02, dy * 0.4, dz * 0.4)], [0.008, 0.032], UV_STARLIGHT, segs=6)
    mb.write_glb(out_path, atlases)


def generate_all(raw_root: Path) -> int:
    items_dir = raw_root / "items"
    items_dir.mkdir(parents=True, exist_ok=True)
    atlases = make_item_pbr_atlases(512)

    # Hero First-Person Weapons & Light Sources
    build_dagger(items_dir / "abfp_dagger.glb", atlases)
    build_axe(items_dir / "abfp_axe.glb", atlases)
    build_staff(items_dir / "abfp_staff.glb", atlases)
    build_torch_hand(items_dir / "abfp_torch_hand.glb", atlases)
    build_phial(items_dir / "abfp_phial.glb", atlases)
    build_mace(items_dir / "abfp_mace.glb", atlases)
    build_spear(items_dir / "abfp_spear.glb", atlases)
    build_scythe(items_dir / "abfp_scythe.glb", atlases)
    build_pickaxe(items_dir / "abfp_pickaxe.glb", atlases)
    build_bow(items_dir / "abfp_bow.glb", atlases)
    build_sling(items_dir / "abfp_sling.glb", atlases)
    build_crossbow(items_dir / "abfp_crossbow.glb", atlases)

    # Hero Floor Props (Replacing KayKit Low-Poly Shield / Arrows / Coins)
    build_shield(items_dir / "abfp_shield.glb", atlases)
    build_arrows(items_dir / "abfp_arrows.glb", atlases)
    build_gold_coins(items_dir / "abfp_gold_coins.glb", atlases)

    # All Angband Object Categories
    build_shot_pouch(items_dir / "abfp_shot_pouch.glb", atlases)
    build_bolts(items_dir / "abfp_bolts.glb", atlases)
    build_whip(items_dir / "abfp_whip.glb", atlases)
    build_flail(items_dir / "abfp_flail.glb", atlases)
    build_boots(items_dir / "abfp_boots.glb", atlases)
    build_gloves(items_dir / "abfp_gloves.glb", atlases)
    build_helm(items_dir / "abfp_helm.glb", atlases)
    build_crown(items_dir / "abfp_crown.glb", atlases)
    build_cloak(items_dir / "abfp_cloak.glb", atlases)
    build_robe(items_dir / "abfp_robe.glb", atlases)
    build_armor(items_dir / "abfp_leather_armor.glb", atlases, UV_LEATHER, UV_DARK_LEATHER, UV_LEATHER)
    build_armor(items_dir / "abfp_plate_armor.glb", atlases, UV_STEEL, UV_IRON, UV_STEEL)
    build_armor(items_dir / "abfp_dragon_armor.glb", atlases, UV_DRAGON, UV_GOLD, UV_DRAGON)
    build_amulet(items_dir / "abfp_amulet.glb", atlases)
    build_ring(items_dir / "abfp_ring.glb", atlases)
    build_rod(items_dir / "abfp_rod.glb", atlases)
    build_item_mushroom(items_dir / "abfp_item_mushroom.glb", atlases)
    build_gems(items_dir / "abfp_gems.glb", atlases)
    build_bottle_drink(items_dir / "abfp_bottle_drink.glb", atlases)
    build_slime_mold(items_dir / "abfp_slime_mold.glb", atlases)
    build_potion(items_dir / "abfp_potion.glb", atlases)
    build_flask(items_dir / "abfp_flask.glb", atlases)
    build_spellbook(items_dir / "abfp_spellbook.glb", atlases)
    build_wand(items_dir / "abfp_wand.glb", atlases)
    build_chest(items_dir / "abfp_chest.glb", atlases)
    build_food_ration(items_dir / "abfp_food_ration.glb", atlases)
    build_projectile_arrow(items_dir / "abfp_projectile_arrow.glb", atlases)
    build_projectile_bolt(items_dir / "abfp_projectile_bolt.glb", atlases)
    return 43


if __name__ == "__main__":
    repo = Path(__file__).resolve().parent.parent
    n = generate_all(repo / "assets" / "raw")
    print(f"Generated {n} bespoke smooth-shaded PBR Angband item & viewmodel GLBs.")

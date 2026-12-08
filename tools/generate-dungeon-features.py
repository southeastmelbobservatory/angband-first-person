#!/usr/bin/env python3
"""Generate bespoke textured, centered, watertight GLB dungeon architecture features
(StairsDown sunken stairwell & StairsUp rising stone staircase) for Angband: First Person.

Uses Python 3 standard library only (zero external dependencies).
Output GLBs follow Blender's exact UE 5.8 Interchange-verified glTF 2.0 binary layout
(uint16 indices, named scene/image, embedded PNG texture, glTF +Z = open entrance).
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


def make_png(width: int, height: int, rgb_fn) -> bytes:
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        v = y / max(1, height - 1)
        for x in range(width):
            u = x / max(1, width - 1)
            r, g, b = rgb_fn(u, v)
            raw.append(max(0, min(255, int(r))))
            raw.append(max(0, min(255, int(g))))
            raw.append(max(0, min(255, int(b))))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=6)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )


def _hash2(x: float, y: float) -> float:
    h = math.sin(x * 127.1 + y * 311.7) * 43758.5453123
    return h - math.floor(h)


def _value_noise(x: float, y: float) -> float:
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash2(ix, iy)
    b = _hash2(ix + 1, iy)
    c = _hash2(ix, iy + 1)
    d = _hash2(ix + 1, iy + 1)
    return (a * (1 - ux) + b * ux) * (1 - uy) + (c * (1 - ux) + d * ux) * uy


def _fbm(x: float, y: float) -> float:
    return (
        0.55 * _value_noise(x, y)
        + 0.30 * _value_noise(x * 2.13 + 7.1, y * 2.13 + 3.4)
        + 0.15 * _value_noise(x * 4.7 + 1.9, y * 4.7 + 11.2)
    )


class ArchMeshBuilder:
    def __init__(self):
        self.pos = []
        self.nor = []
        self.uv = []
        self.idx = []

    def add_quad(self, p0, p1, p2, p3, u0=0.0, v0=0.0, u1=1.0, v1=1.0):
        """Add a CCW outward-facing quad (p0, p1, p2, p3) with flat face normal."""
        ax, ay, az = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        bx, by, bz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx = ay * bz - az * by
        ny = az * bx - ax * bz
        nz = ax * by - ay * bx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        if ln < 1e-8:
            return
        n = (nx / ln, ny / ln, nz / ln)
        base = len(self.pos)
        self.pos.extend([p0, p1, p2, p3])
        self.nor.extend([n, n, n, n])
        self.uv.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        self.idx.extend([base, base + 1, base + 2, base, base + 2, base + 3])

    def add_box(self, x0, y0, z0, x1, y1, z1, uv_rect=(0.0, 0.0, 0.5, 0.5), faces="all"):
        """Add an axis-aligned box with outward normals mapped into uv_rect=(u0, v0, u1, v1)."""
        u0, v0, u1, v1 = uv_rect
        all_f = faces == "all"
        if all_f or "+y" in faces:
            self.add_quad((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), u0, v0, u1, v1)
        if all_f or "-y" in faces:
            self.add_quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), u0, v0, u1, v1)
        if all_f or "+z" in faces:
            self.add_quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), u0, v0, u1, v1)
        if all_f or "-z" in faces:
            self.add_quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), u0, v0, u1, v1)
        if all_f or "+x" in faces:
            self.add_quad((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), u0, v0, u1, v1)
        if all_f or "-x" in faces:
            self.add_quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), u0, v0, u1, v1)

    def add_tri(self, p0, p1, p2, uv0, uv1, uv2):
        ax, ay, az = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        bx, by, bz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx = ay * bz - az * by
        ny = az * bx - ax * bz
        nz = ax * by - ay * bx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        if ln < 1e-8:
            return
        n = (nx / ln, ny / ln, nz / ln)
        base = len(self.pos)
        self.pos.extend([p0, p1, p2])
        self.nor.extend([n, n, n])
        self.uv.extend([uv0, uv1, uv2])
        self.idx.extend([base, base + 1, base + 2])

    def add_cylinder_x(self, x0, x1, cy, cz, radius, segs=16, uv_side=(0.02, 0.02, 0.48, 0.48), uv_cap=(0.52, 0.02, 0.98, 0.48)):
        """Add a closed horizontal cylinder along X centered at (cy, cz) with zero degenerate triangles."""
        u0, v0, u1, v1 = uv_side
        cu0, cv0, cu1, cv1 = uv_cap
        ring0 = []
        ring1 = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            py = cy + math.cos(a) * radius
            pz = cz + math.sin(a) * radius
            ring0.append((x0, py, pz))
            ring1.append((x1, py, pz))
        for s in range(segs):
            ns = (s + 1) % segs
            su0 = u0 + (u1 - u0) * (s / segs)
            su1 = u0 + (u1 - u0) * ((s + 1) / segs)
            self.add_quad(ring0[s], ring1[s], ring1[ns], ring0[ns], su0, v0, su1, v1)
        c0 = (x0, cy, cz)
        c1 = (x1, cy, cz)
        cu_m = 0.5 * (cu0 + cu1)
        cv_m = 0.5 * (cv0 + cv1)
        for s in range(segs):
            ns = (s + 1) % segs
            self.add_tri(c0, ring0[ns], ring0[s], (cu_m, cv_m), (cu1, cv0), (cu1, cv1))
            self.add_tri(c1, ring1[s], ring1[ns], (cu_m, cv_m), (cu1, cv0), (cu1, cv1))

    def smooth_normals(self, crease_deg: float = 48.0):
        cos_thresh = math.cos(math.radians(crease_deg))
        buckets = {}
        for vi, p in enumerate(self.pos):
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

    def write_glb_pbr(self, out_path: Path, albedo_png: bytes, orm_png: bytes, normal_png: bytes, crease_deg: float = 48.0):
        self.smooth_normals(crease_deg=crease_deg)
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
        orm_off, orm_len = add_chunk(orm_png)
        nrm_off, nrm_len = add_chunk(normal_png)
        while len(buf) % 4 != 0:
            buf.append(0)

        gltf = {
            "asset": {"version": "2.0", "generator": "ABFP High-Fidelity PBR Props"},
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
                    "metallicFactor": 1.0,
                    "roughnessFactor": 1.0,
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

    def write_glb(self, out_path: Path, png_bytes: bytes, roughness=0.84, metallic=0.05):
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
        img_off, img_len = add_chunk(png_bytes)
        while len(buf) % 4 != 0:
            buf.append(0)

        gltf = {
            "asset": {"version": "2.0", "generator": "ABFP Dungeon Architecture"},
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
                        "metallicFactor": metallic,
                        "roughnessFactor": roughness,
                    },
                }
            ],
            "textures": [{"source": 0}],
            "images": [{"bufferView": 4, "mimeType": "image/png", "name": f"{out_path.stem}_Tex"}],
            "bufferViews": [
                {"buffer": 0, "byteOffset": pos_off, "byteLength": pos_len, "target": 34962},
                {"buffer": 0, "byteOffset": nor_off, "byteLength": nor_len, "target": 34962},
                {"buffer": 0, "byteOffset": uv_off, "byteLength": uv_len, "target": 34962},
                {"buffer": 0, "byteOffset": idx_off, "byteLength": idx_len, "target": 34963},
                {"buffer": 0, "byteOffset": img_off, "byteLength": img_len},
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


def _stair_atlas_rgb(u: float, v: float):
    """4-quadrant weathered dungeon stone + iron + abyss texture atlas:
    - Top-Left  (u<0.5, v<0.5): Warm sandstone/ashlar stone blocks (matches 2K Poly Haven walls)
    - Top-Right (u>=0.5, v<0.5): Worn flagstone / step tread stone with mossy crevices
    - Bot-Left  (u<0.5, v>=0.5): Deep shadowed pit stone / dark descending stairwell stone
    - Bot-Right (u>=0.5, v>=0.5): Dark rusted iron + brass lantern cap band (for corner posts)
    """
    if u < 0.5 and v < 0.5:
        lu, lv = u * 2.0, v * 2.0
        row = int(lv * 6.0)
        off = 0.5 if (row % 2) else 0.0
        bx = (lu * 3.0 + off) % 1.0
        by = (lv * 6.0) % 1.0
        seam = 1.0 if (bx < 0.055 or bx > 0.945 or by < 0.075 or by > 0.925) else 0.0
        block_var = (_hash2(math.floor(lu * 3.0 + off), row) - 0.5) * 28.0
        n = _fbm(lu * 10.0, lv * 10.0)
        r = 128 + block_var + (n - 0.5) * 40
        g = 109 + block_var * 0.85 + (n - 0.5) * 34
        b = 84 + block_var * 0.70 + (n - 0.5) * 26
        if seam:
            r, g, b = r * 0.42, g * 0.42, b * 0.44
        return (r, g, b)

    if u >= 0.5 and v < 0.5:
        lu, lv = (u - 0.5) * 2.0, v * 2.0
        n = _fbm(lu * 12.0 + 3.0, lv * 12.0 + 5.0)
        bx = (lu * 4.0) % 1.0
        by = (lv * 4.0) % 1.0
        seam = 1.0 if (bx < 0.04 or by < 0.04) else 0.0
        wear = math.sin(lu * math.pi) * 16.0
        moss = max(0.0, _fbm(lu * 7.0 + 19.0, lv * 7.0) - 0.64) * 140.0
        r = 108 + wear + (n - 0.5) * 34 - moss * 0.35
        g = 99 + wear * 0.92 + (n - 0.5) * 30 + moss * 0.25
        b = 86 + wear * 0.82 + (n - 0.5) * 26 - moss * 0.45
        if seam:
            r, g, b = r * 0.48, g * 0.48, b * 0.50
        return (r, g, b)

    if u < 0.5 and v >= 0.5:
        lu, lv = u * 2.0, (v - 0.5) * 2.0
        # Vertical depth gradient: lv=0 near top, lv=1 deep abyss
        depth = max(0.0, min(1.0, lv))
        n = _fbm(lu * 11.0 + 9.0, lv * 11.0 + 2.0)
        bx = (lu * 4.0 + (0.5 if int(lv * 6.0) % 2 else 0.0)) % 1.0
        by = (lv * 6.0) % 1.0
        seam = 1.0 if (bx < 0.05 or by < 0.06) else 0.0
        fade = (1.0 - depth * 0.86)
        r = (76 + (n - 0.5) * 26) * fade + 4
        g = (72 + (n - 0.5) * 24) * fade + 6
        b = (68 + (n - 0.5) * 22) * fade + 11
        if seam:
            r, g, b = r * 0.45, g * 0.45, b * 0.52
        return (r, g, b)

    # Bot-right: Dark forged iron (v < 0.86) + warm glowing bronze/amber finial (v >= 0.86)
    lu, lv = (u - 0.5) * 2.0, (v - 0.5) * 2.0
    n = _fbm(lu * 14.0, lv * 14.0)
    if lv > 0.72:
        # Warm brass/amber brazier finial accent
        glow = 0.85 + 0.15 * math.sin(lu * math.pi)
        return (215 * glow + (n - 0.5) * 22, 152 * glow + (n - 0.5) * 18, 62 * glow)
    rust = max(0.0, _fbm(lu * 8.0 + 4.0, lv * 8.0 + 9.0) - 0.52) * 120.0
    return (38 + rust * 0.8 + (n - 0.5) * 16, 36 + rust * 0.35 + (n - 0.5) * 14, 38 + (n - 0.5) * 14)


UV_ASHLAR = (0.02, 0.02, 0.48, 0.48)
UV_TREAD = (0.52, 0.02, 0.98, 0.48)
UV_PIT_TOP = (0.02, 0.52, 0.48, 0.72)
UV_PIT_DEEP = (0.02, 0.52, 0.48, 0.98)
UV_ABYSS = (0.04, 0.90, 0.46, 0.98)
UV_IRON = (0.52, 0.52, 0.98, 0.82)
UV_BRASS = (0.54, 0.88, 0.96, 0.98)


def generate_stairs_down(out_path: Path, png_bytes: bytes):
    """Watertight 4.0x4.0m sunken stone dungeon stairwell descending down into the depths.
    Entrance is on glTF +Z (UE +X at Yaw=0), steps descend toward -Z."""
    mb = ArchMeshBuilder()

    # 1. Watertight 4.0x4.0m outer floor collar flush at Y=0.0 (thickness 0.14m below Y=0)
    # Surrounding central pit opening X=[-1.15, +1.15], Z=[-1.35, +1.50]
    pit_x0, pit_x1 = -1.15, 1.15
    pit_z0, pit_z1 = -1.35, 1.50
    collar_bot = -0.14
    mb.add_box(-2.0, collar_bot, -2.0, pit_x0, 0.0, 2.0, UV_TREAD)       # West flange
    mb.add_box(pit_x1, collar_bot, -2.0, 2.0, 0.0, 2.0, UV_TREAD)        # East flange
    mb.add_box(pit_x0, collar_bot, -2.0, pit_x1, 0.0, pit_z0, UV_TREAD)  # Back (-Z) flange
    mb.add_box(pit_x0, collar_bot, pit_z1, pit_x1, 0.0, 2.0, UV_TREAD)   # Front (+Z) threshold

    # 2. Raised carved stone parapet curbs around Left, Right, and Back (cleanly abutting bollards — zero overlap)
    mb.add_box(-1.50, 0.002, -1.34, -1.15, 0.76, 1.30, UV_ASHLAR)        # Left parapet wall
    mb.add_box(-1.55, 0.762, -1.34, -1.11, 0.88, 1.30, UV_TREAD)         # Left coping cap
    mb.add_box(1.15, 0.002, -1.34, 1.50, 0.76, 1.30, UV_ASHLAR)          # Right parapet wall
    mb.add_box(1.11, 0.762, -1.34, 1.55, 0.88, 1.30, UV_TREAD)           # Right coping cap
    mb.add_box(-1.14, 0.002, -1.68, 1.14, 0.88, -1.35, UV_ASHLAR)        # Rear parapet wall
    mb.add_box(-1.14, 0.882, -1.72, 1.14, 1.00, -1.31, UV_TREAD)         # Rear coping cap

    # 3. Four stone-and-iron entrance/corner bollards with warm bronze finials so stairs read clearly from afar
    for px in (-1.33, 1.33):
        for pz, top_h in ((1.48, 1.24), (-1.52, 1.36)):
            mb.add_box(px - 0.18, 0.002, pz - 0.18, px + 0.18, top_h, pz + 0.18, UV_ASHLAR)
            mb.add_box(px - 0.22, top_h + 0.002, pz - 0.22, px + 0.22, top_h + 0.09, pz + 0.22, UV_IRON)
            mb.add_box(px - 0.11, top_h + 0.092, pz - 0.11, px + 0.11, top_h + 0.25, pz + 0.11, UV_BRASS)

    # 4. Iron handrails flanking the entrance descent
    for px in (-1.12, 1.12):
        mb.add_box(px - 0.035, 0.96, -1.33, px + 0.035, 1.03, 1.29, UV_IRON)

    # 5. Enclosed deep sunken stone pit walls (Y = -2.65 .. 0.0) so void is never visible
    pit_bot = -2.65
    mb.add_quad((pit_x0, pit_bot, pit_z1), (pit_x0, pit_bot, pit_z0), (pit_x0, 0.0, pit_z0), (pit_x0, 0.0, pit_z1), *UV_PIT_DEEP)
    mb.add_quad((pit_x1, pit_bot, pit_z0), (pit_x1, pit_bot, pit_z1), (pit_x1, 0.0, pit_z1), (pit_x1, 0.0, pit_z0), *UV_PIT_DEEP)
    mb.add_quad((pit_x0, pit_bot, pit_z0), (pit_x1, pit_bot, pit_z0), (pit_x1, 0.0, pit_z0), (pit_x0, 0.0, pit_z0), *UV_PIT_DEEP)
    mb.add_quad((pit_x1, pit_bot, pit_z1), (pit_x0, pit_bot, pit_z1), (pit_x0, 0.0, pit_z1), (pit_x1, 0.0, pit_z1), *UV_PIT_DEEP)
    # Abyssal bottom floor
    mb.add_quad((pit_x0, pit_bot, pit_z1), (pit_x1, pit_bot, pit_z1), (pit_x1, pit_bot, pit_z0), (pit_x0, pit_bot, pit_z0), *UV_ABYSS)

    # 6. 9 wide carved stone steps descending cleanly from +Z (threshold) down toward -Z (dungeon depths)
    n_steps = 9
    step_depth = (pit_z1 - pit_z0 - 0.35) / n_steps
    step_drop = 0.255
    for i in range(n_steps):
        sz1 = pit_z1 - i * step_depth
        sz0 = sz1 - step_depth
        sy1 = -i * step_drop - 0.06
        sy0 = sy1 - 0.26
        if i < 4:
            step_uv = UV_TREAD
        else:
            frac = (i - 3) / float(n_steps - 3)
            v_lo = 0.54 + frac * 0.30
            step_uv = (0.03, v_lo, 0.47, min(0.97, v_lo + 0.14))
        mb.add_box(pit_x0 + 0.015, sy0, sz0, pit_x1 - 0.015, sy1, sz1, step_uv)

    # 7. Dark lower archway frame at bottom back of pit hinting at the subterranean corridor below
    mb.add_box(-1.14, pit_bot, pit_z0 + 0.01, -0.78, -0.55, pit_z0 + 0.28, UV_PIT_DEEP)
    mb.add_box(0.78, pit_bot, pit_z0 + 0.01, 1.14, -0.55, pit_z0 + 0.28, UV_PIT_DEEP)
    mb.add_box(-1.14, -0.82, pit_z0 + 0.01, 1.14, -0.46, pit_z0 + 0.32, UV_PIT_DEEP)
    mb.add_quad((-0.78, pit_bot, pit_z0 + 0.03), (0.78, pit_bot, pit_z0 + 0.03), (0.78, -0.82, pit_z0 + 0.03), (-0.78, -0.82, pit_z0 + 0.03), *UV_ABYSS)

    mb.write_glb(out_path, png_bytes, roughness=0.84, metallic=0.08)


def generate_stairs_up(out_path: Path, png_bytes: bytes):
    """Centered carved stone dungeon ascent staircase (3.1x3.3m, rising Y=0..+2.85m).
    Entrance is on glTF +Z (UE +X at Yaw=0), steps rise toward -Z."""
    mb = ArchMeshBuilder()

    # 1. 10 solid stone steps rising from +Z (+1.55) to -Z (-1.45)
    n_steps = 10
    z_start = 1.55
    z_end = -1.45
    step_d = (z_start - z_end) / n_steps
    step_h = 2.65 / n_steps
    for i in range(n_steps):
        sz1 = z_start - i * step_d
        sz0 = z_end
        sy1 = (i + 1) * step_h
        sy0 = i * step_h + 0.002
        mb.add_box(-1.17, sy0, sz0, 1.17, sy1, sz1, UV_TREAD)
        mb.add_box(-1.17, sy1 - 0.055, sz1, 1.17, sy1, sz1 + 0.035, UV_ASHLAR)

    # 2. Stepped flanking ashlar stone side walls/balustrades (non-overlapping segments)
    seg_span = (1.36 - (-1.32)) / 5.0
    for sx0, sx1 in ((-1.52, -1.18), (1.18, 1.52)):
        for seg in range(5):
            seg_z1 = 1.36 - seg * seg_span
            seg_z0 = seg_z1 - seg_span + 0.004
            wall_h = 0.85 + seg * 0.52
            mb.add_box(sx0, 0.0, seg_z0, sx1, wall_h, seg_z1, UV_ASHLAR)
            mb.add_box(sx0 - 0.04, wall_h + 0.002, seg_z0, sx1 + 0.04, wall_h + 0.09, seg_z1, UV_TREAD)

    # 3. Front newel posts with iron caps & brass finials
    for px in (-1.35, 1.35):
        mb.add_box(px - 0.19, 0.0, z_start - 0.18, px + 0.19, 1.24, z_start + 0.18, UV_ASHLAR)
        mb.add_box(px - 0.23, 1.242, z_start - 0.22, px + 0.23, 1.33, z_start + 0.22, UV_IRON)
        mb.add_box(px - 0.11, 1.332, z_start - 0.11, px + 0.11, 1.48, z_start + 0.11, UV_BRASS)

    # 4. Rear top archway pillars & lintel framing ascent to upper level
    mb.add_box(-1.54, 0.0, z_end - 0.24, -1.15, 2.86, z_end + 0.12, UV_ASHLAR)
    mb.add_box(1.15, 0.0, z_end - 0.24, 1.54, 2.86, z_end + 0.12, UV_ASHLAR)
    mb.add_box(-1.58, 2.862, z_end - 0.28, 1.58, 3.18, z_end + 0.16, UV_TREAD)

    mb.write_glb(out_path, png_bytes, roughness=0.84, metallic=0.06)


def _scroll_atlas_rgb(u: float, v: float):
    """High-detail 4-quadrant 512x512 arcane scroll texture atlas:
    - Top-Left  (u<0.5, v<0.5): Aged warm parchment with scorched deckled edges, rune script & arcane circle sigil
    - Top-Right (u>=0.5, v<0.5): Tightly coiled parchment spiral end rings
    - Bot-Left  (u<0.5, v>=0.5): Turned dark walnut dowel wood grain & burnished gold finials
    - Bot-Right (u>=0.5, v>=0.5): Deep crimson silk ribbon weave & stamped gold-crested wax seal
    """
    if u < 0.5 and v < 0.5:
        lu, lv = u * 2.0, v * 2.0
        n = _fbm(lu * 14.0, lv * 14.0)
        n2 = _fbm(lu * 32.0 + 4.1, lv * 32.0 + 1.9)
        edge_v = min(lv, 1.0 - lv)
        edge_u = min(lu, 1.0 - lu)
        scorch = (
            max(0.0, (0.14 - edge_v) / 0.14) * 52.0
            + max(0.0, (0.09 - edge_u) / 0.09) * 34.0
        )
        # Ornate dark-sepia double border frame
        border = 0.0
        if (0.08 < edge_v < 0.105 or 0.12 < edge_v < 0.132) and 0.07 < lu < 0.93:
            border = 46.0
        if (0.07 < edge_u < 0.088) and 0.08 < lv < 0.92:
            border = max(border, 46.0)
        # Calligraphic arcane rune lines + central geometric sigil circle
        ink = border
        dx, dy = lu - 0.5, lv - 0.5
        dist = math.sqrt(dx * dx + dy * dy)
        if 0.14 < dist < 0.165 or 0.19 < dist < 0.205:
            ink = max(ink, 68.0)
        elif dist < 0.14:
            ang = math.atan2(dy, dx)
            star = abs(math.sin(ang * 3.0))
            if star < 0.09 or abs(dist - 0.075) < 0.012:
                ink = max(ink, 58.0)
        else:
            line_wave = math.sin(lv * math.pi * 18.0)
            if 0.16 < lv < 0.84 and 0.12 < lu < 0.88 and line_wave > 0.62:
                if _hash2(math.floor(lu * 36.0), math.floor(lv * 18.0)) > 0.36:
                    ink = max(ink, 64.0)
        r = 178 + (n - 0.5) * 26 + (n2 - 0.5) * 10 - scorch - ink * 1.20
        g = 154 + (n - 0.5) * 22 + (n2 - 0.5) * 8 - scorch * 1.18 - ink * 1.30
        b = 112 + (n - 0.5) * 16 + (n2 - 0.5) * 6 - scorch * 1.32 - ink * 1.36
        return (r, g, b)

    if u >= 0.5 and v < 0.5:
        lu, lv = (u - 0.5) * 2.0, v * 2.0
        dx, dy = lu - 0.5, lv - 0.5
        rad = math.sqrt(dx * dx + dy * dy)
        ang = math.atan2(dy, dx)
        n = _fbm(lu * 14.0, lv * 14.0)
        spiral = 0.5 + 0.5 * math.sin(rad * 46.0 + ang)
        return (
            126 + spiral * 46 + (n - 0.5) * 14,
            106 + spiral * 40 + (n - 0.5) * 12,
            74 + spiral * 28 + (n - 0.5) * 9,
        )

    if u < 0.5 and v >= 0.5:
        lu, lv = u * 2.0, (v - 0.5) * 2.0
        n = _fbm(lu * 16.0, lv * 8.0)
        if lv > 0.66:
            # Burnished antique bronze-gold finials (grounded metallic albedo, never neon yellow)
            sheen = math.sin(lu * math.pi * 6.0) * 10.0
            return (176 + (n - 0.5) * 18 + sheen, 134 + (n - 0.5) * 14 + sheen * 0.7, 50 + (n - 0.5) * 10)
        grain = math.sin((lu * 24.0 + n * 3.0) * math.pi) * 10.0
        return (62 + (n - 0.5) * 16 + grain, 38 + (n - 0.5) * 12 + grain * 0.7, 22 + (n - 0.5) * 8)

    lu, lv = (u - 0.5) * 2.0, (v - 0.5) * 2.0
    n = _fbm(lu * 14.0, lv * 14.0)
    if lv > 0.62:
        # Antique brass-embossed deep crimson wax seal crest
        dx, dy = lu - 0.5, (lv - 0.81) * 2.6
        d = math.sqrt(dx * dx + dy * dy)
        if 0.18 < d < 0.28 or d < 0.10:
            return (174 + (n - 0.5) * 14, 132 + (n - 0.5) * 10, 52)
        return (116 + (n - 0.5) * 18, 22 + (n - 0.5) * 8, 24 + (n - 0.5) * 8)
    weave = ((int(lu * 32) + int(lv * 32)) % 2) * 6.0
    return (104 + (n - 0.5) * 18 + weave, 18 + (n - 0.5) * 8, 22 + (n - 0.5) * 8)


def _make_scroll_pbr_maps(size: int = 512):
    albedo = bytearray(size * size * 3)
    orm = bytearray(size * size * 3)
    heights = array.array("f", [0.5]) * (size * size)
    inv = 1.0 / max(1, size - 1)
    for y in range(size):
        v = y * inv
        rb = y * size
        for x in range(size):
            u = x * inv
            r, g, b = _scroll_atlas_rgb(u, v)
            ao = 0.94
            rough = 0.86
            metal = 0.0
            h = (r * 0.299 + g * 0.587 + b * 0.114) / 255.0
            if u < 0.5 and v >= 0.5:
                lv = (v - 0.5) * 2.0
                if lv > 0.66:
                    rough = 0.28
                    metal = 0.90
                else:
                    rough = 0.68
            elif u >= 0.5 and v >= 0.5:
                lv = (v - 0.5) * 2.0
                if lv > 0.62:
                    rough = 0.36
                    metal = 0.18 if r > 150 else 0.04
                else:
                    rough = 0.78
            pidx = (rb + x) * 3
            albedo[pidx] = max(0, min(255, int(r)))
            albedo[pidx + 1] = max(0, min(255, int(g)))
            albedo[pidx + 2] = max(0, min(255, int(b)))
            orm[pidx] = max(0, min(255, int(ao * 255)))
            orm[pidx + 1] = max(0, min(255, int(rough * 255)))
            orm[pidx + 2] = max(0, min(255, int(metal * 255)))
            heights[rb + x] = h

    normal = bytearray(size * size * 3)
    half = size // 2
    for y in range(size):
        q_y = 0 if y < half else half
        y0 = max(q_y, y - 1)
        y1 = min(q_y + half - 1, y + 1)
        r0, rm, r1 = y0 * size, y * size, y1 * size
        for x in range(size):
            q_x = 0 if x < half else half
            x0 = max(q_x, x - 1)
            x1 = min(q_x + half - 1, x + 1)
            dx = (heights[rm + x0] - heights[rm + x1]) * 2.4
            dy = (heights[r0 + x] - heights[r1 + x]) * 2.4
            inv_l = 1.0 / math.sqrt(dx * dx + dy * dy + 1.0)
            pidx = (rm + x) * 3
            normal[pidx] = max(0, min(255, int((dx * inv_l * 0.5 + 0.5) * 255)))
            normal[pidx + 1] = max(0, min(255, int((dy * inv_l * 0.5 + 0.5) * 255)))
            normal[pidx + 2] = max(0, min(255, int((inv_l * 0.5 + 0.5) * 255)))

    def _enc(buf):
        raw = bytearray(size * (1 + size * 3))
        st = size * 3
        for row in range(size):
            raw[row * (1 + st)] = 0
            raw[row * (1 + st) + 1 : row * (1 + st) + 1 + st] = buf[row * st : (row + 1) * st]
        ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
        idat = zlib.compress(bytes(raw), level=6)
        return b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b"")

    return _enc(albedo), _enc(orm), _enc(normal)


def generate_scroll_item(out_path: Path):
    """High-fidelity partially unfurled medieval arcane scroll (~0.56m wide) with twin curved
    parchment rolls, organically arched runed sheet, lathed walnut dowels with stepped gilded
    finials, wrapped crimson silk ribbon + hanging tails, and a round embossed wax seal."""
    mb = ArchMeshBuilder()
    uv_parch = (0.02, 0.02, 0.48, 0.48)
    uv_spiral = (0.52, 0.02, 0.98, 0.48)
    uv_wood = (0.02, 0.52, 0.48, 0.80)
    uv_gold = (0.02, 0.85, 0.48, 0.98)
    uv_ribbon = (0.52, 0.52, 0.98, 0.78)
    uv_seal = (0.52, 0.82, 0.98, 0.98)

    def _add_roll_and_dowels(cz: float, cy: float, radius: float, half_len: float):
        # Coiled parchment roll along X
        mb.add_cylinder_x(-half_len, half_len, cy, cz, radius, segs=22, uv_side=uv_parch, uv_cap=uv_spiral)
        # Decorative gold end ferrules hugging roll edges
        mb.add_cylinder_x(-half_len - 0.012, -half_len + 0.008, cy, cz, radius * 0.46, segs=16, uv_side=uv_gold, uv_cap=uv_gold)
        mb.add_cylinder_x(half_len - 0.008, half_len + 0.012, cy, cz, radius * 0.46, segs=16, uv_side=uv_gold, uv_cap=uv_gold)
        # Turned dark-walnut dowel stems + stepped gilded finials on both ends
        for s in (-1.0, 1.0):
            x0, x1 = sorted((s * half_len, s * (half_len + 0.052)))
            mb.add_cylinder_x(x0, x1, cy, cz, 0.024, segs=14, uv_side=uv_wood, uv_cap=uv_wood)
            c0, c1 = sorted((s * (half_len + 0.048), s * (half_len + 0.064)))
            mb.add_cylinder_x(c0, c1, cy, cz, 0.036, segs=14, uv_side=uv_gold, uv_cap=uv_gold)
            k0, k1 = sorted((s * (half_len + 0.062), s * (half_len + 0.088)))
            mb.add_cylinder_x(k0, k1, cy, cz, 0.029, segs=14, uv_side=uv_gold, uv_cap=uv_gold)
            t0, t1 = sorted((s * (half_len + 0.086), s * (half_len + 0.100)))
            mb.add_cylinder_x(t0, t1, cy, cz, 0.014, segs=12, uv_side=uv_gold, uv_cap=uv_gold)

    # Thick upper parchment roll + smaller lower unfurled counter-roll
    _add_roll_and_dowels(cz=-0.105, cy=0.072, radius=0.066, half_len=0.22)
    _add_roll_and_dowels(cz=0.145, cy=0.044, radius=0.038, half_len=0.215)

    # Smoothly arched double-sided parchment sheet connecting the two rolls (organic gentle drape)
    pu0, pv0, pu1, pv1 = uv_parch
    n_u = 8
    n_v = 10
    sheet_thick = 0.008
    top_grid = []
    bot_grid = []
    for iv in range(n_v + 1):
        tv = iv / float(n_v)
        z = -0.095 + tv * 0.235
        # Gentle natural parchment arch rising softly in the middle, tucking into each roll
        arch = math.sin(tv * math.pi) * 0.032 + (1.0 - tv) * 0.024
        row_t, row_b = [], []
        for iu in range(n_u + 1):
            tu = iu / float(n_u)
            x = -0.205 + tu * 0.410
            # Subtle deckled corner lift along outer edges
            edge_curl = ((tu - 0.5) * 2.0) ** 2 * math.sin(tv * math.pi) * 0.010
            y = 0.026 + arch + edge_curl
            u_coord = pu0 + tu * (pu1 - pu0)
            v_coord = pv0 + tv * (pv1 - pv0)
            row_t.append(((x, y + sheet_thick * 0.5, z), (u_coord, v_coord)))
            row_b.append(((x, y - sheet_thick * 0.5, z), (u_coord, v_coord)))
        top_grid.append(row_t)
        bot_grid.append(row_b)

    for iv in range(n_v):
        for iu in range(n_u):
            p00, uv00 = top_grid[iv][iu]
            p10, uv10 = top_grid[iv][iu + 1]
            p01, uv01 = top_grid[iv + 1][iu]
            p11, uv11 = top_grid[iv + 1][iu + 1]
            mb.add_tri(p00, p01, p11, uv00, uv01, uv11)
            mb.add_tri(p00, p11, p10, uv00, uv11, uv10)
            b00, buv00 = bot_grid[iv][iu]
            b10, buv10 = bot_grid[iv][iu + 1]
            b01, buv01 = bot_grid[iv + 1][iu]
            b11, buv11 = bot_grid[iv + 1][iu + 1]
            mb.add_tri(b00, b11, b01, buv00, buv11, buv01)
            mb.add_tri(b00, b10, b11, buv00, buv10, buv11)

    # Crimson silk tie ribbon around the main upper roll + splayed hanging ribbon tails
    mb.add_cylinder_x(-0.028, 0.028, 0.072, -0.105, 0.071, segs=22, uv_side=uv_ribbon, uv_cap=uv_ribbon)
    # Ribbon knot collar & two draped tails fanning onto the parchment
    mb.add_box(-0.022, 0.068, -0.055, -0.002, 0.078, 0.032, uv_ribbon)
    mb.add_box(0.005, 0.068, -0.055, 0.026, 0.078, 0.018, uv_ribbon)

    # Round beveled crimson & gold stamped wax seal medallion perched atop the ribbon knot
    seal_segs = 14
    sx, sy, sz = 0.0, 0.140, -0.095
    su0, sv0, su1, sv1 = uv_seal
    suc, svc = 0.5 * (su0 + su1), 0.5 * (sv0 + sv1)
    sur, svr = 0.45 * (su1 - su0), 0.45 * (sv1 - sv0)
    r_outer, r_inner = 0.044, 0.034
    h_disc, h_rim = 0.014, 0.008
    for i in range(seal_segs):
        a0 = 2.0 * math.pi * i / seal_segs
        a1 = 2.0 * math.pi * (i + 1) / seal_segs
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        p0_bot = (sx + c0 * r_outer, sy, sz + s0 * r_outer)
        p1_bot = (sx + c1 * r_outer, sy, sz + s1 * r_outer)
        p0_top = (sx + c0 * r_outer, sy + h_disc, sz + s0 * r_outer)
        p1_top = (sx + c1 * r_outer, sy + h_disc, sz + s1 * r_outer)
        p0_in = (sx + c0 * r_inner, sy + h_disc + h_rim, sz + s0 * r_inner)
        p1_in = (sx + c1 * r_inner, sy + h_disc + h_rim, sz + s1 * r_inner)
        pc = (sx, sy + h_disc + h_rim * 0.6, sz)
        uv0 = (suc + c0 * sur, svc + s0 * svr)
        uv1 = (suc + c1 * sur, svc + s1 * svr)
        mb.add_tri(p0_bot, p1_bot, p1_top, uv0, uv1, uv1)
        mb.add_tri(p0_bot, p1_top, p0_top, uv0, uv1, uv0)
        mb.add_tri(p0_top, p1_top, p1_in, uv0, uv1, uv1)
        mb.add_tri(p0_top, p1_in, p0_in, uv0, uv1, uv0)
        mb.add_tri(pc, p0_in, p1_in, (suc, svc), uv0, uv1)

    alb_png, orm_png, nrm_png = _make_scroll_pbr_maps(512)
    mb.write_glb_pbr(out_path, alb_png, orm_png, nrm_png, crease_deg=48.0)


def _shop_atlas_rgb(u: float, v: float):
    """2x2 procedural atlas for Town shop facade & broken door:
    TL=ashlar stone jambs, TR=dark oak timber & planks,
    BL=shingled terracotta awning, BR=gilded brass sign & iron straps."""
    n = _fbm(u * 14.0, v * 14.0)
    d = (n - 0.5) * 26.0
    if u < 0.5 and v < 0.5:
        lu, lv = u * 2.0, v * 2.0
        mortar = 0.55 if (abs((lv * 6.0) % 1.0 - 0.5) > 0.45) else 1.0
        return ((126 + d) * mortar, (116 + d * 0.9) * mortar, (102 + d * 0.8) * mortar)
    if u >= 0.5 and v < 0.5:
        lu = (u - 0.5) * 2.0
        grain = math.sin((lu * 24.0 + n * 2.5) * math.pi) * 14.0
        return (92 + d * 0.6 + grain, 58 + d * 0.5 + grain * 0.7, 32 + d * 0.4 + grain * 0.4)
    if u < 0.5 and v >= 0.5:
        lu, lv = u * 2.0, (v - 0.5) * 2.0
        shingle = 0.78 if ((lv * 8.0) % 1.0 < 0.14) else 1.0
        return ((146 + d) * shingle, (54 + d * 0.5) * shingle, (36 + d * 0.4) * shingle)
    return (214 + d * 0.7, 170 + d * 0.6, 62 + d * 0.4)


def generate_shop_facade(out_path: Path):
    """Refactored medieval stone-and-timber shop entrance arch seamlessly joined to the
    surrounding 400x320cm Town building walls & roof, with a prominently framed signboard
    plaque mounted on top of the archway (glTF +Z = street front, -Z = back wall,
    X in [-2.0, +2.0], Y in [0.0, 3.20] flush with building roofline).
    Emits 4 PBR material slots:
      0 = WallMasonry   (mapped to M_DungeonWall_Ashlar — matches adjacent Town walls)
      1 = ArchTrimStone (mapped to M_DungeonWall_Brick  — dressed stone arch & pilasters)
      2 = TimberVestibule (mapped to M_DungeonDoor_Wood — oak roof rafters, rear door & plaque backing)
      3 = ForgedIronTrim  (mapped to M_DungeonDoor_Steel — riveted plaque border & brackets)"""
    wall_mb = ArchMeshBuilder()
    trim_mb = ArchMeshBuilder()
    wood_mb = ArchMeshBuilder()
    iron_mb = ArchMeshBuilder()

    wall = _LeafTransform(wall_mb, 0.0, 0.0, False, 0.0)
    trim = _LeafTransform(trim_mb, 0.0, 0.0, False, 0.0)
    wood = _LeafTransform(wood_mb, 0.0, 0.0, False, 0.0)
    iron = _LeafTransform(iron_mb, 0.0, 0.0, False, 0.0)

    def add_extruded_quad_z(lt: _LeafTransform, p0, p1, p2, p3, z0: float, z1: float, uv_scale: float = 0.45):
        """Extrude a CCW 2D (x, y) quad along Z in [z0, z1] with world-scaled UVs and outward normals."""
        x0, y0 = p0
        x1, y1 = p1
        x2, y2 = p2
        x3, y3 = p3
        # Front face (+z1)
        lt.add_quad(
            (x0, y0, z1), (x1, y1, z1), (x2, y2, z1), (x3, y3, z1),
            (x0 * uv_scale, y0 * uv_scale), (x1 * uv_scale, y1 * uv_scale),
            (x2 * uv_scale, y2 * uv_scale), (x3 * uv_scale, y3 * uv_scale),
        )
        # Back face (-z0)
        lt.add_quad(
            (x1, y1, z0), (x0, y0, z0), (x3, y3, z0), (x2, y2, z0),
            (x1 * uv_scale, y1 * uv_scale), (x0 * uv_scale, y0 * uv_scale),
            (x3 * uv_scale, y3 * uv_scale), (x2 * uv_scale, y2 * uv_scale),
        )
        # 4 perimeter edge faces
        pts = [(x0, y0), (x1, y1), (x2, y2), (x3, y3)]
        dz = (z1 - z0) * uv_scale
        for idx in range(4):
            ax, ay = pts[idx]
            bx, by = pts[(idx + 1) % 4]
            elen = math.hypot(bx - ax, by - ay) * uv_scale
            lt.add_quad(
                (ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1),
                (0.0, 0.0), (elen, 0.0), (elen, dz), (0.0, dz),
            )

    # Archway ellipse parameters (generous 228cm wide x 248cm crown clearance above 162cm camera)
    y_spring = 1.98
    rx_in, ry_in = 1.14, 0.50
    rx_out, ry_out = 1.32, 0.65
    roof_join_y = 2.62

    # 1. FULL-DEPTH BUILDING MASONRY JOINED FLUSH WITH ADJACENT WALLS & ROOF (Y = 0..3.20, Z = -2.0..+2.0)
    # Left & right full-depth wall piers touching adjacent building walls at X = +/-2.00
    wall.add_box(-2.00, 0.00, -2.00, -1.24, 3.20, 2.00, uv_scale=0.38)
    wall.add_box(1.24, 0.00, -2.00, 2.00, 3.20, 2.00, uv_scale=0.38)
    # Continuous full-depth roof deck & upper spandrel joining arch to the rest of the building roof at Y=3.20
    wall.add_box(-2.00, roof_join_y, -2.00, 2.00, 3.20, 2.00, uv_scale=0.38)
    # Arch corner spandrel fills between the curved arch extrados and roof_join_y (zero sky/corner gaps!)
    n_arch = 11
    for i in range(n_arch):
        a0 = math.pi * (1.0 - i / float(n_arch))
        a1 = math.pi * (1.0 - (i + 1) / float(n_arch))
        ox0, oy0 = rx_out * math.cos(a0), y_spring + ry_out * math.sin(a0)
        ox1, oy1 = rx_out * math.cos(a1), y_spring + ry_out * math.sin(a1)
        ix0, iy0 = rx_in * math.cos(a0), y_spring + ry_in * math.sin(a0)
        ix1, iy1 = rx_in * math.cos(a1), y_spring + ry_in * math.sin(a1)
        # Clamp extrados X inside [-1.26, +1.26] for spandrel join up to roof_join_y
        sx0, sx1 = max(-1.26, min(1.26, ox0)), max(-1.26, min(1.26, ox1))
        sy0, sy1 = min(roof_join_y - 0.005, oy0), min(roof_join_y - 0.005, oy1)
        if max(roof_join_y - sy0, roof_join_y - sy1) > 0.015 and abs(sx1 - sx0) > 0.005:
            add_extruded_quad_z(
                wall,
                (sx0, sy0), (sx1, sy1), (sx1, roof_join_y), (sx0, roof_join_y),
                1.68, 2.00, uv_scale=0.38,
            )
        # Inner upper arch soffit backing so looking up under the arch is 100% enclosed masonry
        add_extruded_quad_z(
            wall,
            (ix0, iy0), (ix1, iy1), (ix1, roof_join_y), (ix0, roof_join_y),
            1.66, 1.78, uv_scale=0.38,
        )

    # 2. SCULPTED DRESSED-STONE ARCHWAY, PILASTERS & ROOFLINE CORNICE (Slot 1: M_DungeonWall_Brick)
    # Flanking dressed-stone front pilasters & bases/capitals
    for sx0, sx1 in ((-2.00, -1.16), (1.16, 2.00)):
        trim.add_box(sx0, 0.00, 1.98, sx1, 3.20, 2.07, uv_scale=0.45)
    for sx0, sx1 in ((-2.00, -1.13), (1.13, 2.00)):
        trim.add_box(sx0, 0.00, 1.96, sx1, 0.34, 2.13, uv_scale=0.45)
    for sx0, sx1 in ((-1.64, -1.10), (1.10, 1.64)):
        trim.add_box(sx0, 1.86, 1.90, sx1, 2.02, 2.14, uv_scale=0.45)

    # 11 sculpted radial stone arch voussoirs + raised trapezoidal central keystone
    mid_idx = n_arch // 2
    for i in range(n_arch):
        a0 = math.pi * (1.0 - i / float(n_arch))
        a1 = math.pi * (1.0 - (i + 1) / float(n_arch))
        ix0, iy0 = rx_in * math.cos(a0), y_spring + ry_in * math.sin(a0)
        ix1, iy1 = rx_in * math.cos(a1), y_spring + ry_in * math.sin(a1)
        ox0, oy0 = rx_out * math.cos(a0), y_spring + ry_out * math.sin(a0)
        ox1, oy1 = rx_out * math.cos(a1), y_spring + ry_out * math.sin(a1)
        z_front = 2.135 if (i % 2 == 0) else 2.105
        if i == mid_idx:
            # Keystone rises slightly proud to cradle the bottom of the shop signboard plaque
            ox0 *= 1.06
            ox1 *= 1.06
            oy0 = min(2.65, oy0 + 0.03)
            oy1 = min(2.65, oy1 + 0.03)
            z_front = 2.165
        add_extruded_quad_z(
            trim,
            (ix0, iy0), (ix1, iy1), (ox1, oy1), (ox0, oy0),
            1.74, z_front, uv_scale=0.48,
        )

    # Continuous roofline parapet cornice flush at Y = 3.20 joining seamlessly with adjacent building roofs
    trim.add_box(-2.00, 3.135, 1.98, 2.00, 3.20, 2.115, uv_scale=0.45)
    # Worn stone entrance threshold step
    trim.add_box(-1.24, 0.00, 1.64, 1.24, 0.055, 2.10, uv_scale=0.45)

    # 3. OAK TIMBER VESTIBULE CEILING, REAR SHOP DOORS & SIGNBOARD PLAQUE BACKING (Slot 2: M_DungeonDoor_Wood)
    # Prominently centered dark-walnut signboard plaque ON TOP OF THE ARCH (Y = 2.68..3.09, Z_front = +2.10)
    wood.add_box(-1.36, 2.68, 2.01, 1.36, 3.09, 2.10, vertical_grain=False, uv_scale=0.50)

    # Solid oak ceiling deck + 4 heavy exposed beams inside the covered shop vestibule
    wood.add_box(-1.24, 2.52, -1.96, 1.24, 2.62, 1.76, vertical_grain=False, uv_scale=0.45)
    for bz in (-1.45, -0.55, 0.35, 1.25):
        wood.add_box(-1.24, 2.40, bz - 0.10, 1.24, 2.52, bz + 0.10, vertical_grain=False, uv_scale=0.48)
    # Timber vestibule jamb posts & side wall trim
    for sx0, sx1 in ((-1.24, -1.16), (1.16, 1.24)):
        wood.add_box(sx0, 0.00, -1.96, sx1, 2.52, 1.74, vertical_grain=True, uv_scale=0.48)
        wood.add_box(sx0, 1.92, -1.96, sx1, 2.04, 1.74, vertical_grain=False, uv_scale=0.48)
    # Recessed double-leaf oak shop door at the back of the vestibule (Z = -1.98..-1.78, safely behind camera)
    wood.add_box(-1.18, 0.00, -1.98, 1.18, 2.50, -1.84, vertical_grain=True, uv_scale=0.48)
    # Door frame stiles, rails & center astragal mullion
    wood.add_box(-1.18, 0.00, -1.84, -1.04, 2.50, -1.78, vertical_grain=True, uv_scale=0.50)
    wood.add_box(1.04, 0.00, -1.84, 1.18, 2.50, -1.78, vertical_grain=True, uv_scale=0.50)
    wood.add_box(-0.055, 0.00, -1.84, 0.055, 2.50, -1.77, vertical_grain=True, uv_scale=0.50)
    for ry0, ry1 in ((0.00, 0.20), (1.14, 1.32), (2.32, 2.50)):
        wood.add_box(-1.18, ry0, -1.84, 1.18, ry1, -1.78, vertical_grain=False, uv_scale=0.50)

    # 4. FORGED-IRON SIGNBOARD PLAQUE FRAME, ROOF MOUNTS & SHOP HARDWARE (Slot 3: M_DungeonDoor_Steel)
    # Riveted iron border frame cleanly framing the signboard plaque on top of the arch
    iron.add_box(-1.43, 3.08, 2.01, 1.43, 3.14, 2.145, uv_scale=0.60)
    iron.add_box(-1.43, 2.63, 2.01, 1.43, 2.69, 2.145, uv_scale=0.60)
    iron.add_box(-1.43, 2.63, 2.01, -1.35, 3.14, 2.145, uv_scale=0.60)
    iron.add_box(1.35, 2.63, 2.01, 1.43, 3.14, 2.145, uv_scale=0.60)
    # Corner rosette studs & hanging iron tie-straps joining plaque frame into roofline cornice
    for rx in (-1.39, 1.39):
        for ry in (2.66, 3.11):
            iron.add_box(rx - 0.028, ry - 0.028, 2.12, rx + 0.028, ry + 0.028, 2.162, uv_scale=0.80)
    for mx in (-0.95, 0.95):
        iron.add_box(mx - 0.045, 3.12, 2.06, mx + 0.045, 3.20, 2.13, uv_scale=0.65)
    # Flanking wrought-iron entryway lantern brackets on the front pilasters
    for lx in (-1.56, 1.56):
        iron.add_box(lx - 0.055, 1.62, 2.07, lx + 0.055, 2.04, 2.13, uv_scale=0.65)
        iron.add_box(lx - 0.032, 1.94, 2.07, lx + 0.032, 2.00, 2.28, uv_scale=0.65)
        iron.add_box(lx - 0.085, 1.72, 2.16, lx + 0.085, 1.94, 2.30, uv_scale=0.70)
    # Rear shop door iron strap hinges & pull rings
    for hy in (0.42, 1.88):
        iron.add_box(-1.16, hy - 0.055, -1.79, -0.34, hy + 0.055, -1.755, uv_scale=0.65)
        iron.add_box(0.34, hy - 0.055, -1.79, 1.16, hy + 0.055, -1.755, uv_scale=0.65)
    iron.add_drop_ring(-0.18, 1.06, -1.745, major_r=0.075, tube_r=0.015, segs=10)
    iron.add_drop_ring(0.18, 1.06, -1.745, major_r=0.075, tube_r=0.015, segs=10)

    stone_png = make_png(128, 128, lambda u, v: (158 + (_fbm(u * 8, v * 8) - 0.5) * 26, 146 + (_fbm(u * 8, v * 8) - 0.5) * 22, 118 + (_fbm(u * 8, v * 8) - 0.5) * 18))
    trim_png = make_png(128, 128, lambda u, v: (132 + (_fbm(u * 10, v * 10) - 0.5) * 22, 124 + (_fbm(u * 10, v * 10) - 0.5) * 20, 108 + (_fbm(u * 10, v * 10) - 0.5) * 18))
    wood_png = make_png(128, 128, _door_wood_rgb)
    iron_png = make_png(128, 128, _door_steel_rgb)

    write_glb_multi_mat(out_path, [
        ("WallMasonry", wall_mb, stone_png, 0.88, 0.02),
        ("ArchTrimStone", trim_mb, trim_png, 0.84, 0.04),
        ("TimberVestibule", wood_mb, wood_png, 0.78, 0.05),
        ("ForgedIronTrim", iron_mb, iron_png, 0.42, 0.86),
    ])


def write_glb_multi_mat(out_path: Path, sections: list):
    """Write a multi-material glTF 2.0 binary (.glb) where each entry in `sections` is:
    (mat_name, ArchMeshBuilder, png_bytes, roughness, metallic).
    UE 5.8 Interchange imports each primitive as a distinct StaticMesh Material Slot
    (e.g. Slot 0 = OakWood, Slot 1 = ForgedSteel)."""
    buf = bytearray()

    def add_chunk(raw_bytes: bytes) -> tuple[int, int]:
        while len(buf) % 4 != 0:
            buf.append(0)
        off = len(buf)
        buf.extend(raw_bytes)
        return off, len(raw_bytes)

    primitives = []
    materials = []
    textures = []
    images = []
    buffer_views = []
    accessors = []

    for mat_idx, (mat_name, mb, png_bytes, roughness, metallic) in enumerate(sections):
        assert mb.pos and mb.idx, f"Empty mesh section {mat_name}"
        pos_raw = b"".join(struct.pack("<fff", *p) for p in mb.pos)
        nor_raw = b"".join(struct.pack("<fff", *n) for n in mb.nor)
        uv_raw = b"".join(struct.pack("<ff", *t) for t in mb.uv)
        use_u32 = max(mb.idx) >= 65535
        idx_fmt = "<I" if use_u32 else "<H"
        idx_comp_type = 5125 if use_u32 else 5123
        idx_raw = b"".join(struct.pack(idx_fmt, i) for i in mb.idx)

        pmin = [min(p[c] for p in mb.pos) for c in range(3)]
        pmax = [max(p[c] for p in mb.pos) for c in range(3)]

        pos_off, pos_len = add_chunk(pos_raw)
        nor_off, nor_len = add_chunk(nor_raw)
        uv_off, uv_len = add_chunk(uv_raw)
        idx_off, idx_len = add_chunk(idx_raw)
        img_off, img_len = add_chunk(png_bytes)

        bv_base = len(buffer_views)
        buffer_views.extend([
            {"buffer": 0, "byteOffset": pos_off, "byteLength": pos_len, "target": 34962},
            {"buffer": 0, "byteOffset": nor_off, "byteLength": nor_len, "target": 34962},
            {"buffer": 0, "byteOffset": uv_off, "byteLength": uv_len, "target": 34962},
            {"buffer": 0, "byteOffset": idx_off, "byteLength": idx_len, "target": 34963},
            {"buffer": 0, "byteOffset": img_off, "byteLength": img_len},
        ])

        acc_base = len(accessors)
        accessors.extend([
            {"bufferView": bv_base + 0, "componentType": 5126, "count": len(mb.pos), "type": "VEC3", "min": pmin, "max": pmax},
            {"bufferView": bv_base + 1, "componentType": 5126, "count": len(mb.nor), "type": "VEC3"},
            {"bufferView": bv_base + 2, "componentType": 5126, "count": len(mb.uv), "type": "VEC2"},
            {"bufferView": bv_base + 3, "componentType": idx_comp_type, "count": len(mb.idx), "type": "SCALAR", "min": [0], "max": [max(mb.idx)]},
        ])

        img_idx = len(images)
        images.append({"bufferView": bv_base + 4, "mimeType": "image/png", "name": f"{out_path.stem}_{mat_name}_Tex"})
        tex_idx = len(textures)
        textures.append({"source": img_idx})
        materials.append({
            "name": f"{out_path.stem}_{mat_name}",
            "pbrMetallicRoughness": {
                "baseColorTexture": {"index": tex_idx, "texCoord": 0},
                "metallicFactor": metallic,
                "roughnessFactor": roughness,
            },
        })
        primitives.append({
            "attributes": {"POSITION": acc_base + 0, "NORMAL": acc_base + 1, "TEXCOORD_0": acc_base + 2},
            "indices": acc_base + 3,
            "material": mat_idx,
        })

    while len(buf) % 4 != 0:
        buf.append(0)

    gltf = {
        "asset": {"version": "2.0", "generator": "ABFP Dungeon Architecture"},
        "scene": 0,
        "scenes": [{"name": "Scene", "nodes": [0]}],
        "nodes": [{"name": out_path.stem, "mesh": 0}],
        "meshes": [{"name": out_path.stem, "primitives": primitives}],
        "materials": materials,
        "textures": textures,
        "images": images,
        "bufferViews": buffer_views,
        "accessors": accessors,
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


def _door_wood_rgb(u: float, v: float):
    """Rich weathered dark-oak timber grain flowing along U (matches Poly Haven dark_wood orientation)."""
    n = _fbm(u * 6.0, v * 18.0)
    fine = _fbm(u * 20.0, v * 42.0)
    grain = math.sin((v * 34.0 + n * 4.2) * math.pi) * 14.0
    r = 86 + grain + (fine - 0.5) * 20.0
    g = 52 + grain * 0.72 + (fine - 0.5) * 14.0
    b = 28 + grain * 0.45 + (fine - 0.5) * 10.0
    return (r, g, b)


def _door_steel_rgb(u: float, v: float):
    """Dark hammered forged dungeon steel with subtle anvil pitting and brushed highlights."""
    n = _fbm(u * 14.0, v * 14.0)
    pit = _fbm(u * 32.0 + 4.3, v * 32.0 + 1.7)
    d = (n - 0.5) * 26.0 + (pit - 0.5) * 16.0
    return (58 + d, 64 + d, 74 + d * 1.05)


class _LeafTransform:
    """Rigid-body Y-axis rotation wrapper mapping local door-leaf coordinates
    (lx = 0 at outer hinge jamb -> 1.65 toward center, y = height, lz = thickness)
    into world glTF coordinates while strictly preserving outward CCW winding (det = +1)."""

    def __init__(self, mb: ArchMeshBuilder, hinge_x: float, hinge_z: float, flip_180: bool, swing_rad: float):
        self.mb = mb
        self.hx = hinge_x
        self.hz = hinge_z
        # Right leaf starts rotated 180 deg around Y (lx points -X, lz points -Z), then swings by swing_rad
        ang = (math.pi if flip_180 else 0.0) + swing_rad
        self.ca = math.cos(ang)
        self.sa = math.sin(ang)

    def xform(self, x: float, y: float, z: float):
        wx = self.hx + x * self.ca - z * self.sa
        wz = self.hz + x * self.sa + z * self.ca
        return (wx, y, wz)

    def add_quad(self, p0, p1, p2, p3, uv0, uv1, uv2, uv3):
        tp0, tp1, tp2, tp3 = self.xform(*p0), self.xform(*p1), self.xform(*p2), self.xform(*p3)
        ax, ay, az = tp1[0] - tp0[0], tp1[1] - tp0[1], tp1[2] - tp0[2]
        bx, by, bz = tp2[0] - tp0[0], tp2[1] - tp0[1], tp2[2] - tp0[2]
        nx = ay * bz - az * by
        ny = az * bx - ax * bz
        nz = ax * by - ay * bx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        if ln < 1e-8:
            return
        n = (nx / ln, ny / ln, nz / ln)
        base = len(self.mb.pos)
        self.mb.pos.extend([tp0, tp1, tp2, tp3])
        self.mb.nor.extend([n, n, n, n])
        self.mb.uv.extend([uv0, uv1, uv2, uv3])
        self.mb.idx.extend([base, base + 1, base + 2, base, base + 2, base + 3])

    def add_box(self, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float,
                vertical_grain: bool = False, uv_scale: float = 0.50, uv_off_u: float = 0.0, uv_off_v: float = 0.0):
        """Add an oriented box with world-scaled UVs. When vertical_grain=True, U follows Y so
        Poly Haven's horizontal-grain dark_wood flows vertically down upright oak planks."""
        dx = abs(x1 - x0) * uv_scale
        dy = abs(y1 - y0) * uv_scale
        dz = abs(z1 - z0) * uv_scale
        ou, ov = uv_off_u, uv_off_v

        if vertical_grain:
            # Front (+z) and back (-z): U runs vertically along Y, V runs horizontally along X
            fb_uv = ((ou, ov), (ou, ov + dx), (ou + dy, ov + dx), (ou + dy, ov))
            lr_uv = ((ou, ov), (ou, ov + dz), (ou + dy, ov + dz), (ou + dy, ov))
        else:
            # Horizontal grain: U runs horizontally along X, V runs vertically along Y
            fb_uv = ((ou, ov), (ou + dx, ov), (ou + dx, ov + dy), (ou, ov + dy))
            lr_uv = ((ou, ov), (ou + dz, ov), (ou + dz, ov + dy), (ou, ov + dy))
        tb_uv = ((ou, ov), (ou + dx, ov), (ou + dx, ov + dz), (ou, ov + dz))

        # +y (top)
        self.add_quad((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), *tb_uv)
        # -y (bottom)
        self.add_quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), *tb_uv)
        # +z (front)
        self.add_quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), *fb_uv)
        # -z (back)
        self.add_quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), *fb_uv)
        # +x (right)
        self.add_quad((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), *lr_uv)
        # -x (left)
        self.add_quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), *lr_uv)

    def add_spear_tip(self, x0: float, x1: float, y_mid: float, half_h: float, z0: float, z1: float):
        """Pointed medieval forged-steel spearhead tip capping a horizontal hinge strap."""
        y_lo, y_hi = y_mid - half_h, y_mid + half_h
        tip_h = half_h * 0.16
        yt_lo, yt_hi = y_mid - tip_h, y_mid + tip_h
        # Front (+z) & back (-z) trapezoidal arrow plates
        self.add_quad((x0, y_lo, z1), (x1, yt_lo, z1), (x1, yt_hi, z1), (x0, y_hi, z1),
                      (0.0, 0.0), (0.3, 0.15), (0.3, 0.25), (0.0, 0.4))
        self.add_quad((x1, yt_lo, z0), (x0, y_lo, z0), (x0, y_hi, z0), (x1, yt_hi, z0),
                      (0.3, 0.15), (0.0, 0.0), (0.0, 0.4), (0.3, 0.25))
        # Upper slope, lower slope, blunt forged point tip
        self.add_quad((x0, y_hi, z1), (x1, yt_hi, z1), (x1, yt_hi, z0), (x0, y_hi, z0),
                      (0.0, 0.0), (0.3, 0.0), (0.3, 0.1), (0.0, 0.1))
        self.add_quad((x0, y_lo, z0), (x1, yt_lo, z0), (x1, yt_lo, z1), (x0, y_lo, z1),
                      (0.0, 0.0), (0.3, 0.0), (0.3, 0.1), (0.0, 0.1))
        self.add_quad((x1, yt_lo, z1), (x1, yt_lo, z0), (x1, yt_hi, z0), (x1, yt_hi, z1),
                      (0.0, 0.0), (0.1, 0.0), (0.1, 0.1), (0.0, 0.1))

    def add_cylinder_y(self, cx: float, cz: float, y0: float, y1: float, radius: float, segs: int = 10):
        """Vertical steel hinge barrel cylinder."""
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * (i + 1) / segs
            x0, z0 = cx + math.cos(a0) * radius, cz + math.sin(a0) * radius
            x1, z1 = cx + math.cos(a1) * radius, cz + math.sin(a1) * radius
            u0, u1 = i / segs * 0.5, (i + 1) / segs * 0.5
            self.add_quad((x1, y0, z1), (x0, y0, z0), (x0, y1, z0), (x1, y1, z1),
                          (u1, 0.0), (u0, 0.0), (u0, 0.35), (u1, 0.35))
        # Top & bottom caps
        self.add_box(cx - radius * 0.72, y1 - 0.01, cz - radius * 0.72,
                     cx + radius * 0.72, y1 + 0.01, cz + radius * 0.72, uv_scale=0.6)
        self.add_box(cx - radius * 0.72, y0 - 0.01, cz - radius * 0.72,
                     cx + radius * 0.72, y0 + 0.01, cz + radius * 0.72, uv_scale=0.6)

    def add_drop_ring(self, cx: float, cy: float, cz: float, major_r: float = 0.095, tube_r: float = 0.019, segs: int = 12):
        """Chunky 3D octagonal/12-sided forged iron ring handle hanging parallel to the door face."""
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * (i + 1) / segs
            r_in = major_r - tube_r
            r_out = major_r + tube_r
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            z_lo, z_hi = cz - tube_r, cz + tube_r
            # Front (+z) face
            self.add_quad(
                (cx + c0 * r_in, cy + s0 * r_in, z_hi),
                (cx + c0 * r_out, cy + s0 * r_out, z_hi),
                (cx + c1 * r_out, cy + s1 * r_out, z_hi),
                (cx + c1 * r_in, cy + s1 * r_in, z_hi),
                (0.0, 0.0), (0.15, 0.0), (0.15, 0.15), (0.0, 0.15),
            )
            # Back (-z) face
            self.add_quad(
                (cx + c0 * r_out, cy + s0 * r_out, z_lo),
                (cx + c0 * r_in, cy + s0 * r_in, z_lo),
                (cx + c1 * r_in, cy + s1 * r_in, z_lo),
                (cx + c1 * r_out, cy + s1 * r_out, z_lo),
                (0.0, 0.0), (0.15, 0.0), (0.15, 0.15), (0.0, 0.15),
            )
            # Outer rim
            self.add_quad(
                (cx + c0 * r_out, cy + s0 * r_out, z_hi),
                (cx + c0 * r_out, cy + s0 * r_out, z_lo),
                (cx + c1 * r_out, cy + s1 * r_out, z_lo),
                (cx + c1 * r_out, cy + s1 * r_out, z_hi),
                (0.0, 0.0), (0.15, 0.0), (0.15, 0.15), (0.0, 0.15),
            )
            # Inner rim
            self.add_quad(
                (cx + c0 * r_in, cy + s0 * r_in, z_lo),
                (cx + c0 * r_in, cy + s0 * r_in, z_hi),
                (cx + c1 * r_in, cy + s1 * r_in, z_hi),
                (cx + c1 * r_in, cy + s1 * r_in, z_lo),
                (0.0, 0.0), (0.15, 0.0), (0.15, 0.15), (0.0, 0.15),
            )


def _build_fortified_door_leaf(
    wood_mb: ArchMeshBuilder,
    steel_mb: ArchMeshBuilder,
    hinge_x: float,
    flip_180: bool,
    swing_rad: float,
    has_lockbox: bool,
):
    """Build one sturdy oak + forged-steel-banded dungeon door leaf (1.645m wide x 2.74m tall)."""
    wt = _LeafTransform(wood_mb, hinge_x, 0.0, flip_180, swing_rad)
    st = _LeafTransform(steel_mb, hinge_x, 0.0, flip_180, swing_rad)

    leaf_w = 1.645
    leaf_h = 2.74

    # 1. Solid inner dark-oak backing core (fills plank V-grooves so zero light leaks)
    wt.add_box(0.01, 0.00, -0.068, leaf_w - 0.01, leaf_h, 0.068, vertical_grain=True, uv_scale=0.45)

    # 2. Five thick vertical hand-hewn dark-oak planks with crisp 1.4cm shadow seams
    num_planks = 5
    plank_pitch = leaf_w / num_planks
    groove = 0.007
    for i in range(num_planks):
        px0 = i * plank_pitch + groove
        px1 = (i + 1) * plank_pitch - groove
        uv_u = (i * 0.23) % 1.0
        uv_v = (i * 0.37) % 1.0
        wt.add_box(px0, 0.00, -0.092, px1, leaf_h, 0.092, vertical_grain=True, uv_scale=0.45, uv_off_u=uv_u, uv_off_v=uv_v)

    # 3. Raised heavy perimeter oak framing (vertical stiles + horizontal rails)
    wt.add_box(0.00, 0.00, -0.106, 0.145, leaf_h, 0.106, vertical_grain=True, uv_scale=0.48, uv_off_v=0.12)
    wt.add_box(leaf_w - 0.145, 0.00, -0.106, leaf_w, leaf_h, 0.106, vertical_grain=True, uv_scale=0.48, uv_off_v=0.61)
    wt.add_box(0.135, 0.00, -0.108, leaf_w - 0.135, 0.22, 0.108, vertical_grain=False, uv_scale=0.48, uv_off_v=0.25)
    wt.add_box(0.135, 1.36, -0.105, leaf_w - 0.135, 1.56, 0.105, vertical_grain=False, uv_scale=0.48, uv_off_v=0.52)
    wt.add_box(0.135, 2.50, -0.108, leaf_w - 0.135, leaf_h, 0.108, vertical_grain=False, uv_scale=0.48, uv_off_v=0.80)

    # 4. Forged steel vertical U-channel edge armor on outer hinge edge and center meeting edge
    st.add_box(-0.025, 0.00, -0.122, 0.065, leaf_h, 0.122, uv_scale=0.60)
    st.add_box(leaf_w - 0.055, 0.00, -0.120, leaf_w + 0.005, leaf_h, 0.120, uv_scale=0.60)

    # 5. Forged steel bottom kick-plate band protecting base from damp & boots
    st.add_box(0.00, 0.00, -0.118, leaf_w, 0.11, 0.118, uv_scale=0.60)

    # 6. Three massive horizontal forged-steel hinge straps with spearhead tips & chunky 3D rivets
    strap_bands = [
        (0.30, 0.46, 1.38),
        (1.38, 1.54, 1.38),
        (2.34, 2.50, 1.38),
    ]
    for y0, y1, strap_end in strap_bands:
        y_mid = 0.5 * (y0 + y1)
        half_h = 0.5 * (y1 - y0)
        # Main forged steel band wrapping both faces
        st.add_box(-0.025, y0, -0.130, strap_end, y1, 0.130, uv_scale=0.60)
        # Raised hammered border flanges along top/bottom of each steel band
        st.add_box(-0.020, y0, -0.136, strap_end, y0 + 0.018, 0.136, uv_scale=0.70)
        st.add_box(-0.020, y1 - 0.018, -0.136, strap_end, y1, 0.136, uv_scale=0.70)
        # Pointed medieval spearhead tip extending toward center
        st.add_spear_tip(strap_end, strap_end + 0.135, y_mid, half_h * 0.92, -0.130, 0.130)
        # Heavy barrel hinge knuckle at the outer stone jamb edge
        st.add_cylinder_y(-0.032, 0.0, y0 - 0.025, y1 + 0.025, radius=0.056, segs=10)
        # Sculpted 3D square-head forged iron rivets along both faces of the strap
        for rx in (0.11, 0.34, 0.58, 0.82, 1.06, 1.28):
            st.add_box(rx - 0.021, y_mid - 0.021, -0.148, rx + 0.021, y_mid + 0.021, 0.148, uv_scale=0.90)

    # 7. Corner forged-steel L-gusset brackets with corner rivets
    for cy0, cy1 in ((0.00, 0.24), (2.48, leaf_h)):
        st.add_box(leaf_w - 0.28, cy0, -0.128, leaf_w + 0.005, cy1, 0.128, uv_scale=0.60)
        ry = 0.5 * (cy0 + cy1)
        st.add_box(leaf_w - 0.21, ry - 0.022, -0.145, leaf_w - 0.165, ry + 0.022, 0.145, uv_scale=0.90)
        st.add_box(leaf_w - 0.10, ry - 0.022, -0.145, leaf_w - 0.055, ry + 0.022, 0.145, uv_scale=0.90)

    # 8. Small iron-barred dungeon spy-grate in upper panel (dark oak recessed behind forged bars for crisp contrast)
    gx0, gx1 = 0.62, 1.06
    gy0, gy1 = 1.80, 2.18
    # Riveted forged steel bezel frame around the grate
    fw = 0.048
    st.add_box(gx0, gy0, -0.126, gx1, gy0 + fw, 0.126, uv_scale=0.70)
    st.add_box(gx0, gy1 - fw, -0.126, gx1, gy1, 0.126, uv_scale=0.70)
    st.add_box(gx0, gy0, -0.126, gx0 + fw, gy1, 0.126, uv_scale=0.70)
    st.add_box(gx1 - fw, gy0, -0.126, gx1, gy1, 0.126, uv_scale=0.70)
    # 3 vertical + 1 horizontal forged grate bars standing proud of the dark timber
    for bx in (gx0 + 0.12, 0.5 * (gx0 + gx1), gx1 - 0.12):
        st.add_box(bx - 0.015, gy0 + fw, -0.122, bx + 0.015, gy1 - fw, 0.122, uv_scale=0.80)
    by_mid = 0.5 * (gy0 + gy1)
    st.add_box(gx0 + fw, by_mid - 0.015, -0.124, gx1 - fw, by_mid + 0.015, 0.124, uv_scale=0.80)
    # Corner bezel studs
    for rx in (gx0 + 0.024, gx1 - 0.024):
        for ry in (gy0 + 0.024, gy1 - 0.024):
            st.add_box(rx - 0.016, ry - 0.016, -0.140, rx + 0.016, ry + 0.016, 0.140, uv_scale=0.90)

    # 9. Heavy forged iron escutcheon plate + hanging circular ring handle cleanly below the middle strap
    hx = leaf_w - 0.24
    hy_boss = 1.15
    # Escutcheon backplate & ring mounting staple
    st.add_box(hx - 0.085, hy_boss - 0.11, -0.126, hx + 0.085, hy_boss + 0.11, 0.126, uv_scale=0.70)
    st.add_box(hx - 0.036, hy_boss - 0.036, -0.162, hx + 0.036, hy_boss + 0.036, 0.162, uv_scale=0.80)
    # Hanging 3D forged steel ring handles on both faces
    st.add_drop_ring(hx, hy_boss - 0.095, 0.156, major_r=0.095, tube_r=0.019, segs=12)
    st.add_drop_ring(hx, hy_boss - 0.095, -0.156, major_r=0.095, tube_r=0.019, segs=12)

    # Heavy forged iron lockbox plate beneath the latch ring on the primary leaf
    if has_lockbox:
        st.add_box(hx - 0.075, 0.72, -0.130, leaf_w + 0.01, 0.89, 0.130, uv_scale=0.70)
        st.add_box(hx - 0.02, 0.77, -0.142, hx + 0.02, 0.84, 0.142, uv_scale=0.90)


def generate_door_closed(out_path: Path):
    """Heavy double-leaf fortified dungeon oak doors with forged steel banding, rivets, spy-grates & ring pulls.
    Sized to fit watertightly inside the 400x320cm stone doorframe (X in [-1.66, +1.66], Y in [0, 2.74])."""
    wood_mb = ArchMeshBuilder()
    steel_mb = ArchMeshBuilder()

    _build_fortified_door_leaf(wood_mb, steel_mb, hinge_x=-1.655, flip_180=False, swing_rad=0.0, has_lockbox=False)
    _build_fortified_door_leaf(wood_mb, steel_mb, hinge_x=1.655, flip_180=True, swing_rad=0.0, has_lockbox=True)

    # Center forged-steel astragal overlap strip sealing the twin leaves + central lock clasp
    st_mid = _LeafTransform(steel_mb, 0.0, 0.0, False, 0.0)
    st_mid.add_box(-0.048, 0.00, -0.132, 0.048, 2.74, 0.132, uv_scale=0.60)
    for ry in (0.38, 0.96, 1.33, 1.96, 2.42):
        st_mid.add_box(-0.022, ry - 0.022, -0.148, 0.022, ry + 0.022, 0.148, uv_scale=0.90)

    wood_png = make_png(256, 256, _door_wood_rgb)
    steel_png = make_png(256, 256, _door_steel_rgb)
    write_glb_multi_mat(out_path, [
        ("OakWood", wood_mb, wood_png, 0.78, 0.04),
        ("ForgedSteel", steel_mb, steel_png, 0.38, 0.88),
    ])


def generate_door_open(out_path: Path):
    """Matching double-leaf steel-banded dungeon doors thrown 84 deg wide open inside the 4m tile."""
    wood_mb = ArchMeshBuilder()
    steel_mb = ArchMeshBuilder()

    swing = math.radians(84.0)
    _build_fortified_door_leaf(wood_mb, steel_mb, hinge_x=-1.64, flip_180=False, swing_rad=swing, has_lockbox=False)
    _build_fortified_door_leaf(wood_mb, steel_mb, hinge_x=1.64, flip_180=True, swing_rad=-swing, has_lockbox=True)

    wood_png = make_png(256, 256, _door_wood_rgb)
    steel_png = make_png(256, 256, _door_steel_rgb)
    write_glb_multi_mat(out_path, [
        ("OakWood", wood_mb, wood_png, 0.78, 0.04),
        ("ForgedSteel", steel_mb, steel_png, 0.38, 0.88),
    ])


def generate_door_broken(out_path: Path):
    """Smashed remains of a steel-banded oak dungeon door: jagged stubs on bent hinges & shattered planks."""
    wood_mb = ArchMeshBuilder()
    steel_mb = ArchMeshBuilder()

    # Left & right jagged splintered oak stubs still bolted to the stone jambs
    wt_l = _LeafTransform(wood_mb, -1.655, 0.0, False, math.radians(14.0))
    st_l = _LeafTransform(steel_mb, -1.655, 0.0, False, math.radians(14.0))
    wt_l.add_box(0.01, 0.00, -0.092, 0.48, 1.52, 0.092, vertical_grain=True, uv_scale=0.45)
    wt_l.add_box(0.01, 1.52, -0.088, 0.28, 2.22, 0.088, vertical_grain=True, uv_scale=0.45, uv_off_v=0.3)
    wt_l.add_box(0.48, 0.00, -0.085, 0.72, 0.82, 0.085, vertical_grain=True, uv_scale=0.45, uv_off_v=0.6)
    st_l.add_box(-0.025, 0.00, -0.122, 0.065, 2.24, 0.122, uv_scale=0.60)
    for y0, y1, end_x in ((0.30, 0.46, 0.76), (1.25, 1.41, 0.56), (2.06, 2.22, 0.34)):
        st_l.add_box(-0.025, y0, -0.130, end_x, y1, 0.130, uv_scale=0.60)
        st_l.add_cylinder_y(-0.032, 0.0, y0 - 0.025, y1 + 0.025, radius=0.056, segs=10)
        st_l.add_box(0.16, 0.5 * (y0 + y1) - 0.021, -0.146, 0.20, 0.5 * (y0 + y1) + 0.021, 0.146, uv_scale=0.90)

    wt_r = _LeafTransform(wood_mb, 1.655, 0.0, True, math.radians(-18.0))
    st_r = _LeafTransform(steel_mb, 1.655, 0.0, True, math.radians(-18.0))
    wt_r.add_box(0.01, 0.00, -0.092, 0.44, 1.18, 0.092, vertical_grain=True, uv_scale=0.45, uv_off_v=0.2)
    wt_r.add_box(0.01, 1.18, -0.088, 0.22, 1.78, 0.088, vertical_grain=True, uv_scale=0.45, uv_off_v=0.5)
    st_r.add_box(-0.025, 0.00, -0.122, 0.065, 1.82, 0.122, uv_scale=0.60)
    for y0, y1, end_x in ((0.30, 0.46, 0.54), (1.25, 1.41, 0.30)):
        st_r.add_box(-0.025, y0, -0.130, end_x, y1, 0.130, uv_scale=0.60)
        st_r.add_cylinder_y(-0.032, 0.0, y0 - 0.025, y1 + 0.025, radius=0.056, segs=10)
        st_r.add_box(0.14, 0.5 * (y0 + y1) - 0.021, -0.146, 0.18, 0.5 * (y0 + y1) + 0.021, 0.146, uv_scale=0.90)

    # Shattered steel-banded oak planks resting off to the sides of the clear threshold
    wt_f = _LeafTransform(wood_mb, 0.0, 0.0, False, 0.0)
    st_f = _LeafTransform(steel_mb, 0.0, 0.0, False, 0.0)
    planks = [
        (-1.38, 0.00, 0.24, -0.44, 0.08, 0.52),
        (-1.12, 0.06, -0.58, -0.26, 0.13, -0.30),
        (0.46, 0.00, 0.20, 1.40, 0.08, 0.48),
        (0.56, 0.07, -0.52, 1.34, 0.14, -0.24),
    ]
    for i, (x0, y0, z0, x1, y1, z1) in enumerate(planks):
        wt_f.add_box(x0, y0, z0, x1, y1, z1, vertical_grain=False, uv_scale=0.50, uv_off_u=i * 0.21)
        # Sheared steel strap clinging to each fallen plank
        mx = 0.5 * (x0 + x1)
        st_f.add_box(mx - 0.08, y0, z0 - 0.02, mx + 0.08, y1 + 0.022, z1 + 0.02, uv_scale=0.70)

    wood_png = make_png(256, 256, _door_wood_rgb)
    steel_png = make_png(256, 256, _door_steel_rgb)
    write_glb_multi_mat(out_path, [
        ("OakWood", wood_mb, wood_png, 0.78, 0.04),
        ("ForgedSteel", steel_mb, steel_png, 0.38, 0.88),
    ])


def _flame_atlas_rgb(u: float, v: float):
    """Bright yellow-white core fading to fiery orange-red flame tips."""
    t = max(0.0, min(1.0, v))
    r = 255
    g = int(245 * (1.0 - t * 0.58))
    b = int(170 * max(0.0, 1.0 - t * 1.45))
    return (r, g, b)


def generate_torch_flame(out_path: Path):
    """Sculpted multi-tongue torch flame teardrop (replaces BasicShapes/Sphere)."""
    mb = ArchMeshBuilder()

    def _add_tongue(cx: float, cz: float, base_r: float, height: float, lean_x: float, lean_z: float, segs: int = 16):
        rings = 12
        pts = []
        for r in range(rings + 1):
            t = r / float(rings)
            # Teardrop radius profile: swells smoothly near base, tapers gracefully to flickering whip tip
            rad = base_r * math.sin(math.pi * (t ** 0.62)) * (1.0 - 0.18 * t)
            if r == rings:
                rad = 0.0
            y = t * height
            ox = cx + lean_x * (t * t)
            oz = cz + lean_z * (t * t)
            row = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                row.append((ox + math.cos(a) * rad, y, oz + math.sin(a) * rad))
            pts.append((t, row))
        for r in range(rings):
            t0, row0 = pts[r]
            t1, row1 = pts[r + 1]
            for s in range(segs):
                ns = (s + 1) % segs
                u0, u1 = s / segs, (s + 1) / segs
                if r == rings - 1:
                    mb.add_tri(row0[ns], row0[s], row1[s], (u1, t0), (u0, t0), (0.5, 1.0))
                else:
                    mb.add_tri(row0[ns], row0[s], row1[s], (u1, t0), (u0, t0), (u0, t1))
                    mb.add_tri(row0[ns], row1[s], row1[ns], (u1, t0), (u0, t1), (u1, t1))

    # Central tall flame + 4 sleek licking outer flame tongues (smooth-shaded)
    _add_tongue(0.0, 0.0, 0.36, 1.18, 0.05, 0.02, segs=18)
    _add_tongue(0.14, 0.09, 0.21, 0.84, 0.16, 0.10, segs=14)
    _add_tongue(-0.14, 0.08, 0.20, 0.78, -0.15, 0.09, segs=14)
    _add_tongue(0.03, -0.14, 0.19, 0.74, 0.04, -0.14, segs=14)
    _add_tongue(-0.07, -0.10, 0.15, 0.62, -0.10, -0.11, segs=12)

    mb.smooth_normals(crease_deg=85.0)
    png_bytes = make_png(128, 128, _flame_atlas_rgb)
    mb.write_glb(out_path, png_bytes, roughness=0.25, metallic=0.0)


def _sconce_atlas_rgb(u: float, v: float):
    """2x2 quadrant texture for wrought-iron wall sconce:
    TL (u<0.5,v<0.5): hammered blackened wrought iron
    TR (u>=0.5,v<0.5): aged hammered brass bands & rivets
    BL (u<0.5,v>=0.5): dark charred oak torch handle
    BR (u>=0.5,v>=0.5): glowing ember-lit pitch-soaked torch head."""
    lu = (u * 2.0) % 1.0
    lv = (v * 2.0) % 1.0
    n = _fbm(lu * 10.0, lv * 10.0)
    if u < 0.5 and v < 0.5:
        base = 34 + n * 28
        return (base, base + 2, base + 6)
    if u >= 0.5 and v < 0.5:
        return (165 + n * 52, 124 + n * 42, 46 + n * 24)
    if u < 0.5 and v >= 0.5:
        grain = 0.5 + 0.5 * math.sin(lu * 44.0 + n * 5.0)
        return (68 + grain * 30, 44 + grain * 20, 24 + grain * 12)
    glow = max(0.0, min(1.0, 0.45 + 0.55 * lv))
    return (110 + glow * 135, 38 + glow * 92, 14 + glow * 26)


def generate_wall_sconce(out_path: Path):
    """Wrought-iron wall torch sconce with riveted backplate, arched iron bracket,
    flared iron fire-cage, brass collar bands, and charred oak torch shaft (+Z faces room)."""
    mb = ArchMeshBuilder()
    q_iron = (0.04, 0.04, 0.46, 0.46)
    q_brass = (0.54, 0.04, 0.96, 0.46)
    q_wood = (0.04, 0.54, 0.46, 0.96)
    q_ember = (0.54, 0.54, 0.96, 0.96)

    def _add_prism(p0, p1, r0, r1, uv_rect, segs=8):
        dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        ln = math.sqrt(dx * dx + dy * dy + dz * dz)
        if ln < 1e-6:
            return
        tx, ty, tz = dx / ln, dy / ln, dz / ln
        up = (1.0, 0.0, 0.0) if abs(ty) > 0.92 else (0.0, 1.0, 0.0)
        rx = ty * up[2] - tz * up[1]
        ry = tz * up[0] - tx * up[2]
        rz = tx * up[1] - ty * up[0]
        rl = math.sqrt(rx * rx + ry * ry + rz * rz)
        rx, ry, rz = rx / rl, ry / rl, rz / rl
        ux = ry * tz - rz * ty
        uy = rz * tx - rx * tz
        uz = rx * ty - ry * tx
        u0, v0, u1, v1 = uv_rect
        ring0, ring1 = [], []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ca, sa = math.cos(a), math.sin(a)
            ox, oy, oz = rx * ca + ux * sa, ry * ca + uy * sa, rz * ca + uz * sa
            ring0.append((p0[0] + ox * r0, p0[1] + oy * r0, p0[2] + oz * r0))
            ring1.append((p1[0] + ox * r1, p1[1] + oy * r1, p1[2] + oz * r1))
        for s in range(segs):
            ns = (s + 1) % segs
            mb.add_quad(ring0[s], ring0[ns], ring1[ns], ring1[s], u0, v0, u1, v1)
        # Top cap
        for s in range(1, segs - 1):
            mb.add_tri(ring1[0], ring1[s], ring1[s + 1], (u0, v0), (u1, v0), (u1, v1))

    # Wall mounting iron plate sitting flush at Z = 0, extending slightly into room (+Z)
    mb.add_box(-0.11, -0.34, 0.00, 0.11, 0.24, 0.035, q_iron)
    mb.add_box(-0.075, -0.40, 0.00, 0.075, 0.30, 0.025, q_iron)
    for rx, ry in ((-0.07, 0.18), (0.07, 0.18), (-0.07, -0.26), (0.07, -0.26)):
        mb.add_box(rx - 0.020, ry - 0.020, 0.030, rx + 0.020, ry + 0.020, 0.056, q_brass)

    # Forged horizontal iron bracket + diagonal lower brace supporting the torch ring
    mb.add_box(-0.035, -0.08, 0.02, 0.035, -0.01, 0.23, q_iron)
    _add_prism((0.0, -0.28, 0.03), (0.0, -0.05, 0.21), 0.026, 0.024, q_iron, segs=6)

    # Angled charred oak torch shaft tilting outward from wall (+Z) into the corridor
    _add_prism((0.0, -0.36, 0.12), (0.0, 0.14, 0.26), 0.038, 0.058, q_wood, segs=10)
    # Brass collar clamp ring wrapping the shaft where it meets the bracket
    _add_prism((0.0, -0.08, 0.20), (0.0, 0.00, 0.22), 0.068, 0.068, q_brass, segs=10)
    # Pitch-soaked glowing ember torch head at top of shaft
    _add_prism((0.0, 0.12, 0.255), (0.0, 0.24, 0.285), 0.070, 0.055, q_ember, segs=10)

    # Wrought-iron flared fire-cage basket around the torch head (6 vertical curved ribs + rim hoop)
    cup_cx, cup_cy, cup_cz = 0.0, 0.14, 0.265
    for s in range(6):
        a = 2.0 * math.pi * s / 6.0
        ca, sa = math.cos(a), math.sin(a)
        _add_prism(
            (cup_cx + ca * 0.060, cup_cy - 0.04, cup_cz + sa * 0.060),
            (cup_cx + ca * 0.118, cup_cy + 0.12, cup_cz + sa * 0.118),
            0.014, 0.012, q_iron, segs=6,
        )
    # Upper forged hoop ring connecting the 6 cage ribs
    for s in range(10):
        a0 = 2.0 * math.pi * s / 10.0
        a1 = 2.0 * math.pi * (s + 1) / 10.0
        _add_prism(
            (cup_cx + math.cos(a0) * 0.116, cup_cy + 0.095, cup_cz + math.sin(a0) * 0.116),
            (cup_cx + math.cos(a1) * 0.116, cup_cy + 0.095, cup_cz + math.sin(a1) * 0.116),
            0.015, 0.015, q_brass, segs=6,
        )

    png_bytes = make_png(256, 256, _sconce_atlas_rgb)
    mb.write_glb(out_path, png_bytes, roughness=0.46, metallic=0.62)


def _trap_atlas_rgb(u: float, v: float):
    """2x2 quadrant texture for dungeon iron spike/rune floor trap:
    TL: dark forged iron grateplate
    TR: gleaming forged steel spikes
    BL: crimson-amber hazard rune trim
    BR: recessed dark spike pit stone."""
    lu = (u * 2.0) % 1.0
    lv = (v * 2.0) % 1.0
    n = _fbm(lu * 12.0, lv * 12.0)
    if u < 0.5 and v < 0.5:
        base = 42 + n * 28
        return (base, base + 3, base + 7)
    if u >= 0.5 and v < 0.5:
        sh = 148 + n * 70
        return (sh, sh + 4, sh + 10)
    if u < 0.5 and v >= 0.5:
        return (195 + n * 50, 74 + n * 38, 22 + n * 16)
    base = 18 + n * 16
    return (base, base, base + 4)


def generate_trap_floor(out_path: Path):
    """Menacing iron floor grate + crimson-bronze hazard trim + 9 sharp steel floor spikes."""
    mb = ArchMeshBuilder()
    q_iron = (0.04, 0.04, 0.46, 0.46)
    q_steel = (0.54, 0.04, 0.96, 0.46)
    q_rune = (0.04, 0.54, 0.46, 0.96)
    q_pit = (0.54, 0.54, 0.96, 0.96)

    # Outer beveled iron pressure frame (2.0m x 2.0m centered on tile, 5cm raised lip)
    mb.add_box(-1.02, 0.00, -1.02, 1.02, 0.045, -0.84, q_iron)
    mb.add_box(-1.02, 0.00,  0.84, 1.02, 0.045,  1.02, q_iron)
    mb.add_box(-1.02, 0.00, -0.84, -0.84, 0.045, 0.84, q_iron)
    mb.add_box( 0.84, 0.00, -0.84,  1.02, 0.045, 0.84, q_iron)

    # Glowing bronze-crimson hazard inset strip around border so spotted traps read crisply
    mb.add_box(-0.90, 0.045, -0.90, 0.90, 0.056, -0.82, q_rune)
    mb.add_box(-0.90, 0.045,  0.82, 0.90, 0.056,  0.90, q_rune)
    mb.add_box(-0.90, 0.045, -0.82, -0.82, 0.056, 0.82, q_rune)
    mb.add_box( 0.82, 0.045, -0.82,  0.90, 0.056, 0.82, q_rune)

    # Recessed dark baseplate + iron cross-bars
    mb.add_box(-0.84, 0.00, -0.84, 0.84, 0.022, 0.84, q_pit)
    for off in (-0.42, 0.0, 0.42):
        mb.add_box(off - 0.045, 0.022, -0.84, off + 0.045, 0.048, 0.84, q_iron)
        mb.add_box(-0.84, 0.022, off - 0.045, 0.84, 0.048, off + 0.045, q_iron)

    # 9 sharp forged-steel pyramid spikes protruding upward from the grate slots
    u0, v0, u1, v1 = q_steel
    for gx in (-0.54, 0.0, 0.54):
        for gz in (-0.54, 0.0, 0.54):
            h = 0.46 if (gx == 0.0 and gz == 0.0) else 0.34
            r = 0.11 if (gx == 0.0 and gz == 0.0) else 0.085
            b0 = (gx - r, 0.04, gz - r)
            b1 = (gx + r, 0.04, gz - r)
            b2 = (gx + r, 0.04, gz + r)
            b3 = (gx - r, 0.04, gz + r)
            tip = (gx, 0.04 + h, gz)
            mb.add_tri(b1, b0, tip, (u0, v0), (u1, v0), (0.5 * (u0 + u1), v1))
            mb.add_tri(b2, b1, tip, (u0, v0), (u1, v0), (0.5 * (u0 + u1), v1))
            mb.add_tri(b3, b2, tip, (u0, v0), (u1, v0), (0.5 * (u0 + u1), v1))
            mb.add_tri(b0, b3, tip, (u0, v0), (u1, v0), (0.5 * (u0 + u1), v1))

    png_bytes = make_png(256, 256, _trap_atlas_rgb)
    mb.write_glb(out_path, png_bytes, roughness=0.40, metallic=0.72)


def _rubble_atlas_rgb(u: float, v: float):
    """2x2 quadrant texture for collapsed dungeon rubble pile:
    TL: cracked grey-ochre granite boulder
    TR: dark mossy cave slate
    BL: fractured dressed dungeon ashlar masonry
    BR: splintered weathered mine-timber beam."""
    lu = (u * 2.0) % 1.0
    lv = (v * 2.0) % 1.0
    n = _fbm(lu * 11.0, lv * 11.0)
    if u < 0.5 and v < 0.5:
        return (108 + n * 54, 102 + n * 48, 92 + n * 42)
    if u >= 0.5 and v < 0.5:
        moss = max(0.0, n - 0.52) * 2.0
        return (62 + n * 34 - moss * 14, 72 + n * 38 + moss * 34, 62 + n * 30 - moss * 16)
    if u < 0.5 and v >= 0.5:
        seam = 0.72 if (abs(lv - 0.5) < 0.03 or abs(lu - 0.5) < 0.03) else 1.0
        return ((126 + n * 42) * seam, (118 + n * 38) * seam, (104 + n * 34) * seam)
    grain = 0.5 + 0.5 * math.sin(lu * 38.0 + n * 4.5)
    return (88 + grain * 36, 58 + grain * 24, 34 + grain * 14)


def generate_rubble_pile(out_path: Path):
    """Natural asymmetric dungeon rockfall: clustered jagged faceted granite boulders,
    broken ashlar masonry slabs, and a splintered timber mine-prop beam."""
    mb = ArchMeshBuilder()
    q_granite = (0.04, 0.04, 0.46, 0.46)
    q_slate = (0.54, 0.04, 0.96, 0.46)
    q_ashlar = (0.04, 0.54, 0.46, 0.96)
    q_wood = (0.54, 0.54, 0.96, 0.96)

    def _add_faceted_rock(cx, cy, cz, rx, ry, rz, seed, uv_rect):
        u0, v0, u1, v1 = uv_rect
        rings = 5
        segs = 8
        verts = []
        for ir in range(rings + 1):
            phi = (ir / float(rings)) * math.pi
            sp, cp = math.sin(phi), math.cos(phi)
            row = []
            for iseg in range(segs):
                th = (iseg / float(segs)) * 2.0 * math.pi
                j = 0.76 + 0.42 * _hash2(seed * 7.3 + iseg * 3.1, ir * 5.7 + seed)
                px = sp * math.cos(th) * rx * j
                py = cp * ry * (0.45 if cp < 0.0 else 1.0) * j
                pz = sp * math.sin(th) * rz * j
                row.append((cx + px, max(0.0, cy + py), cz + pz))
            verts.append(row)
        for ir in range(rings):
            for iseg in range(segs):
                ns = (iseg + 1) % segs
                p00 = verts[ir][iseg]
                p01 = verts[ir][ns]
                p10 = verts[ir + 1][iseg]
                p11 = verts[ir + 1][ns]
                if ir > 0:
                    mb.add_tri(p00, p10, p01, (u0, v0), (u0, v1), (u1, v0))
                if ir < rings - 1:
                    mb.add_tri(p01, p10, p11, (u1, v0), (u0, v1), (u1, v1))

    # Central heavy mound + surrounding jagged boulders filling a 3.4m tile footprint
    boulders = [
        ( 0.00, 0.72,  0.00, 0.98, 0.95, 0.92, 1.1, q_granite),
        (-0.78, 0.46,  0.48, 0.68, 0.62, 0.64, 2.3, q_slate),
        ( 0.76, 0.50, -0.34, 0.72, 0.68, 0.66, 3.7, q_granite),
        (-0.52, 0.42, -0.74, 0.62, 0.56, 0.58, 4.9, q_slate),
        ( 0.58, 0.36,  0.76, 0.58, 0.48, 0.56, 5.4, q_granite),
        ( 0.16, 1.18, -0.14, 0.54, 0.52, 0.50, 6.2, q_slate),
        (-0.98, 0.24, -0.18, 0.46, 0.36, 0.44, 7.8, q_granite),
        ( 1.02, 0.22,  0.28, 0.44, 0.32, 0.42, 8.5, q_slate),
        ( 0.08, 0.24,  1.06, 0.48, 0.34, 0.42, 9.1, q_granite),
        (-0.14, 0.22, -1.04, 0.46, 0.32, 0.44, 10.3, q_slate),
    ]
    for cx, cy, cz, rx, ry, rz, seed, q in boulders:
        _add_faceted_rock(cx, cy, cz, rx, ry, rz, seed, q)

    # Two cracked dressed masonry slabs jutting out of the collapse
    mb.add_box(-0.95, 0.02, 0.52, -0.22, 0.34, 0.98, q_ashlar)
    mb.add_box(0.28, 0.30, -0.92, 0.98, 0.66, -0.34, q_ashlar)

    # Splintered mine-timber beam jutting diagonally out of the rockfall
    wt = _LeafTransform(mb, -0.18, 0.0, False, math.radians(28.0))
    wt.add_box(-0.10, 0.48, -0.78, 0.12, 0.72, 1.18, vertical_grain=False, uv_scale=0.45)
    # Remap the beam's UVs into the bottom-right timber quadrant
    beam_start = len(mb.uv) - 24
    for idx in range(max(0, beam_start), len(mb.uv)):
        eu, ev = mb.uv[idx]
        mb.uv[idx] = (0.54 + (eu % 1.0) * 0.42, 0.54 + (ev % 1.0) * 0.42)

    png_bytes = make_png(256, 256, _rubble_atlas_rgb)
    mb.write_glb(out_path, png_bytes, roughness=0.88, metallic=0.04)


def generate_all(raw_root: Path) -> int:
    terrain_dir = raw_root / "terrain"
    terrain_dir.mkdir(parents=True, exist_ok=True)
    atlas_png = make_png(256, 256, _stair_atlas_rgb)
    generate_stairs_down(terrain_dir / "abfp_stairs_down.glb", atlas_png)
    generate_stairs_up(terrain_dir / "abfp_stairs_up.glb", atlas_png)
    generate_shop_facade(terrain_dir / "abfp_shop_facade.glb")
    generate_door_closed(terrain_dir / "abfp_door_closed.glb")
    generate_door_open(terrain_dir / "abfp_door_open.glb")
    generate_door_broken(terrain_dir / "abfp_door_broken.glb")
    generate_torch_flame(terrain_dir / "abfp_torch_flame.glb")
    generate_wall_sconce(terrain_dir / "abfp_wall_sconce.glb")
    generate_trap_floor(terrain_dir / "abfp_trap_floor.glb")
    generate_rubble_pile(terrain_dir / "abfp_rubble_pile.glb")

    items_dir = raw_root / "items"
    items_dir.mkdir(parents=True, exist_ok=True)
    generate_scroll_item(items_dir / "abfp_scroll.glb")
    return 11


if __name__ == "__main__":
    repo = Path(__file__).resolve().parent.parent
    n = generate_all(repo / "assets" / "raw")
    print(f"Generated {n} bespoke dungeon architecture GLBs.")

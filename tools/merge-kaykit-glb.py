#!/usr/bin/env python3
"""Merge multi-part KayKit character GLBs (ArmLeft, ArmRight, Body, Head, LegLeft, LegRight,
Cape/Cloak/Helmet + signature combat gear) into a single unified posed static GLB with
world transforms baked and embedded texture preserved.

Prevents UE 5.8 Interchange from splitting KayKit characters into separate detached limb
assets, and lowers T-pose arms into combat-ready stances holding class-appropriate gear.
Uses Python 3 standard library only (no external dependencies).
"""

import base64
import copy
import json
import math
import struct
import sys
from pathlib import Path

SKIP_NODE_KEYWORDS = (
    "crossbow",
    "shield",
    "sword",
    "dagger",
    "knife",
    "axe",
    "staff",
    "wand",
    "spellbook",
    "throwable",
    "quiver",
    "arrow",
    "bow",
    "mug",
    "blade",
)

KAYKIT_SHOULDER_L = (0.24, 1.11, 0.0)
KAYKIT_SHOULDER_R = (-0.24, 1.11, 0.0)
KAYKIT_HAND_L = (0.883, 1.049, 0.0)
KAYKIT_HAND_R = (-0.883, 1.049, 0.0)

# Per-character signature combat pose + equipped submesh preset (all nodes native to the GLB
# or borrowed from a companion KayKit GLB sharing the exact same 41-bone skeleton).
# Format: stem_lower -> dict(
#   r_pose=(drop_deg, fwd_deg), l_pose=(drop_deg, fwd_deg),
#   r_gear=(companion_glb_or_None, node_name, grip_rot_xyz, offset_xyz),
#   l_gear=(companion_glb_or_None, node_name, grip_rot_xyz, offset_xyz),
#   skip_body_extra=(...)
# )
KAYKIT_PRESETS = {
    "mage": dict(
        r_pose=(38.0, 24.0), l_pose=(36.0, 32.0),
        r_gear=(None, "2H_Staff", (-82.0, 0.0, -34.0), (0.0, 0.08, 0.16)),
        l_gear=(None, "Spellbook_open", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        skip_body_extra=("mage_cape",),
    ),
    "knight": dict(
        r_pose=(38.0, 26.0), l_pose=(38.0, 34.0),
        r_gear=(None, "2H_Sword", (-58.0, 0.0, -32.0), (0.0, 0.02, 0.08)),
        l_gear=(None, "Spike_Shield", (74.0, 0.0, 0.0), (0.0, -0.04, 0.08)),
        skip_body_extra=(),
    ),
    "rogue": dict(
        r_pose=(40.0, 28.0), l_pose=(40.0, 28.0),
        r_gear=(None, "Knife", (-46.0, 0.0, -28.0), (0.0, 0.0, 0.04)),
        l_gear=(None, "Knife_Offhand", (-46.0, 0.0, 28.0), (0.0, 0.0, 0.04)),
        skip_body_extra=(),
    ),
    "rogue_hooded": dict(
        r_pose=(40.0, 30.0), l_pose=(40.0, 28.0),
        r_gear=(None, "Knife", (-48.0, 0.0, -28.0), (0.0, 0.0, 0.04)),
        l_gear=(None, "Knife_Offhand", (-48.0, 0.0, 28.0), (0.0, 0.0, 0.04)),
        skip_body_extra=(),
    ),
    "barbarian": dict(
        r_pose=(38.0, 26.0), l_pose=(40.0, 32.0),
        r_gear=(None, "2H_Axe", (-56.0, 0.0, -32.0), (0.0, 0.02, 0.08)),
        l_gear=(None, "Barbarian_Round_Shield", (74.0, 0.0, 0.0), (0.0, -0.04, 0.08)),
        skip_body_extra=(),
    ),
    "skeleton_mage": dict(
        r_pose=(38.0, 24.0), l_pose=(42.0, 24.0),
        r_gear=("Mage.glb", "2H_Staff", (-82.0, 0.0, -34.0), (0.0, 0.08, 0.16)),
        l_gear=None,
        skip_body_extra=(),
    ),
    "skeleton_warrior": dict(
        r_pose=(38.0, 26.0), l_pose=(38.0, 34.0),
        r_gear=("Knight.glb", "1H_Sword", (-56.0, 0.0, -32.0), (0.0, 0.02, 0.06)),
        l_gear=("Knight.glb", "Round_Shield", (74.0, 0.0, 0.0), (0.0, -0.04, 0.08)),
        skip_body_extra=(),
    ),
    "skeleton_rogue": dict(
        r_pose=(40.0, 28.0), l_pose=(40.0, 28.0),
        r_gear=("Rogue.glb", "Knife", (-48.0, 0.0, -28.0), (0.0, 0.0, 0.04)),
        l_gear=("Rogue.glb", "Knife_Offhand", (-48.0, 0.0, 28.0), (0.0, 0.0, 0.04)),
        skip_body_extra=(),
    ),
    "skeleton_minion": dict(
        r_pose=(40.0, 28.0), l_pose=(46.0, 18.0),
        r_gear=("Barbarian.glb", "1H_Axe", (-54.0, 0.0, -32.0), (0.0, 0.02, 0.06)),
        l_gear=None,
        skip_body_extra=(),
    ),
}


def mat4_identity():
    return [
        1.0, 0.0, 0.0, 0.0,
        0.0, 1.0, 0.0, 0.0,
        0.0, 0.0, 1.0, 0.0,
        0.0, 0.0, 0.0, 1.0,
    ]


def mat4_mul(a, b):
    out = [0.0] * 16
    for col in range(4):
        for row in range(4):
            out[col * 4 + row] = (
                a[0 * 4 + row] * b[col * 4 + 0]
                + a[1 * 4 + row] * b[col * 4 + 1]
                + a[2 * 4 + row] * b[col * 4 + 2]
                + a[3 * 4 + row] * b[col * 4 + 3]
            )
    return out


def mat4_translate(tx, ty, tz):
    m = mat4_identity()
    m[12], m[13], m[14] = float(tx), float(ty), float(tz)
    return m


def mat4_rot_x(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return [1.0, 0.0, 0.0, 0.0, 0.0, c, s, 0.0, 0.0, -s, c, 0.0, 0.0, 0.0, 0.0, 1.0]


def mat4_rot_y(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return [c, 0.0, -s, 0.0, 0.0, 1.0, 0.0, 0.0, s, 0.0, c, 0.0, 0.0, 0.0, 0.0, 1.0]


def mat4_rot_z(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return [c, s, 0.0, 0.0, -s, c, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]


def mat4_pivot(pivot, rot_m):
    px, py, pz = pivot
    return mat4_mul(mat4_translate(px, py, pz), mat4_mul(rot_m, mat4_translate(-px, -py, -pz)))


def mat4_from_trs(t, r, s):
    tx, ty, tz = t
    qx, qy, qz, qw = r
    sx, sy, sz = s
    xx, yy, zz = qx * qx, qy * qy, qz * qz
    xy, xz, yz = qx * qy, qx * qz, qy * qz
    wx, wy, wz = qw * qx, qw * qy, qw * qz
    return [
        (1.0 - 2.0 * (yy + zz)) * sx, (2.0 * (xy + wz)) * sx, (2.0 * (xz - wy)) * sx, 0.0,
        (2.0 * (xy - wz)) * sy, (1.0 - 2.0 * (xx + zz)) * sy, (2.0 * (yz + wx)) * sy, 0.0,
        (2.0 * (xz + wy)) * sz, (2.0 * (yz - wx)) * sz, (1.0 - 2.0 * (xx + yy)) * sz, 0.0,
        tx, ty, tz, 1.0,
    ]


def node_local_mat(node):
    if "matrix" in node:
        return list(node["matrix"])
    t = node.get("translation", [0.0, 0.0, 0.0])
    r = node.get("rotation", [0.0, 0.0, 0.0, 1.0])
    s = node.get("scale", [1.0, 1.0, 1.0])
    return mat4_from_trs(t, r, s)


def transform_point(m, x, y, z):
    return (
        m[0] * x + m[4] * y + m[8] * z + m[12],
        m[1] * x + m[5] * y + m[9] * z + m[13],
        m[2] * x + m[6] * y + m[10] * z + m[14],
    )


def transform_normal(m, nx, ny, nz):
    x = m[0] * nx + m[4] * ny + m[8] * nz
    y = m[1] * nx + m[5] * ny + m[9] * nz
    z = m[2] * nx + m[6] * ny + m[10] * nz
    length = math.sqrt(x * x + y * y + z * z)
    if length > 1e-8:
        return (x / length, y / length, z / length)
    return (0.0, 1.0, 0.0)


def read_accessor(gltf, bin_data, acc_idx):
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    count = acc["count"]
    comp_type = acc["componentType"]
    acc_type = acc["type"]
    fmt_map = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
    size_map = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
    num_map = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    n_comp = num_map[acc_type]
    c_fmt = fmt_map[comp_type]
    elem_size = size_map[comp_type] * n_comp
    stride = bv.get("byteStride", elem_size)
    offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    s_obj = struct.Struct("<" + c_fmt * n_comp)
    out = []
    for i in range(count):
        vals = s_obj.unpack_from(bin_data, offset + i * stride)
        out.append(vals[0] if n_comp == 1 else vals)
    return out


def _load_glb(path: Path):
    data = path.read_bytes()
    if len(data) < 28 or data[:4] != b"glTF":
        return None, None, None
    json_len = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20 : 20 + json_len].decode("utf-8"))
    bin_off = 20 + json_len + 8
    bin_len = struct.unpack_from("<I", data, 20 + json_len)[0]
    bin_data = data[bin_off : bin_off + bin_len]

    nodes = gltf.get("nodes", [])
    scenes = gltf.get("scenes", [])
    root_nodes = scenes[gltf.get("scene", 0)].get("nodes", []) if scenes else list(range(len(nodes)))
    world_mats = {}

    def walk(idx, parent_m):
        m = mat4_mul(parent_m, node_local_mat(nodes[idx]))
        world_mats[idx] = m
        for ch in nodes[idx].get("children", []):
            walk(ch, m)

    for r in root_nodes:
        walk(r, mat4_identity())
    return gltf, bin_data, world_mats


def _extract_img(gltf, bin_data):
    if gltf.get("images"):
        im0 = gltf["images"][0]
        if "bufferView" in im0:
            ibv = gltf["bufferViews"][im0["bufferView"]]
            ioff = ibv.get("byteOffset", 0)
            return bin_data[ioff : ioff + ibv["byteLength"]], im0.get("mimeType", "image/png")
    return None, "image/png"


def _append_node_mesh(gltf, bin_data, node, world_m, extra_m, bucket):
    m = mat4_mul(extra_m, world_m) if extra_m is not None else world_m
    mesh = gltf["meshes"][node["mesh"]]
    for prim in mesh.get("primitives", []):
        attrs = prim.get("attributes", {})
        if "POSITION" not in attrs:
            continue
        pos = read_accessor(gltf, bin_data, attrs["POSITION"])
        nor = read_accessor(gltf, bin_data, attrs["NORMAL"]) if "NORMAL" in attrs else [(0.0, 1.0, 0.0)] * len(pos)
        uv = read_accessor(gltf, bin_data, attrs["TEXCOORD_0"]) if "TEXCOORD_0" in attrs else [(0.0, 0.0)] * len(pos)
        indices = read_accessor(gltf, bin_data, prim["indices"]) if "indices" in prim else list(range(len(pos)))

        base_v = len(bucket["pos"])
        for p, n, t in zip(pos, nor, uv):
            bucket["pos"].append(transform_point(m, p[0], p[1], p[2]))
            bucket["nor"].append(transform_normal(m, n[0], n[1], n[2]))
            bucket["uv"].append((float(t[0]), float(t[1])))
        for k in indices:
            bucket["idx"].append(base_v + int(k))


def merge_kaykit_glb(src_path: Path, dst_path: Path) -> bool:
    gltf, bin_data, world_mats = _load_glb(src_path)
    if gltf is None:
        return False

    stem_l = src_path.stem.lower()
    preset = KAYKIT_PRESETS.get(stem_l)
    r_pose = preset["r_pose"] if preset else (42.0, 22.0)
    l_pose = preset["l_pose"] if preset else (42.0, 22.0)
    skip_extra = preset["skip_body_extra"] if preset else ()

    m_arm_l = mat4_pivot(KAYKIT_SHOULDER_L, mat4_mul(mat4_rot_y(l_pose[1]), mat4_rot_z(-l_pose[0])))
    m_arm_r = mat4_pivot(KAYKIT_SHOULDER_R, mat4_mul(mat4_rot_y(-r_pose[1]), mat4_rot_z(r_pose[0])))

    img_bytes, img_mime = _extract_img(gltf, bin_data)
    primary = {"pos": [], "nor": [], "uv": [], "idx": [], "img_bytes": img_bytes, "img_mime": img_mime, "name": f"{dst_path.stem}_Mat"}
    buckets = [primary]

    core_body_pts = []
    nodes = gltf.get("nodes", [])
    for idx, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        name_l = (node.get("name") or "").lower()
        if any(bad in name_l for bad in SKIP_NODE_KEYWORDS):
            continue
        if any(ex == name_l for ex in skip_extra):
            continue
        extra_m = None
        is_arm = ("armleft" in name_l or "armright" in name_l)
        if "armleft" in name_l:
            extra_m = m_arm_l
        elif "armright" in name_l:
            extra_m = m_arm_r
        before_n = len(primary["pos"])
        _append_node_mesh(gltf, bin_data, node, world_mats.get(idx, mat4_identity()), extra_m, primary)
        if not is_arm:
            core_body_pts.extend(primary["pos"][before_n:])

    # Attach posed signature gear (either from this GLB or companion KayKit GLB)
    if preset:
        for side, gear_spec, arm_m, hand_pt in (
            ("r", preset.get("r_gear"), m_arm_r, KAYKIT_HAND_R),
            ("l", preset.get("l_gear"), m_arm_l, KAYKIT_HAND_L),
        ):
            if not gear_spec:
                continue
            comp_name, target_node, grip_xyz, off_xyz = gear_spec
            gx, gy, gz = grip_xyz
            grip_rot = mat4_mul(mat4_rot_z(gz), mat4_mul(mat4_rot_y(gy), mat4_rot_x(gx)))
            extra_m = mat4_mul(arm_m, mat4_mul(mat4_translate(*off_xyz), mat4_pivot(hand_pt, grip_rot)))

            if comp_name is None:
                g_gltf, g_bin, g_world, dst_bucket = gltf, bin_data, world_mats, primary
            else:
                comp_path = src_path.parent / comp_name
                if not comp_path.is_file():
                    continue
                g_gltf, g_bin, g_world = _load_glb(comp_path)
                if g_gltf is None:
                    continue
                g_img, g_mime = _extract_img(g_gltf, g_bin)
                dst_bucket = {"pos": [], "nor": [], "uv": [], "idx": [], "img_bytes": g_img, "img_mime": g_mime, "name": f"{dst_path.stem}_Gear_{side}_Mat"}
                buckets.append(dst_bucket)

            tn_l = target_node.lower()
            for gidx, gnode in enumerate(g_gltf.get("nodes", [])):
                if "mesh" in gnode and (gnode.get("name") or "").lower() == tn_l:
                    _append_node_mesh(g_gltf, g_bin, gnode, g_world.get(gidx, mat4_identity()), extra_m, dst_bucket)
                    break

    buckets = [b for b in buckets if b["pos"] and b["idx"]]
    if not buckets:
        return False

    # Re-ground bottom of merged mesh cleanly to Y = 0 and center X/Z on the core body
    # (never letting asymmetric outstretched weapons/mugs/shields pull the character off-center)
    ref_pts = core_body_pts if core_body_pts else [p for b in buckets for p in b["pos"]]
    xs = [p[0] for p in ref_pts]
    ys = [p[1] for p in ref_pts]
    zs = [p[2] for p in ref_pts]
    cx = 0.5 * (min(xs) + max(xs))
    cz = 0.5 * (min(zs) + max(zs))
    min_y = min(ys)
    for b in buckets:
        b["pos"] = [(p[0] - cx, p[1] - min_y, p[2] - cz) for p in b["pos"]]

    buf = bytearray()

    def add_chunk(raw_bytes):
        while len(buf) % 4 != 0:
            buf.append(0)
        off = len(buf)
        buf.extend(raw_bytes)
        return off, len(raw_bytes)

    buffer_views, accessors, primitives, materials, images, textures = [], [], [], [], [], []
    for mi, b in enumerate(buckets):
        pos, nor, uv, idx_arr = b["pos"], b["nor"], b["uv"], b["idx"]
        pmin = [min(p[k] for p in pos) for k in range(3)]
        pmax = [max(p[k] for p in pos) for k in range(3)]
        pos_off, pos_len = add_chunk(struct.pack(f"<{len(pos) * 3}f", *[v for p in pos for v in p]))
        nor_off, nor_len = add_chunk(struct.pack(f"<{len(nor) * 3}f", *[v for n in nor for v in n]))
        uv_off, uv_len = add_chunk(struct.pack(f"<{len(uv) * 2}f", *[v for t in uv for v in t]))
        use_u16 = len(pos) < 65535
        idx_ct = 5123 if use_u16 else 5125
        idx_off, idx_len = add_chunk(struct.pack(f"<{len(idx_arr)}{'H' if use_u16 else 'I'}", *idx_arr))

        bv0 = len(buffer_views)
        buffer_views.extend([
            {"buffer": 0, "byteOffset": pos_off, "byteLength": pos_len, "target": 34962},
            {"buffer": 0, "byteOffset": nor_off, "byteLength": nor_len, "target": 34962},
            {"buffer": 0, "byteOffset": uv_off, "byteLength": uv_len, "target": 34962},
            {"buffer": 0, "byteOffset": idx_off, "byteLength": idx_len, "target": 34963},
        ])
        acc0 = len(accessors)
        accessors.extend([
            {"bufferView": bv0 + 0, "componentType": 5126, "count": len(pos), "type": "VEC3", "min": pmin, "max": pmax},
            {"bufferView": bv0 + 1, "componentType": 5126, "count": len(nor), "type": "VEC3"},
            {"bufferView": bv0 + 2, "componentType": 5126, "count": len(uv), "type": "VEC2"},
            {"bufferView": bv0 + 3, "componentType": idx_ct, "count": len(idx_arr), "type": "SCALAR", "min": [0], "max": [max(idx_arr)]},
        ])
        pbr = {"baseColorFactor": [1.0, 1.0, 1.0, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.80}
        if b.get("img_bytes"):
            ioff, ilen = add_chunk(b["img_bytes"])
            ibv = len(buffer_views)
            buffer_views.append({"buffer": 0, "byteOffset": ioff, "byteLength": ilen})
            ii = len(images)
            images.append({"bufferView": ibv, "mimeType": b["img_mime"], "name": f"{dst_path.stem}_Tex{mi}"})
            ti = len(textures)
            textures.append({"source": ii})
            pbr["baseColorTexture"] = {"index": ti, "texCoord": 0}
        materials.append({"name": b["name"], "pbrMetallicRoughness": pbr})
        primitives.append({
            "attributes": {"POSITION": acc0 + 0, "NORMAL": acc0 + 1, "TEXCOORD_0": acc0 + 2},
            "indices": acc0 + 3,
            "material": mi,
        })

    while len(buf) % 4 != 0:
        buf.append(0)

    out_gltf = {
        "asset": {"version": "2.0", "generator": "ABFP KayKit Unified Merger"},
        "scene": 0,
        "scenes": [{"name": "Scene", "nodes": [0]}],
        "nodes": [{"name": dst_path.stem, "mesh": 0}],
        "meshes": [{"name": dst_path.stem, "primitives": primitives}],
        "materials": materials,
        "bufferViews": buffer_views,
        "accessors": accessors,
        "buffers": [{"byteLength": len(buf)}],
    }
    if images:
        out_gltf["images"] = images
    if textures:
        out_gltf["textures"] = textures

    jbytes = json.dumps(out_gltf, separators=(",", ":")).encode("utf-8")
    while len(jbytes) % 4 != 0:
        jbytes += b" "

    total_len = 12 + 8 + len(jbytes) + 8 + len(buf)
    header = struct.pack("<III", 0x46546C67, 2, total_len)
    jchunk = struct.pack("<II", len(jbytes), 0x4E4F534A) + jbytes
    bchunk = struct.pack("<II", len(buf), 0x004E4942) + bytes(buf)

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    dst_path.write_bytes(header + jchunk + bchunk)
    return True


def _load_gltf_or_glb(path: Path):
    """Load either a binary .glb or JSON .gltf (resolving .bin / base64 buffers) and compute world transforms."""
    ext = path.suffix.lower()
    if ext == ".glb":
        data = path.read_bytes()
        if len(data) < 28 or data[:4] != b"glTF":
            return None, None, None
        json_len = struct.unpack_from("<I", data, 12)[0]
        gltf = json.loads(data[20 : 20 + json_len].decode("utf-8"))
        bin_off = 20 + json_len + 8
        bin_len = struct.unpack_from("<I", data, 20 + json_len)[0]
        buffers = [data[bin_off : bin_off + bin_len]]
    elif ext == ".gltf":
        gltf = json.loads(path.read_text(encoding="utf-8"))
        buffers = []
        for b in gltf.get("buffers", []):
            uri = b.get("uri", "")
            if uri.startswith("data:"):
                b64 = uri.split(",", 1)[1]
                buffers.append(base64.b64decode(b64))
            elif uri:
                buffers.append((path.parent / uri).read_bytes())
            else:
                buffers.append(b"")
    else:
        return None, None, None

    nodes = gltf.get("nodes", [])
    scenes = gltf.get("scenes", [])
    root_nodes = scenes[gltf.get("scene", 0)].get("nodes", []) if scenes else list(range(len(nodes)))
    world_mats = {}

    def walk(idx, parent_m):
        m = mat4_mul(parent_m, node_local_mat(nodes[idx]))
        world_mats[idx] = m
        for ch in nodes[idx].get("children", []):
            walk(ch, m)

    for r in root_nodes:
        walk(r, mat4_identity())
    return gltf, buffers, world_mats


def _read_accessor_bufs(gltf, buffers, acc_idx):
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    bin_data = buffers[bv.get("buffer", 0)]
    count = acc["count"]
    comp_type = acc["componentType"]
    acc_type = acc["type"]
    fmt_map = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
    size_map = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
    num_map = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    n_comp = num_map[acc_type]
    c_fmt = fmt_map[comp_type]
    elem_size = size_map[comp_type] * n_comp
    stride = bv.get("byteStride", elem_size)
    offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    s_obj = struct.Struct("<" + c_fmt * n_comp)
    out = []
    for i in range(count):
        vals = s_obj.unpack_from(bin_data, offset + i * stride)
        out.append(vals[0] if n_comp == 1 else vals)
    return out


def needs_static_multimesh_merge(src_path: Path) -> bool:
    """Return True if a static glTF/GLB has multiple mesh nodes or multiple meshes
    (which UE 5.8 Interchange would otherwise split into separate StaticMesh assets)."""
    try:
        ext = src_path.suffix.lower()
        if ext == ".glb":
            data = src_path.read_bytes()
            if len(data) < 28 or data[:4] != b"glTF":
                return False
            json_len = struct.unpack_from("<I", data, 12)[0]
            gltf = json.loads(data[20 : 20 + json_len].decode("utf-8"))
        elif ext == ".gltf":
            gltf = json.loads(src_path.read_text(encoding="utf-8"))
        else:
            return False
        if gltf.get("skins"):
            return False
        if "KHR_draco_mesh_compression" in gltf.get("extensionsRequired", []):
            return False
        mesh_nodes = [n for n in gltf.get("nodes", []) if "mesh" in n]
        return len(gltf.get("meshes", [])) > 1 or len(mesh_nodes) > 1
    except Exception:
        return False


def merge_static_multimesh_gltf(src_path: Path, dst_path: Path) -> bool:
    """Merge a multi-mesh static .glb or .gltf into ONE single-mesh, multi-primitive GLB
    preserving all original materials, PBR textures (albedo/normal/ORM/emissive), and
    node hierarchy transforms so UE 5.8 Interchange imports one complete StaticMesh."""
    gltf, buffers, world_mats = _load_gltf_or_glb(src_path)
    if gltf is None:
        return False
    if gltf.get("skins") or "KHR_draco_mesh_compression" in gltf.get("extensionsRequired", []):
        return False

    nodes = gltf.get("nodes", [])
    meshes = gltf.get("meshes", [])
    mesh_nodes = [(idx, n) for idx, n in enumerate(nodes) if "mesh" in n]
    if not mesh_nodes:
        return False

    out_buf = bytearray()

    def add_chunk(raw_bytes):
        while len(out_buf) % 4 != 0:
            out_buf.append(0)
        off = len(out_buf)
        out_buf.extend(raw_bytes)
        return off, len(raw_bytes)

    buffer_views = []
    accessors = []
    out_images = []
    out_textures = copy.deepcopy(gltf.get("textures", []))
    out_materials = copy.deepcopy(gltf.get("materials", []))
    out_samplers = copy.deepcopy(gltf.get("samplers", []))

    # Copy/embed all images (from bufferView, data URI, or external relative file)
    for ii, img in enumerate(gltf.get("images", [])):
        img_bytes = None
        mime = img.get("mimeType", "")
        if "bufferView" in img:
            ibv = gltf["bufferViews"][img["bufferView"]]
            ibuf = buffers[ibv.get("buffer", 0)]
            ioff = ibv.get("byteOffset", 0)
            img_bytes = ibuf[ioff : ioff + ibv["byteLength"]]
        elif img.get("uri", "").startswith("data:"):
            hdr, b64 = img["uri"].split(",", 1)
            img_bytes = base64.b64decode(b64)
            if not mime and ";" in hdr:
                mime = hdr.split(":", 1)[1].split(";", 1)[0]
        elif img.get("uri"):
            ip = src_path.parent / img["uri"]
            if ip.is_file():
                img_bytes = ip.read_bytes()
                if not mime:
                    mime = "image/jpeg" if ip.suffix.lower() in (".jpg", ".jpeg") else "image/png"
        if not img_bytes:
            return False
        if not mime:
            mime = "image/jpeg" if img_bytes[:2] == b"\xff\xd8" else "image/png"
        ioff, ilen = add_chunk(img_bytes)
        ibv_idx = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": ioff, "byteLength": ilen})
        entry = {"bufferView": ibv_idx, "mimeType": mime}
        if img.get("name"):
            entry["name"] = img["name"]
        else:
            entry["name"] = f"{dst_path.stem}_Img{ii}"
        out_images.append(entry)

    # Group transformed geometry by material index so each material slot becomes 1 clean primitive
    buckets_by_mat = {}
    mat_order = []
    for node_idx, node in mesh_nodes:
        wm = world_mats.get(node_idx, mat4_identity())
        # Check determinant sign in case of negative mirror scale (flip winding if det < 0)
        det3 = (
            wm[0] * (wm[5] * wm[10] - wm[6] * wm[9])
            - wm[4] * (wm[1] * wm[10] - wm[2] * wm[9])
            + wm[8] * (wm[1] * wm[6] - wm[2] * wm[5])
        )
        flip_wind = det3 < 0.0
        mesh = meshes[node["mesh"]]
        for prim in mesh.get("primitives", []):
            attrs = prim.get("attributes", {})
            if "POSITION" not in attrs:
                continue
            mat_idx = prim.get("material", 0)
            if mat_idx not in buckets_by_mat:
                buckets_by_mat[mat_idx] = {"pos": [], "nor": [], "uv": [], "idx": []}
                mat_order.append(mat_idx)
            bkt = buckets_by_mat[mat_idx]
            pos = _read_accessor_bufs(gltf, buffers, attrs["POSITION"])
            nor = _read_accessor_bufs(gltf, buffers, attrs["NORMAL"]) if "NORMAL" in attrs else [(0.0, 1.0, 0.0)] * len(pos)
            uv = _read_accessor_bufs(gltf, buffers, attrs["TEXCOORD_0"]) if "TEXCOORD_0" in attrs else [(0.0, 0.0)] * len(pos)
            indices = _read_accessor_bufs(gltf, buffers, prim["indices"]) if "indices" in prim else list(range(len(pos)))

            base_v = len(bkt["pos"])
            for p, n, t in zip(pos, nor, uv):
                bkt["pos"].append(transform_point(wm, p[0], p[1], p[2]))
                bkt["nor"].append(transform_normal(wm, n[0], n[1], n[2]))
                bkt["uv"].append((float(t[0]), float(t[1])))
            if flip_wind:
                for ti in range(0, len(indices) - 2, 3):
                    bkt["idx"].extend((base_v + int(indices[ti]), base_v + int(indices[ti + 2]), base_v + int(indices[ti + 1])))
            else:
                for k in indices:
                    bkt["idx"].append(base_v + int(k))

    primitives = []
    for mat_idx in mat_order:
        bkt = buckets_by_mat[mat_idx]
        pos, nor, uv, idx_arr = bkt["pos"], bkt["nor"], bkt["uv"], bkt["idx"]
        if not pos or not idx_arr:
            continue
        pmin = [min(p[k] for p in pos) for k in range(3)]
        pmax = [max(p[k] for p in pos) for k in range(3)]
        pos_off, pos_len = add_chunk(struct.pack(f"<{len(pos) * 3}f", *[v for p in pos for v in p]))
        nor_off, nor_len = add_chunk(struct.pack(f"<{len(nor) * 3}f", *[v for n in nor for v in n]))
        uv_off, uv_len = add_chunk(struct.pack(f"<{len(uv) * 2}f", *[v for t in uv for v in t]))
        use_u16 = len(pos) < 65535
        idx_ct = 5123 if use_u16 else 5125
        idx_off, idx_len = add_chunk(struct.pack(f"<{len(idx_arr)}{'H' if use_u16 else 'I'}", *idx_arr))

        bv0 = len(buffer_views)
        buffer_views.extend([
            {"buffer": 0, "byteOffset": pos_off, "byteLength": pos_len, "target": 34962},
            {"buffer": 0, "byteOffset": nor_off, "byteLength": nor_len, "target": 34962},
            {"buffer": 0, "byteOffset": uv_off, "byteLength": uv_len, "target": 34962},
            {"buffer": 0, "byteOffset": idx_off, "byteLength": idx_len, "target": 34963},
        ])
        acc0 = len(accessors)
        accessors.extend([
            {"bufferView": bv0 + 0, "componentType": 5126, "count": len(pos), "type": "VEC3", "min": pmin, "max": pmax},
            {"bufferView": bv0 + 1, "componentType": 5126, "count": len(nor), "type": "VEC3"},
            {"bufferView": bv0 + 2, "componentType": 5126, "count": len(uv), "type": "VEC2"},
            {"bufferView": bv0 + 3, "componentType": idx_ct, "count": len(idx_arr), "type": "SCALAR", "min": [0], "max": [max(idx_arr)]},
        ])
        prim_def = {
            "attributes": {"POSITION": acc0 + 0, "NORMAL": acc0 + 1, "TEXCOORD_0": acc0 + 2},
            "indices": acc0 + 3,
        }
        if out_materials and 0 <= mat_idx < len(out_materials):
            prim_def["material"] = mat_idx
        primitives.append(prim_def)

    if not primitives:
        return False

    while len(out_buf) % 4 != 0:
        out_buf.append(0)

    out_gltf = {
        "asset": {"version": "2.0", "generator": "ABFP Static Multi-Mesh Unified Merger"},
        "scene": 0,
        "scenes": [{"name": "Scene", "nodes": [0]}],
        "nodes": [{"name": dst_path.stem, "mesh": 0}],
        "meshes": [{"name": dst_path.stem, "primitives": primitives}],
        "bufferViews": buffer_views,
        "accessors": accessors,
        "buffers": [{"byteLength": len(out_buf)}],
    }
    if out_materials:
        out_gltf["materials"] = out_materials
    if out_images:
        out_gltf["images"] = out_images
    if out_textures:
        out_gltf["textures"] = out_textures
    if out_samplers:
        out_gltf["samplers"] = out_samplers
    if gltf.get("extensionsUsed"):
        keep_ext = [e for e in gltf["extensionsUsed"] if e != "KHR_draco_mesh_compression"]
        if keep_ext:
            out_gltf["extensionsUsed"] = keep_ext

    jbytes = json.dumps(out_gltf, separators=(",", ":")).encode("utf-8")
    while len(jbytes) % 4 != 0:
        jbytes += b" "

    total_len = 12 + 8 + len(jbytes) + 8 + len(out_buf)
    header = struct.pack("<III", 0x46546C67, 2, total_len)
    jchunk = struct.pack("<II", len(jbytes), 0x4E4F534A) + jbytes
    bchunk = struct.pack("<II", len(out_buf), 0x004E4942) + bytes(out_buf)

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    dst_path.write_bytes(header + jchunk + bchunk)
    return True


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: merge-kaykit-glb.py <src.glb> <dst.glb>")
    ok = merge_kaykit_glb(Path(sys.argv[1]), Path(sys.argv[2]))
    raise SystemExit(0 if ok else 1)

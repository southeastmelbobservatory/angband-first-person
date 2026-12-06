#!/usr/bin/env python3
"""Generate modular kitbashed & procedurally deformed 3D creature variant GLBs
from our existing CC0 KayKit, Quaternius, and bespoke item GLBs.

Splits the most heavily reused Angband monster archetypes into distinct silhouettes
with combat-ready poses, role-specific weapons/shields/headgear, and anatomical
deformations — using Python 3 standard library ONLY (works on Windows, WSL, and
Unreal's embedded Python).

Generated GLBs (written to assets/raw/creatures/):
  Mages / Casters:
    - abfp_apprentice.glb      (hatless, capeless Mage holding 1H Wand)
    - abfp_priest.glb          (hooded Rogue head + Mage robe + 2H Staff + Spellbook)
    - abfp_sorcerer.glb        (Mage Hat + Cape + 2H Staff + Open Spellbook + Crown)
  Warriors / Townsfolk / Rogues:
    - abfp_soldier.glb         (unhelmeted Knight + 1H Sword + Round Shield)
    - abfp_townsfolk.glb       (capeless unarmed Rogue with tavern Mug)
    - abfp_archer.glb          (Hooded Rogue aiming 2H Crossbow)
  Undead:
    - abfp_lich.glb            (Skeleton Mage + Warrior Cloak + Golden Crown + 2H Staff + Open Spellbook)
    - abfp_skeleton_archer.glb (Skeleton Rogue aiming 2H Crossbow)
  Kobolds / Yeeks / Orcs:
    - abfp_kobold.glb          (snouted, pointy-eared lean Orc-base + Dagger)
    - abfp_kobold_archer.glb   (lean Orc-base aiming 2H Crossbow)
    - abfp_kobold_shaman.glb   (Orc-base + Shaman Hat + 2H Staff)
    - abfp_yeek.glb            (squat big-headed floppy-eared goblinoid + Dagger)
    - abfp_uruk_captain.glb    (broad-shouldered Orc + Knight Helmet + 2H Sword + Spike Shield)
  Trolls / Giants / Greater Demons / Elementals:
    - abfp_troll.glb           (thick hunched BlueDemon-base + 2H Axe)
    - abfp_giant.glb           (towering BlueDemon-base + Barbarian Horned Helm + 2H Sword)
    - abfp_greater_demon.glb   (hulking Demon-base with huge curved horns + 2H Sword + Whip)
    - abfp_vortex.glb          (procedural swirling elemental funnel + orbiting shards)
"""

import base64
import json
import math
import struct
from pathlib import Path


# ---------------------------------------------------------------------------
# Minimal 4x4 column-major linear algebra (stdlib only)
# ---------------------------------------------------------------------------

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


def mat4_scale(sx, sy, sz):
    m = mat4_identity()
    m[0], m[5], m[10] = float(sx), float(sy), float(sz)
    return m


def mat4_rot_x(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return [
        1.0, 0.0, 0.0, 0.0,
        0.0, c,   s,   0.0,
        0.0, -s,  c,   0.0,
        0.0, 0.0, 0.0, 1.0,
    ]


def mat4_rot_y(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return [
        c,   0.0, -s,  0.0,
        0.0, 1.0, 0.0, 0.0,
        s,   0.0, c,   0.0,
        0.0, 0.0, 0.0, 1.0,
    ]


def mat4_rot_z(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return [
        c,   s,   0.0, 0.0,
        -s,  c,   0.0, 0.0,
        0.0, 0.0, 1.0, 0.0,
        0.0, 0.0, 0.0, 1.0,
    ]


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
    return mat4_from_trs(
        node.get("translation", [0.0, 0.0, 0.0]),
        node.get("rotation", [0.0, 0.0, 0.0, 1.0]),
        node.get("scale", [1.0, 1.0, 1.0]),
    )


def xform_pt(m, p):
    x, y, z = p
    return (
        m[0] * x + m[4] * y + m[8] * z + m[12],
        m[1] * x + m[5] * y + m[9] * z + m[13],
        m[2] * x + m[6] * y + m[10] * z + m[14],
    )


def xform_nor(m, n):
    nx, ny, nz = n
    x = m[0] * nx + m[4] * ny + m[8] * nz
    y = m[1] * nx + m[5] * ny + m[9] * nz
    z = m[2] * nx + m[6] * ny + m[10] * nz
    l = math.sqrt(x * x + y * y + z * z)
    return (x / l, y / l, z / l) if l > 1e-8 else (0.0, 1.0, 0.0)


# ---------------------------------------------------------------------------
# glTF / GLB loader (stdlib only, supports both .glb and embedded .gltf)
# ---------------------------------------------------------------------------

def load_gltf_doc(path: Path):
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

    def walk(idx, parent_m):
        m = mat4_mul(parent_m, node_local_mat(nodes[idx]))
        world[idx] = m
        for ch in nodes[idx].get("children", []):
            walk(ch, m)

    for r in roots:
        walk(r, mat4_identity())

    return gltf, buffers, world


def read_accessor(gltf, buffers, acc_idx):
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    buf = buffers[bv["buffer"]]
    count = acc["count"]
    fmt_map = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
    size_map = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
    num_map = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    n_comp = num_map[acc["type"]]
    c_fmt = fmt_map[acc["componentType"]]
    elem_size = size_map[acc["componentType"]] * n_comp
    stride = bv.get("byteStride", elem_size)
    offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    s_obj = struct.Struct("<" + c_fmt * n_comp)
    out = []
    for i in range(count):
        vals = s_obj.unpack_from(buf, offset + i * stride)
        out.append(vals[0] if n_comp == 1 else vals)
    return out


def extract_primary_image(gltf, buffers, path: Path):
    """Extract the baseColorTexture image bytes (fallback images[0]) + mime."""
    images = gltf.get("images", [])
    textures = gltf.get("textures", [])
    img_idx = None
    for m in gltf.get("materials", []):
        bc = m.get("pbrMetallicRoughness", {}).get("baseColorTexture")
        if bc and "index" in bc:
            ti = int(bc["index"])
            if 0 <= ti < len(textures) and textures[ti].get("source") is not None:
                img_idx = int(textures[ti]["source"])
                break
    if img_idx is None and images:
        img_idx = 0
    if img_idx is None or img_idx >= len(images):
        return None, "image/png"
    im = images[img_idx]
    if "bufferView" in im:
        bv = gltf["bufferViews"][im["bufferView"]]
        off = bv.get("byteOffset", 0)
        return buffers[bv["buffer"]][off : off + bv["byteLength"]], im.get("mimeType", "image/png")
    uri = im.get("uri", "")
    if uri.startswith("data:"):
        hdr, payload = uri.split(",", 1)
        mime = hdr.split(":")[1].split(";")[0] if ":" in hdr else "image/png"
        return base64.b64decode(payload), mime
    if uri and (path.parent / uri).is_file():
        return (path.parent / uri).read_bytes(), im.get("mimeType", "image/png")
    return None, "image/png"


def extract_nodes_geometry(path: Path, node_predicate, extra_xform=None, deform_fn=None, local_space=False):
    """Extract (pos, nor, uv, idx, img_bytes, img_mime, base_color_factor) for matching mesh nodes."""
    gltf, buffers, world = load_gltf_doc(path)
    nodes = gltf.get("nodes", [])
    all_pos, all_nor, all_uv, all_idx = [], [], [], []
    bcf = [1.0, 1.0, 1.0, 1.0]

    for idx, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        name = node.get("name") or ""
        if not node_predicate(name, idx):
            continue
        m = mat4_identity() if local_space else world.get(idx, mat4_identity())
        if extra_xform is not None:
            m = mat4_mul(extra_xform, m)
        mesh = gltf["meshes"][node["mesh"]]
        for prim in mesh.get("primitives", []):
            attrs = prim.get("attributes", {})
            if "POSITION" not in attrs:
                continue
            mi = prim.get("material", 0)
            mats = gltf.get("materials", [])
            if 0 <= mi < len(mats):
                bcf = mats[mi].get("pbrMetallicRoughness", {}).get("baseColorFactor", [1.0, 1.0, 1.0, 1.0])
            pos = read_accessor(gltf, buffers, attrs["POSITION"])
            nor = read_accessor(gltf, buffers, attrs["NORMAL"]) if "NORMAL" in attrs else [(0.0, 1.0, 0.0)] * len(pos)
            uv = read_accessor(gltf, buffers, attrs["TEXCOORD_0"]) if "TEXCOORD_0" in attrs else [(0.0, 0.0)] * len(pos)
            inds = read_accessor(gltf, buffers, prim["indices"]) if "indices" in prim else list(range(len(pos)))

            base_v = len(all_pos)
            for p, n, t in zip(pos, nor, uv):
                wp = xform_pt(m, p)
                wn = xform_nor(m, n)
                if deform_fn is not None:
                    wp, wn = deform_fn(wp, wn)
                all_pos.append(wp)
                all_nor.append(wn)
                all_uv.append((float(t[0]), float(t[1])))
            for k in inds:
                all_idx.append(base_v + int(k))

    img_bytes, img_mime = extract_primary_image(gltf, buffers, path)
    return {
        "pos": all_pos,
        "nor": all_nor,
        "uv": all_uv,
        "idx": all_idx,
        "img_bytes": img_bytes,
        "img_mime": img_mime,
        "bcf": list(bcf),
    }


def merge_part_into(bucket, part):
    base_v = len(bucket["pos"])
    bucket["pos"].extend(part["pos"])
    bucket["nor"].extend(part["nor"])
    bucket["uv"].extend(part["uv"])
    bucket["idx"].extend(base_v + k for k in part["idx"])


# ---------------------------------------------------------------------------
# Multi-material GLB writer (re-grounds to Y=0 and centers X/Z cleanly)
# ---------------------------------------------------------------------------

def write_multi_material_glb(dst_path: Path, material_buckets: list, ground_center: bool = True, center_pts=None):
    """material_buckets: list of dicts {name, pos, nor, uv, idx, img_bytes, img_mime, bcf, roughness, metallic}.
    When center_pts is provided (the character's core torso/head/legs BEFORE asymmetric held weapons),
    centering uses core anatomy so outstretched mugs, staffs, and crossbows never pull the body off-center."""
    buckets = [b for b in material_buckets if b["pos"] and b["idx"]]
    if not buckets:
        raise RuntimeError(f"No geometry to write for {dst_path}")

    if ground_center:
        ref = center_pts if center_pts else [p for b in buckets for p in b["pos"]]
        xs = [p[0] for p in ref]
        ys = [p[1] for p in ref]
        zs = [p[2] for p in ref]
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

    buffer_views = []
    accessors = []
    primitives = []
    materials = []
    images = []
    textures = []

    for mi, b in enumerate(buckets):
        pos = b["pos"]
        nor = b["nor"]
        uv = b["uv"]
        idx = b["idx"]
        pmin = [min(p[k] for p in pos) for k in range(3)]
        pmax = [max(p[k] for p in pos) for k in range(3)]

        pos_off, pos_len = add_chunk(struct.pack(f"<{len(pos) * 3}f", *[v for p in pos for v in p]))
        nor_off, nor_len = add_chunk(struct.pack(f"<{len(nor) * 3}f", *[v for n in nor for v in n]))
        uv_off, uv_len = add_chunk(struct.pack(f"<{len(uv) * 2}f", *[v for t in uv for v in t]))
        use_u16 = len(pos) < 65535
        idx_ct = 5123 if use_u16 else 5125
        idx_off, idx_len = add_chunk(struct.pack(f"<{len(idx)}{'H' if use_u16 else 'I'}", *idx))

        bv_base = len(buffer_views)
        buffer_views.extend([
            {"buffer": 0, "byteOffset": pos_off, "byteLength": pos_len, "target": 34962},
            {"buffer": 0, "byteOffset": nor_off, "byteLength": nor_len, "target": 34962},
            {"buffer": 0, "byteOffset": uv_off, "byteLength": uv_len, "target": 34962},
            {"buffer": 0, "byteOffset": idx_off, "byteLength": idx_len, "target": 34963},
        ])
        acc_base = len(accessors)
        accessors.extend([
            {"bufferView": bv_base + 0, "componentType": 5126, "count": len(pos), "type": "VEC3", "min": pmin, "max": pmax},
            {"bufferView": bv_base + 1, "componentType": 5126, "count": len(nor), "type": "VEC3"},
            {"bufferView": bv_base + 2, "componentType": 5126, "count": len(uv), "type": "VEC2"},
            {"bufferView": bv_base + 3, "componentType": idx_ct, "count": len(idx), "type": "SCALAR", "min": [0], "max": [max(idx)]},
        ])

        pbr = {
            "baseColorFactor": [float(c) for c in b.get("bcf", [1.0, 1.0, 1.0, 1.0])],
            "metallicFactor": float(b.get("metallic", 0.0)),
            "roughnessFactor": float(b.get("roughness", 0.80)),
        }
        if b.get("img_bytes"):
            img_off, img_len = add_chunk(b["img_bytes"])
            img_bv = len(buffer_views)
            buffer_views.append({"buffer": 0, "byteOffset": img_off, "byteLength": img_len})
            img_i = len(images)
            images.append({"bufferView": img_bv, "mimeType": b.get("img_mime", "image/png"), "name": f"{dst_path.stem}_Tex{mi}"})
            tex_i = len(textures)
            textures.append({"source": img_i})
            pbr["baseColorTexture"] = {"index": tex_i, "texCoord": 0}
            pbr["baseColorFactor"] = [1.0, 1.0, 1.0, 1.0]

        materials.append({"name": b.get("name", f"{dst_path.stem}_Mat{mi}"), "pbrMetallicRoughness": pbr})
        primitives.append({
            "attributes": {"POSITION": acc_base + 0, "NORMAL": acc_base + 1, "TEXCOORD_0": acc_base + 2},
            "indices": acc_base + 3,
            "material": mi,
        })

    while len(buf) % 4 != 0:
        buf.append(0)

    out_gltf = {
        "asset": {"version": "2.0", "generator": "ABFP Creature Variant Kitbasher"},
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


# ---------------------------------------------------------------------------
# KayKit combat pose & kitbash builder
# ---------------------------------------------------------------------------

KAYKIT_SHOULDER_L = (0.24, 1.11, 0.0)
KAYKIT_SHOULDER_R = (-0.24, 1.11, 0.0)
KAYKIT_HAND_L = (0.883, 1.049, 0.0)
KAYKIT_HAND_R = (-0.883, 1.049, 0.0)


def kaykit_arm_matrix(side: str, drop_deg: float, forward_deg: float):
    if side == "l":
        rot = mat4_mul(mat4_rot_y(forward_deg), mat4_rot_z(-drop_deg))
        return mat4_pivot(KAYKIT_SHOULDER_L, rot)
    rot = mat4_mul(mat4_rot_y(-forward_deg), mat4_rot_z(drop_deg))
    return mat4_pivot(KAYKIT_SHOULDER_R, rot)


def build_kaykit_variant(
    dst_path: Path,
    body_glb: Path,
    keep_body_parts,
    right_arm_pose=(44.0, 26.0),
    left_arm_pose=(44.0, 22.0),
    right_gear=None,
    left_gear=None,
    head_gear=None,
    extra_parts=None,
    body_scale=(1.0, 1.0, 1.0),
):
    """Build a posed, equipped KayKit humanoid variant.

    right_gear / left_gear: tuple (src_glb, node_name, grip_rot_xyz_deg, extra_offset_xyz, same_mat: bool)
    head_gear: list of (src_glb, node_name, xform_mat, same_mat: bool)
    """
    m_arm_r = kaykit_arm_matrix("r", right_arm_pose[0], right_arm_pose[1])
    m_arm_l = kaykit_arm_matrix("l", left_arm_pose[0], left_arm_pose[1])
    s_mat = mat4_scale(*body_scale)

    base_gltf, base_bufs, _ = load_gltf_doc(body_glb)
    base_img, base_mime = extract_primary_image(base_gltf, base_bufs, body_glb)
    primary = {
        "name": f"{dst_path.stem}_BodyMat",
        "pos": [], "nor": [], "uv": [], "idx": [],
        "img_bytes": base_img, "img_mime": base_mime,
        "bcf": [1.0, 1.0, 1.0, 1.0], "roughness": 0.80, "metallic": 0.0,
    }
    buckets = [primary]

    def add_to_buckets(part, same_mat: bool, mat_name: str, metallic=0.12, roughness=0.68):
        if same_mat:
            merge_part_into(primary, part)
        else:
            buckets.append({
                "name": mat_name,
                "pos": part["pos"], "nor": part["nor"], "uv": part["uv"], "idx": part["idx"],
                "img_bytes": part["img_bytes"], "img_mime": part["img_mime"],
                "bcf": part["bcf"], "roughness": roughness, "metallic": metallic,
            })

    # Core torso, legs, head, cape, hat (excluding arms which get posed)
    core_center_pts = []
    for node_name in keep_body_parts:
        nl = node_name.lower()
        is_arm = ("armleft" in nl or "armright" in nl)
        if "armleft" in nl:
            xf = mat4_mul(s_mat, m_arm_l)
        elif "armright" in nl:
            xf = mat4_mul(s_mat, m_arm_r)
        else:
            xf = s_mat
        part = extract_nodes_geometry(body_glb, lambda nm, _i, target=nl: nm.lower() == target, extra_xform=xf)
        if part["pos"]:
            merge_part_into(primary, part)
            if not is_arm:
                core_center_pts.extend(part["pos"])

    if extra_parts:
        for src_glb, node_name, same_mat in extra_parts:
            nl = node_name.lower()
            xf = s_mat
            part = extract_nodes_geometry(src_glb, lambda nm, _i, target=nl: nm.lower() == target, extra_xform=xf)
            if part["pos"]:
                add_to_buckets(part, same_mat, f"{dst_path.stem}_{node_name}_Mat")

    # Held gear (posed cleanly with its arm!)
    for side, gear, arm_m, hand_pt in (
        ("r", right_gear, m_arm_r, KAYKIT_HAND_R),
        ("l", left_gear, m_arm_l, KAYKIT_HAND_L),
    ):
        if not gear:
            continue
        src_glb, node_name, grip_xyz, offset_xyz, same_mat = gear
        gx, gy, gz = grip_xyz
        grip_rot = mat4_mul(mat4_rot_z(gz), mat4_mul(mat4_rot_y(gy), mat4_rot_x(gx)))
        grip_m = mat4_mul(mat4_translate(*offset_xyz), mat4_pivot(hand_pt, grip_rot))
        xf = mat4_mul(s_mat, mat4_mul(arm_m, grip_m))
        nl = node_name.lower()
        part = extract_nodes_geometry(src_glb, lambda nm, _i, target=nl: nm.lower() == target, extra_xform=xf)
        if part["pos"]:
            add_to_buckets(part, same_mat, f"{dst_path.stem}_Gear_{side}_Mat", metallic=0.22, roughness=0.58)

    if head_gear:
        for src_glb, node_name, local_xf, same_mat, is_local in head_gear:
            xf = mat4_mul(s_mat, local_xf)
            if node_name == "*":
                part = extract_nodes_geometry(src_glb, lambda _nm, _i: True, extra_xform=xf, local_space=is_local)
            else:
                nl = node_name.lower()
                part = extract_nodes_geometry(src_glb, lambda nm, _i, target=nl: nm.lower() == target, extra_xform=xf, local_space=is_local)
            if part["pos"]:
                add_to_buckets(part, same_mat, f"{dst_path.stem}_HeadGear_Mat", metallic=0.45, roughness=0.42)

    write_multi_material_glb(dst_path, buckets, center_pts=core_center_pts or None)


# ---------------------------------------------------------------------------
# Quaternius (Orc / Demon / BlueDemon) arm-lowering + deformation + gear
# ---------------------------------------------------------------------------

def make_quaternius_deformer(
    drop_r_deg=42.0,
    fwd_r_deg=24.0,
    drop_l_deg=42.0,
    fwd_l_deg=22.0,
    scale_xyz=(1.0, 1.0, 1.0),
    shoulder_bulk=1.0,
    hunch_z=0.0,
    snout_pull=0.0,
    ear_pointy=0.0,
    ear_floppy=0.0,
    big_head=1.0,
    horn_boost=1.0,
):
    """Smoothly lowers T-pose arms around shoulder pivots and applies species anatomy."""
    sh_l = (0.48, 1.66, -0.08)
    sh_r = (-0.48, 1.66, -0.08)
    m_l = mat4_pivot(sh_l, mat4_mul(mat4_rot_y(-fwd_l_deg), mat4_rot_z(-drop_l_deg)))
    m_r = mat4_pivot(sh_r, mat4_mul(mat4_rot_y(fwd_r_deg), mat4_rot_z(drop_r_deg)))
    sx, sy, sz = scale_xyz

    def deform(p, n):
        x, y, z = p
        nx, ny, nz = n

        # 1. Smoothly lower arms out of T-pose (|x| > 0.50, upper body y > 1.15)
        if y > 1.10 and abs(x) > 0.50:
            t = min(1.0, max(0.0, (abs(x) - 0.50) / 0.34))
            t = t * t * (3.0 - 2.0 * t)
            arm_m = m_l if x > 0 else m_r
            ap = xform_pt(arm_m, (x, y, z))
            an = xform_nor(arm_m, (nx, ny, nz))
            x = x + (ap[0] - x) * t
            y = y + (ap[1] - y) * t
            z = z + (ap[2] - z) * t
            nx = nx + (an[0] - nx) * t
            ny = ny + (an[1] - ny) * t
            nz = nz + (an[2] - nz) * t

        # 2. Species-specific head / snout / ears / horns deformations (head sits around y=1.85..3.15)
        if y > 1.80:
            hy = y - 2.20
            if big_head != 1.0:
                ht = min(1.0, (y - 1.80) / 0.35)
                sc = 1.0 + (big_head - 1.0) * ht
                x *= sc
                y = 1.85 + (y - 1.85) * sc
                z = 0.12 + (z - 0.12) * sc
            if snout_pull > 0.0 and z > 0.18 and abs(x) < 0.45 and 1.85 < y < 2.55:
                st = min(1.0, (z - 0.18) / 0.35) * (1.0 - min(1.0, abs(x) / 0.45))
                z += snout_pull * st
                x *= (1.0 - 0.28 * st)
                y -= 0.08 * snout_pull * st
            if ear_pointy > 0.0 and abs(x) > 0.30 and 2.05 < y < 2.80:
                et = min(1.0, (abs(x) - 0.30) / 0.25)
                x += math.copysign(ear_pointy * 0.40 * et, x)
                y += ear_pointy * 0.48 * et
                z -= ear_pointy * 0.16 * et
            if ear_floppy > 0.0 and abs(x) > 0.28 and 1.95 < y < 2.75:
                et = min(1.0, (abs(x) - 0.28) / 0.25)
                x += math.copysign(ear_floppy * 0.72 * et, x)
                y -= ear_floppy * 0.18 * et
            if horn_boost > 1.0 and y > 2.62:
                ht = min(1.0, (y - 2.62) / 0.45)
                y += (horn_boost - 1.0) * 0.65 * ht
                x *= 1.0 + (horn_boost - 1.0) * 0.45 * ht
                z += (horn_boost - 1.0) * 0.22 * ht

        # 3. Shoulder bulk & feral hunch
        if shoulder_bulk != 1.0 and 1.15 < y < 2.10:
            bt = math.sin(min(1.0, max(0.0, (y - 1.15) / 0.95)) * math.pi)
            x *= 1.0 + (shoulder_bulk - 1.0) * bt
            z *= 1.0 + (shoulder_bulk - 1.0) * 0.65 * bt
        if hunch_z != 0.0 and y > 1.0:
            z += hunch_z * min(1.0, (y - 1.0) / 1.4)

        # 4. Overall proportions
        x *= sx
        y *= sy
        z *= sz
        l = math.sqrt(nx * nx + ny * ny + nz * nz)
        if l > 1e-8:
            nx, ny, nz = nx / l, ny / l, nz / l
        return (x, y, z), (nx, ny, nz)

    def hand_world(side: str):
        # Raw Quaternius hand tip in T-pose sits around (±1.88, 1.80, -0.05)
        raw_pt = (1.82, 1.78, -0.05) if side == "l" else (-1.82, 1.78, -0.05)
        p, _ = deform(raw_pt, (0.0, 1.0, 0.0))
        return p

    def head_top():
        p, _ = deform((0.0, 2.55, 0.16), (0.0, 1.0, 0.0))
        return p

    return deform, hand_world, head_top


def place_local_mesh_at(src_path: Path, node_name: str, target_pos, rot_xyz_deg, scale_val):
    """Extract a node in its local space, recenter its origin/pivot cleanly, rotate, scale, and translate."""
    if node_name == "*":
        part = extract_nodes_geometry(src_path, lambda _nm, _i: True, local_space=True)
    else:
        nl = node_name.lower()
        part = extract_nodes_geometry(src_path, lambda nm, _i, t=nl: nm.lower() == t, local_space=True)
    if not part["pos"]:
        return part
    rx, ry, rz = rot_xyz_deg
    if isinstance(scale_val, (int, float)):
        sc = (scale_val, scale_val, scale_val)
    else:
        sc = scale_val
    m = mat4_mul(
        mat4_translate(*target_pos),
        mat4_mul(
            mat4_rot_z(rz),
            mat4_mul(mat4_rot_y(ry), mat4_mul(mat4_rot_x(rx), mat4_scale(*sc))),
        ),
    )
    part["pos"] = [xform_pt(m, p) for p in part["pos"]]
    part["nor"] = [xform_nor(m, n) for n in part["nor"]]
    return part


def build_quaternius_variant(
    dst_path: Path,
    base_gltf_path: Path,
    body_node_name: str,
    deform_kwargs: dict,
    attachments: list,
):
    """Build a deformed, combat-posed, geared Quaternius monster variant GLB.

    attachments: list of (src_path, node_name, anchor, offset_xyz, rot_xyz_deg, scale, mat_name)
      anchor in ('hand_r', 'hand_l', 'head')
    """
    deform_fn, hand_world, head_top = make_quaternius_deformer(**deform_kwargs)
    nl = body_node_name.lower()
    body = extract_nodes_geometry(
        base_gltf_path,
        lambda nm, _i, t=nl: nm.lower() == t,
        deform_fn=deform_fn,
    )
    buckets = [{
        "name": f"{dst_path.stem}_BodyMat",
        "pos": body["pos"], "nor": body["nor"], "uv": body["uv"], "idx": body["idx"],
        "img_bytes": body["img_bytes"], "img_mime": body["img_mime"],
        "bcf": [1.0, 1.0, 1.0, 1.0], "roughness": 0.78, "metallic": 0.0,
    }]

    anchors = {
        "hand_r": hand_world("r"),
        "hand_l": hand_world("l"),
        "head": head_top(),
    }

    for src_path, node_name, anchor, offset_xyz, rot_xyz_deg, sc, mat_name in attachments:
        ap = anchors[anchor]
        target = (ap[0] + offset_xyz[0], ap[1] + offset_xyz[1], ap[2] + offset_xyz[2])
        part = place_local_mesh_at(src_path, node_name, target, rot_xyz_deg, sc)
        if part["pos"]:
            buckets.append({
                "name": mat_name,
                "pos": part["pos"], "nor": part["nor"], "uv": part["uv"], "idx": part["idx"],
                "img_bytes": part["img_bytes"], "img_mime": part["img_mime"],
                "bcf": part["bcf"], "roughness": 0.56, "metallic": 0.25,
            })

    write_multi_material_glb(dst_path, buckets, center_pts=body["pos"] or None)


# ---------------------------------------------------------------------------
# Procedural Elemental Vortex (swirling tornado ribbons + orbiting energy shards)
# ---------------------------------------------------------------------------

def build_vortex_glb(dst_path: Path):
    pos, nor, uv, idx = [], [], [], []

    def add_quad(p0, p1, p2, p3, uv0, uv1, uv2, uv3):
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        l = math.sqrt(nx * nx + ny * ny + nz * nz)
        n = (nx / l, ny / l, nz / l) if l > 1e-8 else (0.0, 1.0, 0.0)
        b = len(pos)
        pos.extend([p0, p1, p2, p3])
        nor.extend([n, n, n, n])
        uv.extend([uv0, uv1, uv2, uv3])
        idx.extend([b, b + 1, b + 2, b, b + 2, b + 3])

    # 1. Inner twisting funnel core (28 vertical rings x 20 radial segments)
    rings = 28
    segs = 20
    ring_pts = []
    for ri in range(rings + 1):
        t = ri / rings
        y = 0.08 + t * 1.95
        base_r = 0.09 + 0.54 * (t ** 1.35)
        wobble_x = 0.08 * math.sin(t * math.pi * 2.5)
        wobble_z = 0.08 * math.cos(t * math.pi * 2.5)
        twist = t * math.pi * 4.0
        row = []
        for si in range(segs):
            a = (si / segs) * math.pi * 2.0 + twist
            flute = 1.0 + 0.14 * math.sin(si * 3.0 + t * 9.0)
            r = base_r * flute
            row.append((wobble_x + r * math.cos(a), y, wobble_z + r * math.sin(a)))
        ring_pts.append(row)

    for ri in range(rings):
        t0, t1 = ri / rings, (ri + 1) / rings
        for si in range(segs):
            sn = (si + 1) % segs
            u0, u1 = si / segs, (si + 1) / segs
            add_quad(
                ring_pts[ri][si], ring_pts[ri][sn], ring_pts[ri + 1][sn], ring_pts[ri + 1][si],
                (u0, t0), (u1, t0), (u1, t1), (u0, t1),
            )

    # 2. Three outer spiraling wind/energy ribbons wrapping the vortex
    for arm in range(3):
        a_off = arm * (2.0 * math.pi / 3.0)
        steps = 36
        for k in range(steps):
            t0 = k / steps
            t1 = (k + 1) / steps
            r0 = 0.16 + 0.68 * (t0 ** 1.2)
            r1 = 0.16 + 0.68 * (t1 ** 1.2)
            a0 = a_off + t0 * math.pi * 5.2
            a1 = a_off + t1 * math.pi * 5.2
            y0, y1 = 0.12 + t0 * 1.92, 0.12 + t1 * 1.92
            h0 = 0.06 + 0.09 * math.sin(t0 * math.pi)
            h1 = 0.06 + 0.09 * math.sin(t1 * math.pi)
            p00 = (r0 * math.cos(a0), y0 - h0, r0 * math.sin(a0))
            p01 = (r0 * math.cos(a0), y0 + h0, r0 * math.sin(a0))
            p10 = (r1 * math.cos(a1), y1 - h1, r1 * math.sin(a1))
            p11 = (r1 * math.cos(a1), y1 + h1, r1 * math.sin(a1))
            # Double-sided ribbon
            add_quad(p00, p10, p11, p01, (0.2, t0), (0.8, t1), (0.8, t1), (0.2, t0))
            add_quad(p01, p11, p10, p00, (0.2, t0), (0.8, t1), (0.8, t1), (0.2, t0))

    # 3. 14 orbiting faceted crystal/spark octahedra suspended around the funnel
    for si in range(14):
        t = (si + 0.5) / 14.0
        ang = si * 2.39996
        rad = 0.28 + 0.64 * (t ** 1.1)
        cy = 0.25 + t * 1.72
        cx = rad * math.cos(ang)
        cz = rad * math.sin(ang)
        sz = 0.065 + 0.045 * (si % 3 == 0)
        pts = [
            (cx, cy + sz * 1.6, cz),
            (cx + sz, cy, cz),
            (cx, cy, cz + sz),
            (cx - sz, cy, cz),
            (cx, cy, cz - sz),
            (cx, cy - sz * 1.6, cz),
        ]
        tris = [
            (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1),
            (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4),
        ]
        for i0, i1, i2 in tris:
            p0, p1, p2 = pts[i0], pts[i1], pts[i2]
            e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
            e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            l = math.sqrt(nx * nx + ny * ny + nz * nz)
            n = (nx / l, ny / l, nz / l) if l > 1e-8 else (0.0, 1.0, 0.0)
            b = len(pos)
            pos.extend([p0, p1, p2])
            nor.extend([n, n, n])
            uv.extend([(0.5, t), (0.5, t), (0.5, t)])
            idx.extend([b, b + 1, b + 2])

    write_multi_material_glb(
        dst_path,
        [{
            "name": "abfp_vortex_Mat",
            "pos": pos, "nor": nor, "uv": uv, "idx": idx,
            "img_bytes": None, "img_mime": "image/png",
            "bcf": [0.72, 0.88, 1.0, 1.0],
            "roughness": 0.25, "metallic": 0.15,
        }],
    )


# ---------------------------------------------------------------------------
# Generate all 17 modular creature variants
# ---------------------------------------------------------------------------

def generate_all(raw_root: Path):
    cdir = raw_root / "creatures"
    idir = raw_root / "items"

    mage = cdir / "Mage.glb"
    knight = cdir / "Knight.glb"
    rogue = cdir / "Rogue.glb"
    rogue_h = cdir / "Rogue_Hooded.glb"
    barb = cdir / "Barbarian.glb"
    sk_mage = cdir / "Skeleton_Mage.glb"
    sk_war = cdir / "Skeleton_Warrior.glb"
    sk_rog = cdir / "Skeleton_Rogue.glb"
    orc = cdir / "Orc.gltf"
    demon = cdir / "Demon.gltf"
    bdemon = cdir / "BlueDemon.gltf"
    crown = idir / "abfp_crown.glb"
    whip = idir / "abfp_whip.glb"

    generated = 0

    # 1. Apprentice / Acolyte: hatless, capeless Mage holding 1H Wand
    if mage.is_file():
        build_kaykit_variant(
            cdir / "abfp_apprentice.glb",
            mage,
            ["Mage_Body", "Mage_Head", "Mage_ArmLeft", "Mage_ArmRight", "Mage_LegLeft", "Mage_LegRight"],
            right_arm_pose=(34.0, 32.0),
            left_arm_pose=(44.0, 18.0),
            right_gear=(mage, "1H_Wand", (-54.0, 0.0, -30.0), (0.0, 0.04, 0.08), True),
            body_scale=(0.94, 0.94, 0.94),
        )
        generated += 1

    # 2. Priest / Druid / Mystic: Hooded Rogue head + Mage robe + 2H Staff + closed Spellbook
    if mage.is_file() and rogue_h.is_file():
        build_kaykit_variant(
            cdir / "abfp_priest.glb",
            mage,
            ["Mage_Body", "Mage_ArmLeft", "Mage_ArmRight", "Mage_LegLeft", "Mage_LegRight"],
            right_arm_pose=(38.0, 24.0),
            left_arm_pose=(38.0, 32.0),
            right_gear=(mage, "2H_Staff", (-82.0, 0.0, -34.0), (0.0, 0.08, 0.16), True),
            left_gear=(mage, "Spellbook", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), True),
            extra_parts=[(rogue_h, "Rogue_Head_Hooded", True)],
        )
        generated += 1

    # 3. Sorcerer / Archmage: Mage Hat + Cape + 2H Staff + Open Spellbook + Golden Crown
    if mage.is_file():
        hg = []
        if crown.is_file():
            hg.append((crown, "*", mat4_mul(mat4_translate(0.0, 2.02, 0.0), mat4_scale(1.55, 1.55, 1.55)), False, True))
        build_kaykit_variant(
            cdir / "abfp_sorcerer.glb",
            mage,
            ["Mage_Body", "Mage_Head", "Mage_Hat", "Mage_Cape", "Mage_ArmLeft", "Mage_ArmRight", "Mage_LegLeft", "Mage_LegRight"],
            right_arm_pose=(38.0, 26.0),
            left_arm_pose=(34.0, 34.0),
            right_gear=(mage, "2H_Staff", (-82.0, 0.0, -34.0), (0.0, 0.08, 0.16), True),
            left_gear=(mage, "Spellbook_open", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), True),
            head_gear=hg,
            body_scale=(1.04, 1.05, 1.04),
        )
        generated += 1

    # 4. Soldier / Mercenary / Veteran: bare-headed Knight (no helmet/cape) + 1H Sword + Round Shield
    if knight.is_file():
        build_kaykit_variant(
            cdir / "abfp_soldier.glb",
            knight,
            ["Knight_Body", "Knight_Head", "Knight_ArmLeft", "Knight_ArmRight", "Knight_LegLeft", "Knight_LegRight"],
            right_arm_pose=(38.0, 26.0),
            left_arm_pose=(38.0, 34.0),
            right_gear=(knight, "1H_Sword", (-56.0, 0.0, -32.0), (0.0, 0.02, 0.06), True),
            left_gear=(knight, "Round_Shield", (74.0, 0.0, 0.0), (0.0, -0.04, 0.08), True),
        )
        generated += 1

    # 5. Townsfolk / Beggar / Drunk / Idiot: capeless bare-headed Rogue holding a tavern Mug
    if rogue.is_file():
        r_gear = (barb, "Mug", (-28.0, 0.0, -24.0), (-0.12, 0.0, 0.04), False) if barb.is_file() else None
        build_kaykit_variant(
            cdir / "abfp_townsfolk.glb",
            rogue,
            ["Rogue_Body", "Rogue_Head", "Rogue_ArmLeft", "Rogue_ArmRight", "Rogue_LegLeft", "Rogue_LegRight"],
            right_arm_pose=(42.0, 28.0),
            left_arm_pose=(48.0, 14.0),
            right_gear=r_gear,
        )
        generated += 1

    # 6. Ranger / Archer / Hunter: Hooded Rogue aiming 2H Crossbow forward
    if rogue_h.is_file():
        build_kaykit_variant(
            cdir / "abfp_archer.glb",
            rogue_h,
            ["Rogue_Body", "Rogue_Head_Hooded", "Rogue_Cape", "Rogue_ArmLeft", "Rogue_ArmRight", "Rogue_LegLeft", "Rogue_LegRight"],
            right_arm_pose=(18.0, 62.0),
            left_arm_pose=(30.0, 48.0),
            right_gear=(rogue_h, "2H_Crossbow", (0.0, 32.0, -18.0), (0.0, 0.06, 0.08), True),
        )
        generated += 1

    # 7. Lich / Necromancer / Wraith Lord: Skeleton Mage + Warrior Cloak + Crown + 2H Staff + Open Spellbook
    if sk_mage.is_file() and sk_war.is_file() and mage.is_file():
        hg = []
        if crown.is_file():
            hg.append((crown, "*", mat4_mul(mat4_translate(0.0, 2.08, 0.0), mat4_scale(1.65, 1.65, 1.65)), False, True))
        build_kaykit_variant(
            cdir / "abfp_lich.glb",
            sk_mage,
            ["Skeleton_Mage_Body", "Skeleton_Mage_Skull", "Skeleton_Mage_Jaw", "Skeleton_Mage_Eyes",
             "Skeleton_Mage_ArmLeft", "Skeleton_Mage_ArmRight", "Skeleton_Mage_LegLeft", "Skeleton_Mage_LegRight"],
            right_arm_pose=(38.0, 24.0),
            left_arm_pose=(34.0, 34.0),
            right_gear=(mage, "2H_Staff", (-82.0, 0.0, -34.0), (0.0, 0.08, 0.16), False),
            left_gear=(mage, "Spellbook_open", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), False),
            extra_parts=[(sk_war, "Skeleton_Warrior_Cloak", True)],
            head_gear=hg,
            body_scale=(1.04, 1.06, 1.04),
        )
        generated += 1

    # 8. Skeleton Archer: Skeleton Rogue aiming 2H Crossbow
    if sk_rog.is_file() and rogue_h.is_file():
        build_kaykit_variant(
            cdir / "abfp_skeleton_archer.glb",
            sk_rog,
            ["Skeleton_Rogue_Body", "Skeleton_Rogue_Head", "Skeleton_Rogue_Jaw", "Skeleton_Rogue_Eyes",
             "Skeleton_Rogue_Hood", "Skeleton_Rogue_Cape", "Skeleton_Rogue_ArmLeft", "Skeleton_Rogue_ArmRight",
             "Skeleton_Rogue_LegLeft", "Skeleton_Rogue_LegRight"],
            right_arm_pose=(18.0, 62.0),
            left_arm_pose=(30.0, 48.0),
            right_gear=(rogue_h, "2H_Crossbow", (0.0, 32.0, -18.0), (0.0, 0.06, 0.08), False),
        )
        generated += 1

    # 9. Kobold: slender snouted, pointy-eared creature holding a Dagger
    if orc.is_file() and rogue.is_file():
        build_quaternius_variant(
            cdir / "abfp_kobold.glb",
            orc,
            "Orc",
            dict(
                drop_r_deg=44.0, fwd_r_deg=-26.0, drop_l_deg=48.0, fwd_l_deg=-18.0,
                scale_xyz=(0.82, 0.84, 0.86), hunch_z=0.14, snout_pull=0.34, ear_pointy=0.35,
            ),
            [
                (rogue, "Knife", "hand_r", (0.0, 0.08, 0.16), (38.0, 0.0, -10.0), 1.35, "abfp_kobold_DaggerMat"),
            ],
        )
        generated += 1

    # 10. Kobold / Orc Archer: leaner build aiming 2H Crossbow
    if orc.is_file() and rogue_h.is_file():
        build_quaternius_variant(
            cdir / "abfp_kobold_archer.glb",
            orc,
            "Orc",
            dict(
                drop_r_deg=26.0, fwd_r_deg=-52.0, drop_l_deg=34.0, fwd_l_deg=-42.0,
                scale_xyz=(0.88, 0.92, 0.90), snout_pull=0.22, ear_pointy=0.28,
            ),
            [
                (rogue_h, "2H_Crossbow", "hand_r", (0.16, 0.10, 0.34), (0.0, 0.0, 0.0), 1.38, "abfp_kobold_archer_BowMat"),
            ],
        )
        generated += 1

    # 11. Kobold / Orc Shaman: shaman witch-hat + upright 2H Staff
    if orc.is_file() and mage.is_file() and sk_mage.is_file():
        build_quaternius_variant(
            cdir / "abfp_kobold_shaman.glb",
            orc,
            "Orc",
            dict(
                drop_r_deg=38.0, fwd_r_deg=-30.0, drop_l_deg=46.0, fwd_l_deg=-20.0,
                scale_xyz=(0.90, 0.95, 0.92), snout_pull=0.24, ear_pointy=0.22,
            ),
            [
                (mage, "2H_Staff", "hand_r", (0.02, 0.14, 0.18), (10.0, 0.0, -6.0), 1.40, "abfp_shaman_StaffMat"),
                (sk_mage, "Skeleton_Mage_Hat", "head", (0.0, 0.44, -0.06), (-8.0, 0.0, 0.0), 1.08, "abfp_shaman_HatMat"),
            ],
        )
        generated += 1

    # 12. Yeek: squat, big-headed, wide floppy-eared goblinoid with Dagger
    if orc.is_file() and rogue.is_file():
        build_quaternius_variant(
            cdir / "abfp_yeek.glb",
            orc,
            "Orc",
            dict(
                drop_r_deg=46.0, fwd_r_deg=-22.0, drop_l_deg=46.0, fwd_l_deg=-22.0,
                scale_xyz=(0.88, 0.72, 0.88), big_head=1.15, ear_floppy=0.55,
            ),
            [
                (rogue, "Knife", "hand_r", (0.0, 0.06, 0.14), (42.0, 0.0, -8.0), 1.25, "abfp_yeek_DaggerMat"),
            ],
        )
        generated += 1

    # 13. Uruk / Orc Captain: broad hulking orc + Knight Helmet + 2H Sword + Spike Shield
    if orc.is_file() and knight.is_file():
        build_quaternius_variant(
            cdir / "abfp_uruk_captain.glb",
            orc,
            "Orc",
            dict(
                drop_r_deg=40.0, fwd_r_deg=-28.0, drop_l_deg=40.0, fwd_l_deg=-36.0,
                scale_xyz=(1.08, 1.08, 1.06), shoulder_bulk=1.18,
            ),
            [
                (knight, "Knight_Helmet", "head", (0.0, -0.28, 0.02), (0.0, 0.0, 0.0), 1.32, "abfp_uruk_HelmMat"),
                (knight, "2H_Sword", "hand_r", (0.0, 0.18, 0.20), (26.0, 0.0, -8.0), 1.42, "abfp_uruk_SwordMat"),
                (knight, "Spike_Shield", "hand_l", (0.04, 0.02, 0.26), (0.0, 14.0, 0.0), 1.52, "abfp_uruk_ShieldMat"),
            ],
        )
        generated += 1

    # 14. Troll: thick hunched BlueDemon-base wielding massive 2H Axe
    if bdemon.is_file() and barb.is_file():
        build_quaternius_variant(
            cdir / "abfp_troll.glb",
            bdemon,
            "BlueDemon",
            dict(
                drop_r_deg=40.0, fwd_r_deg=-28.0, drop_l_deg=46.0, fwd_l_deg=-20.0,
                scale_xyz=(1.16, 1.04, 1.15), shoulder_bulk=1.20, hunch_z=0.22,
            ),
            [
                (barb, "2H_Axe", "hand_r", (0.0, 0.36, 0.22), (24.0, 0.0, -10.0), 1.65, "abfp_troll_AxeMat"),
            ],
        )
        generated += 1

    # 15. Hill / Fire / Frost / Storm Giant: towering BlueDemon + Horned Barbarian Helm + 2H Sword
    if bdemon.is_file() and barb.is_file() and knight.is_file():
        build_quaternius_variant(
            cdir / "abfp_giant.glb",
            bdemon,
            "BlueDemon",
            dict(
                drop_r_deg=38.0, fwd_r_deg=-26.0, drop_l_deg=44.0, fwd_l_deg=-22.0,
                scale_xyz=(1.08, 1.22, 1.06), shoulder_bulk=1.14,
            ),
            [
                (barb, "Barbarian_Hat", "head", (0.0, -0.44, -0.02), (0.0, 0.0, 0.0), (1.55, 1.28, 1.48), "abfp_giant_HelmMat"),
                (knight, "2H_Sword", "hand_r", (0.0, 0.22, 0.20), (24.0, 0.0, -6.0), 1.62, "abfp_giant_SwordMat"),
            ],
        )
        generated += 1

    # 16. Greater Demon / Balrog: hulking Demon + doubled curved horns + 2H Sword + Flaming Whip
    if demon.is_file() and knight.is_file():
        atts = [
            (knight, "2H_Sword", "hand_r", (0.0, 0.22, 0.20), (26.0, 0.0, -8.0), 1.55, "abfp_balrog_SwordMat"),
        ]
        if whip.is_file():
            atts.append((whip, "*", "hand_l", (0.10, -0.02, 0.34), (18.0, -18.0, 24.0), 3.60, "abfp_balrog_WhipMat"))
        build_quaternius_variant(
            cdir / "abfp_greater_demon.glb",
            demon,
            "Demon",
            dict(
                drop_r_deg=36.0, fwd_r_deg=-28.0, drop_l_deg=36.0, fwd_l_deg=-30.0,
                scale_xyz=(1.12, 1.14, 1.10), shoulder_bulk=1.22, horn_boost=1.95,
            ),
            atts,
        )
        generated += 1

    # 17. Elemental Vortex / Wisp / Shardstorm (procedural swirling funnel)
    build_vortex_glb(cdir / "abfp_vortex.glb")
    generated += 1

    print(f"Generated {generated} modular creature variant GLBs in {cdir}")
    return generated


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parent.parent
    generate_all(repo_root / "assets" / "raw")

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
import importlib.util
import json
import math
import struct
from pathlib import Path


def _load_rig_merger():
    p = Path(__file__).resolve().with_name("merge-kaykit-glb.py")
    spec = importlib.util.spec_from_file_location("abfp_rig_merger_mod", str(p))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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
    anim_map=None,
):
    """Build a unified, rigged, 5-clip animated KayKit humanoid variant GLB preserving
    the 41-bone KayKit skeleton and binding rigid weapons/hats/shields/crowns to their
    exact hand/head/chest bones (zero T-pose hacks, zero extra animation bloat).

    right_gear / left_gear: tuple (src_glb, node_name, grip_rot_xyz_deg, extra_offset_xyz, same_mat: bool)
    head_gear: list of (src_glb, node_name, xform_mat, same_mat: bool, is_local: bool)
    """
    rmod = _load_rig_merger()
    base_gltf, base_bufs, base_world = rmod._load_gltf_or_glb(body_glb)
    if base_gltf is None or not base_gltf.get("skins"):
        raise RuntimeError(f"Expected rigged KayKit GLB at {body_glb}")

    if anim_map is None:
        anim_map = [
            (("Idle", "Idle_Combat"), "Idle"),
            (("Walking_A", "Walking_B"), "Walk"),
            (("1H_Melee_Attack_Slice_Diagonal", "Spellcast_Shoot", "2H_Melee_Attack_Chop"), "Attack"),
            (("Hit_A", "Hit_B"), "Hit"),
            (("Death_A", "Death_B"), "Death"),
        ]

    base_nodes = base_gltf.get("nodes", [])
    base_joints = base_gltf["skins"][0]["joints"]
    base_node_to_joint = {jn: ji for ji, jn in enumerate(base_joints)}
    base_name_to_joint = {(base_nodes[jn].get("name") or "").lower(): ji for ji, jn in enumerate(base_joints)}
    base_parent = {}
    for ni, n in enumerate(base_nodes):
        for ch in n.get("children", []):
            base_parent[ch] = ni

    base_img, base_mime = extract_primary_image(base_gltf, base_bufs, body_glb)
    primary = {
        "name": f"{dst_path.stem}_BodyMat",
        "pos": [], "nor": [], "uv": [], "joints": [], "weights": [], "idx": [],
        "img_bytes": base_img, "img_mime": base_mime,
        "bcf": [1.0, 1.0, 1.0, 1.0], "roughness": 0.80, "metallic": 0.0,
    }
    buckets = [primary]

    def _new_bucket(mat_name, img_bytes, img_mime, bcf=None, metallic=0.12, roughness=0.68):
        b = {
            "name": mat_name,
            "pos": [], "nor": [], "uv": [], "joints": [], "weights": [], "idx": [],
            "img_bytes": img_bytes, "img_mime": img_mime,
            "bcf": list(bcf) if bcf else [1.0, 1.0, 1.0, 1.0],
            "roughness": roughness, "metallic": metallic,
        }
        buckets.append(b)
        return b

    # 1. Core body parts from base_glb (skinned parts keep exact JOINTS_0/WEIGHTS_0;
    #    bone-parented hats/capes get rigidly bound to their parent joint in bind space)
    keep_set = {nm.lower() for nm in keep_body_parts}
    for ni, node in enumerate(base_nodes):
        if "mesh" not in node:
            continue
        nl = (node.get("name") or "").lower()
        if nl not in keep_set:
            continue
        if "skin" in node:
            rmod._append_skinned_node(base_gltf, base_bufs, base_world, ni, node, primary, rigid_joint_idx=None)
        else:
            par = base_parent.get(ni)
            j_idx = base_node_to_joint.get(par, base_name_to_joint.get("head", 0))
            rmod._append_skinned_node(base_gltf, base_bufs, base_world, ni, node, primary, rigid_joint_idx=j_idx)

    # 2. Borrowed body parts from companion KayKit GLBs (identical 41-bone skeleton!)
    if extra_parts:
        for src_glb, node_name, same_mat in extra_parts:
            sg, sb, sw = rmod._load_gltf_or_glb(src_glb)
            if sg is None:
                continue
            snodes = sg.get("nodes", [])
            sparent = {}
            for sni, sn in enumerate(snodes):
                for ch in sn.get("children", []):
                    sparent[ch] = sni
            s_img, s_mime = extract_primary_image(sg, sb, src_glb)
            dst_b = primary if same_mat else _new_bucket(f"{dst_path.stem}_{node_name}_Mat", s_img, s_mime)
            tn = node_name.lower()
            for sni, snode in enumerate(snodes):
                if "mesh" in snode and (snode.get("name") or "").lower() == tn:
                    if "skin" in snode:
                        rmod._append_skinned_node(sg, sb, sw, sni, snode, dst_b, rigid_joint_idx=None)
                    else:
                        par = sparent.get(sni)
                        par_name = (snodes[par].get("name") or "").lower() if par is not None else "chest"
                        j_idx = base_name_to_joint.get(par_name, base_name_to_joint.get("chest", 0))
                        rmod._append_skinned_node(sg, sb, sw, sni, snode, dst_b, rigid_joint_idx=j_idx)
                    break

    # 3. Held gear rigidly bound to handslot.r / handslot.l in exact KayKit bind pose
    for side, gear, default_slot in (
        ("r", right_gear, "handslot.r"),
        ("l", left_gear, "handslot.l"),
    ):
        if not gear:
            continue
        src_glb, node_name, _grip_xyz, _offset_xyz, same_mat = gear
        gg, gb, gw = (base_gltf, base_bufs, base_world) if src_glb == body_glb else rmod._load_gltf_or_glb(src_glb)
        if gg is None:
            continue
        gnodes = gg.get("nodes", [])
        gparent = {}
        for gni, gn in enumerate(gnodes):
            for ch in gn.get("children", []):
                gparent[ch] = gni
        if same_mat:
            dst_b = primary
        else:
            g_img, g_mime = extract_primary_image(gg, gb, src_glb)
            dst_b = _new_bucket(f"{dst_path.stem}_Gear_{side}_Mat", g_img, g_mime, metallic=0.22, roughness=0.58)
        tn = node_name.lower()
        for gni, gnode in enumerate(gnodes):
            if "mesh" in gnode and (gnode.get("name") or "").lower() == tn:
                par = gparent.get(gni)
                par_name = (gnodes[par].get("name") or "").lower() if par is not None else default_slot
                j_idx = base_name_to_joint.get(par_name, base_name_to_joint.get(default_slot, 0))
                rmod._append_skinned_node(gg, gb, gw, gni, gnode, dst_b, rigid_joint_idx=j_idx)
                break

    # 4. Headgear / crowns rigidly bound to head joint (joint 14)
    head_joint_idx = base_name_to_joint.get("head", 14)
    if head_gear:
        for src_glb, node_name, local_xf, same_mat, is_local in head_gear:
            if node_name == "*":
                part = extract_nodes_geometry(src_glb, lambda _nm, _i: True, extra_xform=local_xf, local_space=is_local)
            else:
                nl = node_name.lower()
                part = extract_nodes_geometry(src_glb, lambda nm, _i, t=nl: nm.lower() == t, extra_xform=local_xf, local_space=is_local)
            if part["pos"]:
                dst_b = primary if same_mat else _new_bucket(
                    f"{dst_path.stem}_HeadGear_Mat", part["img_bytes"], part["img_mime"],
                    bcf=part["bcf"], metallic=0.45, roughness=0.42
                )
                base_v = len(dst_b["pos"])
                n_v = len(part["pos"])
                dst_b["pos"].extend(part["pos"])
                dst_b["nor"].extend(part["nor"])
                dst_b["uv"].extend(part["uv"])
                dst_b["joints"].extend([(head_joint_idx, 0, 0, 0)] * n_v)
                dst_b["weights"].extend([(1.0, 0.0, 0.0, 0.0)] * n_v)
                dst_b["idx"].extend(base_v + k for k in part["idx"])

    ok = rmod.write_skinned_glb(
        dst_path,
        base_gltf,
        base_bufs,
        buckets,
        anim_map,
        generator="ABFP Rigged KayKit Variant Builder",
    )
    if not ok:
        raise RuntimeError(f"Failed writing rigged KayKit variant {dst_path}")


# ---------------------------------------------------------------------------
# Quaternius (Orc / Demon / BlueDemon) bind-space sculpting + rigged gear
# ---------------------------------------------------------------------------

def make_quaternius_bind_sculptor(
    shoulder_bulk=1.0,
    hunch_z=0.0,
    snout_pull=0.0,
    ear_pointy=0.0,
    ear_floppy=0.0,
    big_head=1.0,
    horn_boost=1.0,
):
    """Apply species-specific anatomical sculpting directly in Quaternius bind-pose space
    (preserving all 43 bone joint centers cleanly so Idle/Walk/Weapon/HitReact/Death skinning
    has zero stretching or detachment)."""

    def deform(p, n):
        x, y, z = p
        nx, ny, nz = n

        # 1. Head / snout / ears / horns sculpting around Head joint (0, 2.06, 0.04)
        if y > 1.80:
            if big_head != 1.0:
                ht = min(1.0, (y - 1.80) / 0.35)
                sc = 1.0 + (big_head - 1.0) * ht
                x *= sc
                y = 1.92 + (y - 1.92) * sc
                z = 0.06 + (z - 0.06) * sc
            if snout_pull > 0.0 and z > 0.16 and abs(x) < 0.45 and 1.85 < y < 2.55:
                st = min(1.0, (z - 0.16) / 0.35) * (1.0 - min(1.0, abs(x) / 0.45))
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

        # 2. Upper-torso bulk & feral hunch (confined to central torso so shoulder/arm joints stay exact)
        if shoulder_bulk != 1.0 and 1.15 < y < 2.05 and abs(x) < 0.78:
            bt = math.sin(min(1.0, max(0.0, (y - 1.15) / 0.90)) * math.pi)
            bt *= max(0.0, 1.0 - (abs(x) / 0.78) ** 2)
            x *= 1.0 + (shoulder_bulk - 1.0) * bt
            z *= 1.0 + (shoulder_bulk - 1.0) * 0.75 * bt
        if hunch_z != 0.0 and y > 1.05 and abs(x) < 0.85:
            wt = min(1.0, (y - 1.05) / 1.35) * max(0.0, 1.0 - (abs(x) / 0.85) ** 2)
            z += hunch_z * wt

        l = math.sqrt(nx * nx + ny * ny + nz * nz)
        if l > 1e-8:
            nx, ny, nz = nx / l, ny / l, nz / l
        return (x, y, z), (nx, ny, nz)

    return deform


def place_local_mesh_at(src_path: Path, node_name: str, target_pos, rot_xyz_deg, scale_val):
    """Extract a node in its local space, rotate, scale, and translate into target bind position."""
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
    anim_map=None,
):
    """Build a sculpted, geared, fully rigged 5-clip animated Quaternius monster variant GLB
    preserving all 43 skeleton joints and binding weapons/shields/helmets to Middle1.L /
    Middle1.R / Head bones in exact bind-pose space.

    attachments: list of (src_path, node_name, anchor, offset_xyz, rot_xyz_deg, scale, mat_name)
      anchor in ('hand_l', 'hand_r', 'head')
    """
    rmod = _load_rig_merger()
    base_gltf, base_bufs, _ = rmod._load_gltf_or_glb(base_gltf_path)
    if base_gltf is None or not base_gltf.get("skins"):
        raise RuntimeError(f"Expected rigged Quaternius glTF at {base_gltf_path}")

    if anim_map is None:
        anim_map = [
            (("Idle",), "Idle"),
            (("Walk", "Run"), "Walk"),
            (("Weapon", "Punch"), "Attack"),
            (("HitReact",), "Hit"),
            (("Death",), "Death"),
        ]

    # Filter deform_kwargs to bind-space anatomical keys only
    sculpt_keys = ("shoulder_bulk", "hunch_z", "snout_pull", "ear_pointy", "ear_floppy", "big_head", "horn_boost")
    sculpt_cfg = {k: deform_kwargs[k] for k in sculpt_keys if k in deform_kwargs}
    deform_fn = make_quaternius_bind_sculptor(**sculpt_cfg)

    base_nodes = base_gltf.get("nodes", [])
    base_joints = base_gltf["skins"][0]["joints"]
    jname_to_idx = {(base_nodes[jn].get("name") or ""): ji for ji, jn in enumerate(base_joints)}

    # Extract skinned body mesh with exact JOINTS_0 / WEIGHTS_0 preserved
    body_img, body_mime = extract_primary_image(base_gltf, base_bufs, base_gltf_path)
    body_bucket = {
        "name": f"{dst_path.stem}_BodyMat",
        "pos": [], "nor": [], "uv": [], "joints": [], "weights": [], "idx": [],
        "img_bytes": body_img, "img_mime": body_mime,
        "bcf": [1.0, 1.0, 1.0, 1.0], "roughness": 0.78, "metallic": 0.0,
    }

    nl = body_node_name.lower()
    for ni, node in enumerate(base_nodes):
        if "mesh" not in node or (node.get("name") or "").lower() != nl:
            continue
        mesh = base_gltf["meshes"][node["mesh"]]
        for prim in mesh.get("primitives", []):
            attrs = prim.get("attributes", {})
            if "POSITION" not in attrs:
                continue
            pos = rmod._read_accessor_bufs(base_gltf, base_bufs, attrs["POSITION"])
            nor = rmod._read_accessor_bufs(base_gltf, base_bufs, attrs["NORMAL"]) if "NORMAL" in attrs else [(0.0, 1.0, 0.0)] * len(pos)
            uv = rmod._read_accessor_bufs(base_gltf, base_bufs, attrs["TEXCOORD_0"]) if "TEXCOORD_0" in attrs else [(0.0, 0.0)] * len(pos)
            jnts = rmod._read_accessor_bufs(base_gltf, base_bufs, attrs["JOINTS_0"])
            wgts = rmod._read_accessor_bufs(base_gltf, base_bufs, attrs["WEIGHTS_0"])
            inds = rmod._read_accessor_bufs(base_gltf, base_bufs, prim["indices"]) if "indices" in prim else list(range(len(pos)))

            base_v = len(body_bucket["pos"])
            for p, n, t, j, w in zip(pos, nor, uv, jnts, wgts):
                dp, dn = deform_fn(p, n)
                body_bucket["pos"].append(dp)
                body_bucket["nor"].append(dn)
                body_bucket["uv"].append((float(t[0]), float(t[1])))
                body_bucket["joints"].append((int(j[0]), int(j[1]), int(j[2]), int(j[3])))
                body_bucket["weights"].append(rmod._normalize_weights4(w))
            for k in inds:
                body_bucket["idx"].append(base_v + int(k))
        break

    buckets = [body_bucket]

    # Exact Quaternius T-pose bind anchors (inv(IBM[joint]) positions verified across Orc/Demon/BlueDemon):
    #   Middle1.L (14): (+1.737, 1.851, -0.154) — Quaternius primary Weapon swing hand (+Z points forward)
    #   Middle1.R (28): (-1.737, 1.851, -0.154) — offhand mirror
    #   Head      (7) : ( 0.000, 2.062,  0.044) — head center
    anchor_info = {
        "hand_l": ((1.737, 1.851, -0.154), jname_to_idx.get("Middle1.L", 14)),
        "hand_r": ((-1.737, 1.851, -0.154), jname_to_idx.get("Middle1.R", 28)),
        "head":   ((0.0, 2.062, 0.044), jname_to_idx.get("Head", 7)),
    }

    for src_path, node_name, anchor, offset_xyz, rot_xyz_deg, sc, mat_name in attachments:
        ap, j_idx = anchor_info[anchor]
        target = (ap[0] + offset_xyz[0], ap[1] + offset_xyz[1], ap[2] + offset_xyz[2])
        part = place_local_mesh_at(src_path, node_name, target, rot_xyz_deg, sc)
        if part["pos"]:
            n_v = len(part["pos"])
            buckets.append({
                "name": mat_name,
                "pos": part["pos"], "nor": part["nor"], "uv": part["uv"],
                "joints": [(j_idx, 0, 0, 0)] * n_v,
                "weights": [(1.0, 0.0, 0.0, 0.0)] * n_v,
                "idx": part["idx"],
                "img_bytes": part["img_bytes"], "img_mime": part["img_mime"],
                "bcf": part["bcf"], "roughness": 0.56, "metallic": 0.25,
            })

    ok = rmod.write_skinned_glb(
        dst_path,
        base_gltf,
        base_bufs,
        buckets,
        anim_map,
        generator="ABFP Rigged Quaternius Variant Builder",
    )
    if not ok:
        raise RuntimeError(f"Failed writing rigged Quaternius variant {dst_path}")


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

    anim_caster = [
        (("Idle", "Idle_Combat"), "Idle"),
        (("Walking_A", "Walking_B"), "Walk"),
        (("Spellcast_Shoot", "Spellcast_Raise"), "Attack"),
        (("Hit_A", "Hit_B"), "Hit"),
        (("Death_A", "Death_B"), "Death"),
    ]
    anim_skel_caster = [
        (("Idle", "Idle_Combat"), "Idle"),
        (("Walking_D_Skeletons", "Walking_A"), "Walk"),
        (("Spellcast_Shoot", "Spellcast_Raise"), "Attack"),
        (("Hit_A", "Hit_B"), "Hit"),
        (("Death_A", "Death_B"), "Death"),
    ]
    anim_soldier = [
        (("Idle", "2H_Melee_Idle"), "Idle"),
        (("Walking_A", "Walking_B"), "Walk"),
        (("1H_Melee_Attack_Slice_Diagonal", "1H_Melee_Attack_Chop"), "Attack"),
        (("Hit_A", "Hit_B"), "Hit"),
        (("Death_A", "Death_B"), "Death"),
    ]
    anim_townsfolk = [
        (("Unarmed_Idle", "Idle"), "Idle"),
        (("Walking_A", "Walking_B"), "Walk"),
        (("Unarmed_Melee_Attack_Punch_A", "Unarmed_Melee_Attack_Kick"), "Attack"),
        (("Hit_A", "Hit_B"), "Hit"),
        (("Death_A", "Death_B"), "Death"),
    ]
    anim_archer = [
        (("Idle", "2H_Ranged_Aiming"), "Idle"),
        (("Walking_A", "Walking_B"), "Walk"),
        (("2H_Ranged_Shoot", "1H_Ranged_Shoot"), "Attack"),
        (("Hit_A", "Hit_B"), "Hit"),
        (("Death_A", "Death_B"), "Death"),
    ]
    anim_skel_archer = [
        (("Idle", "2H_Ranged_Aiming"), "Idle"),
        (("Walking_D_Skeletons", "Walking_A"), "Walk"),
        (("2H_Ranged_Shoot", "1H_Ranged_Shoot"), "Attack"),
        (("Hit_A", "Hit_B"), "Hit"),
        (("Death_A", "Death_B"), "Death"),
    ]

    # 1. Apprentice / Acolyte: hatless, capeless Mage holding 1H Wand
    if mage.is_file():
        build_kaykit_variant(
            cdir / "abfp_apprentice.glb",
            mage,
            ["Mage_Body", "Mage_Head", "Mage_ArmLeft", "Mage_ArmRight", "Mage_LegLeft", "Mage_LegRight"],
            right_gear=(mage, "1H_Wand", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), True),
            anim_map=anim_caster,
        )
        generated += 1

    # 2. Priest / Druid / Mystic: Hooded Rogue head + Mage robe + 2H Staff + closed Spellbook
    if mage.is_file() and rogue_h.is_file():
        build_kaykit_variant(
            cdir / "abfp_priest.glb",
            mage,
            ["Mage_Body", "Mage_ArmLeft", "Mage_ArmRight", "Mage_LegLeft", "Mage_LegRight"],
            right_gear=(mage, "2H_Staff", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), True),
            left_gear=(mage, "Spellbook", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), True),
            extra_parts=[(rogue_h, "Rogue_Head_Hooded", True)],
            anim_map=anim_caster,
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
            right_gear=(mage, "2H_Staff", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), True),
            left_gear=(mage, "Spellbook_open", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), True),
            head_gear=hg,
            anim_map=anim_caster,
        )
        generated += 1

    # 4. Soldier / Mercenary / Veteran: bare-headed Knight (no helmet/cape) + 1H Sword + Round Shield
    if knight.is_file():
        build_kaykit_variant(
            cdir / "abfp_soldier.glb",
            knight,
            ["Knight_Body", "Knight_Head", "Knight_ArmLeft", "Knight_ArmRight", "Knight_LegLeft", "Knight_LegRight"],
            right_gear=(knight, "1H_Sword", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), True),
            left_gear=(knight, "Round_Shield", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), True),
            anim_map=anim_soldier,
        )
        generated += 1

    # 5. Townsfolk / Beggar / Drunk / Idiot: capeless bare-headed Rogue holding a tavern Mug
    if rogue.is_file():
        r_gear = (barb, "Mug", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), False) if barb.is_file() else None
        build_kaykit_variant(
            cdir / "abfp_townsfolk.glb",
            rogue,
            ["Rogue_Body", "Rogue_Head", "Rogue_ArmLeft", "Rogue_ArmRight", "Rogue_LegLeft", "Rogue_LegRight"],
            right_gear=r_gear,
            anim_map=anim_townsfolk,
        )
        generated += 1

    # 6. Ranger / Archer / Hunter: Hooded Rogue aiming 2H Crossbow forward
    if rogue_h.is_file():
        build_kaykit_variant(
            cdir / "abfp_archer.glb",
            rogue_h,
            ["Rogue_Body", "Rogue_Head_Hooded", "Rogue_Cape", "Rogue_ArmLeft", "Rogue_ArmRight", "Rogue_LegLeft", "Rogue_LegRight"],
            right_gear=(rogue_h, "2H_Crossbow", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), True),
            anim_map=anim_archer,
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
            right_gear=(mage, "2H_Staff", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), False),
            left_gear=(mage, "Spellbook_open", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), False),
            extra_parts=[(sk_war, "Skeleton_Warrior_Cloak", True)],
            head_gear=hg,
            anim_map=anim_skel_caster,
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
            right_gear=(rogue_h, "2H_Crossbow", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), False),
            anim_map=anim_skel_archer,
        )
        generated += 1

    # 9. Kobold: slender snouted, pointy-eared creature holding a Dagger (Middle1.L Weapon swing)
    if orc.is_file() and rogue.is_file():
        build_quaternius_variant(
            cdir / "abfp_kobold.glb",
            orc,
            "Orc",
            dict(hunch_z=0.14, snout_pull=0.34, ear_pointy=0.35),
            [
                (rogue, "Knife", "hand_l", (0.02, 0.0, 0.08), (90.0, 0.0, 0.0), 1.35, "abfp_kobold_DaggerMat"),
            ],
        )
        generated += 1

    # 10. Kobold / Orc Archer: snouted archer with 2H Crossbow
    if orc.is_file() and rogue_h.is_file():
        build_quaternius_variant(
            cdir / "abfp_kobold_archer.glb",
            orc,
            "Orc",
            dict(snout_pull=0.22, ear_pointy=0.28),
            [
                (rogue_h, "2H_Crossbow", "hand_l", (0.04, 0.04, 0.16), (0.0, 0.0, 0.0), 1.35, "abfp_kobold_archer_BowMat"),
            ],
        )
        generated += 1

    # 11. Kobold / Orc Shaman: shaman witch-hat + 2H Staff
    if orc.is_file() and mage.is_file() and sk_mage.is_file():
        build_quaternius_variant(
            cdir / "abfp_kobold_shaman.glb",
            orc,
            "Orc",
            dict(snout_pull=0.24, ear_pointy=0.22),
            [
                (mage, "2H_Staff", "hand_l", (0.02, 0.0, 0.12), (90.0, 0.0, 0.0), 1.38, "abfp_shaman_StaffMat"),
                (sk_mage, "Skeleton_Mage_Hat", "head", (0.0, 0.88, 0.06), (-8.0, 0.0, 0.0), 1.08, "abfp_shaman_HatMat"),
            ],
        )
        generated += 1

    # 12. Yeek: big-headed, wide floppy-eared goblinoid with Dagger
    if orc.is_file() and rogue.is_file():
        build_quaternius_variant(
            cdir / "abfp_yeek.glb",
            orc,
            "Orc",
            dict(big_head=1.18, ear_floppy=0.58),
            [
                (rogue, "Knife", "hand_l", (0.02, 0.0, 0.06), (90.0, 0.0, 0.0), 1.25, "abfp_yeek_DaggerMat"),
            ],
        )
        generated += 1

    # 13. Uruk / Orc Captain: broad hulking orc + Knight Helmet + 2H Sword + Spike Shield
    if orc.is_file() and knight.is_file():
        build_quaternius_variant(
            cdir / "abfp_uruk_captain.glb",
            orc,
            "Orc",
            dict(shoulder_bulk=1.18),
            [
                (knight, "Knight_Helmet", "head", (0.0, 0.18, 0.12), (0.0, 0.0, 0.0), 1.32, "abfp_uruk_HelmMat"),
                (knight, "2H_Sword", "hand_l", (0.02, 0.0, 0.12), (90.0, 0.0, 0.0), 1.42, "abfp_uruk_SwordMat"),
                (knight, "Spike_Shield", "hand_r", (-0.06, -0.02, 0.18), (0.0, -35.0, 0.0), 1.48, "abfp_uruk_ShieldMat"),
            ],
        )
        generated += 1

    # 14. Troll: thick hunched BlueDemon-base wielding massive 2H Axe
    if bdemon.is_file() and barb.is_file():
        build_quaternius_variant(
            cdir / "abfp_troll.glb",
            bdemon,
            "BlueDemon",
            dict(shoulder_bulk=1.20, hunch_z=0.22),
            [
                (barb, "2H_Axe", "hand_l", (0.04, 0.0, 0.14), (90.0, 0.0, 0.0), 1.62, "abfp_troll_AxeMat"),
            ],
        )
        generated += 1

    # 15. Hill / Fire / Frost / Storm Giant: towering BlueDemon + Horned Barbarian Helm + 2H Sword
    if bdemon.is_file() and barb.is_file() and knight.is_file():
        build_quaternius_variant(
            cdir / "abfp_giant.glb",
            bdemon,
            "BlueDemon",
            dict(shoulder_bulk=1.14),
            [
                (barb, "Barbarian_Hat", "head", (0.0, 0.06, 0.10), (0.0, 0.0, 0.0), (1.55, 1.28, 1.48), "abfp_giant_HelmMat"),
                (knight, "2H_Sword", "hand_l", (0.04, 0.0, 0.14), (90.0, 0.0, 0.0), 1.62, "abfp_giant_SwordMat"),
            ],
        )
        generated += 1

    # 16. Greater Demon / Balrog: hulking Demon + doubled curved horns + 2H Sword + Flaming Whip
    if demon.is_file() and knight.is_file():
        atts = [
            (knight, "2H_Sword", "hand_l", (0.04, 0.0, 0.14), (90.0, 0.0, 0.0), 1.55, "abfp_balrog_SwordMat"),
        ]
        if whip.is_file():
            atts.append((whip, "*", "hand_r", (-0.04, -0.02, 0.18), (90.0, 0.0, 18.0), 3.40, "abfp_balrog_WhipMat"))
        build_quaternius_variant(
            cdir / "abfp_greater_demon.glb",
            demon,
            "Demon",
            dict(shoulder_bulk=1.22, horn_boost=1.95),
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

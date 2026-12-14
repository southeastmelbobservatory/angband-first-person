#!/usr/bin/env python3
"""Stage 3: Headless Blender skeletal animation baker & PBR GLB finalizer.

Run via:
  blender --background --python tools/hyperreal/blender_bake_anims.py -- \
    --catalog assets/hyperreal/concepts/catalog.json --category all --tier all

What it does:
  1. For every UniRig-rigged creature (`assets/hyperreal/work/rigged/creatures/<id>.glb`):
     - Normalizes scale to `target_height_cm / 100.0` (meters) and grounds `min_z = 0.0`.
     - Analyzes the UniRig bone hierarchy & 3D rest coordinates automatically (works
       regardless of arbitrary bone naming!) and classifies root, spine, head, tail,
       left/right arms, left/right legs, multi-legs, wings, and tentacles.
     - Procedurally authors 5 clean NLA skeletal animations tailored to the creature's
       `motion_archetype` (`biped`, `quadruped`, `winged_biped`, `winged_avian`,
       `winged_dragon`, `serpent`, `arachnid_insect`, `tentacle_multi`):
         * `Idle`   (60 frames @ 24 fps, seamless loop)
         * `Walk`   (24 frames @ 24 fps, seamless loop)
         * `Attack` (18 frames @ 24 fps, strike lunge & recovery)
         * `Hit`    (12 frames @ 24 fps, recoil flinch & recovery)
         * `Death`  (28 frames @ 24 fps, stagger & floor collapse)
     - Exports final game-ready PBR + skeletal animated GLB to:
         `assets/hyperreal/meshes/creatures/<id>.glb`
  2. For static WPO creatures (amorphous oozes, eyes, molds, or UniRig fallbacks) and
     all 44 items:
     - Imports `assets/hyperreal/work/textured/{creatures,items}/<id>.glb`.
     - Centers X/Y cleanly, grounds `min_z = 0.0`, optionally caps dense meshes to
       `--max-tris` while preserving UVs and full PBR BaseColor/Normal/Roughness/Metallic
       textures, and exports to `assets/hyperreal/meshes/{creatures,items}/<id>.glb`.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    ap = argparse.ArgumentParser(description="Bake 5 skeletal animations & finalize PBR GLBs in headless Blender.")
    ap.add_argument("--catalog", type=Path, required=True)
    ap.add_argument("--repo-root", type=Path, required=True)
    ap.add_argument("--category", choices=("all", "creature", "item"), default="all")
    ap.add_argument("--tier", choices=("dl0_10", "dl11_25", "dl26_50", "dl51_100", "all"), default="all")
    ap.add_argument("--ids", nargs="*")
    ap.add_argument("--max-tris", type=int, default=38000, help="Soft decimation cap before UE5 LOD generation")
    ap.add_argument("--force", action="store_true")
    return ap.parse_args(argv)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_mesh_world_bounds(mesh_objs):
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    found = False
    for obj in mesh_objs:
        if obj.type != "MESH" or not obj.data.vertices:
            continue
        mat = obj.matrix_world
        for corner in obj.bound_box:
            wc = mat @ Vector(corner)
            min_v.x = min(min_v.x, wc.x)
            min_v.y = min(min_v.y, wc.y)
            min_v.z = min(min_v.z, wc.z)
            max_v.x = max(max_v.x, wc.x)
            max_v.y = max(max_v.y, wc.y)
            max_v.z = max(max_v.z, wc.z)
            found = True
    return (min_v, max_v) if found else (Vector((0, 0, 0)), Vector((1, 1, 1)))


def maybe_decimate_meshes(mesh_objs, max_tris: int) -> None:
    if max_tris <= 0:
        return
    total_polys = sum(len(o.data.polygons) for o in mesh_objs if o.type == "MESH")
    if total_polys <= max_tris:
        return
    ratio = max(0.15, float(max_tris) / float(total_polys))
    for obj in mesh_objs:
        if obj.type != "MESH" or len(obj.data.polygons) < 4000:
            continue
        mod = obj.modifiers.new(name="ABFP_Decimate", type="DECIMATE")
        mod.ratio = ratio
        mod.use_collapse_triangulate = False
        bpy.context.view_layer.objects.active = obj
        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
        except Exception:
            obj.modifiers.remove(mod)


def normalize_transform(
    root_objs,
    mesh_objs,
    target_height_m: float = 0.0,
    target_max_span_m: float = 0.0,
    ground_to_zero: bool = True,
):
    bpy.context.view_layer.update()
    min_v, max_v = get_mesh_world_bounds(mesh_objs)
    size = max_v - min_v
    if target_height_m > 0:
        cur_dim = max(size.z, 1e-4)
        scale_factor = target_height_m / cur_dim
    elif target_max_span_m > 0:
        cur_dim = max(size.x, size.y, size.z, 1e-4)
        scale_factor = target_max_span_m / cur_dim
    else:
        scale_factor = 1.0
    center_xy = Vector(((min_v.x + max_v.x) * 0.5, (min_v.y + max_v.y) * 0.5, min_v.z if ground_to_zero else (min_v.z + max_v.z) * 0.5))

    for obj in root_objs:
        if obj.parent is not None:
            continue
        obj.location = (obj.location - center_xy) * scale_factor
        obj.scale = obj.scale * scale_factor
    bpy.context.view_layer.update()


def bone_depth(bone) -> int:
    d = 0
    cur = bone.parent
    while cur is not None:
        d += 1
        cur = cur.parent
    return d


def classify_bones(arm_obj, archetype: str) -> dict[str, list[str]]:
    """Classify arbitrary UniRig bone hierarchies into semantic anatomical groups
    using rest-pose geometry + topology depth."""
    bones = list(arm_obj.data.bones)
    if not bones:
        return {}

    mat = arm_obj.matrix_world
    pts = [mat @ b.head_local for b in bones] + [mat @ b.tail_local for b in bones]
    min_x = min(p.x for p in pts)
    max_x = max(p.x for p in pts)
    min_y = min(p.y for p in pts)
    max_y = max(p.y for p in pts)
    min_z = min(p.z for p in pts)
    max_z = max(p.z for p in pts)
    span_x = max(max_x - min_x, 1e-4)
    span_y = max(max_y - min_y, 1e-4)
    span_z = max(max_z - min_z, 1e-4)
    mid_x = 0.5 * (min_x + max_x)
    mid_y = 0.5 * (min_y + max_y)

    groups: dict[str, list[str]] = {
        "root": [],
        "spine": [],
        "head": [],
        "tail": [],
        "left_arm": [],
        "right_arm": [],
        "left_leg": [],
        "right_leg": [],
        "left_wing": [],
        "right_wing": [],
        "tendrils": [],
        "all": [b.name for b in bones],
    }

    # Find root bone(s)
    roots = [b for b in bones if b.parent is None]
    if roots:
        roots.sort(key=lambda b: abs((mat @ b.head_local).x - mid_x))
        groups["root"].append(roots[0].name)

    for b in bones:
        if b.name in groups["root"]:
            continue
        h = mat @ b.head_local
        t = mat @ b.tail_local
        c = (h + t) * 0.5
        nx = (c.x - mid_x) / (0.5 * span_x)  # -1..+1 left/right
        ny = (c.y - mid_y) / (0.5 * span_y)  # -1..+1 front/back
        nz = (c.z - min_z) / span_z          # 0..1 bottom..top
        lname = b.name.lower()

        if archetype == "tentacle_multi":
            if bone_depth(b) <= 1 and abs(nx) < 0.28 and 0.25 <= nz <= 0.78:
                groups["spine"].append(b.name)
            else:
                groups["tendrils"].append(b.name)
            continue

        if archetype == "serpent":
            if nz > 0.72 and bone_depth(b) >= 2:
                groups["head"].append(b.name)
            elif abs(nx) > 0.35 and nz > 0.45:
                (groups["left_arm"] if nx < 0 else groups["right_arm"]).append(b.name)
            elif nz < 0.35:
                groups["tail"].append(b.name)
            else:
                groups["spine"].append(b.name)
            continue

        # Explicit name hints if present (Mixamo/Rigify/UniRig)
        if any(k in lname for k in ("wing", "feather")):
            (groups["left_wing"] if nx < 0 else groups["right_wing"]).append(b.name)
            continue
        if any(k in lname for k in ("head", "neck", "jaw")):
            groups["head"].append(b.name)
            continue
        if "tail" in lname:
            groups["tail"].append(b.name)
            continue

        # Geometric classification by archetype
        is_winged = archetype in ("winged_biped", "winged_avian", "winged_dragon")
        if is_winged and abs(nx) > 0.30 and nz > 0.44:
            (groups["left_wing"] if nx < 0 else groups["right_wing"]).append(b.name)
            continue

        if archetype == "arachnid_insect":
            if abs(nx) > 0.22:
                (groups["left_leg"] if nx < 0 else groups["right_leg"]).append(b.name)
            elif ny < -0.25 or nz > 0.65:
                groups["head"].append(b.name)
            elif ny > 0.28:
                groups["tail"].append(b.name)
            else:
                groups["spine"].append(b.name)
            continue

        if archetype in ("quadruped", "winged_dragon"):
            if abs(nx) > 0.16 and nz < 0.52:
                (groups["left_leg"] if nx < 0 else groups["right_leg"]).append(b.name)
            elif nz > 0.66 and abs(nx) < 0.28:
                groups["head"].append(b.name)
            elif ny > 0.35 and abs(nx) < 0.25:
                groups["tail"].append(b.name)
            else:
                groups["spine"].append(b.name)
            continue

        # Default: biped / winged_biped / winged_avian
        if abs(nx) < 0.18:
            if nz > 0.76:
                groups["head"].append(b.name)
            elif nz < 0.30 and ny > 0.22:
                groups["tail"].append(b.name)
            else:
                groups["spine"].append(b.name)
        else:
            if nz >= 0.48:
                (groups["left_arm"] if nx < 0 else groups["right_arm"]).append(b.name)
            else:
                (groups["left_leg"] if nx < 0 else groups["right_leg"]).append(b.name)

    # Sort chains deterministically so phase waves propagate smoothly along chains
    for k in groups:
        groups[k].sort(key=lambda n: (bone_depth(arm_obj.data.bones[n]), n))
    return groups


def reset_pose(arm_obj) -> None:
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def key_pose_bones(arm_obj, frame: int) -> None:
    for pb in arm_obj.pose.bones:
        pb.keyframe_insert(data_path="location", frame=frame)
        pb.keyframe_insert(data_path="rotation_euler", frame=frame)


def set_rot(arm_obj, bname: str, rx_deg: float, ry_deg: float, rz_deg: float) -> None:
    pb = arm_obj.pose.bones.get(bname)
    if pb is None:
        return
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ")


def add_loc(arm_obj, bname: str, dx: float, dy: float, dz: float) -> None:
    pb = arm_obj.pose.bones.get(bname)
    if pb is None:
        return
    pb.location = Vector((dx, dy, dz))


def build_action(arm_obj, groups: dict[str, list[str]], archetype: str, clip_name: str, n_frames: int, cyclic: bool):
    act = bpy.data.actions.new(name=clip_name)
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act

    root_name = groups["root"][0] if groups.get("root") else None
    spine = groups.get("spine", [])
    head = groups.get("head", [])
    tail = groups.get("tail", [])
    l_arm = groups.get("left_arm", [])
    r_arm = groups.get("right_arm", [])
    l_leg = groups.get("left_leg", [])
    r_leg = groups.get("right_leg", [])
    l_wing = groups.get("left_wing", [])
    r_wing = groups.get("right_wing", [])
    tendrils = groups.get("tendrils", [])

    # Keyframe every 2 frames + exact start/end for crisp smooth curves
    sample_frames = sorted(set(list(range(1, n_frames + 1, 2)) + [1, n_frames]))

    for f in sample_frames:
        t = (f - 1) / float(max(1, n_frames - 1))  # 0.0 .. 1.0
        ang = 2.0 * math.pi * t
        reset_pose(arm_obj)

        if clip_name == "Idle":
            breath = math.sin(ang)
            sway = math.sin(ang * 0.5)
            if root_name:
                bob = 0.035 * math.sin(ang) if archetype in ("winged_avian", "tentacle_multi") else 0.012 * breath
                add_loc(arm_obj, root_name, 0.0, 0.0, bob)
                set_rot(arm_obj, root_name, 1.5 * breath, 0.0, 2.0 * sway)
            for i, b in enumerate(spine):
                set_rot(arm_obj, b, 2.8 * breath / max(1, len(spine)), 0.0, 1.5 * math.sin(ang + i * 0.4))
            for b in head:
                set_rot(arm_obj, b, -2.5 * breath, 0.0, 5.0 * math.sin(ang))
            for i, b in enumerate(tail):
                set_rot(arm_obj, b, 2.0 * math.sin(ang - i * 0.5), 0.0, 8.0 * math.sin(ang - i * 0.6))
            for i, b in enumerate(l_arm):
                set_rot(arm_obj, b, 3.0 * math.sin(ang + i * 0.3), 0.0, 3.5 * breath)
            for i, b in enumerate(r_arm):
                set_rot(arm_obj, b, -3.0 * math.sin(ang + i * 0.3), 0.0, -3.5 * breath)
            flap_amp = 18.0 if archetype == "winged_avian" else 7.5
            for i, b in enumerate(l_wing):
                set_rot(arm_obj, b, 0.0, flap_amp * math.sin(ang - i * 0.35), 2.0 * breath)
            for i, b in enumerate(r_wing):
                set_rot(arm_obj, b, 0.0, -flap_amp * math.sin(ang - i * 0.35), -2.0 * breath)
            for i, b in enumerate(tendrils):
                set_rot(arm_obj, b, 9.0 * math.sin(ang + i * 0.9), 6.0 * math.cos(ang + i * 0.7), 7.0 * math.sin(ang + i * 1.1))

        elif clip_name == "Walk":
            s = math.sin(ang)
            c = math.cos(ang)
            double_bounce = abs(math.sin(ang))
            if root_name:
                lift = 0.06 * s if archetype == "winged_avian" else 0.032 * double_bounce
                add_loc(arm_obj, root_name, 0.0, 0.0, lift)
                set_rot(arm_obj, root_name, 4.0 + 3.0 * c, 2.5 * s, 3.5 * s)
            if archetype == "serpent":
                for i, b in enumerate(spine + tail):
                    phase = ang - i * 0.75
                    set_rot(arm_obj, b, 2.5 * math.cos(phase), 0.0, 18.0 * math.sin(phase))
                for b in head:
                    set_rot(arm_obj, b, 3.0, 0.0, -10.0 * s)
            elif archetype == "arachnid_insect":
                for i, b in enumerate(l_leg):
                    sign = 1.0 if (i % 2 == 0) else -1.0
                    set_rot(arm_obj, b, 18.0 * sign * s, 10.0 * sign * c, 12.0 * sign * s)
                for i, b in enumerate(r_leg):
                    sign = -1.0 if (i % 2 == 0) else 1.0
                    set_rot(arm_obj, b, 18.0 * sign * s, -10.0 * sign * c, 12.0 * sign * s)
                for b in spine:
                    set_rot(arm_obj, b, 2.0 * c, 0.0, 3.0 * s)
            else:
                for i, b in enumerate(spine):
                    set_rot(arm_obj, b, 3.5 * double_bounce, 0.0, -4.5 * s / max(1, len(spine)))
                for b in head:
                    set_rot(arm_obj, b, -3.0 * double_bounce, 0.0, 4.0 * s)
                for i, b in enumerate(l_leg):
                    alt = 1.0 if (archetype != "quadruped" or i % 2 == 0) else -1.0
                    set_rot(arm_obj, b, 26.0 * alt * s, 0.0, 0.0)
                for i, b in enumerate(r_leg):
                    alt = -1.0 if (archetype != "quadruped" or i % 2 == 0) else 1.0
                    set_rot(arm_obj, b, 26.0 * alt * s, 0.0, 0.0)
                for i, b in enumerate(l_arm):
                    set_rot(arm_obj, b, -22.0 * s, 0.0, 3.0)
                for i, b in enumerate(r_arm):
                    set_rot(arm_obj, b, 22.0 * s, 0.0, -3.0)
                w_amp = 32.0 if archetype in ("winged_avian", "winged_dragon") else 18.0
                for i, b in enumerate(l_wing):
                    set_rot(arm_obj, b, 6.0 * c, w_amp * math.sin(ang - i * 0.4), 0.0)
                for i, b in enumerate(r_wing):
                    set_rot(arm_obj, b, 6.0 * c, -w_amp * math.sin(ang - i * 0.4), 0.0)
                for i, b in enumerate(tail):
                    set_rot(arm_obj, b, 4.0 * c, 0.0, 14.0 * math.sin(ang - i * 0.55))
                for i, b in enumerate(tendrils):
                    set_rot(arm_obj, b, 16.0 * math.sin(ang + i * 0.8), 10.0 * math.cos(ang + i * 0.6), 14.0 * math.sin(ang + i))

        elif clip_name == "Attack":
            # Wind-up (0..0.35) -> Strike lunge (0.35..0.60) -> Follow-through/recover (0.60..1.0)
            if t < 0.35:
                k = math.sin((t / 0.35) * (math.pi * 0.5))
                wind, strike = k, 0.0
            elif t < 0.62:
                u = (t - 0.35) / 0.27
                wind = 1.0 - u
                strike = math.sin(u * math.pi * 0.5)
            else:
                u = (t - 0.62) / 0.38
                wind = 0.0
                strike = math.cos(u * math.pi * 0.5)

            if root_name:
                add_loc(arm_obj, root_name, 0.0, -0.14 * strike + 0.06 * wind, 0.04 * wind - 0.03 * strike)
                set_rot(arm_obj, root_name, -10.0 * wind + 16.0 * strike, 0.0, -10.0 * wind + 14.0 * strike)
            for b in spine:
                set_rot(arm_obj, b, (-14.0 * wind + 22.0 * strike) / max(1, len(spine)), 0.0, (-12.0 * wind + 16.0 * strike) / max(1, len(spine)))
            for b in head:
                set_rot(arm_obj, b, -12.0 * wind + 20.0 * strike, 0.0, 0.0)
            for b in r_arm:
                set_rot(arm_obj, b, -52.0 * wind + 48.0 * strike, 0.0, -18.0 * wind + 12.0 * strike)
            for b in l_arm:
                set_rot(arm_obj, b, 12.0 * wind - 22.0 * strike, 0.0, 14.0 * strike)
            for b in l_wing:
                set_rot(arm_obj, b, -12.0 * wind + 14.0 * strike, -26.0 * wind + 32.0 * strike, 0.0)
            for b in r_wing:
                set_rot(arm_obj, b, -12.0 * wind + 14.0 * strike, 26.0 * wind - 32.0 * strike, 0.0)
            for i, b in enumerate(tendrils):
                set_rot(arm_obj, b, -22.0 * wind + 38.0 * strike, 0.0, 10.0 * math.sin(i + strike * 3.0))

        elif clip_name == "Hit":
            imp = math.sin(t * math.pi)
            if root_name:
                add_loc(arm_obj, root_name, 0.0, 0.10 * imp, -0.03 * imp)
                set_rot(arm_obj, root_name, -14.0 * imp, 5.0 * imp, -8.0 * imp)
            for b in spine:
                set_rot(arm_obj, b, -16.0 * imp / max(1, len(spine)), 0.0, -8.0 * imp / max(1, len(spine)))
            for b in head:
                set_rot(arm_obj, b, -22.0 * imp, 0.0, 12.0 * imp)
            for b in l_arm + l_wing:
                set_rot(arm_obj, b, -18.0 * imp, -15.0 * imp, 18.0 * imp)
            for b in r_arm + r_wing:
                set_rot(arm_obj, b, -18.0 * imp, 15.0 * imp, -18.0 * imp)
            for b in tendrils:
                set_rot(arm_obj, b, -20.0 * imp, 0.0, 12.0 * imp)

        elif clip_name == "Death":
            # Smooth S-curve topple onto ground
            fall = t * t * (3.0 - 2.0 * t)
            if root_name:
                add_loc(arm_obj, root_name, 0.0, 0.18 * fall, -0.38 * fall)
                set_rot(arm_obj, root_name, -82.0 * fall, 14.0 * fall, 10.0 * fall)
            for b in spine:
                set_rot(arm_obj, b, -18.0 * fall / max(1, len(spine)), 0.0, 6.0 * fall / max(1, len(spine)))
            for b in head:
                set_rot(arm_obj, b, -25.0 * fall, 15.0 * fall, 12.0 * fall)
            for b in l_arm + l_wing:
                set_rot(arm_obj, b, -30.0 * fall, 24.0 * fall, 32.0 * fall)
            for b in r_arm + r_wing:
                set_rot(arm_obj, b, -25.0 * fall, -24.0 * fall, -28.0 * fall)
            for b in l_leg + r_leg:
                set_rot(arm_obj, b, 24.0 * fall, 0.0, 0.0)
            for b in tendrils:
                set_rot(arm_obj, b, 35.0 * fall, 0.0, 0.0)

        key_pose_bones(arm_obj, f)

    # Set smooth interpolation on all curves (compatible with both Blender 4.x and Blender 5.0+ Slotted Actions)
    action_slot = getattr(arm_obj.animation_data, "action_slot", None)
    fcurves = None
    if hasattr(act, "fcurves"):
        fcurves = act.fcurves
    elif action_slot is not None:
        try:
            from bpy_extras import anim_utils

            cb = anim_utils.action_get_channelbag_for_slot(act, action_slot)
            if cb is not None:
                fcurves = cb.fcurves
        except Exception:
            fcurves = None
    if fcurves:
        for fc in fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"

    # Push to NLA track so glTF exporter writes all 5 named animations into one GLB
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = clip_name
    strip = track.strips.new(clip_name, 1, act)
    if action_slot is not None and hasattr(strip, "action_slot"):
        try:
            strip.action_slot = action_slot
        except Exception:
            pass
    strip.action_frame_start = 1
    strip.action_frame_end = n_frames
    arm_obj.animation_data.action = None
    return act


def process_asset(entry: dict, repo_root: Path, max_tris: int, force: bool) -> str:
    out_glb = repo_root / entry["mesh_output"]
    if not force and out_glb.is_file() and out_glb.stat().st_size > 16384:
        return "skipped"

    is_creature = entry["category"] == "creature"
    rigged_src = repo_root / entry["rigged_mesh_output"] if entry.get("rigged_mesh_output") else None
    textured_src = repo_root / "assets" / "hyperreal" / "work" / "textured" / f"{entry['category']}s" / f"{entry['id']}.glb"

    use_rigged = bool(is_creature and rigged_src and rigged_src.is_file() and rigged_src.stat().st_size > 16384)
    src_glb = rigged_src if use_rigged else textured_src
    if not src_glb.is_file():
        return "missing_input"

    clear_scene()
    bpy.context.scene.render.fps = 24

    bpy.ops.import_scene.gltf(filepath=str(src_glb))
    all_objs = list(bpy.context.scene.objects)
    mesh_objs = [o for o in all_objs if o.type == "MESH"]
    arm_objs = [o for o in all_objs if o.type == "ARMATURE"]
    if not mesh_objs:
        return "empty_mesh"

    # Normalize scale/grounding (creatures match exact manifest target_height_cm;
    # items match exact procedural item bounding span so weapons fit first-person hands and loot tiles)
    if is_creature:
        target_h = float(entry.get("target_height_cm", 170.0)) / 100.0
        normalize_transform(all_objs, mesh_objs, target_height_m=target_h, ground_to_zero=True)
    else:
        target_span = float(entry.get("target_span_m", 0.55))
        normalize_transform(all_objs, mesh_objs, target_max_span_m=target_span, ground_to_zero=True)

    # Decimate overly dense static meshes (keep rigged meshes untouched to protect skin weights)
    if not arm_objs:
        maybe_decimate_meshes(mesh_objs, max_tris=max_tris)

    baked_clips = 0
    if arm_objs and is_creature:
        arm_obj = arm_objs[0]
        archetype = entry.get("motion_archetype", "biped")
        groups = classify_bones(arm_obj, archetype)
        for clip_name, n_frames, cyclic in (
            ("Idle", 60, True),
            ("Walk", 24, True),
            ("Attack", 18, False),
            ("Hit", 12, False),
            ("Death", 28, False),
        ):
            build_action(arm_obj, groups, archetype, clip_name, n_frames, cyclic)
            baked_clips += 1
        reset_pose(arm_obj)

    out_glb.parent.mkdir(parents=True, exist_ok=True)
    export_kwargs = dict(
        filepath=str(out_glb),
        export_format="GLB",
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_animations=bool(baked_clips > 0),
    )
    try:
        bpy.ops.export_scene.gltf(**export_kwargs, export_animation_mode="NLA_TRACKS")
    except TypeError:
        bpy.ops.export_scene.gltf(**export_kwargs, export_nla_strips=bool(baked_clips > 0))

    return f"rigged+5anims" if baked_clips > 0 else "static_pbr"


def main() -> int:
    args = parse_args()
    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))

    tier_order = {"dl0_10": 1, "dl11_25": 2, "dl26_50": 3, "dl51_100": 4, "all": 99}
    max_rank = tier_order[args.tier]
    id_set = set(args.ids or [])

    selected = []
    for a in catalog["assets"]:
        if id_set and a["id"] not in id_set:
            continue
        if args.category != "all" and a["category"] != args.category:
            continue
        if args.tier != "all" and tier_order.get(a.get("tier", "dl51_100"), 4) > max_rank:
            continue
        selected.append(a)

    print(f"[Stage 3 - Blender] Processing {len(selected)} assets...")
    counts = {"rigged+5anims": 0, "static_pbr": 0, "skipped": 0, "missing_input": 0, "empty_mesh": 0, "error": 0}
    for idx, entry in enumerate(selected, start=1):
        try:
            res = process_asset(entry, args.repo_root, args.max_tris, args.force)
            counts[res] = counts.get(res, 0) + 1
            if res not in ("skipped", "missing_input"):
                print(f"[Stage 3] ({idx}/{len(selected)}) {entry['id']} -> {res} ({entry['mesh_output']})")
        except Exception as exc:
            counts["error"] += 1
            print(f"[Stage 3] ERROR on {entry['id']}: {exc}", file=sys.stderr)

    print(f"[Stage 3 - Blender] Summary: {counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

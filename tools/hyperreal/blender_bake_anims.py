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
    ap.add_argument("--no-auto-rig", action="store_true", help="Disable Blender mesh-adaptive auto-rigging fallback")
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

        # Explicit name hints if present (Adaptive Blender rig / Mixamo / Rigify / UniRig)
        if any(k in lname for k in ("wing", "feather")):
            (groups["left_wing"] if ("_l" in lname or nx < 0) else groups["right_wing"]).append(b.name)
            continue
        if any(k in lname for k in ("head", "neck", "jaw")):
            groups["head"].append(b.name)
            continue
        if "tail" in lname:
            groups["tail"].append(b.name)
            continue
        if "tendril" in lname:
            groups["tendrils"].append(b.name)
            continue
        if any(k in lname for k in ("upperarm", "forearm", "arm")):
            (groups["left_arm"] if ("_l" in lname or nx < 0) else groups["right_arm"]).append(b.name)
            continue
        if any(k in lname for k in ("thigh", "shin", "leg_")):
            (groups["left_leg"] if ("_l" in lname or "fl_" in lname or "bl_" in lname or nx < 0) else groups["right_leg"]).append(b.name)
            continue
        if any(k in lname for k in ("spine", "chest")):
            groups["spine"].append(b.name)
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


def apply_mesh_transforms(mesh_objs) -> None:
    """Bake object location/rotation/scale into mesh vertices so local coordinates equal
    exact normalized world meters before adaptive armature fitting & skinning."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in mesh_objs:
        if o.type == "MESH":
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
    try:
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    except Exception:
        pass
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.update()


def build_adaptive_armature(mesh_objs, archetype: str):
    """Build an anatomical hierarchical skeleton fitted directly to the mesh's actual
    3D vertex cloud for any Angband creature motion archetype (zero CUDA dependencies)."""
    import numpy as np

    verts_list = []
    for o in mesh_objs:
        if o.type != "MESH" or not o.data.vertices:
            continue
        mat = o.matrix_world
        pts = np.array([tuple(mat @ v.co) for v in o.data.vertices], dtype=np.float32)
        verts_list.append(pts)
    if not verts_list:
        return None
    pts = np.vstack(verts_list)

    min_x, min_y, min_z = float(pts[:, 0].min()), float(pts[:, 1].min()), float(pts[:, 2].min())
    max_x, max_y, max_z = float(pts[:, 0].max()), float(pts[:, 1].max()), float(pts[:, 2].max())
    sx = max(max_x - min_x, 0.1)
    sy = max(max_y - min_y, 0.1)
    sz = max(max_z - min_z, 0.1)
    cx = 0.5 * (min_x + max_x)
    cy = 0.5 * (min_y + max_y)

    def slice_stats(z0f: float, z1f: float):
        lo = min_z + z0f * sz
        hi = min_z + z1f * sz
        m = (pts[:, 2] >= lo) & (pts[:, 2] <= hi)
        sub = pts[m] if m.sum() >= 12 else pts
        return (
            float(np.percentile(sub[:, 0], 4)),
            float(np.percentile(sub[:, 0], 96)),
            float(np.percentile(sub[:, 1], 4)),
            float(np.percentile(sub[:, 1], 96)),
            float(np.median(sub[:, 1])),
        )

    arm_data = bpy.data.armatures.new("ABFP_ArmatureData")
    arm_obj = bpy.data.objects.new("ABFP_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name: str, head, tail, parent_name: str | None = None, connect: bool = False):
        b = eb.new(name)
        hv = Vector(head)
        tv = Vector(tail)
        if (tv - hv).length < 0.02:
            tv = hv + Vector((0.0, 0.0, 0.04))
        b.head = hv
        b.tail = tv
        if parent_name and parent_name in eb:
            b.parent = eb[parent_name]
            b.use_connect = connect
        return b

    u_x0, u_x1, u_y0, u_y1, u_ym = slice_stats(0.55, 0.90)
    l_x0, l_x1, l_y0, l_y1, l_ym = slice_stats(0.05, 0.48)
    h_x0, h_x1, h_y0, h_y1, h_ym = slice_stats(0.75, 0.98)

    if archetype in ("biped", "winged_biped"):
        z_pelvis = min_z + 0.48 * sz
        z_chest = min_z + 0.75 * sz
        z_neck = min_z + 0.84 * sz
        z_head = min_z + 0.97 * sz
        add_bone("Root", (cx, cy, z_pelvis), (cx, cy, min_z + 0.57 * sz))
        add_bone("Spine", (cx, cy, min_z + 0.57 * sz), (cx, u_ym, z_chest), "Root", True)
        add_bone("Chest", (cx, u_ym, z_chest), (cx, h_ym, z_neck), "Spine", True)
        add_bone("Head", (cx, h_ym, z_neck), (cx, h_ym, z_head), "Chest", True)

        arm_reach_l = max(abs(cx - u_x0), 0.22 * sx)
        arm_reach_r = max(abs(u_x1 - cx), 0.22 * sx)
        sh_x = 0.14 * min(sx, sz)
        add_bone("UpperArm_L", (cx - sh_x, u_ym, z_chest), (cx - min(arm_reach_l * 0.62, 0.34 * sz), u_ym, min_z + 0.62 * sz), "Chest")
        add_bone("Forearm_L", (cx - min(arm_reach_l * 0.62, 0.34 * sz), u_ym, min_z + 0.62 * sz), (cx - min(arm_reach_l * 0.92, 0.48 * sz), u_ym, min_z + 0.46 * sz), "UpperArm_L", True)
        add_bone("UpperArm_R", (cx + sh_x, u_ym, z_chest), (cx + min(arm_reach_r * 0.62, 0.34 * sz), u_ym, min_z + 0.62 * sz), "Chest")
        add_bone("Forearm_R", (cx + min(arm_reach_r * 0.62, 0.34 * sz), u_ym, min_z + 0.62 * sz), (cx + min(arm_reach_r * 0.92, 0.48 * sz), u_ym, min_z + 0.46 * sz), "UpperArm_R", True)

        hip_x = max(0.08 * sz, min(0.28 * (l_x1 - l_x0), 0.18 * sz))
        add_bone("Thigh_L", (cx - hip_x, l_ym, z_pelvis), (cx - hip_x, l_ym, min_z + 0.24 * sz), "Root")
        add_bone("Shin_L", (cx - hip_x, l_ym, min_z + 0.24 * sz), (cx - hip_x, l_ym, min_z + 0.03 * sz), "Thigh_L", True)
        add_bone("Thigh_R", (cx + hip_x, l_ym, z_pelvis), (cx + hip_x, l_ym, min_z + 0.24 * sz), "Root")
        add_bone("Shin_R", (cx + hip_x, l_ym, min_z + 0.24 * sz), (cx + hip_x, l_ym, min_z + 0.03 * sz), "Thigh_R", True)

        if archetype == "winged_biped":
            wy = u_ym + 0.14 * sy
            add_bone("Wing_L_1", (cx - sh_x, wy, z_chest), (cx - 0.52 * abs(cx - u_x0), wy + 0.08 * sy, min_z + 0.84 * sz), "Chest")
            add_bone("Wing_L_2", (cx - 0.52 * abs(cx - u_x0), wy + 0.08 * sy, min_z + 0.84 * sz), (u_x0, wy + 0.10 * sy, min_z + 0.72 * sz), "Wing_L_1", True)
            add_bone("Wing_R_1", (cx + sh_x, wy, z_chest), (cx + 0.52 * abs(u_x1 - cx), wy + 0.08 * sy, min_z + 0.84 * sz), "Chest")
            add_bone("Wing_R_2", (cx + 0.52 * abs(u_x1 - cx), wy + 0.08 * sy, min_z + 0.84 * sz), (u_x1, wy + 0.10 * sy, min_z + 0.72 * sz), "Wing_R_1", True)

    elif archetype in ("quadruped", "winged_dragon"):
        z_body = min_z + (0.44 if archetype == "winged_dragon" else 0.50) * sz
        add_bone("Root", (cx, cy, z_body), (cx, cy - 0.12 * sy, z_body + 0.04 * sz))
        add_bone("Spine_Front", (cx, cy - 0.12 * sy, z_body + 0.04 * sz), (cx, min_y + 0.25 * sy, min_z + 0.62 * sz), "Root", True)
        add_bone("Neck", (cx, min_y + 0.25 * sy, min_z + 0.62 * sz), (cx, h_y0 + 0.12 * sy, min_z + 0.78 * sz), "Spine_Front", True)
        add_bone("Head", (cx, h_y0 + 0.12 * sy, min_z + 0.78 * sz), (cx, h_y0, min_z + 0.86 * sz), "Neck", True)

        add_bone("Tail_1", (cx, cy + 0.08 * sy, z_body), (cx, cy + 0.26 * sy, min_z + 0.36 * sz), "Root")
        add_bone("Tail_2", (cx, cy + 0.26 * sy, min_z + 0.36 * sz), (cx, max_y - 0.12 * sy, min_z + 0.28 * sz), "Tail_1", True)
        add_bone("Tail_3", (cx, max_y - 0.12 * sy, min_z + 0.28 * sz), (cx, max_y, min_z + 0.24 * sz), "Tail_2", True)

        leg_x = max(0.08 * sz, min(0.32 * (l_x1 - l_x0), 0.24 * sx))
        yf = min_y + 0.26 * sy
        yb = max_y - 0.28 * sy
        for side, sgn in (("L", -1.0), ("R", 1.0)):
            add_bone(f"Leg_F{side}_1", (cx + sgn * leg_x, yf, z_body), (cx + sgn * leg_x, yf, min_z + 0.22 * sz), "Spine_Front")
            add_bone(f"Leg_F{side}_2", (cx + sgn * leg_x, yf, min_z + 0.22 * sz), (cx + sgn * leg_x, yf, min_z + 0.02 * sz), f"Leg_F{side}_1", True)
            add_bone(f"Leg_B{side}_1", (cx + sgn * leg_x, yb, z_body), (cx + sgn * leg_x, yb, min_z + 0.22 * sz), "Root")
            add_bone(f"Leg_B{side}_2", (cx + sgn * leg_x, yb, min_z + 0.22 * sz), (cx + sgn * leg_x, yb, min_z + 0.02 * sz), f"Leg_B{side}_1", True)

        if archetype == "winged_dragon":
            w_root_x = 0.08 * sx
            add_bone("Wing_L_1", (cx - w_root_x, cy, min_z + 0.56 * sz), (cx - 0.38 * abs(cx - u_x0), cy + 0.05 * sy, min_z + 0.80 * sz), "Spine_Front")
            add_bone("Wing_L_2", (cx - 0.38 * abs(cx - u_x0), cy + 0.05 * sy, min_z + 0.80 * sz), (cx - 0.72 * abs(cx - u_x0), cy + 0.08 * sy, min_z + 0.86 * sz), "Wing_L_1", True)
            add_bone("Wing_L_3", (cx - 0.72 * abs(cx - u_x0), cy + 0.08 * sy, min_z + 0.86 * sz), (u_x0, cy + 0.06 * sy, min_z + 0.70 * sz), "Wing_L_2", True)

            add_bone("Wing_R_1", (cx + w_root_x, cy, min_z + 0.56 * sz), (cx + 0.38 * abs(u_x1 - cx), cy + 0.05 * sy, min_z + 0.80 * sz), "Spine_Front")
            add_bone("Wing_R_2", (cx + 0.38 * abs(u_x1 - cx), cy + 0.05 * sy, min_z + 0.80 * sz), (cx + 0.72 * abs(u_x1 - cx), cy + 0.08 * sy, min_z + 0.86 * sz), "Wing_R_1", True)
            add_bone("Wing_R_3", (cx + 0.72 * abs(u_x1 - cx), cy + 0.08 * sy, min_z + 0.86 * sz), (u_x1, cy + 0.06 * sy, min_z + 0.70 * sz), "Wing_R_2", True)

    elif archetype == "winged_avian":
        z_mid = min_z + 0.52 * sz
        add_bone("Root", (cx, cy, z_mid), (cx, cy - 0.14 * sy, z_mid + 0.06 * sz))
        add_bone("Head", (cx, cy - 0.14 * sy, z_mid + 0.06 * sz), (cx, min_y + 0.08 * sy, min_z + 0.74 * sz), "Root", True)
        add_bone("Tail_1", (cx, cy + 0.08 * sy, z_mid), (cx, max_y, min_z + 0.42 * sz), "Root")
        add_bone("Wing_L_1", (cx - 0.08 * sx, cy, z_mid + 0.04 * sz), (cx - 0.42 * abs(cx - min_x), cy, min_z + 0.68 * sz), "Root")
        add_bone("Wing_L_2", (cx - 0.42 * abs(cx - min_x), cy, min_z + 0.68 * sz), (min_x, cy + 0.04 * sy, min_z + 0.62 * sz), "Wing_L_1", True)
        add_bone("Wing_R_1", (cx + 0.08 * sx, cy, z_mid + 0.04 * sz), (cx + 0.42 * abs(max_x - cx), cy, min_z + 0.68 * sz), "Root")
        add_bone("Wing_R_2", (cx + 0.42 * abs(max_x - cx), cy, min_z + 0.68 * sz), (max_x, cy + 0.04 * sy, min_z + 0.62 * sz), "Wing_R_1", True)

    elif archetype == "serpent":
        prev = "Root"
        add_bone("Root", (cx, cy, min_z + 0.10 * sz), (cx, cy, min_z + 0.25 * sz))
        for i in range(1, 6):
            z0 = min_z + (0.10 + 0.15 * i) * sz
            z1 = min_z + (0.10 + 0.15 * (i + 1)) * sz
            bname = "Head" if i == 5 else f"Spine_{i}"
            add_bone(bname, (cx, cy, z0), (cx, cy - (0.08 * sy if i == 5 else 0.0), min(max_z, z1)), prev, True)
            prev = bname
        if sz > 1.3 * max(sx, sy):
            # Upright humanoid-torso Naga: add arms too
            z_sh = min_z + 0.72 * sz
            add_bone("UpperArm_L", (cx - 0.12 * sx, cy, z_sh), (u_x0, cy, z_sh - 0.12 * sz), "Spine_4")
            add_bone("UpperArm_R", (cx + 0.12 * sx, cy, z_sh), (u_x1, cy, z_sh - 0.12 * sz), "Spine_4")

    elif archetype == "arachnid_insect":
        z_mid = min_z + 0.42 * sz
        add_bone("Root", (cx, cy, z_mid), (cx, cy - 0.16 * sy, z_mid))
        add_bone("Head", (cx, cy - 0.16 * sy, z_mid), (cx, min_y + 0.06 * sy, z_mid + 0.04 * sz), "Root", True)
        add_bone("Tail_1", (cx, cy + 0.08 * sy, z_mid), (cx, max_y - 0.06 * sy, z_mid + 0.18 * sz), "Root")
        for idx in range(4):
            yf = min_y + (0.20 + 0.20 * idx) * sy
            for side, sgn, lim_x in (("L", -1.0, min_x), ("R", 1.0, max_x)):
                mid_x = cx + sgn * 0.28 * sx
                add_bone(f"Leg_{side}{idx}_1", (cx + sgn * 0.10 * sx, yf, z_mid), (mid_x, yf, z_mid + 0.10 * sz), "Root")
                add_bone(f"Leg_{side}{idx}_2", (mid_x, yf, z_mid + 0.10 * sz), (lim_x, yf, min_z + 0.02 * sz), f"Leg_{side}{idx}_1", True)

    else:
        # tentacle_multi (kraken, hydra, beholder, spirit)
        z_core = min_z + 0.50 * sz
        add_bone("Root", (cx, cy, z_core), (cx, cy, min_z + 0.68 * sz))
        add_bone("Spine", (cx, cy, min_z + 0.68 * sz), (cx, cy, min_z + 0.85 * sz), "Root", True)
        for i in range(6):
            ang = 2.0 * math.pi * i / 6.0
            dx = math.cos(ang)
            dy = math.sin(ang)
            p0 = (cx + dx * 0.14 * sx, cy + dy * 0.14 * sy, z_core)
            p1 = (cx + dx * 0.34 * sx, cy + dy * 0.34 * sy, min_z + 0.34 * sz)
            p2 = (cx + dx * 0.48 * sx, cy + dy * 0.48 * sy, min_z + 0.10 * sz)
            add_bone(f"Tendril_{i}_1", p0, p1, "Root")
            add_bone(f"Tendril_{i}_2", p1, p2, f"Tendril_{i}_1", True)

    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()
    return arm_obj


def assign_smooth_distance_weights(arm_obj, mesh_obj, max_influences: int = 4) -> None:
    """Fast vectorized segment-distance power-4 smooth bone weighting capped to 4 bones/vertex
    (UE5 GPU skinning optimal). Guarantees 100% of vertices deform smoothly even on raw meshes."""
    import numpy as np

    bones = list(arm_obj.data.bones)
    if not bones or not mesh_obj.data.vertices:
        return

    mesh_obj.vertex_groups.clear()
    vgroups = [mesh_obj.vertex_groups.new(name=b.name) for b in bones]

    arm_mat = arm_obj.matrix_world
    heads = np.array([tuple(arm_mat @ b.head_local) for b in bones], dtype=np.float32)  # (B, 3)
    tails = np.array([tuple(arm_mat @ b.tail_local) for b in bones], dtype=np.float32)  # (B, 3)
    segs = tails - heads
    seg_len2 = np.maximum((segs * segs).sum(axis=1), 1e-8)  # (B,)

    m_mat = mesh_obj.matrix_world
    verts = np.array([tuple(m_mat @ v.co) for v in mesh_obj.data.vertices], dtype=np.float32)  # (V, 3)

    # Compute exact point-to-bone-segment distances in chunks to stay memory-light
    n_verts = verts.shape[0]
    n_bones = len(bones)
    k = min(max_influences, n_bones)
    eps2 = max(1e-4, float(np.mean(seg_len2)) * 0.04)

    chunk = 4096
    for start in range(0, n_verts, chunk):
        end = min(n_verts, start + chunk)
        p = verts[start:end, None, :]  # (C, 1, 3)
        rel = p - heads[None, :, :]  # (C, B, 3)
        t = np.clip((rel * segs[None, :, :]).sum(axis=2) / seg_len2[None, :], 0.0, 1.0)  # (C, B)
        closest = heads[None, :, :] + t[:, :, None] * segs[None, :, :]
        diff = p - closest
        d2 = (diff * diff).sum(axis=2) + eps2  # (C, B)
        inv_w = 1.0 / (d2 * d2)  # power-4 smooth falloff

        if k < n_bones:
            top_idx = np.argpartition(-inv_w, k - 1, axis=1)[:, :k]
            top_w = np.take_along_axis(inv_w, top_idx, axis=1)
        else:
            top_idx = np.broadcast_to(np.arange(n_bones)[None, :], (end - start, n_bones))
            top_w = inv_w

        top_w = top_w / np.maximum(top_w.sum(axis=1, keepdims=True), 1e-12)
        for local_i in range(end - start):
            v_idx = start + local_i
            for j in range(k):
                w = float(top_w[local_i, j])
                if w > 1e-4:
                    vgroups[int(top_idx[local_i, j])].add([v_idx], w, "REPLACE")


def bind_meshes_to_armature(arm_obj, mesh_objs) -> None:
    """Bind meshes to the adaptive armature with Blender heat-diffusion weights, falling
    back seamlessly to vectorized inverse-distance smooth weights if heat solver skips any mesh."""
    for obj in mesh_objs:
        if obj.type != "MESH" or not obj.data.vertices:
            continue
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        arm_obj.select_set(True)
        bpy.context.view_layer.objects.active = arm_obj
        heat_ok = False
        try:
            bpy.ops.object.parent_set(type="ARMATURE_AUTO")
            # Verify >= 95% of vertices received non-zero bone weights
            weighted = sum(1 for v in obj.data.vertices if len(v.groups) > 0)
            heat_ok = (weighted >= int(0.95 * len(obj.data.vertices)))
        except Exception:
            heat_ok = False

        if not heat_ok:
            obj.parent = arm_obj
            has_arm_mod = any(m.type == "ARMATURE" for m in obj.modifiers)
            if not has_arm_mod:
                mod = obj.modifiers.new(name="Armature", type="ARMATURE")
                mod.object = arm_obj
            assign_smooth_distance_weights(arm_obj, obj, max_influences=4)


def process_asset(entry: dict, repo_root: Path, max_tris: int, force: bool, auto_rig: bool = True) -> str:
    out_glb = repo_root / entry["mesh_output"]
    if not force and out_glb.is_file() and out_glb.stat().st_size > 16384:
        return "skipped"

    is_creature = entry["category"] == "creature"
    wants_skeletal = is_creature and entry.get("rig_strategy") == "skeletal_unirig"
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

    # Decimate overly dense static meshes BEFORE rigging (keeps skin weights fast & UE5-friendly)
    if not arm_objs:
        maybe_decimate_meshes(mesh_objs, max_tris=max_tris)

    # Mesh-adaptive Blender auto-rigging when no external UniRig armature is present
    if wants_skeletal and not arm_objs and auto_rig:
        apply_mesh_transforms(mesh_objs)
        archetype = entry.get("motion_archetype", "biped")
        new_arm = build_adaptive_armature(mesh_objs, archetype)
        if new_arm is not None:
            bind_meshes_to_armature(new_arm, mesh_objs)
            arm_objs = [new_arm]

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

    return "rigged+5anims" if baked_clips > 0 else "static_pbr"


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
            res = process_asset(entry, args.repo_root, args.max_tris, args.force, auto_rig=not args.no_auto_rig)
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

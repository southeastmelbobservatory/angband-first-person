"""Unreal Engine 5.x Editor Python script for Angband: First Person.

Imports all CC0 assets from assets/raw/ (fetched by tools/fetch-assets.py),
builds PBR Materials from the Poly Haven 2K texture sets (Diffuse, DirectX Normal,
and ARM Ambient Occlusion / Roughness / Metallic), and populates
/Game/Data/DA_DungeonVisualCatalog (UABFPVisualCatalog).

Run inside Unreal Editor:
  Tools -> Execute Python Script -> <repo>/tools/import-assets-to-unreal.py

Or headless via UnrealEditor-Cmd.exe:
  UnrealEditor-Cmd.exe "<project>.uproject" -run=pythonscript -script="<repo>/tools/import-assets-to-unreal.py" -stdout -FullStdOutLogOutput -nop4 -unattended -nosplash
"""

import importlib.util
import json
import os
import re
import struct
import traceback
import zlib
from pathlib import Path

import unreal


def load_glb_merger_module(repo_root: Path):
    merger_path = repo_root / "tools" / "merge-kaykit-glb.py"
    if not merger_path.is_file():
        return None
    spec = importlib.util.spec_from_file_location("abfp_merge_kaykit", str(merger_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def find_repo_root() -> Path:
    env_root = os.environ.get("ABFP_REPO_ROOT")
    if env_root:
        p = Path(env_root).resolve()
        if (p / "assets" / "manifest.json").is_file():
            return p
    if "__file__" in globals():
        p = Path(__file__).resolve().parent.parent
        if (p / "assets" / "manifest.json").is_file():
            return p
    proj_dir = Path(unreal.Paths.project_dir()).resolve()
    for candidate in (proj_dir.parent, proj_dir):
        if (candidate / "assets" / "manifest.json").is_file():
            return candidate
    raise RuntimeError("Could not locate repo root containing assets/manifest.json (set ABFP_REPO_ROOT).")


def import_asset(source_file: Path, dest_path: str, asset_name: str = None, is_skeletal: bool = False) -> list:
    if not unreal.EditorAssetLibrary.does_directory_exist(dest_path):
        unreal.EditorAssetLibrary.make_directory(dest_path)

    task = unreal.AssetImportTask()
    task.filename = str(source_file)
    task.destination_path = dest_path
    if asset_name:
        task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = True

    ext = source_file.suffix.lower()
    if ext == ".fbx":
        opts = unreal.FbxImportUI()
        opts.import_mesh = True
        opts.import_textures = True
        opts.import_materials = True
        opts.import_as_skeletal = is_skeletal
        opts.import_animations = is_skeletal
        if is_skeletal:
            opts.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
            try:
                opts.skeletal_mesh_import_data.set_editor_property("import_meshes_in_bone_hierarchy", True)
            except Exception:
                pass
        else:
            opts.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
            opts.static_mesh_import_data.combine_meshes = True
        task.options = opts

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return list(task.imported_object_paths)


def find_asset_in_paths_or_folder(imported_paths: list, folder_path: str, asset_class, name_hint: str = ""):
    hint_lower = name_hint.lower()
    fallback = None

    # 1. Check directly returned imported object paths first (most reliable in headless commandlets).
    for obj_path in imported_paths or []:
        obj = unreal.EditorAssetLibrary.load_asset(obj_path)
        if isinstance(obj, asset_class):
            if not hint_lower or hint_lower in obj.get_name().lower():
                return obj
            if fallback is None:
                fallback = obj

    # 2. Fall back to listing all assets under the destination folder.
    if unreal.EditorAssetLibrary.does_directory_exist(folder_path):
        for asset_path in unreal.EditorAssetLibrary.list_assets(folder_path, recursive=True, include_folder=False):
            obj = unreal.EditorAssetLibrary.load_asset(asset_path)
            if isinstance(obj, asset_class):
                if not hint_lower or hint_lower in obj.get_name().lower():
                    return obj
                if fallback is None:
                    fallback = obj

    return fallback


def find_creature_anim_sequence(imported_paths: list, folder_path: str, include_terms, exclude_terms=()):
    """Find the best-matching AnimSequence asset for a rigged creature from its imported
    paths or destination folder, respecting ordered include priorities and exclusions."""
    anims = []
    seen = set()
    for obj_path in imported_paths or []:
        if obj_path in seen:
            continue
        seen.add(obj_path)
        obj = unreal.EditorAssetLibrary.load_asset(obj_path)
        if isinstance(obj, unreal.AnimSequence):
            anims.append(obj)
    if unreal.EditorAssetLibrary.does_directory_exist(folder_path):
        for asset_path in unreal.EditorAssetLibrary.list_assets(folder_path, recursive=True, include_folder=False):
            if asset_path in seen:
                continue
            seen.add(asset_path)
            obj = unreal.EditorAssetLibrary.load_asset(asset_path)
            if isinstance(obj, unreal.AnimSequence):
                anims.append(obj)
    if not anims:
        return None

    excl = tuple(e.lower() for e in exclude_terms)
    for term in include_terms:
        tl = term.lower()
        # Prefer exact suffix/token match before substring match
        best = None
        for anim in anims:
            nl = anim.get_name().lower()
            if any(bad in nl for bad in excl):
                continue
            if nl == tl or nl.endswith("_" + tl) or nl.endswith("." + tl) or nl.startswith(tl + "_"):
                return anim
            if tl in nl and best is None:
                best = anim
        if best is not None:
            return best
    return None


def connect_single_input(mel, from_node, from_pin: str, to_node) -> bool:
    for pin_name in ("", "Input"):
        try:
            if mel.connect_material_expressions(from_node, from_pin, to_node, pin_name):
                return True
        except Exception:
            continue
    return False


def connect_uv_to_sampler(mel, uv_node, sampler_node):
    for pin_name in ("UVs", "Coordinates"):
        try:
            if mel.connect_material_expressions(uv_node, "", sampler_node, pin_name):
                return True
        except Exception:
            continue
    return False


def connect_rgb_to_property(mel, from_node, mat_prop, label=""):
    """Connect a TextureSample/TextureSampleParameter2D RGB output to a material property.
    In UE 5.x, TextureSample output 0 (RGB) is named '' (NAME_None), not 'RGB'."""
    for out_pin in ("", "RGBA", "RGB"):
        try:
            if mel.connect_material_property(from_node, out_pin, mat_prop):
                return True
        except Exception:
            continue
    unreal.log_warning(f"[ABFP] Failed connecting {label} output pin to {mat_prop}")
    return False


def write_solid_rgba_png(path: Path, width: int, height: int, rgba=(255, 255, 255, 255)) -> None:
    """Write a minimal valid RGBA8 PNG using stdlib zlib (zero external dependencies)."""
    def _chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw_rows = b"".join(b"\x00" + bytes(rgba) * width for _ in range(height))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(raw_rows, 9))
        + _chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png_bytes)


def ensure_default_lightfield_texture(raw_root: Path):
    """Create and import a tiny 4x4 linear white mask texture used as the default parameter value
    for ABFP_LightField on dungeon materials so SM5/TC_Masks validation succeeds cleanly."""
    tex_folder = "/Game/Assets/Materials/Textures"
    tex_name = "T_ABFP_DefaultLightField"
    png_path = raw_root / "terrain" / "_abfp_default_lightfield.png"
    try:
        write_solid_rgba_png(png_path, 4, 4, (255, 255, 255, 255))
        paths = import_asset(png_path, tex_folder, asset_name=tex_name)
        tex = find_asset_in_paths_or_folder(paths, tex_folder, unreal.Texture2D, tex_name)
        if isinstance(tex, unreal.Texture2D):
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
            tex.set_editor_property("srgb", False)
            unreal.EditorAssetLibrary.save_loaded_asset(tex)
            return tex
    except Exception as exc:
        unreal.log_warning(f"[ABFP] Could not create {tex_name}: {exc}")
    return None


def wire_world_light_field(
    mel,
    mat,
    color_node,
    color_pin: str,
    default_lf_tex,
    label: str = "",
    wire_specular: bool = True,
) -> bool:
    """Modulate a dungeon/terrain material's BaseColor (and optionally Specular) using the
    runtime 64x64 bilinear world-space light/visibility field (ABFP_LightField) driven by
    ABFPDungeonActor. Keeps materials 100% Opaque (bright-green Shader Complexity) and defaults
    ABFP_UseLightField=0.0 so asset thumbnails stay full-bright."""
    if not default_lf_tex or not color_node:
        return False
    try:
        use_lf = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, 120, -620)
        use_lf.set_editor_property("parameter_name", "ABFP_UseLightField")
        use_lf.set_editor_property("default_value", 0.0)

        bounds_p = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -780, -760)
        bounds_p.set_editor_property("parameter_name", "ABFP_LightBounds")
        bounds_p.set_editor_property("default_value", unreal.LinearColor(0.0, 0.0, 1.0 / 12800.0, 1.0))

        shadow_tint = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -260, -820)
        shadow_tint.set_editor_property("parameter_name", "ABFP_ShadowTint")
        shadow_tint.set_editor_property("default_value", unreal.LinearColor(0.76, 0.86, 1.15, 1.0))

        world_pos = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -780, -960)
        wp_xy = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -580, -960)
        wp_xy.set_editor_property("r", True)
        wp_xy.set_editor_property("g", True)
        wp_xy.set_editor_property("b", False)
        wp_xy.set_editor_property("a", False)
        connect_single_input(mel, world_pos, "", wp_xy)

        origin_uv = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -580, -820)
        origin_uv.set_editor_property("r", True)
        origin_uv.set_editor_property("g", True)
        origin_uv.set_editor_property("b", False)
        origin_uv.set_editor_property("a", False)
        connect_single_input(mel, bounds_p, "", origin_uv)

        uv_scale = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -580, -700)
        uv_scale.set_editor_property("r", False)
        uv_scale.set_editor_property("g", False)
        uv_scale.set_editor_property("b", True)
        uv_scale.set_editor_property("a", False)
        connect_single_input(mel, bounds_p, "", uv_scale)

        wp_scaled = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -400, -900)
        mel.connect_material_expressions(wp_xy, "", wp_scaled, "A")
        mel.connect_material_expressions(uv_scale, "", wp_scaled, "B")

        lf_uv = mel.create_material_expression(mat, unreal.MaterialExpressionSubtract, -240, -900)
        mel.connect_material_expressions(wp_scaled, "", lf_uv, "A")
        mel.connect_material_expressions(origin_uv, "", lf_uv, "B")

        lf_sample = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -60, -900)
        lf_sample.set_editor_property("parameter_name", "ABFP_LightField")
        lf_sample.texture = default_lf_tex
        lf_sample.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
        connect_uv_to_sampler(mel, lf_uv, lf_sample)

        # Smooth nonlinear toe: LightMul = L * (0.22 + 0.78 * L)
        c_slope = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, 120, -980)
        c_slope.set_editor_property("r", 0.78)
        c_bias = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, 240, -980)
        c_bias.set_editor_property("r", 0.22)

        l_scaled = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 240, -900)
        mel.connect_material_expressions(lf_sample, "R", l_scaled, "A")
        mel.connect_material_expressions(c_slope, "", l_scaled, "B")

        l_term = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, 360, -900)
        mel.connect_material_expressions(l_scaled, "", l_term, "A")
        mel.connect_material_expressions(c_bias, "", l_term, "B")

        light_mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 480, -900)
        mel.connect_material_expressions(lf_sample, "R", light_mul, "A")
        mel.connect_material_expressions(l_term, "", light_mul, "B")

        white_c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, 120, -760)
        white_c.set_editor_property("constant", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))

        tint_lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 320, -760)
        mel.connect_material_expressions(shadow_tint, "", tint_lerp, "A")
        mel.connect_material_expressions(white_c, "", tint_lerp, "B")
        mel.connect_material_expressions(lf_sample, "G", tint_lerp, "Alpha")

        field_rgb = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 600, -780)
        mel.connect_material_expressions(tint_lerp, "", field_rgb, "A")
        mel.connect_material_expressions(light_mul, "", field_rgb, "B")

        # Ultra-cheap world-space macro stone variation (+-7% organic weathering wave over ~5 tiles,
        # zero extra texture fetches so Shader Complexity stays bright green).
        varied_rgb = field_rgb
        try:
            macro_freq = mel.create_material_expression(mat, unreal.MaterialExpressionConstant2Vector, -400, -1080)
            macro_freq.set_editor_property("r", 0.00055)
            macro_freq.set_editor_property("g", 0.00037)
            macro_dot = mel.create_material_expression(mat, unreal.MaterialExpressionDotProduct, -200, -1080)
            mel.connect_material_expressions(wp_xy, "", macro_dot, "A")
            mel.connect_material_expressions(macro_freq, "", macro_dot, "B")
            macro_sin = mel.create_material_expression(mat, unreal.MaterialExpressionSine, -20, -1080)
            connect_single_input(mel, macro_dot, "", macro_sin)
            macro_amp = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, 120, -1120)
            macro_amp.set_editor_property("r", 0.07)
            macro_bias = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, 260, -1120)
            macro_bias.set_editor_property("r", 0.96)
            macro_sc = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 260, -1060)
            mel.connect_material_expressions(macro_sin, "", macro_sc, "A")
            mel.connect_material_expressions(macro_amp, "", macro_sc, "B")
            macro_val = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, 420, -1060)
            mel.connect_material_expressions(macro_sc, "", macro_val, "A")
            mel.connect_material_expressions(macro_bias, "", macro_val, "B")
            macro_mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 660, -900)
            mel.connect_material_expressions(field_rgb, "", macro_mul, "A")
            mel.connect_material_expressions(macro_val, "", macro_mul, "B")
            varied_rgb = macro_mul
        except Exception:
            varied_rgb = field_rgb

        gated_mul = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 740, -640)
        mel.connect_material_expressions(white_c, "", gated_mul, "A")
        mel.connect_material_expressions(varied_rgb, "", gated_mul, "B")
        mel.connect_material_expressions(use_lf, "", gated_mul, "Alpha")

        final_base = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 880, -320)
        if not (
            mel.connect_material_expressions(color_node, color_pin, final_base, "A")
            and mel.connect_material_expressions(gated_mul, "", final_base, "B")
            and mel.connect_material_property(final_base, "", unreal.MaterialProperty.MP_BASE_COLOR)
        ):
            return False

        if wire_specular:
            spec_k = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, 120, -500)
            spec_k.set_editor_property("r", 1.6)
            spec_r = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 260, -500)
            mel.connect_material_expressions(lf_sample, "R", spec_r, "A")
            mel.connect_material_expressions(spec_k, "", spec_r, "B")
            spec_sat = mel.create_material_expression(mat, unreal.MaterialExpressionSaturate, 400, -500)
            connect_single_input(mel, spec_r, "", spec_sat)
            spec_half = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, 400, -420)
            spec_half.set_editor_property("r", 0.5)
            spec_scaled = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 560, -480)
            mel.connect_material_expressions(spec_sat, "", spec_scaled, "A")
            mel.connect_material_expressions(spec_half, "", spec_scaled, "B")
            final_spec = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 720, -460)
            mel.connect_material_expressions(spec_half, "", final_spec, "A")
            mel.connect_material_expressions(spec_scaled, "", final_spec, "B")
            mel.connect_material_expressions(use_lf, "", final_spec, "Alpha")
            mel.connect_material_property(final_spec, "", unreal.MaterialProperty.MP_SPECULAR)

        return True
    except Exception as exc:
        unreal.log_warning(f"[ABFP] World light-field node fallback on {label}: {exc}")
        return False


def build_pbr_material(
    mat_name: str,
    tex_dir: Path,
    unreal_tex_folder: str,
    unreal_mat_folder: str,
    uv_tiling: float = 2.0,
    default_lf_tex=None,
):
    """Import Poly Haven 2K Diffuse, DirectX Normal, and ARM maps and wire a UE PBR Material."""
    diff_file = next(tex_dir.glob("*_diff_*"), None)
    nor_file = next(tex_dir.glob("*_nor_dx_*"), None)
    arm_file = next(tex_dir.glob("*_arm_*"), None)

    diff_tex = None
    nor_tex = None
    arm_tex = None

    if diff_file:
        paths = import_asset(diff_file, unreal_tex_folder)
        diff_tex = find_asset_in_paths_or_folder(paths, unreal_tex_folder, unreal.Texture2D, diff_file.stem)
    if nor_file:
        paths = import_asset(nor_file, unreal_tex_folder)
        nor_tex = find_asset_in_paths_or_folder(paths, unreal_tex_folder, unreal.Texture2D, nor_file.stem)
        if isinstance(nor_tex, unreal.Texture2D):
            nor_tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            nor_tex.set_editor_property("srgb", False)
            unreal.EditorAssetLibrary.save_loaded_asset(nor_tex)
    if arm_file:
        paths = import_asset(arm_file, unreal_tex_folder)
        arm_tex = find_asset_in_paths_or_folder(paths, unreal_tex_folder, unreal.Texture2D, arm_file.stem)
        if isinstance(arm_tex, unreal.Texture2D):
            arm_tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
            arm_tex.set_editor_property("srgb", False)
            unreal.EditorAssetLibrary.save_loaded_asset(arm_tex)

    if not unreal.EditorAssetLibrary.does_directory_exist(unreal_mat_folder):
        unreal.EditorAssetLibrary.make_directory(unreal_mat_folder)

    mat_asset_path = f"{unreal_mat_folder}/{mat_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(mat_asset_path):
        mat = unreal.EditorAssetLibrary.load_asset(mat_asset_path)
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            mat_name, unreal_mat_folder, unreal.Material, factory
        )

    if not isinstance(mat, unreal.Material):
        return None

    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_instanced_static_meshes", True)

    uv_node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -680, 40)
    uv_node.set_editor_property("u_tiling", float(uv_tiling))
    uv_node.set_editor_property("v_tiling", float(uv_tiling))

    if diff_tex:
        node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, -240)
        node.texture = diff_tex
        connect_uv_to_sampler(mel, uv_node, node)
        base_color_expr = node
        try:
            tint_param = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -420, -440)
            tint_param.set_editor_property("parameter_name", "Tint")
            tint_param.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
            mul_node = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -180, -260)
            if (
                mel.connect_material_expressions(node, "", mul_node, "A")
                and mel.connect_material_expressions(tint_param, "", mul_node, "B")
            ):
                base_color_expr = mul_node
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Tint node fallback on {mat_name}: {exc}")

        if not wire_world_light_field(mel, mat, base_color_expr, "", default_lf_tex, label=mat_name, wire_specular=True):
            if base_color_expr is not node:
                if not mel.connect_material_property(base_color_expr, "", unreal.MaterialProperty.MP_BASE_COLOR):
                    connect_rgb_to_property(mel, node, unreal.MaterialProperty.MP_BASE_COLOR, f"{mat_name}.BaseColor")
            else:
                connect_rgb_to_property(mel, node, unreal.MaterialProperty.MP_BASE_COLOR, f"{mat_name}.BaseColor")

    if nor_tex:
        node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, 40)
        node.texture = nor_tex
        node.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
        connect_uv_to_sampler(mel, uv_node, node)
        connect_rgb_to_property(mel, node, unreal.MaterialProperty.MP_NORMAL, f"{mat_name}.Normal")

    if arm_tex:
        node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, 320)
        node.texture = arm_tex
        node.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
        connect_uv_to_sampler(mel, uv_node, node)
        mel.connect_material_property(node, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
        mel.connect_material_property(node, "G", unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(node, "B", unreal.MaterialProperty.MP_METALLIC)

        # Subtle warm golden mineral fleck shimmer on diggable treasure veins (M_DungeonVein_Rock)
        if mat_name == "M_DungeonVein_Rock":
            try:
                v_pow = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -180, 440)
                mel.connect_material_expressions(node, "R", v_pow, "A")
                mel.connect_material_expressions(node, "R", v_pow, "B")
                v_col = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -180, 540)
                v_col.set_editor_property("constant", unreal.LinearColor(0.11, 0.075, 0.018, 1.0))
                v_em = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 40, 480)
                mel.connect_material_expressions(v_pow, "", v_em, "A")
                mel.connect_material_expressions(v_col, "", v_em, "B")
                mel.connect_material_property(v_em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            except Exception as exc:
                unreal.log_warning(f"[ABFP] Vein glimmer skipped on {mat_name}: {exc}")

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(mat_asset_path, only_if_is_dirty=False)
    return mat


def build_forged_steel_material(
    tex_dir: Path,
    unreal_tex_folder: str,
    unreal_mat_folder: str,
    default_lf_tex=None,
):
    """Build an ISM-safe 2K PBR dark forged-steel material (M_DungeonDoor_Steel) for door
    banding, hinge straps, rivets, grates, and iron ring pulls using the 2K hammered metal
    normal/ARM maps with a cool gunmetal metallic finish (Metallic=0.88, Roughness=0.28..0.56)."""
    if not unreal.EditorAssetLibrary.does_directory_exist(unreal_mat_folder):
        unreal.EditorAssetLibrary.make_directory(unreal_mat_folder)

    mat_name = "M_DungeonDoor_Steel"
    mat_asset_path = f"{unreal_mat_folder}/{mat_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(mat_asset_path):
        mat = unreal.EditorAssetLibrary.load_asset(mat_asset_path)
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            mat_name, unreal_mat_folder, unreal.Material, factory
        )

    if not isinstance(mat, unreal.Material):
        return None

    nor_tex = None
    arm_tex = None
    if tex_dir.exists():
        nor_file = next(tex_dir.glob("*_nor_dx_*"), None)
        arm_file = next(tex_dir.glob("*_arm_*"), None)
        if nor_file:
            nor_tex = find_asset_in_paths_or_folder([], unreal_tex_folder, unreal.Texture2D, nor_file.stem)
        if arm_file:
            arm_tex = find_asset_in_paths_or_folder([], unreal_tex_folder, unreal.Texture2D, arm_file.stem)

    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_instanced_static_meshes", True)

    uv_node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -700, 40)
    uv_node.set_editor_property("u_tiling", 2.0)
    uv_node.set_editor_property("v_tiling", 2.0)

    steel_color = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -440, -320)
    steel_color.set_editor_property("parameter_name", "SteelTint")
    steel_color.set_editor_property("default_value", unreal.LinearColor(0.20, 0.23, 0.28, 1.0))

    metallic_c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -200, 180)
    metallic_c.set_editor_property("r", 0.88)
    mel.connect_material_property(metallic_c, "", unreal.MaterialProperty.MP_METALLIC)

    if arm_tex:
        arm_node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -440, 260)
        arm_node.texture = arm_tex
        arm_node.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
        connect_uv_to_sampler(mel, uv_node, arm_node)

        # Modulate dark forged steel base color subtly by ARM.R for hammered patina variation
        patina_lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -240, -180)
        patina_lerp.set_editor_property("const_a", 0.62)
        patina_lerp.set_editor_property("const_b", 1.18)
        mel.connect_material_expressions(arm_node, "R", patina_lerp, "Alpha")

        color_mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -80, -260)
        mel.connect_material_expressions(steel_color, "", color_mul, "A")
        mel.connect_material_expressions(patina_lerp, "", color_mul, "B")
        if not wire_world_light_field(mel, mat, color_mul, "", default_lf_tex, label=mat_name, wire_specular=False):
            mel.connect_material_property(color_mul, "", unreal.MaterialProperty.MP_BASE_COLOR)

        # Crisp forged-steel roughness range (0.28 brushed highlights -> 0.56 hammered pits)
        rough_lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -180, 300)
        rough_lerp.set_editor_property("const_a", 0.28)
        rough_lerp.set_editor_property("const_b", 0.56)
        mel.connect_material_expressions(arm_node, "G", rough_lerp, "Alpha")
        mel.connect_material_property(rough_lerp, "", unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(arm_node, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    else:
        if not wire_world_light_field(mel, mat, steel_color, "", default_lf_tex, label=mat_name, wire_specular=False):
            mel.connect_material_property(steel_color, "", unreal.MaterialProperty.MP_BASE_COLOR)
        rough_c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -200, 260)
        rough_c.set_editor_property("r", 0.38)
        mel.connect_material_property(rough_c, "", unreal.MaterialProperty.MP_ROUGHNESS)

    if nor_tex:
        nor_node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -440, 20)
        nor_node.texture = nor_tex
        nor_node.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
        connect_uv_to_sampler(mel, uv_node, nor_node)
        connect_rgb_to_property(mel, nor_node, unreal.MaterialProperty.MP_NORMAL, f"{mat_name}.Normal")

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(mat_asset_path, only_if_is_dirty=False)
    return mat


def extract_glb_embedded_png(glb_path: Path, out_png: Path) -> bool:
    """Extract the first embedded PNG image from a binary glTF (.glb) file."""
    try:
        data = glb_path.read_bytes()
        if len(data) < 28 or data[:4] != b"glTF":
            return False
        json_len = struct.unpack_from("<I", data, 12)[0]
        gltf = json.loads(data[20 : 20 + json_len].decode("utf-8"))
        bin_offset = 20 + json_len + 8
        images = gltf.get("images", [])
        if not images:
            return False
        bv = gltf["bufferViews"][images[0]["bufferView"]]
        start = bin_offset + bv.get("byteOffset", 0)
        img_bytes = data[start : start + bv["byteLength"]]
        if not img_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
            return False
        out_png.parent.mkdir(parents=True, exist_ok=True)
        out_png.write_bytes(img_bytes)
        return True
    except Exception as exc:
        unreal.log_warning(f"[ABFP] Could not extract embedded PNG from {glb_path}: {exc}")
        return False


def build_kaykit_dungeon_material(raw_root: Path, unreal_mat_folder: str, default_lf_tex=None):
    """Build a single ISM-safe Material using KayKit Dungeon's embedded palette texture
    so every KayKit prop (doors, pillars, torches, banners, barrels, crates, candles)
    renders with full medieval colors and zero InstancedStaticMeshes warnings."""
    terrain_dir = raw_root / "terrain"
    palette_png = terrain_dir / "kaykit_dungeon_palette.png"
    if not palette_png.is_file() and terrain_dir.exists():
        for glb in sorted(terrain_dir.glob("*.glb")):
            if glb.name.startswith("abfp_"):
                continue
            if extract_glb_embedded_png(glb, palette_png):
                unreal.log(f"[ABFP] Extracted KayKit dungeon palette PNG from {glb.name}")
                break

    if not palette_png.is_file():
        return None

    tex_folder = "/Game/Assets/Materials/Textures/KayKitDungeon"
    paths = import_asset(palette_png, tex_folder, asset_name="T_KayKitDungeonPalette")
    palette_tex = find_asset_in_paths_or_folder(paths, tex_folder, unreal.Texture2D, "KayKitDungeonPalette")
    if not palette_tex:
        return None

    if not unreal.EditorAssetLibrary.does_directory_exist(unreal_mat_folder):
        unreal.EditorAssetLibrary.make_directory(unreal_mat_folder)

    mat_name = "M_ABFP_KayKitDungeon"
    mat_asset_path = f"{unreal_mat_folder}/{mat_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(mat_asset_path):
        mat = unreal.EditorAssetLibrary.load_asset(mat_asset_path)
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            mat_name, unreal_mat_folder, unreal.Material, factory
        )

    if not isinstance(mat, unreal.Material):
        return None

    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_instanced_static_meshes", True)

    tex_node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, -140)
    tex_node.texture = palette_tex
    if not wire_world_light_field(mel, mat, tex_node, "", default_lf_tex, label="KayKitDungeon", wire_specular=True):
        connect_rgb_to_property(mel, tex_node, unreal.MaterialProperty.MP_BASE_COLOR, "KayKitDungeon.BaseColor")

    rough_const = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -320, 140)
    rough_const.set_editor_property("r", 0.78)
    mel.connect_material_property(rough_const, "", unreal.MaterialProperty.MP_ROUGHNESS)

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(mat_asset_path, only_if_is_dirty=False)
    return mat


def build_remembered_material(unreal_mat_folder: str):
    """Build an unlit pitch-black ISM-safe Material for subterranean fog-of-war darkness shrouds
    (zero specular glare from the player's lantern)."""
    if not unreal.EditorAssetLibrary.does_directory_exist(unreal_mat_folder):
        unreal.EditorAssetLibrary.make_directory(unreal_mat_folder)

    mat_name = "M_ABFP_RememberedStone"
    mat_asset_path = f"{unreal_mat_folder}/{mat_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(mat_asset_path):
        mat = unreal.EditorAssetLibrary.load_asset(mat_asset_path)
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            mat_name, unreal_mat_folder, unreal.Material, factory
        )

    if not isinstance(mat, unreal.Material):
        return None

    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    try:
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    except Exception:
        base_col = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -360, -240)
        base_col.set_editor_property("constant", unreal.LinearColor(0.0, 0.0, 0.0, 1.0))
        mel.connect_material_property(base_col, "", unreal.MaterialProperty.MP_BASE_COLOR)
        spec_zero = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -360, 80)
        spec_zero.set_editor_property("r", 0.0)
        mel.connect_material_property(spec_zero, "", unreal.MaterialProperty.MP_SPECULAR)
        rough_one = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -360, 180)
        rough_one.set_editor_property("r", 1.0)
        mel.connect_material_property(rough_one, "", unreal.MaterialProperty.MP_ROUGHNESS)

    col = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -360, -100)
    col.set_editor_property("parameter_name", "FogColor")
    col.set_editor_property("default_value", unreal.LinearColor(0.002, 0.0025, 0.004, 1.0))
    mel.connect_material_property(col, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(mat_asset_path, only_if_is_dirty=False)
    return mat


def enable_instanced_mesh_usage_in_folder(folder_path: str) -> int:
    """Ensure every Material (including base materials of Interchange MaterialInstances)
    under folder_path has bUsedWithInstancedStaticMeshes=True so UInstancedStaticMeshComponent
    never falls back to WorldGridMaterial."""
    if not unreal.EditorAssetLibrary.does_directory_exist(folder_path):
        return 0

    mel = unreal.MaterialEditingLibrary
    updated_paths = set()
    for asset_path in unreal.EditorAssetLibrary.list_assets(folder_path, recursive=True, include_folder=False):
        obj = unreal.EditorAssetLibrary.load_asset(asset_path)
        base_mat = None
        if isinstance(obj, unreal.Material):
            base_mat = obj
        elif isinstance(obj, unreal.MaterialInterface):
            try:
                base_mat = obj.get_base_material()
            except Exception:
                base_mat = None
        if not isinstance(base_mat, unreal.Material):
            continue
        base_path = base_mat.get_path_name().split(".")[0]
        if base_path in updated_paths or not base_path.startswith("/Game/"):
            continue
        try:
            if not base_mat.get_editor_property("used_with_instanced_static_meshes"):
                base_mat.set_editor_property("used_with_instanced_static_meshes", True)
                mel.recompile_material(base_mat)
                unreal.EditorAssetLibrary.save_loaded_asset(base_mat)
                updated_paths.add(base_path)
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Could not enable InstancedStaticMeshes on {base_path}: {exc}")

    # Also resave any MaterialInstances under the folder so they don't recompile every editor launch.
    for asset_path in unreal.EditorAssetLibrary.list_assets(folder_path, recursive=True, include_folder=False):
        obj = unreal.EditorAssetLibrary.load_asset(asset_path)
        if isinstance(obj, unreal.MaterialInstanceConstant):
            try:
                unreal.EditorAssetLibrary.save_loaded_asset(obj)
            except Exception:
                pass
    return len(updated_paths)


def build_instanced_master_material(unreal_mat_folder: str, default_lf_tex=None):
    """Build a lightweight ISM-safe master Material for glTF/KayKit terrain meshes so they
    never reference Interchange base materials that lack bUsedWithInstancedStaticMeshes."""
    if not unreal.EditorAssetLibrary.does_directory_exist(unreal_mat_folder):
        unreal.EditorAssetLibrary.make_directory(unreal_mat_folder)

    mat_name = "M_ABFP_InstancedMaster"
    mat_asset_path = f"{unreal_mat_folder}/{mat_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(mat_asset_path):
        mat = unreal.EditorAssetLibrary.load_asset(mat_asset_path)
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            mat_name, unreal_mat_folder, unreal.Material, factory
        )

    if not isinstance(mat, unreal.Material):
        return None

    default_white = unreal.EditorAssetLibrary.load_asset("/Engine/EngineResources/WhiteSquareTexture")
    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_instanced_static_meshes", True)

    tex_param = mel.create_material_expression(
        mat, unreal.MaterialExpressionTextureSampleParameter2D, -420, -140
    )
    tex_param.set_editor_property("parameter_name", "BaseColorTexture")
    if isinstance(default_white, unreal.Texture2D):
        tex_param.texture = default_white
    if not wire_world_light_field(mel, mat, tex_param, "", default_lf_tex, label="InstancedMaster", wire_specular=True):
        connect_rgb_to_property(mel, tex_param, unreal.MaterialProperty.MP_BASE_COLOR, "InstancedMaster.BaseColor")

    rough_const = mel.create_material_expression(
        mat, unreal.MaterialExpressionConstant, -320, 140
    )
    rough_const.set_editor_property("r", 0.78)
    mel.connect_material_property(rough_const, "", unreal.MaterialProperty.MP_ROUGHNESS)

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(mat_asset_path, only_if_is_dirty=False)
    return mat


def make_instanced_material_for_mesh(entry_id: str, imported_paths: list, dest_sub: str, master_mat):
    """Create a saved MaterialInstanceConstant derived from M_ABFP_InstancedMaster using the
    mesh's own imported BaseColor Texture2D."""
    if not master_mat:
        return None
    inst_folder = "/Game/Assets/Materials/Instances"
    if not unreal.EditorAssetLibrary.does_directory_exist(inst_folder):
        unreal.EditorAssetLibrary.make_directory(inst_folder)

    inst_name = f"MI_{entry_id}"
    inst_path = f"{inst_folder}/{inst_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(inst_path):
        mic = unreal.EditorAssetLibrary.load_asset(inst_path)
    else:
        factory = unreal.MaterialInstanceConstantFactoryNew()
        mic = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            inst_name, inst_folder, unreal.MaterialInstanceConstant, factory
        )

    if not isinstance(mic, unreal.MaterialInstanceConstant):
        return None

    mel = unreal.MaterialEditingLibrary
    try:
        mel.clear_all_material_instance_parameters(mic)
    except Exception:
        pass
    mel.set_material_instance_parent(mic, master_mat)

    # Prefer the mesh's own albedo Texture2D (never accidentally pick normal/ORM or helper textures)
    tex = None
    candidates = []
    seen = set()
    for p in list(imported_paths or []) + (
        list(unreal.EditorAssetLibrary.list_assets(dest_sub, recursive=True, include_folder=False))
        if unreal.EditorAssetLibrary.does_directory_exist(dest_sub)
        else []
    ):
        if p in seen:
            continue
        seen.add(p)
        obj = unreal.EditorAssetLibrary.load_asset(p)
        if isinstance(obj, unreal.Texture2D):
            nl = obj.get_name().lower()
            if any(bad in nl for bad in ("_normal", "_nor", "_nrm", "_orm", "_arm", "whitesquare")):
                continue
            candidates.append(obj)
    if candidates:
        tex = candidates[0]
    if tex:
        try:
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
            tex.set_editor_property("srgb", True)
            unreal.EditorAssetLibrary.save_loaded_asset(tex)
        except Exception:
            pass
        mel.set_material_instance_texture_parameter_value(mic, "BaseColorTexture", tex)
    try:
        mel.update_material_instance(mic)
    except Exception:
        pass
    unreal.EditorAssetLibrary.save_asset(inst_path, only_if_is_dirty=False)
    return mic


def assign_material_all_slots(mesh, material):
    if not mesh or not material:
        return
    try:
        slots = mesh.get_editor_property("static_materials")
        count = max(1, len(slots) if slots is not None else 1)
    except Exception:
        count = 1
    for slot_idx in range(count):
        mesh.set_material(slot_idx, material)
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)


def build_torch_flame_material(unreal_mat_folder: str):
    """Build a glowing emissive ISM-safe Material for wall torch flames (DX11/SM5 bloom friendly)."""
    if not unreal.EditorAssetLibrary.does_directory_exist(unreal_mat_folder):
        unreal.EditorAssetLibrary.make_directory(unreal_mat_folder)

    mat_name = "M_ABFP_TorchFlame"
    mat_asset_path = f"{unreal_mat_folder}/{mat_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(mat_asset_path):
        mat = unreal.EditorAssetLibrary.load_asset(mat_asset_path)
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            mat_name, unreal_mat_folder, unreal.Material, factory
        )

    if not isinstance(mat, unreal.Material):
        return None

    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_instanced_static_meshes", True)

    base_col = mel.create_material_expression(
        mat, unreal.MaterialExpressionConstant3Vector, -360, -140
    )
    base_col.set_editor_property("constant", unreal.LinearColor(1.0, 0.58, 0.12, 1.0))
    mel.connect_material_property(base_col, "", unreal.MaterialProperty.MP_BASE_COLOR)

    emissive_col = mel.create_material_expression(
        mat, unreal.MaterialExpressionConstant3Vector, -360, 80
    )
    emissive_col.set_editor_property("constant", unreal.LinearColor(8.5, 3.4, 0.55, 1.0))
    mel.connect_material_property(emissive_col, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(mat_asset_path, only_if_is_dirty=False)
    return mat


def build_creature_textured_material(entry_id: str, tex_path: Path, roughness: float = 0.80):
    """Build a skeletal-mesh PBR Material directly from a companion character texture PNG
    (used for KayKit FBX characters so every outfit/hood/armor renders crisply)."""
    if not tex_path.is_file():
        return None
    tex_folder = "/Game/Assets/Materials/Textures/Creatures"
    tex_name = f"T_Char_{tex_path.stem}"
    paths = import_asset(tex_path, tex_folder, asset_name=tex_name)
    tex = find_asset_in_paths_or_folder(paths, tex_folder, unreal.Texture2D, tex_name)
    if not tex:
        return None

    mat_folder = "/Game/Assets/Materials/Creatures"
    if not unreal.EditorAssetLibrary.does_directory_exist(mat_folder):
        unreal.EditorAssetLibrary.make_directory(mat_folder)

    mat_name = f"M_ABFP_CharTex_{tex_path.stem}"
    mat_asset_path = f"{mat_folder}/{mat_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(mat_asset_path):
        mat = unreal.EditorAssetLibrary.load_asset(mat_asset_path)
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            mat_name, mat_folder, unreal.Material, factory
        )
    if not isinstance(mat, unreal.Material):
        return None

    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_skeletal_mesh", True)

    node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, -140)
    node.texture = tex
    connect_rgb_to_property(mel, node, unreal.MaterialProperty.MP_BASE_COLOR, f"{mat_name}.BaseColor")

    rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -320, 100)
    rough.set_editor_property("r", float(roughness))
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(mat_asset_path, only_if_is_dirty=False)
    return mat


def wire_creature_vertex_motion(mel, mat, tag: str):
    """Attach zero-branch GPU WorldPositionOffset articulated animation to creature master
    materials (Tier 2 static-creature animation + subtle skeletal breath).

    Parameters (all default to 0.0 amplitude so unconfigured meshes/thumbnails stay static):
      - AnimFacing      : (FwdX, FwdY, MeshHeightCm, 0) for actor-aligned local coords
      - AnimAmp         : gentle torso breathing bob (cm)
      - AnimWingAmp     : wing-beat vertical sweep driven by lateral Side^2 (cm)
      - AnimStridePhase : continuous stride cycle (0..1 cycles, matching UE Sine period=1)
      - AnimStrideAmp   : alternating leg-stride & counter-arm swing along Forward (cm)
      - AnimSlitherAmp  : traveling lateral S-wave along Forward + Height (cm)
      - AnimAttackPulse : 0..1 strike curve snapping upper torso/claws forward (feet planted)
      - AnimSpeed       : idle breath / wing / slither frequency (Hz)
      - AnimPhase       : per-actor phase offset (0..1)
    """
    try:
        def _scalar(name, val, gx, gy):
            p = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, gx, gy)
            p.set_editor_property("parameter_name", name)
            p.set_editor_property("default_value", float(val))
            return p

        def _const(val, gx, gy):
            c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, gx, gy)
            c.set_editor_property("r", float(val))
            return c

        def _mask(node, r, g, b, gx, gy):
            m = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, gx, gy)
            m.set_editor_property("r", bool(r))
            m.set_editor_property("g", bool(g))
            m.set_editor_property("b", bool(b))
            m.set_editor_property("a", False)
            connect_single_input(mel, node, "", m)
            return m

        def _bin(expr_cls, a, b, gx, gy):
            n = mel.create_material_expression(mat, expr_cls, gx, gy)
            mel.connect_material_expressions(a, "", n, "A")
            mel.connect_material_expressions(b, "", n, "B")
            return n

        def _unary(expr_cls, a, gx, gy):
            n = mel.create_material_expression(mat, expr_cls, gx, gy)
            connect_single_input(mel, a, "", n)
            return n

        anim_amp = _scalar("AnimAmp", 0.0, -1180, 900)
        anim_wing_amp = _scalar("AnimWingAmp", 0.0, -1180, 980)
        anim_speed = _scalar("AnimSpeed", 0.42, -1180, 1060)
        anim_phase = _scalar("AnimPhase", 0.0, -1180, 1140)
        anim_stride_phase = _scalar("AnimStridePhase", 0.0, -1180, 1220)
        anim_stride_amp = _scalar("AnimStrideAmp", 0.0, -1180, 1300)
        anim_slither_amp = _scalar("AnimSlitherAmp", 0.0, -1180, 1380)
        anim_attack_pulse = _scalar("AnimAttackPulse", 0.0, -1180, 1460)

        anim_facing = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -1420, 1120)
        anim_facing.set_editor_property("parameter_name", "AnimFacing")
        anim_facing.set_editor_property("default_value", unreal.LinearColor(1.0, 0.0, 150.0, 0.0))

        # Actor-local offset RelPos = WorldPosition - ActorPositionWS (feet at Z=0 on floor!)
        wpos = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -1420, 740)
        try:
            opos = mel.create_material_expression(mat, unreal.MaterialExpressionActorPositionWS, -1420, 840)
        except Exception:
            opos = mel.create_material_expression(mat, unreal.MaterialExpressionObjectPositionWS, -1420, 840)
        rel_pos = _bin(unreal.MaterialExpressionSubtract, wpos, opos, -1200, 780)

        rel_x = _mask(rel_pos, True, False, False, -1000, 720)
        rel_y = _mask(rel_pos, False, True, False, -1000, 780)
        rel_z = _mask(rel_pos, False, False, True, -1000, 840)

        fwd_x = _mask(anim_facing, True, False, False, -1200, 1560)
        fwd_y = _mask(anim_facing, False, True, False, -1200, 1620)
        raw_h = _mask(anim_facing, False, False, True, -1200, 1680)

        # Pin-explicit safe height floor (avoids relying on Clamp min_default/max_default properties)
        safe_h = _bin(unreal.MaterialExpressionMax, raw_h, _const(40.0, -1120, 1740), -1020, 1680)

        # HeightNorm = Saturate(RelZ / safe_h), FootPin = Saturate(HeightNorm * 4.5)
        h_norm = _unary(unreal.MaterialExpressionSaturate, _bin(unreal.MaterialExpressionDivide, rel_z, safe_h, -840, 840), -680, 840)
        foot_pin = _unary(unreal.MaterialExpressionSaturate, _bin(unreal.MaterialExpressionMultiply, h_norm, _const(4.5, -840, 920), -680, 920), -520, 920)

        # Actor-aligned horizontal coordinates:
        #   FwdCoord  = RelX * FwdX + RelY * FwdY
        #   SideCoord = RelY * FwdX - RelX * FwdY  (- Left, + Right)
        fwd_coord = _bin(
            unreal.MaterialExpressionAdd,
            _bin(unreal.MaterialExpressionMultiply, rel_x, fwd_x, -820, 1460),
            _bin(unreal.MaterialExpressionMultiply, rel_y, fwd_y, -820, 1540),
            -640, 1500,
        )
        side_coord = _bin(
            unreal.MaterialExpressionSubtract,
            _bin(unreal.MaterialExpressionMultiply, rel_y, fwd_x, -820, 1620),
            _bin(unreal.MaterialExpressionMultiply, rel_x, fwd_y, -820, 1700),
            -640, 1660,
        )

        # World horizontal unit vectors FwdVec3 = (FwdX, FwdY, 0), RightVec3 = (-FwdY, FwdX, 0)
        zero_c = _const(0.0, -820, 1780)
        fwd_xy = _bin(unreal.MaterialExpressionAppendVector, fwd_x, fwd_y, -820, 1840)
        fwd_vec3 = _bin(unreal.MaterialExpressionAppendVector, fwd_xy, zero_c, -640, 1840)
        neg_fwd_y = _bin(unreal.MaterialExpressionMultiply, fwd_y, _const(-1.0, -1000, 1920), -820, 1920)
        right_xy = _bin(unreal.MaterialExpressionAppendVector, neg_fwd_y, fwd_x, -640, 1920)
        right_vec3 = _bin(unreal.MaterialExpressionAppendVector, right_xy, zero_c, -460, 1920)

        # Shared time phase (UE Sine period=1.0 -> cycles)
        t_node = mel.create_material_expression(mat, unreal.MaterialExpressionTime, -980, 1040)
        t_phase = _bin(
            unreal.MaterialExpressionAdd,
            _bin(unreal.MaterialExpressionMultiply, t_node, anim_speed, -820, 1040),
            anim_phase,
            -660, 1040,
        )

        # 1. Breathing + subtle torso sway (feet strictly pinned via h_norm)
        breath_wave = _unary(unreal.MaterialExpressionSine, t_phase, -480, 1040)
        breath_s = _bin(
            unreal.MaterialExpressionMultiply,
            breath_wave,
            _bin(unreal.MaterialExpressionMultiply, anim_amp, h_norm, -480, 940),
            -300, 980,
        )
        breath_dir = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 860)
        breath_dir.set_editor_property("constant", unreal.LinearColor(0.22, 0.16, 1.0, 1.0))
        breath_vec = _bin(unreal.MaterialExpressionMultiply, breath_dir, breath_s, -120, 920)

        # 2. Lateral Wing-Beat (SideCoord^2 selects outstretched wings without bending snout/tail)
        side_sq = _bin(unreal.MaterialExpressionMultiply, side_coord, side_coord, -460, 1660)
        wing_mask = _unary(
            unreal.MaterialExpressionSaturate,
            _bin(unreal.MaterialExpressionMultiply, side_sq, _const(0.00024, -460, 1740), -300, 1680),
            -140, 1680,
        )
        wing_wave = _unary(
            unreal.MaterialExpressionSine,
            _bin(unreal.MaterialExpressionMultiply, t_phase, _const(2.15, -660, 1140), -480, 1140),
            -300, 1140,
        )
        wing_s = _bin(
            unreal.MaterialExpressionMultiply,
            _bin(
                unreal.MaterialExpressionMultiply,
                _bin(unreal.MaterialExpressionMultiply, anim_wing_amp, wing_mask, -120, 1180),
                h_norm,
                40, 1180,
            ),
            wing_wave,
            180, 1160,
        )
        up_vec = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, 180, 1040)
        up_vec.set_editor_property("constant", unreal.LinearColor(0.0, 0.0, 1.0, 1.0))
        wing_vec = _bin(unreal.MaterialExpressionMultiply, up_vec, wing_s, 340, 1100)

        # 3. Legged Stride + Counter-Swinging Shoulders/Arms (feet pinned at Z=0!)
        # Exact Clamp(side_coord * 0.045, -1, 1) via 2 * Saturate(side_coord * 0.0225 + 0.5) - 1
        side_unit = _unary(
            unreal.MaterialExpressionSaturate,
            _bin(
                unreal.MaterialExpressionAdd,
                _bin(unreal.MaterialExpressionMultiply, side_coord, _const(0.0225, -520, 1540), -380, 1540),
                _const(0.5, -380, 1600),
                -260, 1540,
            ),
            -160, 1540,
        )
        side_sign = _bin(
            unreal.MaterialExpressionSubtract,
            _bin(unreal.MaterialExpressionMultiply, side_unit, _const(2.0, -160, 1600), -60, 1540),
            _const(1.0, -60, 1600),
            40, 1540,
        )
        limb_wave = _bin(
            unreal.MaterialExpressionSubtract,
            _const(1.0, -480, 1280),
            _bin(unreal.MaterialExpressionMultiply, h_norm, _const(1.55, -640, 1320), -480, 1340),
            -300, 1300,
        )
        stride_sin = _unary(unreal.MaterialExpressionSine, anim_stride_phase, -480, 1200)
        stride_scalar = _bin(
            unreal.MaterialExpressionMultiply,
            _bin(
                unreal.MaterialExpressionMultiply,
                _bin(unreal.MaterialExpressionMultiply, stride_sin, side_sign, -120, 1280),
                _bin(unreal.MaterialExpressionMultiply, limb_wave, foot_pin, -120, 1360),
                40, 1320,
            ),
            anim_stride_amp,
            180, 1320,
        )
        stride_vec = _bin(unreal.MaterialExpressionMultiply, fwd_vec3, stride_scalar, 340, 1320)

        # 4. Traveling Serpentine Slither / Tentacle / Ooze Lateral S-Wave
        slither_phase = _bin(
            unreal.MaterialExpressionAdd,
            _bin(
                unreal.MaterialExpressionAdd,
                _bin(unreal.MaterialExpressionMultiply, t_phase, _const(1.15, -480, 1440), -300, 1440),
                _bin(unreal.MaterialExpressionMultiply, fwd_coord, _const(0.0055, -480, 1500), -300, 1500),
                -120, 1470,
            ),
            _bin(unreal.MaterialExpressionMultiply, h_norm, _const(0.65, -300, 1580), -120, 1580),
            40, 1500,
        )
        slither_scalar = _bin(
            unreal.MaterialExpressionMultiply,
            _unary(unreal.MaterialExpressionSine, slither_phase, 180, 1500),
            _bin(unreal.MaterialExpressionMultiply, h_norm, anim_slither_amp, 180, 1580),
            340, 1540,
        )
        slither_vec = _bin(unreal.MaterialExpressionMultiply, right_vec3, slither_scalar, 480, 1540)

        # 5. Upper-Body Attack Snap & Torso Twist (feet stay planted on flagstones!)
        upper_mask = _unary(
            unreal.MaterialExpressionSaturate,
            _bin(
                unreal.MaterialExpressionMultiply,
                _bin(unreal.MaterialExpressionSubtract, h_norm, _const(0.35, -300, 1760), -120, 1760),
                _const(1.55, -120, 1840),
                40, 1780,
            ),
            180, 1780,
        )
        twist_factor = _bin(
            unreal.MaterialExpressionAdd,
            _const(1.0, 40, 1880),
            _bin(unreal.MaterialExpressionMultiply, side_sign, _const(0.48, 40, 1940), 180, 1900),
            320, 1880,
        )
        atk_scalar = _bin(
            unreal.MaterialExpressionMultiply,
            _bin(
                unreal.MaterialExpressionMultiply,
                _bin(unreal.MaterialExpressionMultiply, upper_mask, twist_factor, 440, 1820),
                anim_attack_pulse,
                560, 1820,
            ),
            _const(14.0, 560, 1900),
            680, 1840,
        )
        atk_vec = _bin(unreal.MaterialExpressionMultiply, fwd_vec3, atk_scalar, 820, 1840)

        # Combine all 5 orthogonal GPU motion channels
        sum_12 = _bin(unreal.MaterialExpressionAdd, breath_vec, wing_vec, 520, 1020)
        sum_34 = _bin(unreal.MaterialExpressionAdd, stride_vec, slither_vec, 640, 1420)
        sum_1234 = _bin(unreal.MaterialExpressionAdd, sum_12, sum_34, 780, 1200)
        total_wpo = _bin(unreal.MaterialExpressionAdd, sum_1234, atk_vec, 960, 1420)
        mel.connect_material_property(total_wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    except Exception as exc:
        unreal.log_warning(f"[ABFP] {tag} vertex motion WPO skipped: {exc}")


def build_creature_pbr_master_material(raw_root: Path):
    """Build ONE shared PBR Master Material for untextured/vertex-colored CC0 creatures
    (M_ABFP_CreaturePBRMaster) with object-local organic micro-detail Normal + Roughness/AO
    and subtle Fresnel rim lighting. All 14+ fallback-colored beasts share this single shader
    via lightweight MaterialInstanceConstants — richer visuals AND fewer shader compiles."""
    mat_folder = "/Game/Assets/Materials/Creatures"
    if not unreal.EditorAssetLibrary.does_directory_exist(mat_folder):
        unreal.EditorAssetLibrary.make_directory(mat_folder)

    detail_tex = None
    normal_tex = None
    tex_folder = "/Game/Assets/Materials/Textures/Creatures"
    detail_src = raw_root / "creatures" / "_shared_organic_detail.png"
    normal_src = raw_root / "creatures" / "_shared_organic_normal.png"
    if detail_src.is_file():
        paths = import_asset(detail_src, tex_folder, asset_name="T_ABFP_OrganicDetail")
        detail_tex = find_asset_in_paths_or_folder(paths, tex_folder, unreal.Texture2D, "T_ABFP_OrganicDetail")
        if isinstance(detail_tex, unreal.Texture2D):
            detail_tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
            detail_tex.set_editor_property("srgb", False)
            unreal.EditorAssetLibrary.save_loaded_asset(detail_tex)
    if normal_src.is_file():
        paths = import_asset(normal_src, tex_folder, asset_name="T_ABFP_OrganicNormal")
        normal_tex = find_asset_in_paths_or_folder(paths, tex_folder, unreal.Texture2D, "T_ABFP_OrganicNormal")
        if isinstance(normal_tex, unreal.Texture2D):
            normal_tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            normal_tex.set_editor_property("srgb", False)
            unreal.EditorAssetLibrary.save_loaded_asset(normal_tex)

    mat_name = "M_ABFP_CreaturePBRMaster"
    mat_asset_path = f"{mat_folder}/{mat_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(mat_asset_path):
        mat = unreal.EditorAssetLibrary.load_asset(mat_asset_path)
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            mat_name, mat_folder, unreal.Material, factory
        )
    if not isinstance(mat, unreal.Material):
        return None

    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_skeletal_mesh", True)

    base_param = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -760, -340)
    base_param.set_editor_property("parameter_name", "BaseColor")
    base_param.set_editor_property("default_value", unreal.LinearColor(0.16, 0.12, 0.09, 1.0))

    accent_param = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -760, -140)
    accent_param.set_editor_property("parameter_name", "AccentColor")
    accent_param.set_editor_property("default_value", unreal.LinearColor(0.08, 0.06, 0.04, 1.0))

    use_vc_param = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -760, 40)
    use_vc_param.set_editor_property("parameter_name", "UseVertexColor")
    use_vc_param.set_editor_property("default_value", 0.0)

    rough_min_param = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -760, 220)
    rough_min_param.set_editor_property("parameter_name", "RoughnessMin")
    rough_min_param.set_editor_property("default_value", 0.42)

    rough_max_param = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -760, 320)
    rough_max_param.set_editor_property("parameter_name", "RoughnessMax")
    rough_max_param.set_editor_property("default_value", 0.86)

    detail_scale_param = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -1180, 140)
    detail_scale_param.set_editor_property("parameter_name", "DetailScale")
    detail_scale_param.set_editor_property("default_value", 0.015)

    rim_color_param = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -760, 520)
    rim_color_param.set_editor_property("parameter_name", "RimColor")
    rim_color_param.set_editor_property("default_value", unreal.LinearColor(0.28, 0.24, 0.20, 1.0))

    rim_str_param = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -760, 680)
    rim_str_param.set_editor_property("parameter_name", "RimStrength")
    rim_str_param.set_editor_property("default_value", 0.14)

    # Object-local 2D coordinates (WorldPosition - ObjectPositionWS) so organic bump & mottling
    # stick to moving beasts and work identically on both UV and non-UV meshes.
    proj_uv = None
    try:
        world_pos = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -1400, 0)
        obj_pos = mel.create_material_expression(mat, unreal.MaterialExpressionObjectPositionWS, -1400, 120)
        local_pos = mel.create_material_expression(mat, unreal.MaterialExpressionSubtract, -1180, 40)
        mel.connect_material_expressions(world_pos, "", local_pos, "A")
        mel.connect_material_expressions(obj_pos, "", local_pos, "B")

        scaled_pos = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -1000, 60)
        mel.connect_material_expressions(local_pos, "", scaled_pos, "A")
        mel.connect_material_expressions(detail_scale_param, "", scaled_pos, "B")

        mask_xy = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -820, -20)
        mask_xy.set_editor_property("r", True)
        mask_xy.set_editor_property("g", True)
        mask_xy.set_editor_property("b", False)
        mask_xy.set_editor_property("a", False)
        connect_single_input(mel, scaled_pos, "", mask_xy)

        mask_zy = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -820, 80)
        mask_zy.set_editor_property("r", False)
        mask_zy.set_editor_property("g", True)
        mask_zy.set_editor_property("b", True)
        mask_zy.set_editor_property("a", False)
        connect_single_input(mel, scaled_pos, "", mask_zy)

        proj_uv = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, -640, 20)
        mel.connect_material_expressions(mask_xy, "", proj_uv, "A")
        mel.connect_material_expressions(mask_zy, "", proj_uv, "B")
    except Exception as exc:
        unreal.log_warning(f"[ABFP] CreaturePBRMaster object-local UV fallback: {exc}")
        proj_uv = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -640, 20)
        proj_uv.set_editor_property("u_tiling", 3.0)
        proj_uv.set_editor_property("v_tiling", 3.0)

    detail_node = None
    if detail_tex:
        detail_node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -480, 120)
        detail_node.texture = detail_tex
        detail_node.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
        connect_uv_to_sampler(mel, proj_uv, detail_node)

    # BaseColor: Lerp(BaseColor, AccentColor, Detail.R) -> optional VertexColor mix -> micro-AO
    mottled_col = base_param
    if detail_node:
        lerp_col = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -420, -240)
        mel.connect_material_expressions(base_param, "", lerp_col, "A")
        mel.connect_material_expressions(accent_param, "", lerp_col, "B")
        mel.connect_material_expressions(detail_node, "R", lerp_col, "Alpha")
        mottled_col = lerp_col

    vc_node = mel.create_material_expression(mat, unreal.MaterialExpressionVertexColor, -420, -80)
    vc_lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -220, -200)
    mel.connect_material_expressions(mottled_col, "", vc_lerp, "A")
    mel.connect_material_expressions(vc_node, "", vc_lerp, "B")
    mel.connect_material_expressions(use_vc_param, "", vc_lerp, "Alpha")

    # Runtime Angband d_attr luminance-preserving variant recolor (VariantTint / TintStrength)
    var_tint_param = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -760, -520)
    var_tint_param.set_editor_property("parameter_name", "VariantTint")
    var_tint_param.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))

    tint_str_param = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -760, -420)
    tint_str_param.set_editor_property("parameter_name", "TintStrength")
    tint_str_param.set_editor_property("default_value", 0.0)

    final_base_col = vc_lerp
    try:
        lum_w = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -360, -460)
        lum_w.set_editor_property("constant", unreal.LinearColor(0.299, 0.587, 0.114, 1.0))
        lum_dot = mel.create_material_expression(mat, unreal.MaterialExpressionDotProduct, -200, -420)
        mel.connect_material_expressions(vc_lerp, "", lum_dot, "A")
        mel.connect_material_expressions(lum_w, "", lum_dot, "B")

        lum_scale = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -80, -420)
        lum_k = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -200, -340)
        lum_k.set_editor_property("r", 1.42)
        mel.connect_material_expressions(lum_dot, "", lum_scale, "A")
        mel.connect_material_expressions(lum_k, "", lum_scale, "B")

        lum_bias = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, 40, -420)
        lum_b = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -80, -340)
        lum_b.set_editor_property("r", 0.08)
        mel.connect_material_expressions(lum_scale, "", lum_bias, "A")
        mel.connect_material_expressions(lum_b, "", lum_bias, "B")

        recol = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 160, -460)
        mel.connect_material_expressions(var_tint_param, "", recol, "A")
        mel.connect_material_expressions(lum_bias, "", recol, "B")

        tint_lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 280, -320)
        mel.connect_material_expressions(vc_lerp, "", tint_lerp, "A")
        mel.connect_material_expressions(recol, "", tint_lerp, "B")
        mel.connect_material_expressions(tint_str_param, "", tint_lerp, "Alpha")
        final_base_col = tint_lerp
    except Exception as exc:
        unreal.log_warning(f"[ABFP] CreaturePBRMaster VariantTint graph skipped: {exc}")

    if detail_node:
        ao_mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 400, -180)
        mel.connect_material_expressions(final_base_col, "", ao_mul, "A")
        mel.connect_material_expressions(detail_node, "B", ao_mul, "B")
        mel.connect_material_property(ao_mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(detail_node, "B", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)

        rough_lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -200, 240)
        mel.connect_material_expressions(rough_min_param, "", rough_lerp, "A")
        mel.connect_material_expressions(rough_max_param, "", rough_lerp, "B")
        mel.connect_material_expressions(detail_node, "G", rough_lerp, "Alpha")
        mel.connect_material_property(rough_lerp, "", unreal.MaterialProperty.MP_ROUGHNESS)
    else:
        mel.connect_material_property(final_base_col, "", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(rough_max_param, "", unreal.MaterialProperty.MP_ROUGHNESS)

    if normal_tex:
        nrm_node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, 380)
        nrm_node.texture = normal_tex
        nrm_node.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
        connect_uv_to_sampler(mel, proj_uv, nrm_node)
        connect_rgb_to_property(mel, nrm_node, unreal.MaterialProperty.MP_NORMAL, "CreaturePBRMaster.Normal")

    # Subtle Fresnel rim sheen so dark beasts pop cleanly against torchlit walls
    try:
        fresnel = mel.create_material_expression(mat, unreal.MaterialExpressionFresnel, -420, 560)
        try:
            fresnel.set_editor_property("exponent", 3.4)
            fresnel.set_editor_property("base_reflect_fraction", 0.04)
        except Exception:
            pass
        rim_mul1 = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -220, 560)
        mel.connect_material_expressions(fresnel, "", rim_mul1, "A")
        mel.connect_material_expressions(rim_color_param, "", rim_mul1, "B")
        rim_mul2 = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -60, 580)
        mel.connect_material_expressions(rim_mul1, "", rim_mul2, "A")
        mel.connect_material_expressions(rim_str_param, "", rim_mul2, "B")
        mel.connect_material_property(rim_mul2, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    except Exception as exc:
        unreal.log_warning(f"[ABFP] CreaturePBRMaster Fresnel rim skipped: {exc}")

    wire_creature_vertex_motion(mel, mat, "CreaturePBRMaster")

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(mat_asset_path, only_if_is_dirty=False)
    return mat


def build_creature_textured_master_material():
    """Build ONE shared textured PBR Master Material (M_ABFP_CreatureTexturedMaster)
    supporting selective UV-box luminance-preserving recoloring (TintUMin/VMin/UMax/VMax +
    VariantTint + TintStrength) and Fresnel RimColor/RimStrength for boss/elemental auras."""
    mat_folder = "/Game/Assets/Materials/Creatures"
    if not unreal.EditorAssetLibrary.does_directory_exist(mat_folder):
        unreal.EditorAssetLibrary.make_directory(mat_folder)

    mat_name = "M_ABFP_CreatureTexturedMaster"
    mat_asset_path = f"{mat_folder}/{mat_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(mat_asset_path):
        mat = unreal.EditorAssetLibrary.load_asset(mat_asset_path)
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            mat_name, mat_folder, unreal.Material, factory
        )
    if not isinstance(mat, unreal.Material):
        return None

    default_white = unreal.EditorAssetLibrary.load_asset("/Engine/EngineResources/WhiteSquareTexture")
    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_skeletal_mesh", True)

    base_tex = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -760, -240)
    base_tex.set_editor_property("parameter_name", "BaseTexture")
    if isinstance(default_white, unreal.Texture2D):
        base_tex.texture = default_white

    var_tint = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -760, -480)
    var_tint.set_editor_property("parameter_name", "VariantTint")
    var_tint.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))

    tint_str = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -760, -340)
    tint_str.set_editor_property("parameter_name", "TintStrength")
    tint_str.set_editor_property("default_value", 0.0)

    def make_scalar(name, val, x, y):
        n = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, x, y)
        n.set_editor_property("parameter_name", name)
        n.set_editor_property("default_value", float(val))
        return n

    u_min = make_scalar("TintUMin", 0.0, -1080, 100)
    v_min = make_scalar("TintVMin", 0.0, -1080, 190)
    u_max = make_scalar("TintUMax", 1.0, -1080, 280)
    v_max = make_scalar("TintVMax", 1.0, -1080, 370)
    rough_p = make_scalar("Roughness", 0.78, -320, 440)

    rim_col = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -560, 560)
    rim_col.set_editor_property("parameter_name", "RimColor")
    rim_col.set_editor_property("default_value", unreal.LinearColor(0.26, 0.22, 0.18, 1.0))
    rim_str = make_scalar("RimStrength", 0.08, -560, 720)

    alpha_node = tint_str
    try:
        tc = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1240, 200)
        frac_tc = mel.create_material_expression(mat, unreal.MaterialExpressionFrac, -1100, 0)
        connect_single_input(mel, tc, "", frac_tc)

        u_ch = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -960, -20)
        u_ch.set_editor_property("r", True)
        u_ch.set_editor_property("g", False)
        u_ch.set_editor_property("b", False)
        u_ch.set_editor_property("a", False)
        connect_single_input(mel, frac_tc, "", u_ch)

        v_ch = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -960, 60)
        v_ch.set_editor_property("r", False)
        v_ch.set_editor_property("g", True)
        v_ch.set_editor_property("b", False)
        v_ch.set_editor_property("a", False)
        connect_single_input(mel, frac_tc, "", v_ch)

        sharp = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -860, 420)
        sharp.set_editor_property("r", 200.0)

        def step_ge(a_node, b_node, gx, gy):
            sub = mel.create_material_expression(mat, unreal.MaterialExpressionSubtract, gx, gy)
            mel.connect_material_expressions(a_node, "", sub, "A")
            mel.connect_material_expressions(b_node, "", sub, "B")
            mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, gx + 120, gy)
            mel.connect_material_expressions(sub, "", mul, "A")
            mel.connect_material_expressions(sharp, "", mul, "B")
            sat = mel.create_material_expression(mat, unreal.MaterialExpressionSaturate, gx + 230, gy)
            connect_single_input(mel, mul, "", sat)
            return sat

        ge_u = step_ge(u_ch, u_min, -800, 80)
        le_u = step_ge(u_max, u_ch, -800, 160)
        ge_v = step_ge(v_ch, v_min, -800, 240)
        le_v = step_ge(v_max, v_ch, -800, 320)

        in_u = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -440, 110)
        mel.connect_material_expressions(ge_u, "", in_u, "A")
        mel.connect_material_expressions(le_u, "", in_u, "B")

        in_v = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -440, 260)
        mel.connect_material_expressions(ge_v, "", in_v, "A")
        mel.connect_material_expressions(le_v, "", in_v, "B")

        in_box = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -300, 180)
        mel.connect_material_expressions(in_u, "", in_box, "A")
        mel.connect_material_expressions(in_v, "", in_box, "B")

        alpha_mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -160, 120)
        mel.connect_material_expressions(in_box, "", alpha_mul, "A")
        mel.connect_material_expressions(tint_str, "", alpha_mul, "B")
        tint_scale = make_scalar("TintScale", 1.0, -300, 60)
        alpha_scaled = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -20, 120)
        mel.connect_material_expressions(alpha_mul, "", alpha_scaled, "A")
        mel.connect_material_expressions(tint_scale, "", alpha_scaled, "B")
        alpha_node = alpha_scaled
    except Exception as exc:
        unreal.log_warning(f"[ABFP] CreatureTexturedMaster UV mask fallback: {exc}")

    lum_w = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -640, -340)
    lum_w.set_editor_property("constant", unreal.LinearColor(0.299, 0.587, 0.114, 1.0))
    lum_dot = mel.create_material_expression(mat, unreal.MaterialExpressionDotProduct, -480, -320)
    mel.connect_material_expressions(base_tex, "", lum_dot, "A")
    mel.connect_material_expressions(lum_w, "", lum_dot, "B")

    # BaseTexture is decoded to linear space in UE5 (so medium-dark red/brown albedos like abfp_ant
    # have linear lum ~0.08-0.15). Taking Sqrt(Max(lum, 0.001)) restores perceptual detail contrast so
    # white/silver/yellow variants of dark base meshes stay unmistakably bright while black variants stay obsidian.
    lum_detail = lum_dot
    try:
        lum_eps = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -480, -240)
        lum_eps.set_editor_property("r", 0.001)
        lum_safe = mel.create_material_expression(mat, unreal.MaterialExpressionMax, -360, -320)
        mel.connect_material_expressions(lum_dot, "", lum_safe, "A")
        mel.connect_material_expressions(lum_eps, "", lum_safe, "B")
        lum_sqrt = mel.create_material_expression(mat, unreal.MaterialExpressionSquareRoot, -250, -320)
        if connect_single_input(mel, lum_safe, "", lum_sqrt):
            lum_detail = lum_sqrt
    except Exception as exc:
        unreal.log_warning(f"[ABFP] CreatureTexturedMaster sqrt luminance fallback: {exc}")

    lum_k = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -250, -240)
    lum_k.set_editor_property("r", 1.25)
    lum_sc = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -140, -320)
    mel.connect_material_expressions(lum_detail, "", lum_sc, "A")
    mel.connect_material_expressions(lum_k, "", lum_sc, "B")

    lum_b = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -140, -240)
    lum_b.set_editor_property("r", 0.12)
    lum_add = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, -30, -320)
    mel.connect_material_expressions(lum_sc, "", lum_add, "A")
    mel.connect_material_expressions(lum_b, "", lum_add, "B")

    lum_clamped = lum_add
    try:
        cl_node = mel.create_material_expression(mat, unreal.MaterialExpressionClamp, 50, -320)
        cl_node.set_editor_property("min_default", 0.12)
        cl_node.set_editor_property("max_default", 1.28)
        if connect_single_input(mel, lum_add, "", cl_node):
            lum_clamped = cl_node
    except Exception:
        pass

    recol = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 140, -380)
    mel.connect_material_expressions(var_tint, "", recol, "A")
    mel.connect_material_expressions(lum_clamped, "", recol, "B")

    alpha_sat = alpha_node
    try:
        sat_a = mel.create_material_expression(mat, unreal.MaterialExpressionSaturate, 80, 120)
        if connect_single_input(mel, alpha_node, "", sat_a):
            alpha_sat = sat_a
    except Exception:
        pass

    final_lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 250, -220)
    mel.connect_material_expressions(base_tex, "", final_lerp, "A")
    mel.connect_material_expressions(recol, "", final_lerp, "B")
    mel.connect_material_expressions(alpha_sat, "", final_lerp, "Alpha")

    mel.connect_material_property(final_lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # Optional full PBR Normal + glTF ORM (G=Roughness, B=Metallic) maps for hyper-real GLBs
    rough_out = rough_p
    try:
        flat_nrm = _ensure_solid_helper_texture("T_ABFP_FlatNormal", mat_folder, (128, 128, 255), is_normal=True)
        if flat_nrm is None:
            eng_nor = unreal.EditorAssetLibrary.load_asset("/Engine/EngineMaterials/DefaultNormal")
            if isinstance(eng_nor, unreal.Texture2D):
                flat_nrm = eng_nor
        def_orm = _ensure_solid_helper_texture("T_ABFP_DefaultORM", mat_folder, (255, 199, 0), is_normal=False)
        if flat_nrm:
            nrm_tex = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -220, 320)
            nrm_tex.set_editor_property("parameter_name", "NormalTexture")
            nrm_tex.texture = flat_nrm
            nrm_tex.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
            connect_rgb_to_property(mel, nrm_tex, unreal.MaterialProperty.MP_NORMAL, "CreatureTexturedMaster.Normal")
        if def_orm:
            use_orm = make_scalar("UseORMTexture", 0.0, -320, 520)
            orm_tex = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -520, 420)
            orm_tex.set_editor_property("parameter_name", "ORMTexture")
            orm_tex.texture = def_orm
            orm_tex.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
            rough_floor = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -340, 410)
            rough_floor.set_editor_property("r", 0.28)
            rough_clamped = mel.create_material_expression(mat, unreal.MaterialExpressionMax, -200, 420)
            mel.connect_material_expressions(orm_tex, "G", rough_clamped, "A")
            mel.connect_material_expressions(rough_floor, "", rough_clamped, "B")
            rough_lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -60, 440)
            mel.connect_material_expressions(rough_p, "", rough_lerp, "A")
            mel.connect_material_expressions(rough_clamped, "", rough_lerp, "B")
            mel.connect_material_expressions(use_orm, "", rough_lerp, "Alpha")
            rough_out = rough_lerp
            met_damp = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -320, 580)
            met_damp.set_editor_property("r", 0.80)
            met_scaled = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -180, 540)
            mel.connect_material_expressions(orm_tex, "B", met_scaled, "A")
            mel.connect_material_expressions(met_damp, "", met_scaled, "B")
            met_mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -40, 540)
            mel.connect_material_expressions(met_scaled, "", met_mul, "A")
            mel.connect_material_expressions(use_orm, "", met_mul, "B")
            mel.connect_material_property(met_mul, "", unreal.MaterialProperty.MP_METALLIC)
    except Exception as exc:
        unreal.log_warning(f"[ABFP] CreatureTexturedMaster PBR Normal/ORM wiring skipped: {exc}")

    mel.connect_material_property(rough_out, "", unreal.MaterialProperty.MP_ROUGHNESS)

    try:
        fresnel = mel.create_material_expression(mat, unreal.MaterialExpressionFresnel, -360, 560)
        try:
            fresnel.set_editor_property("exponent", 3.2)
            fresnel.set_editor_property("base_reflect_fraction", 0.04)
        except Exception:
            pass
        rim_m1 = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -180, 560)
        mel.connect_material_expressions(fresnel, "", rim_m1, "A")
        mel.connect_material_expressions(rim_col, "", rim_m1, "B")
        rim_m2 = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -20, 580)
        mel.connect_material_expressions(rim_m1, "", rim_m2, "A")
        mel.connect_material_expressions(rim_str, "", rim_m2, "B")
        mel.connect_material_property(rim_m2, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    except Exception as exc:
        unreal.log_warning(f"[ABFP] CreatureTexturedMaster Fresnel rim skipped: {exc}")

    wire_creature_vertex_motion(mel, mat, "CreatureTexturedMaster")

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(mat_asset_path, only_if_is_dirty=False)
    return mat


def _tex_name_tokens(name: str) -> set:
    return {tok for tok in re.split(r"[^a-z0-9]+", name.lower()) if tok}


def _is_normal_tex_name(name: str) -> bool:
    nl = name.lower()
    toks = _tex_name_tokens(nl)
    return bool(toks & {"normal", "normalmap", "nor", "nrm"} or "normal" in nl)


def _is_orm_tex_name(name: str) -> bool:
    nl = name.lower()
    toks = _tex_name_tokens(nl)
    return bool(
        toks & {"orm", "arm", "rough", "roughness", "metal", "metallic", "metallicroughness", "ao", "occlusion"}
        or "metallicroughness" in nl
        or "roughness" in nl
        or "metallic" in nl
    )


def extract_base_color_texture_from_mat(orig_mat):
    """Extract the albedo Texture2D from an Interchange-imported Material or MaterialInstance."""
    if not orig_mat:
        return None
    if isinstance(orig_mat, unreal.MaterialInstance):
        for pname in ("BaseColorTexture", "Texture", "BaseTexture", "Albedo", "DiffuseTexture"):
            try:
                t = orig_mat.get_texture_parameter_value(pname)
                if isinstance(t, unreal.Texture2D):
                    return t
            except Exception:
                continue
    try:
        used = unreal.MaterialEditingLibrary.get_used_textures(orig_mat)
        candidates = []
        for t in used or []:
            if not isinstance(t, unreal.Texture2D):
                continue
            nl = t.get_name().lower()
            if _is_normal_tex_name(nl) or _is_orm_tex_name(nl) or "emissive" in nl:
                continue
            candidates.append(t)
        if candidates:
            return candidates[0]
    except Exception:
        pass
    return None


def glb_has_skeleton(glb_path: Path) -> bool:
    """Fast zero-dependency inspection of a binary .glb JSON chunk to detect if it
    contains a glTF skeleton (`skins` array) for automatic StaticMesh vs SkeletalMesh import."""
    try:
        with glb_path.open("rb") as f:
            hdr = f.read(20)
            if len(hdr) < 20 or hdr[:4] != b"glTF":
                return False
            chunk_len, chunk_type = struct.unpack("<II", hdr[12:20])
            if chunk_type != 0x4E4F534A:  # 'JSON'
                return False
            doc = json.loads(f.read(chunk_len).decode("utf-8", errors="ignore"))
            skins = doc.get("skins")
            return bool(isinstance(skins, list) and len(skins) > 0)
    except Exception:
        return False


def extract_pbr_textures_from_mat(orig_mat):
    """Extract (BaseColor, Normal, MetallicRoughness/ORM) Texture2D maps from an
    Interchange-imported glTF Material or MaterialInstance."""
    base_tex = extract_base_color_texture_from_mat(orig_mat)
    normal_tex = None
    orm_tex = None
    if not orig_mat:
        return base_tex, normal_tex, orm_tex
    if isinstance(orig_mat, unreal.MaterialInstance):
        for pname in ("NormalTexture", "Normal", "NormalMap"):
            try:
                t = orig_mat.get_texture_parameter_value(pname)
                if isinstance(t, unreal.Texture2D):
                    normal_tex = t
                    break
            except Exception:
                continue
        for pname in ("MetallicRoughnessTexture", "RoughnessTexture", "ORMTexture", "ARMTexture", "SpecularTexture"):
            try:
                t = orig_mat.get_texture_parameter_value(pname)
                if isinstance(t, unreal.Texture2D):
                    orm_tex = t
                    break
            except Exception:
                continue
    try:
        used = unreal.MaterialEditingLibrary.get_used_textures(orig_mat) or []
        for t in used:
            if not isinstance(t, unreal.Texture2D) or t == base_tex:
                continue
            nl = t.get_name().lower()
            if normal_tex is None and _is_normal_tex_name(nl):
                normal_tex = t
            elif orm_tex is None and _is_orm_tex_name(nl):
                orm_tex = t
    except Exception:
        pass
    return base_tex, normal_tex, orm_tex


def wrap_creature_mesh_with_variant_materials(
    mesh_obj, entry: dict, textured_master, is_hyperreal: bool = False, dest_folder: str = ""
):
    """Assign lightweight MaterialInstanceConstants derived from M_ABFP_CreatureTexturedMaster
    onto every textured slot of mesh_obj so runtime Angband d_attr selective tinting, full PBR
    Normal/ORM maps, and boss/elemental rim effects work uniformly across all textured GLB creatures."""
    if not mesh_obj or not isinstance(textured_master, unreal.Material):
        return 0
    mat_folder = "/Game/Assets/Materials/Creatures"
    if not unreal.EditorAssetLibrary.does_directory_exist(mat_folder):
        unreal.EditorAssetLibrary.make_directory(mat_folder)

    rect = [0.0, 0.0, 1.0, 1.0] if is_hyperreal else entry.get("tint_uv_rect", [0.0, 0.0, 1.0, 1.0])
    roughness = float(entry.get("fallback_roughness", 0.78))
    # Keep full TintScale=1.0 on all creature materials; ABFPCreatureActor.cpp selectively
    # drives TintStrength=0.90 for explicit Angband color/elemental variants (giant white ant,
    # giant black ant, blue yeek, green naga, silver mouse, dragons, jellies, molds, etc.)
    # and TintStrength=0.0 for natural uncolored species (townsfolk, soldier ant, Morgoth).
    hr_tint_scale = 1.0
    mel = unreal.MaterialEditingLibrary
    wrapped = 0

    def _process_slots(prop_name):
        nonlocal wrapped
        slots = list(mesh_obj.get_editor_property(prop_name) or [])
        changed = False
        for idx, sm in enumerate(slots):
            tex, nrm_tex, orm_tex = extract_pbr_textures_from_mat(sm.material_interface)
            if (tex is None or orm_tex is None) and dest_folder:
                f_alb, f_orm, f_nor = _find_item_pbr_textures(sm.material_interface, dest_folder)
                if tex is None:
                    tex = f_alb
                if orm_tex is None:
                    orm_tex = f_orm
                if nrm_tex is None:
                    nrm_tex = f_nor
            if not tex:
                continue
            try:
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
                tex.set_editor_property("srgb", True)
                unreal.EditorAssetLibrary.save_loaded_asset(tex)
            except Exception:
                pass
            suffix = "_HR" if is_hyperreal else ""
            inst_name = f"MI_ABFP_CreatureTex_{entry['id']}{suffix}_{idx}"
            inst_path = f"{mat_folder}/{inst_name}"
            if unreal.EditorAssetLibrary.does_asset_exist(inst_path):
                mic = unreal.EditorAssetLibrary.load_asset(inst_path)
            else:
                mic = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                    inst_name, mat_folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()
                )
            if not isinstance(mic, unreal.MaterialInstanceConstant):
                continue
            try:
                mel.clear_all_material_instance_parameters(mic)
            except Exception:
                pass
            mel.set_material_instance_parent(mic, textured_master)
            mel.set_material_instance_texture_parameter_value(mic, "BaseTexture", tex)
            mel.set_material_instance_scalar_parameter_value(mic, "Roughness", roughness)
            mel.set_material_instance_scalar_parameter_value(mic, "TintScale", hr_tint_scale)
            if nrm_tex is not None:
                try:
                    nrm_tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                    nrm_tex.set_editor_property("srgb", False)
                    unreal.EditorAssetLibrary.save_loaded_asset(nrm_tex)
                    if nrm_tex.get_editor_property("compression_settings") == unreal.TextureCompressionSettings.TC_NORMALMAP:
                        mel.set_material_instance_texture_parameter_value(mic, "NormalTexture", nrm_tex)
                except Exception:
                    pass
            if orm_tex is not None:
                try:
                    orm_tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
                    orm_tex.set_editor_property("srgb", False)
                    unreal.EditorAssetLibrary.save_loaded_asset(orm_tex)
                    if orm_tex.get_editor_property("compression_settings") == unreal.TextureCompressionSettings.TC_MASKS:
                        mel.set_material_instance_texture_parameter_value(mic, "ORMTexture", orm_tex)
                        mel.set_material_instance_scalar_parameter_value(mic, "UseORMTexture", 1.0)
                    else:
                        mel.set_material_instance_scalar_parameter_value(mic, "UseORMTexture", 0.0)
                except Exception:
                    mel.set_material_instance_scalar_parameter_value(mic, "UseORMTexture", 0.0)
            else:
                mel.set_material_instance_scalar_parameter_value(mic, "UseORMTexture", 0.0)
            if is_hyperreal or idx == 0 or entry["id"] == "cc0_mimic":
                mel.set_material_instance_scalar_parameter_value(mic, "TintUMin", float(rect[0]))
                mel.set_material_instance_scalar_parameter_value(mic, "TintVMin", float(rect[1]))
                mel.set_material_instance_scalar_parameter_value(mic, "TintUMax", float(rect[2]))
                mel.set_material_instance_scalar_parameter_value(mic, "TintVMax", float(rect[3]))
            else:
                mel.set_material_instance_scalar_parameter_value(mic, "TintUMin", 0.0)
                mel.set_material_instance_scalar_parameter_value(mic, "TintVMin", 0.0)
                mel.set_material_instance_scalar_parameter_value(mic, "TintUMax", 0.0)
                mel.set_material_instance_scalar_parameter_value(mic, "TintVMax", 0.0)
            try:
                mel.update_material_instance(mic)
            except Exception:
                pass
            unreal.EditorAssetLibrary.save_asset(inst_path, only_if_is_dirty=False)
            sm.material_interface = mic
            changed = True
            wrapped += 1
        if changed:
            mesh_obj.set_editor_property(prop_name, slots)
            unreal.EditorAssetLibrary.save_loaded_asset(mesh_obj)

    if isinstance(mesh_obj, unreal.StaticMesh):
        _process_slots("static_materials")
    elif isinstance(mesh_obj, unreal.SkeletalMesh):
        _process_slots("materials")
    return wrapped


def _ensure_solid_helper_texture(tex_name: str, dest_folder: str, rgb: tuple, is_normal: bool = False):
    """Create or load a tiny 4x4 PNG Texture2D with exact Masks or Normal compression so
    MaterialExpressionTextureSampleParameter2D defaults always match sampler_type cleanly."""
    asset_path = f"{dest_folder}/{tex_name}"
    desired_cs = (
        unreal.TextureCompressionSettings.TC_NORMALMAP
        if is_normal
        else unreal.TextureCompressionSettings.TC_MASKS
    )
    tex = None
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        loaded = unreal.EditorAssetLibrary.load_asset(asset_path)
        if isinstance(loaded, unreal.Texture2D):
            tex = loaded

    if tex is None:
        w = h = 4
        raw = bytearray()
        r, g, b = int(rgb[0]), int(rgb[1]), int(rgb[2])
        for _ in range(h):
            raw.append(0)
            for _ in range(w):
                raw.extend((r, g, b))

        def _chunk(ct, data):
            crc = zlib.crc32(ct + data) & 0xFFFFFFFF
            return struct.pack(">I", len(data)) + ct + data + struct.pack(">I", crc)

        ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        png_bytes = (
            b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), level=6))
            + _chunk(b"IEND", b"")
        )
        tmp_dir = Path(unreal.Paths.project_saved_dir()) / "ABFP_TempTextures"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        tmp_png = tmp_dir / f"{tex_name}.png"
        tmp_png.write_bytes(png_bytes)

        paths = import_asset(tmp_png, dest_folder, is_skeletal=False, asset_name=tex_name)
        tex = find_asset_in_paths_or_folder(paths, dest_folder, unreal.Texture2D, tex_name)

    if isinstance(tex, unreal.Texture2D):
        try:
            tex.set_editor_property("compression_settings", desired_cs)
            tex.set_editor_property("srgb", False)
            unreal.EditorAssetLibrary.save_loaded_asset(tex)
            actual_cs = tex.get_editor_property("compression_settings")
            if actual_cs != desired_cs:
                unreal.log_warning(f"[ABFP] Helper texture {tex_name} compression mismatch: {actual_cs} != {desired_cs}")
                return None
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Could not configure helper texture {tex_name}: {exc}")
            return None
        return tex
    return None


def build_item_pbr_master_material():
    """Build ONE shared full-PBR Master Material (M_ABFP_ItemPBRMaster) for dropped & wielded
    Angband items supporting Albedo + ORM (AO/Roughness/Metallic) + Tangent Normal Map +
    selective UV-box Angband flavor tinting + artifact/ego Fresnel rim (default 0.0, zero wobble)."""
    mat_folder = "/Game/Assets/Materials/Items"
    if not unreal.EditorAssetLibrary.does_directory_exist(mat_folder):
        unreal.EditorAssetLibrary.make_directory(mat_folder)

    default_orm = _ensure_solid_helper_texture("T_ABFP_DefaultItemORM", mat_folder, (255, 165, 0), is_normal=False)
    default_nor = _ensure_solid_helper_texture("T_ABFP_DefaultItemNormal", mat_folder, (128, 128, 255), is_normal=True)
    if default_nor is None:
        eng_nor = unreal.EditorAssetLibrary.load_asset("/Engine/EngineMaterials/DefaultNormal")
        if isinstance(eng_nor, unreal.Texture2D):
            default_nor = eng_nor
    default_white = unreal.EditorAssetLibrary.load_asset("/Engine/EngineResources/WhiteSquareTexture")

    mat_name = "M_ABFP_ItemPBRMaster"
    mat_asset_path = f"{mat_folder}/{mat_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(mat_asset_path):
        mat = unreal.EditorAssetLibrary.load_asset(mat_asset_path)
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            mat_name, mat_folder, unreal.Material, factory
        )
    if not isinstance(mat, unreal.Material):
        return None

    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(mat)

    base_tex = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -760, -260)
    base_tex.set_editor_property("parameter_name", "BaseTexture")
    if isinstance(default_white, unreal.Texture2D):
        base_tex.texture = default_white

    var_tint = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -760, -500)
    var_tint.set_editor_property("parameter_name", "VariantTint")
    var_tint.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))

    tint_str = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -760, -360)
    tint_str.set_editor_property("parameter_name", "TintStrength")
    tint_str.set_editor_property("default_value", 0.0)

    def make_scalar(name, val, x, y):
        n = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, x, y)
        n.set_editor_property("parameter_name", name)
        n.set_editor_property("default_value", float(val))
        return n

    u_min = make_scalar("TintUMin", 0.0, -1080, 100)
    v_min = make_scalar("TintVMin", 0.0, -1080, 190)
    u_max = make_scalar("TintUMax", 1.0, -1080, 280)
    v_max = make_scalar("TintVMax", 1.0, -1080, 370)

    rim_col = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -560, 720)
    rim_col.set_editor_property("parameter_name", "RimColor")
    rim_col.set_editor_property("default_value", unreal.LinearColor(1.0, 0.85, 0.35, 1.0))
    rim_str = make_scalar("RimStrength", 0.0, -560, 880)

    alpha_node = tint_str
    try:
        tc = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1240, 200)
        frac_tc = mel.create_material_expression(mat, unreal.MaterialExpressionFrac, -1100, 0)
        connect_single_input(mel, tc, "", frac_tc)

        u_ch = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -960, -20)
        u_ch.set_editor_property("r", True)
        u_ch.set_editor_property("g", False)
        u_ch.set_editor_property("b", False)
        u_ch.set_editor_property("a", False)
        connect_single_input(mel, frac_tc, "", u_ch)

        v_ch = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -960, 60)
        v_ch.set_editor_property("r", False)
        v_ch.set_editor_property("g", True)
        v_ch.set_editor_property("b", False)
        v_ch.set_editor_property("a", False)
        connect_single_input(mel, frac_tc, "", v_ch)

        sharp = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -860, 420)
        sharp.set_editor_property("r", 200.0)

        def step_ge(a_node, b_node, gx, gy):
            sub = mel.create_material_expression(mat, unreal.MaterialExpressionSubtract, gx, gy)
            mel.connect_material_expressions(a_node, "", sub, "A")
            mel.connect_material_expressions(b_node, "", sub, "B")
            mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, gx + 120, gy)
            mel.connect_material_expressions(sub, "", mul, "A")
            mel.connect_material_expressions(sharp, "", mul, "B")
            sat = mel.create_material_expression(mat, unreal.MaterialExpressionSaturate, gx + 230, gy)
            connect_single_input(mel, mul, "", sat)
            return sat

        ge_u = step_ge(u_ch, u_min, -800, 80)
        le_u = step_ge(u_max, u_ch, -800, 160)
        ge_v = step_ge(v_ch, v_min, -800, 240)
        le_v = step_ge(v_max, v_ch, -800, 320)

        in_u = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -440, 110)
        mel.connect_material_expressions(ge_u, "", in_u, "A")
        mel.connect_material_expressions(le_u, "", in_u, "B")

        in_v = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -440, 260)
        mel.connect_material_expressions(ge_v, "", in_v, "A")
        mel.connect_material_expressions(le_v, "", in_v, "B")

        in_box = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -300, 180)
        mel.connect_material_expressions(in_u, "", in_box, "A")
        mel.connect_material_expressions(in_v, "", in_box, "B")

        alpha_mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -160, 120)
        mel.connect_material_expressions(in_box, "", alpha_mul, "A")
        mel.connect_material_expressions(tint_str, "", alpha_mul, "B")
        item_tint_scale = make_scalar("TintScale", 1.0, -300, 60)
        alpha_scaled = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -20, 120)
        mel.connect_material_expressions(alpha_mul, "", alpha_scaled, "A")
        mel.connect_material_expressions(item_tint_scale, "", alpha_scaled, "B")
        alpha_node = alpha_scaled
    except Exception as exc:
        unreal.log_warning(f"[ABFP] ItemPBRMaster UV mask fallback: {exc}")

    lum_w = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -520, -340)
    lum_w.set_editor_property("constant", unreal.LinearColor(0.299, 0.587, 0.114, 1.0))
    lum_dot = mel.create_material_expression(mat, unreal.MaterialExpressionDotProduct, -360, -320)
    mel.connect_material_expressions(base_tex, "", lum_dot, "A")
    mel.connect_material_expressions(lum_w, "", lum_dot, "B")

    lum_k = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -360, -240)
    lum_k.set_editor_property("r", 1.38)
    lum_sc = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -220, -320)
    mel.connect_material_expressions(lum_dot, "", lum_sc, "A")
    mel.connect_material_expressions(lum_k, "", lum_sc, "B")

    lum_b = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -220, -240)
    lum_b.set_editor_property("r", 0.05)
    lum_add = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, -90, -320)
    mel.connect_material_expressions(lum_sc, "", lum_add, "A")
    mel.connect_material_expressions(lum_b, "", lum_add, "B")

    recol = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 40, -380)
    mel.connect_material_expressions(var_tint, "", recol, "A")
    mel.connect_material_expressions(lum_add, "", recol, "B")

    final_lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 190, -220)
    mel.connect_material_expressions(base_tex, "", final_lerp, "A")
    mel.connect_material_expressions(recol, "", final_lerp, "B")
    mel.connect_material_expressions(alpha_node, "", final_lerp, "Alpha")
    mel.connect_material_property(final_lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # Full per-texel ORM (R=AO when UseAO=1, G=Roughness, B=Metallic)
    if default_orm:
        orm_tex = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -420, 420)
        orm_tex.set_editor_property("parameter_name", "ORMTexture")
        orm_tex.texture = default_orm
        orm_tex.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
        use_ao = make_scalar("UseAO", 1.0, -420, 320)
        ao_one = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -280, 320)
        ao_one.set_editor_property("r", 1.0)
        ao_lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -120, 360)
        mel.connect_material_expressions(ao_one, "", ao_lerp, "A")
        mel.connect_material_expressions(orm_tex, "R", ao_lerp, "B")
        mel.connect_material_expressions(use_ao, "", ao_lerp, "Alpha")
        mel.connect_material_property(ao_lerp, "", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
        rough_floor = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -280, 460)
        rough_floor.set_editor_property("r", 0.14)
        rough_clamped = mel.create_material_expression(mat, unreal.MaterialExpressionMax, -120, 460)
        mel.connect_material_expressions(orm_tex, "G", rough_clamped, "A")
        mel.connect_material_expressions(rough_floor, "", rough_clamped, "B")
        mel.connect_material_property(rough_clamped, "", unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(orm_tex, "B", unreal.MaterialProperty.MP_METALLIC)
    else:
        rough_p = make_scalar("Roughness", 0.45, -320, 440)
        mel.connect_material_property(rough_p, "", unreal.MaterialProperty.MP_ROUGHNESS)

    # Full tangent-space Normal map
    if default_nor:
        nor_tex = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -420, 580)
        nor_tex.set_editor_property("parameter_name", "NormalTexture")
        nor_tex.texture = default_nor
        nor_tex.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
        connect_rgb_to_property(mel, nor_tex, unreal.MaterialProperty.MP_NORMAL, "ItemPBRMaster.Normal")

    # Optional rarity/artifact Fresnel rim (defaults to 0.0 so mundane items never glow)
    try:
        fresnel = mel.create_material_expression(mat, unreal.MaterialExpressionFresnel, -360, 760)
        try:
            fresnel.set_editor_property("exponent", 3.6)
            fresnel.set_editor_property("base_reflect_fraction", 0.04)
        except Exception:
            pass
        rim_m1 = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -180, 760)
        mel.connect_material_expressions(fresnel, "", rim_m1, "A")
        mel.connect_material_expressions(rim_col, "", rim_m1, "B")
        rim_m2 = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -20, 780)
        mel.connect_material_expressions(rim_m1, "", rim_m2, "A")
        mel.connect_material_expressions(rim_str, "", rim_m2, "B")
        mel.connect_material_property(rim_m2, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    except Exception as exc:
        unreal.log_warning(f"[ABFP] ItemPBRMaster Fresnel rim skipped: {exc}")

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(mat_asset_path, only_if_is_dirty=False)
    return mat


def _find_item_pbr_textures(orig_mat, dest_folder: str):
    """Extract (albedo_tex, orm_tex, normal_tex) from an Interchange-imported item folder/material.
    Scans dest_folder first so freshly re-imported 3-map GLB textures always take priority over
    any previously wrapped MaterialInstance or legacy single-texture assets."""
    tex_pool = []
    seen = set()

    def _add_tex(t):
        if not isinstance(t, unreal.Texture2D):
            return
        p = t.get_path_name()
        pl = p.lower()
        # Never accidentally pick engine fallbacks or our shared default helper textures
        if pl.startswith("/engine/") or "/materials/items/t_abfp_default" in pl or "whitesquare" in pl:
            return
        if p not in seen:
            seen.add(p)
            tex_pool.append(t)

    if unreal.EditorAssetLibrary.does_directory_exist(dest_folder):
        for ap in sorted(unreal.EditorAssetLibrary.list_assets(dest_folder, recursive=True, include_folder=False)):
            obj = unreal.EditorAssetLibrary.load_asset(ap)
            _add_tex(obj)

    if orig_mat:
        try:
            for t in unreal.MaterialEditingLibrary.get_used_textures(orig_mat) or []:
                _add_tex(t)
        except Exception:
            pass

    albedo = orm = normal = None
    legacy_albedo = None
    for t in tex_pool:
        nl = t.get_name().lower()
        if _is_normal_tex_name(nl):
            if normal is None:
                normal = t
        elif _is_orm_tex_name(nl):
            if orm is None:
                orm = t
        elif any(k in nl for k in ("_albedo", "basecolor", "diffuse")):
            if albedo is None:
                albedo = t
        elif "_tex" in nl:
            if legacy_albedo is None:
                legacy_albedo = t
    if albedo is None:
        albedo = legacy_albedo
    if albedo is None:
        for t in tex_pool:
            if t is not orm and t is not normal:
                albedo = t
                break
    return albedo, orm, normal


def wrap_item_mesh_with_pbr_materials(
    mesh_obj, entry: dict, dest_folder: str, item_pbr_master, is_hyperreal: bool = False
):
    """Assign full-PBR MaterialInstanceConstant derived from M_ABFP_ItemPBRMaster preserving
    Albedo + ORM + Normal maps while enabling selective Angband flavor tint & artifact shimmer."""
    if not mesh_obj or not isinstance(item_pbr_master, unreal.Material):
        return 0
    mat_folder = "/Game/Assets/Materials/Items"
    if not unreal.EditorAssetLibrary.does_directory_exist(mat_folder):
        unreal.EditorAssetLibrary.make_directory(mat_folder)

    rect = [0.0, 0.0, 1.0, 1.0] if is_hyperreal else entry.get("tint_uv_rect", [0.0, 0.0, 1.0, 1.0])
    mel = unreal.MaterialEditingLibrary
    slots = list(mesh_obj.get_editor_property("static_materials") or [])
    changed = False
    wrapped = 0

    for idx, sm in enumerate(slots):
        albedo, orm, normal = _find_item_pbr_textures(sm.material_interface, dest_folder)
        if not albedo:
            continue

        # Ensure exact UE 5.8 compression_settings + sRGB matching M_ABFP_ItemPBRMaster samplers
        albedo_ok = False
        try:
            albedo.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
            albedo.set_editor_property("srgb", True)
            unreal.EditorAssetLibrary.save_loaded_asset(albedo)
            albedo_ok = (albedo.get_editor_property("compression_settings") == unreal.TextureCompressionSettings.TC_DEFAULT)
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Could not configure albedo texture for {entry['id']}: {exc}")
        if not albedo_ok:
            continue

        orm_ok = False
        if orm:
            try:
                orm.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
                orm.set_editor_property("srgb", False)
                unreal.EditorAssetLibrary.save_loaded_asset(orm)
                orm_ok = (orm.get_editor_property("compression_settings") == unreal.TextureCompressionSettings.TC_MASKS)
            except Exception as exc:
                unreal.log_warning(f"[ABFP] Could not configure ORM texture for {entry['id']}: {exc}")

        normal_ok = False
        if normal:
            try:
                normal.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                normal.set_editor_property("srgb", False)
                unreal.EditorAssetLibrary.save_loaded_asset(normal)
                normal_ok = (normal.get_editor_property("compression_settings") == unreal.TextureCompressionSettings.TC_NORMALMAP)
            except Exception as exc:
                unreal.log_warning(f"[ABFP] Could not configure Normal texture for {entry['id']}: {exc}")

        suffix = "_HR" if is_hyperreal else ""
        inst_name = f"MI_ABFP_ItemPBR_{entry['id']}{suffix}_{idx}"
        inst_path = f"{mat_folder}/{inst_name}"
        if unreal.EditorAssetLibrary.does_asset_exist(inst_path):
            mic = unreal.EditorAssetLibrary.load_asset(inst_path)
        else:
            mic = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                inst_name, mat_folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()
            )
        if not isinstance(mic, unreal.MaterialInstanceConstant):
            continue
        try:
            mel.clear_all_material_instance_parameters(mic)
        except Exception:
            pass
        mel.set_material_instance_parent(mic, item_pbr_master)
        mel.set_material_instance_texture_parameter_value(mic, "BaseTexture", albedo)
        if orm and orm_ok:
            mel.set_material_instance_texture_parameter_value(mic, "ORMTexture", orm)
        if normal and normal_ok:
            mel.set_material_instance_texture_parameter_value(mic, "NormalTexture", normal)
        mel.set_material_instance_scalar_parameter_value(mic, "UseAO", 0.0 if is_hyperreal else 1.0)
        mel.set_material_instance_scalar_parameter_value(mic, "TintScale", 0.28 if is_hyperreal else 1.0)
        mel.set_material_instance_scalar_parameter_value(mic, "TintUMin", float(rect[0]))
        mel.set_material_instance_scalar_parameter_value(mic, "TintVMin", float(rect[1]))
        mel.set_material_instance_scalar_parameter_value(mic, "TintUMax", float(rect[2]))
        mel.set_material_instance_scalar_parameter_value(mic, "TintVMax", float(rect[3]))
        mel.set_material_instance_scalar_parameter_value(mic, "RimStrength", 0.0)
        try:
            mel.update_material_instance(mic)
        except Exception:
            pass
        unreal.EditorAssetLibrary.save_asset(inst_path, only_if_is_dirty=False)
        sm.material_interface = mic
        changed = True
        wrapped += 1
        if idx == 0:
            unreal.log(
                f"[ABFP] ItemPBR {entry['id']}{suffix}: albedo={albedo.get_name()} "
                f"orm={orm.get_name() if (orm and orm_ok) else 'default'} "
                f"nor={normal.get_name() if (normal and normal_ok) else 'default'}"
            )

    if changed:
        mesh_obj.set_editor_property("static_materials", slots)
        unreal.EditorAssetLibrary.save_loaded_asset(mesh_obj)
    return wrapped


def build_contact_shadow_material():
    """Build a single ultra-cheap translucent radial contact-shadow disc Material
    (M_ABFP_ContactShadow) placed under creatures so every monster looks grounded on the floor
    with zero dynamic shadow-map cost."""
    mat_folder = "/Game/Assets/Materials/Creatures"
    if not unreal.EditorAssetLibrary.does_directory_exist(mat_folder):
        unreal.EditorAssetLibrary.make_directory(mat_folder)

    mat_name = "M_ABFP_ContactShadow"
    mat_asset_path = f"{mat_folder}/{mat_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(mat_asset_path):
        mat = unreal.EditorAssetLibrary.load_asset(mat_asset_path)
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            mat_name, mat_folder, unreal.Material, factory
        )
    if not isinstance(mat, unreal.Material):
        return None

    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    try:
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    except Exception:
        pass

    black = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -360, -180)
    black.set_editor_property("constant", unreal.LinearColor(0.0, 0.0, 0.0, 1.0))
    mel.connect_material_property(black, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    uv = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -980, 60)
    center = mel.create_material_expression(mat, unreal.MaterialExpressionConstant2Vector, -980, 180)
    center.set_editor_property("r", 0.5)
    center.set_editor_property("g", 0.5)

    delta = mel.create_material_expression(mat, unreal.MaterialExpressionSubtract, -780, 80)
    mel.connect_material_expressions(uv, "", delta, "A")
    mel.connect_material_expressions(center, "", delta, "B")

    dist_sq = mel.create_material_expression(mat, unreal.MaterialExpressionDotProduct, -600, 80)
    mel.connect_material_expressions(delta, "", dist_sq, "A")
    mel.connect_material_expressions(delta, "", dist_sq, "B")

    four = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -600, 200)
    four.set_editor_property("r", 4.0)
    norm_sq = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -440, 100)
    mel.connect_material_expressions(dist_sq, "", norm_sq, "A")
    mel.connect_material_expressions(four, "", norm_sq, "B")

    inv = mel.create_material_expression(mat, unreal.MaterialExpressionOneMinus, -300, 100)
    connect_single_input(mel, norm_sq, "", inv)

    clamped = mel.create_material_expression(mat, unreal.MaterialExpressionClamp, -180, 100)
    try:
        clamped.set_editor_property("min_default", 0.0)
        clamped.set_editor_property("max_default", 1.0)
    except Exception:
        pass
    connect_single_input(mel, inv, "", clamped)

    soft = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -40, 100)
    mel.connect_material_expressions(clamped, "", soft, "A")
    mel.connect_material_expressions(clamped, "", soft, "B")

    strength = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -40, 220)
    strength.set_editor_property("r", 0.62)
    opacity = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 100, 120)
    mel.connect_material_expressions(soft, "", opacity, "A")
    mel.connect_material_expressions(strength, "", opacity, "B")
    mel.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(mat_asset_path, only_if_is_dirty=False)
    return mat


def build_creature_color_material(entry_id: str, color_rgb, use_vertex_color: bool = False,
                                  roughness: float = 0.72, master_mat=None):
    """Build a lightweight MaterialInstanceConstant derived from M_ABFP_CreaturePBRMaster
    (with organic normal/roughness/rim detail and zero extra shader compiles) for untextured
    or vertex-colored CC0 creature meshes."""
    mat_folder = "/Game/Assets/Materials/Creatures"
    if not unreal.EditorAssetLibrary.does_directory_exist(mat_folder):
        unreal.EditorAssetLibrary.make_directory(mat_folder)

    r = float(color_rgb[0])
    g = float(color_rgb[1])
    b = float(color_rgb[2])

    if isinstance(master_mat, unreal.Material):
        inst_name = f"MI_ABFP_Creature_{entry_id}"
        inst_path = f"{mat_folder}/{inst_name}"
        if unreal.EditorAssetLibrary.does_asset_exist(inst_path):
            mic = unreal.EditorAssetLibrary.load_asset(inst_path)
        else:
            factory = unreal.MaterialInstanceConstantFactoryNew()
            mic = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                inst_name, mat_folder, unreal.MaterialInstanceConstant, factory
            )
        if isinstance(mic, unreal.MaterialInstanceConstant):
            mel = unreal.MaterialEditingLibrary
            mel.set_material_instance_parent(mic, master_mat)
            # Slightly darker crevice accent + subtle warm dungeon rim lift so dark fur/chitin reads clearly
            mel.set_material_instance_vector_parameter_value(
                mic, "BaseColor", unreal.LinearColor(r, g, b, 1.0)
            )
            mel.set_material_instance_vector_parameter_value(
                mic, "AccentColor", unreal.LinearColor(r * 0.48, g * 0.46, b * 0.44, 1.0)
            )
            mel.set_material_instance_vector_parameter_value(
                mic, "RimColor",
                unreal.LinearColor(min(1.0, r * 1.4 + 0.16), min(1.0, g * 1.3 + 0.13), min(1.0, b * 1.3 + 0.11), 1.0)
            )
            mel.set_material_instance_scalar_parameter_value(
                mic, "UseVertexColor", 1.0 if use_vertex_color else 0.0
            )
            rough_clamped = max(0.18, min(0.95, float(roughness)))
            mel.set_material_instance_scalar_parameter_value(mic, "RoughnessMin", max(0.14, rough_clamped - 0.24))
            mel.set_material_instance_scalar_parameter_value(mic, "RoughnessMax", min(0.96, rough_clamped + 0.10))
            mel.set_material_instance_scalar_parameter_value(mic, "RimStrength", 0.16)
            try:
                mel.update_material_instance(mic)
            except Exception:
                pass
            unreal.EditorAssetLibrary.save_asset(inst_path, only_if_is_dirty=False)
            return mic

    # Fallback: standalone material if master failed to build
    mat_name = f"M_ABFP_Creature_{entry_id}"
    mat_asset_path = f"{mat_folder}/{mat_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(mat_asset_path):
        mat = unreal.EditorAssetLibrary.load_asset(mat_asset_path)
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            mat_name, mat_folder, unreal.Material, factory
        )
    if not isinstance(mat, unreal.Material):
        return None
    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_skeletal_mesh", True)
    if use_vertex_color:
        vc = mel.create_material_expression(mat, unreal.MaterialExpressionVertexColor, -420, -140)
        connect_rgb_to_property(mel, vc, unreal.MaterialProperty.MP_BASE_COLOR, f"{mat_name}.VertexColor")
    else:
        col = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -360, -140)
        col.set_editor_property("constant", unreal.LinearColor(r, g, b, 1.0))
        mel.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -320, 100)
    rough.set_editor_property("r", float(roughness))
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(mat_asset_path, only_if_is_dirty=False)
    return mat


def decimate_creature_mesh(mesh, entry_id: str, lod0_tris: int = 24000,
                           lod1_tris: int = 6500, lod2_tris: int = 1800,
                           is_hyperreal: bool = False) -> None:
    """Build a 3-tier automatic LOD chain for creature meshes so close-up beasts render
    with crisp ~24K-triangle sculpted fidelity while mid/far monsters drop seamlessly to
    ~6.5K / ~1.8K triangles — high visual detail with zero GPU stalls."""
    if not mesh:
        return
    try:
        if isinstance(mesh, unreal.StaticMesh):
            sm_subsys = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
            if not sm_subsys:
                return
            tris = int(sm_subsys.get_number_triangles(mesh, 0))
            if tris <= 3000:
                return

            if tris > lod0_tris + 1500:
                p0 = max(0.04, min(1.0, float(lod0_tris) / float(tris)))
                p1 = max(0.015, min(p0 * 0.5, float(lod1_tris) / float(tris)))
                p2 = max(0.005, min(p1 * 0.5, float(lod2_tris) / float(tris)))
            else:
                # Preserve 100% full fidelity on LOD0 for 3K..25K meshes, add LOD1 & LOD2 for distance
                p0 = 1.0
                p1 = 0.42
                p2 = 0.16

            applied_chain = False
            try:
                red_opts = unreal.StaticMeshReductionOptions()
                red_opts.auto_compute_lod_screen_size = False
                tiers = []
                for pct, screen_sz in ((p0, 1.0), (p1, 0.28), (p2, 0.10)):
                    s = unreal.StaticMeshReductionSettings()
                    s.percent_triangles = float(pct)
                    s.screen_size = float(screen_sz)
                    tiers.append(s)
                red_opts.reduction_settings = tiers
                sm_subsys.set_lods(mesh, red_opts)
                applied_chain = True
            except Exception as lod_exc:
                unreal.log_warning(f"[ABFP] set_lods fallback on {entry_id}: {lod_exc}")
                if p0 < 0.999:
                    opts = sm_subsys.get_lod_reduction_settings(mesh, 0)
                    opts.set_editor_property("percent_triangles", p0)
                    sm_subsys.set_lod_reduction_settings(mesh, 0, opts)
                    applied_chain = True

            if applied_chain:
                unreal.EditorAssetLibrary.save_loaded_asset(mesh)
                after0 = int(sm_subsys.get_number_triangles(mesh, 0))
                lod_cnt = int(sm_subsys.get_lod_count(mesh))
                unreal.log(f"[ABFP] Built {lod_cnt}-LOD StaticMesh {entry_id}: {tris} -> LOD0={after0} tris")

        elif isinstance(mesh, unreal.SkeletalMesh):
            sk_subsys = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
            if not sk_subsys:
                return
            # High-fidelity 3-tier targets for heavy rigged CC0 meshes (~24K LOD0 / ~7K LOD1 / ~2.4K LOD2)
            heavy_rigged = {
                "cc0_yeti":        (0.085, 0.024, 0.008),
                "cc0_stone_golem": (0.085, 0.024, 0.008),
                "cc0_werewolf":    (0.085, 0.024, 0.008),
                "cc0_zombie":      (0.095, 0.026, 0.009),
                "cc0_vampire_bat": (0.75,  0.26,  0.09),
                "quaternius_creep": (1.0,  0.42,  0.16),
            }
            pcts = None if is_hyperreal else heavy_rigged.get(entry_id)
            if pcts is None and is_hyperreal:
                # Dynamic 3-tier LOD percentages for hyper-real UniRig skeletal meshes
                sk_tris = 0
                try:
                    sk_tris = int(sk_subsys.get_lod_info(mesh, 0).num_triangles)
                except Exception:
                    sk_tris = 36000
                if sk_tris > lod0_tris + 1500:
                    p0 = max(0.15, min(1.0, float(lod0_tris) / float(sk_tris)))
                    p1 = max(0.05, min(p0 * 0.45, float(lod1_tris) / float(sk_tris)))
                    p2 = max(0.02, min(p1 * 0.45, float(lod2_tris) / float(sk_tris)))
                    pcts = (p0, p1, p2)
                else:
                    pcts = (1.0, 0.42, 0.16)
            if pcts is None:
                return
            # Regenerate a 3-LOD skeletal chain (LOD0 high detail + LOD1/LOD2 for distance)
            ok = sk_subsys.regenerate_lod(mesh, 3, True)
            lod_infos = mesh.get_editor_property("lod_info")
            if lod_infos and len(lod_infos) >= 1:
                screens = (1.0, 0.30, 0.11)
                for idx in range(min(3, len(lod_infos))):
                    red = lod_infos[idx].get_editor_property("reduction_settings")
                    red.set_editor_property("num_of_triangles_percentage", float(pcts[idx]))
                    lod_infos[idx].set_editor_property("reduction_settings", red)
                    try:
                        lod_infos[idx].set_editor_property("screen_size", unreal.PerPlatformFloat(default=screens[idx]))
                    except Exception:
                        pass
                mesh.set_editor_property("lod_info", lod_infos)
                ok = sk_subsys.regenerate_lod(mesh, len(lod_infos), True)
                unreal.EditorAssetLibrary.save_loaded_asset(mesh)
                unreal.log(f"[ABFP] Built {len(lod_infos)}-LOD SkeletalMesh {entry_id} (LOD0={pcts[0]*100:.1f}%, ok={ok})")
    except Exception as exc:
        unreal.log_warning(f"[ABFP] Mesh LOD build skipped for {entry_id}: {exc}")


def compute_creature_fit(mesh, entry: dict):
    """Compute uniform scale and floor-grounding Z offset from the imported Unreal mesh bounds
    so every creature matches its target_height_cm and stands cleanly on the floor."""
    fallback_scale = tuple(entry.get("scale", [1.0, 1.0, 1.0]))
    base_loc = list(entry.get("location_offset", [0.0, 0.0, 0.0]))
    target_h = float(entry.get("target_height_cm", 0.0))
    if not mesh or target_h <= 0.0:
        return fallback_scale, tuple(base_loc)
    try:
        bounds = mesh.get_bounds()
        ext = bounds.box_extent
        orig = bounds.origin
        raw_h = max(1.0, float(ext.z) * 2.0)
        raw_xy = max(1.0, float(ext.x) * 2.0, float(ext.y) * 2.0)
        fit_scale = min(target_h / raw_h, 310.0 / raw_xy)
        fit_scale = max(0.01, min(fit_scale, 30.0))
        bottom_z = float(orig.z) - float(ext.z)
        # Only lift upward if the mesh actually extends below Z=0 (centered pivot);
        # never push already-grounded skeletal meshes (e.g. KayKit) underground!
        if bottom_z < -5.0:
            base_loc[2] = float(base_loc[2]) - bottom_z * fit_scale
        unreal.log(
            f"[ABFP] Fitted {entry['id']}: raw=({ext.x*2:.0f}x{ext.y*2:.0f}x{raw_h:.0f}cm) "
            f"-> scale={fit_scale:.3f}, z_off={base_loc[2]:.1f}cm (target_h={target_h:.0f}cm)"
        )
        return (fit_scale, fit_scale, fit_scale), tuple(base_loc)
    except Exception as exc:
        unreal.log_warning(f"[ABFP] Could not compute bounds for {entry['id']}: {exc}")
        return fallback_scale, tuple(base_loc)


def make_mesh_variant(mesh, material=None, scale=(1.0, 1.0, 1.0), loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0)):
    v = unreal.ABFPMeshVariant()
    v.set_editor_property("mesh", mesh)
    if material:
        v.set_editor_property("material_override", material)
    v.set_editor_property("location_offset", unreal.Vector(*loc))
    # Explicit keyword args: unreal.Rotator positional order is (roll, pitch, yaw), NOT (pitch, yaw, roll)!
    v.set_editor_property("rotation_offset", unreal.Rotator(pitch=float(rot[0]), yaw=float(rot[1]), roll=float(rot[2])))
    v.set_editor_property("scale", unreal.Vector(*scale))
    return v


def compute_viewmodel_scale(mesh, target_height_cm: float, fallback_scale: float = 0.5) -> tuple:
    """Scale a first-person weapon/light mesh to a consistent target length in cm regardless
    of FBX vs glTF import units."""
    if not mesh:
        return (fallback_scale, fallback_scale, fallback_scale)
    try:
        ext = mesh.get_bounds().box_extent
        raw_h = max(1.0, float(ext.z) * 2.0, float(ext.x) * 2.0, float(ext.y) * 2.0)
        s = max(0.05, min(target_height_cm / raw_h, 20.0))
        return (s, s, s)
    except Exception:
        return (fallback_scale, fallback_scale, fallback_scale)


def emit_item_visual_entries(item_entries: list, mesh, cfg: dict) -> None:
    """Emit category-scoped keyword overrides, blanket tval category rules, and unscoped
    fallback keyword rules for one item mesh."""
    rot = cfg.get("rotation_offset", [0, 0, 0])
    scale = cfg.get("scale", [1, 1, 1])
    loc = cfg.get("location_offset", [0, 0, 8])
    float_spin = bool(cfg.get("float_and_spin", False))
    emit_light = bool(cfg.get("emit_light", False))
    light_color = cfg.get("light_color")
    base_name = cfg.get("entry_name", "Item")

    def _build_entry(entry_name: str, category_id: int, name_contains: str):
        item = unreal.ABFPItemVisualEntry()
        item.set_editor_property("entry_name", entry_name)
        item.set_editor_property("kind_id", -1)
        item.set_editor_property("category_id", int(category_id))
        item.set_editor_property("variant_id", -1)
        item.set_editor_property("name_contains", name_contains)
        item.set_editor_property("static_mesh", mesh)
        item.set_editor_property("scale", unreal.Vector(*scale))
        item.set_editor_property("location_offset", unreal.Vector(*loc))
        item.set_editor_property("rotation_offset", unreal.Rotator(pitch=float(rot[0]), yaw=float(rot[1]), roll=float(rot[2])))
        item.set_editor_property("float_and_spin", float_spin)
        item.set_editor_property("emit_subtle_light", emit_light)
        if light_color:
            item.set_editor_property("accent_light_color", unreal.LinearColor(light_color[0], light_color[1], light_color[2], 1.0))
        item_entries.append(item)

    scoped_cid = cfg.get("scoped_category_id")
    if scoped_cid is not None:
        for kw in cfg.get("scoped_keywords", []):
            _build_entry(f"{base_name}_Cat{scoped_cid}_{kw}", int(scoped_cid), kw)

    for cid in cfg.get("category_ids", []):
        _build_entry(f"{base_name}_Cat{cid}", int(cid), "")

    kws = cfg.get("keywords") or ([cfg["name_contains"]] if cfg.get("name_contains") else [])
    for kw in kws:
        _build_entry(f"{base_name}_{kw}", -1, kw)


def main():
    unreal.log("[ABFP] Starting Unreal asset import...")
    repo_root = find_repo_root()
    manifest_path = repo_root / "assets" / "manifest.json"
    raw_root = repo_root / "assets" / "raw"

    if not raw_root.exists():
        raise RuntimeError(f"assets/raw/ not found at {raw_root}. Run tools/fetch-assets.py first.")

    if not hasattr(unreal, "ABFPVisualCatalog"):
        raise RuntimeError(
            "unreal.ABFPVisualCatalog class not found. Compile the AngbandFirstPerson C++ module first."
        )

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    # 1. Build Poly Haven 2K PBR Materials + ISM-safe KayKit, Remembered & Flame materials
    default_lightfield_tex = ensure_default_lightfield_texture(raw_root)
    instanced_master_mat = build_instanced_master_material("/Game/Assets/Materials", default_lf_tex=default_lightfield_tex)
    kaykit_dungeon_mat = build_kaykit_dungeon_material(raw_root, "/Game/Assets/Materials", default_lf_tex=default_lightfield_tex)
    remembered_mat = build_remembered_material("/Game/Assets/Materials")
    torch_flame_mat = build_torch_flame_material("/Game/Assets/Materials")
    materials_by_name = {}
    for entry in manifest.get("pbr_materials", []):
        tex_dir = raw_root / entry["dest_dir"]
        if not tex_dir.exists():
            continue
        mat_name = entry["unreal_material_name"]
        try:
            unreal.log(f"[ABFP] Building PBR material {mat_name}...")
            mat = build_pbr_material(
                mat_name,
                tex_dir,
                f"/Game/Assets/Materials/Textures/{entry['id']}",
                "/Game/Assets/Materials",
                uv_tiling=float(entry.get("uv_tiling", 1.5)),
                default_lf_tex=default_lightfield_tex,
            )
            if mat:
                materials_by_name[mat_name] = mat
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Failed building material {mat_name}: {exc}")

    try:
        steel_mat = build_forged_steel_material(
            raw_root / "materials" / "rusty_metal_02",
            "/Game/Assets/Materials/Textures/rusty_metal_02",
            "/Game/Assets/Materials",
            default_lf_tex=default_lightfield_tex,
        )
        if steel_mat:
            materials_by_name["M_DungeonDoor_Steel"] = steel_mat
            unreal.log("[ABFP] Built 2K forged steel material M_DungeonDoor_Steel.")
    except Exception as exc:
        unreal.log_warning(f"[ABFP] Failed building M_DungeonDoor_Steel: {exc}")

    # 2. Generate Procedural Dungeon Audio & Import Audio Cues
    audio_gen_path = repo_root / "tools" / "generate-dungeon-audio.py"
    if audio_gen_path.is_file():
        try:
            spec = importlib.util.spec_from_file_location("abfp_gen_audio", str(audio_gen_path))
            audio_mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(audio_mod)
            n_audio = audio_mod.generate_all(raw_root)
            unreal.log(f"[ABFP] Generated {n_audio} procedural dungeon WAV audio cues.")
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Failed generating procedural audio: {exc}")

    audio_by_id = {}
    for entry in manifest.get("audio", []):
        src = raw_root / entry["dest"]
        if not src.exists():
            continue
        try:
            paths = import_asset(src, entry["unreal_dest"], asset_name=entry["id"])
            sound = find_asset_in_paths_or_folder(paths, entry["unreal_dest"], unreal.SoundBase, entry["id"])
            if sound:
                if entry.get("looping") and isinstance(sound, unreal.SoundWave):
                    try:
                        sound.set_editor_property("looping", True)
                        unreal.EditorAssetLibrary.save_loaded_asset(sound)
                    except Exception:
                        pass
                audio_by_id[entry["id"]] = sound
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Failed importing audio {entry['id']}: {exc}")

    # 3. Create or load DA_DungeonVisualCatalog
    catalog_folder = "/Game/Data"
    catalog_name = "DA_DungeonVisualCatalog"
    catalog_path = f"{catalog_folder}/{catalog_name}"
    if not unreal.EditorAssetLibrary.does_directory_exist(catalog_folder):
        unreal.EditorAssetLibrary.make_directory(catalog_folder)

    if unreal.EditorAssetLibrary.does_asset_exist(catalog_path):
        catalog = unreal.EditorAssetLibrary.load_asset(catalog_path)
    else:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.ABFPVisualCatalog.static_class())
        catalog = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            catalog_name, catalog_folder, unreal.ABFPVisualCatalog, factory
        )

    if not catalog:
        raise RuntimeError(f"Failed to create or load {catalog_path}.")

    dungeon_terrain = catalog.get_editor_property("dungeon_terrain")
    town_terrain = catalog.get_editor_property("town_terrain")

    floor_variants = []
    town_floor_variants = []
    wall_variants = []
    vein_variants = []
    pillar_variants = []
    wall_decor_variants = []
    ceiling_variants = []

    # 4a. Build watertight solid 400x400x320cm Walls/Veins and 400x400x12cm Floors/Ceilings
    # using UE's box-UV BasicShapes/Cube paired with our 2K Poly Haven PBR stone/cobble materials.
    # This eliminates open-slab alcoves, corner gaps, and KayKit collapsed palette UVs.
    cube_mesh = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube")
    if cube_mesh:
        for mat_name in ("M_DungeonFloor_Slate", "M_DungeonFloor_Worn"):
            mat = materials_by_name.get(mat_name)
            if mat:
                floor_variants.append(
                    make_mesh_variant(cube_mesh, material=mat, scale=(4.0, 4.0, 0.12), loc=(0.0, 0.0, -6.0))
                )
        town_cobble = materials_by_name.get("M_TownFloor_Cobble") or materials_by_name.get("M_DungeonFloor_Slate")
        if town_cobble:
            town_floor_variants.append(
                make_mesh_variant(cube_mesh, material=town_cobble, scale=(4.0, 4.0, 0.12), loc=(0.0, 0.0, -6.0))
            )
        ceil_mat = materials_by_name.get("M_DungeonCeiling_Stone") or materials_by_name.get("M_DungeonWall_Ashlar")
        if ceil_mat:
            ceiling_variants.append(
                make_mesh_variant(cube_mesh, material=ceil_mat, scale=(4.0, 4.0, 0.12), loc=(0.0, 0.0, 6.0))
            )
        for mat_name in ("M_DungeonWall_Ashlar", "M_DungeonWall_Brick"):
            mat = materials_by_name.get(mat_name)
            if mat:
                wall_variants.append(
                    make_mesh_variant(cube_mesh, material=mat, scale=(4.0, 4.0, 3.2), loc=(0.0, 0.0, 160.0))
                )
        vein_mat = materials_by_name.get("M_DungeonVein_Rock")
        if vein_mat:
            vein_variants.append(
                make_mesh_variant(cube_mesh, material=vein_mat, scale=(4.0, 4.0, 3.2), loc=(0.0, 0.0, 160.0))
            )

    # 4b. Generate & Import Modular Dungeon Props (Stairs, Rubble, Traps, Torches, Wall Decor)
    feat_gen_path = repo_root / "tools" / "generate-dungeon-features.py"
    if feat_gen_path.is_file():
        try:
            spec = importlib.util.spec_from_file_location("abfp_gen_features", str(feat_gen_path))
            feat_mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(feat_mod)
            n_feat = feat_mod.generate_all(raw_root)
            unreal.log(f"[ABFP] Generated {n_feat} bespoke dungeon architecture GLBs.")
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Failed generating dungeon features: {exc}")

    glb_merger_mod = load_glb_merger_module(repo_root)
    merge_kaykit_fn = getattr(glb_merger_mod, "merge_kaykit_glb", None) if glb_merger_mod else None
    merge_kaykit_rigged_fn = getattr(glb_merger_mod, "merge_kaykit_rigged_glb", None) if glb_merger_mod else None
    needs_multimesh_merge_fn = getattr(glb_merger_mod, "needs_static_multimesh_merge", None) if glb_merger_mod else None
    merge_multimesh_fn = getattr(glb_merger_mod, "merge_static_multimesh_gltf", None) if glb_merger_mod else None

    has_custom_closed_door = False
    has_custom_open_door = False
    has_custom_broken_door = False
    has_custom_shop_facade = False
    imported_terrain = 0
    failed_terrain = []
    for entry in manifest.get("terrain_meshes", []):
        src = raw_root / entry["dest"]
        if not src.exists():
            failed_terrain.append(f"{entry['id']}(missing-file)")
            continue
        try:
            unreal.log(f"[ABFP] Importing terrain prop {entry['id']}...")
            dest_sub = f"{entry['unreal_dest']}/{entry['id']}"
            paths = import_asset(src, dest_sub, is_skeletal=False)
            mesh = find_asset_in_paths_or_folder(paths, dest_sub, unreal.StaticMesh)
            if not mesh:
                unreal.log_warning(f"[ABFP] No StaticMesh imported for {entry['id']}")
                failed_terrain.append(f"{entry['id']}(no-mesh)")
                continue
            imported_terrain += 1

            slot = entry.get("catalog_slot", "")
            mat_slots = entry.get("material_slots")
            mat_override = None
            if slot == "dungeon.torch_flame" and torch_flame_mat:
                mat_override = torch_flame_mat
            elif mat_slots:
                for slot_idx, mat_name in enumerate(mat_slots):
                    slot_mat = materials_by_name.get(mat_name)
                    if slot_mat:
                        mesh.set_material(slot_idx, slot_mat)
                unreal.EditorAssetLibrary.save_loaded_asset(mesh)
            elif entry.get("use_own_material"):
                mat_override = make_instanced_material_for_mesh(
                    entry["id"], paths, dest_sub, instanced_master_mat
                )
            else:
                mat_override = materials_by_name.get(entry.get("material_override", ""))
                if not mat_override:
                    mat_override = kaykit_dungeon_mat or make_instanced_material_for_mesh(
                        entry["id"], paths, dest_sub, instanced_master_mat
                    )
            if mat_override:
                assign_material_all_slots(mesh, mat_override)
            variant = make_mesh_variant(
                mesh,
                material=mat_override,
                scale=tuple(entry.get("scale", [1.0, 1.0, 1.0])),
                loc=tuple(entry.get("location_offset", [0.0, 0.0, 0.0])),
                rot=tuple(entry.get("rotation_offset", [0.0, 0.0, 0.0])),
            )
            if slot == "dungeon.floor":
                floor_variants.append(variant)
            elif slot == "town.floor":
                town_floor_variants.append(variant)
            elif slot == "dungeon.wall":
                wall_variants.append(variant)
            elif slot == "dungeon.vein":
                vein_variants.append(variant)
            elif slot == "dungeon.pillar":
                pillar_variants.append(variant)
            elif slot == "dungeon.wall_decor":
                wall_decor_variants.append(variant)
            elif slot == "dungeon.door_frame":
                dungeon_terrain.set_editor_property("door_frame", variant)
            elif slot == "dungeon.door_closed":
                dungeon_terrain.set_editor_property("door_closed_panel", variant)
                town_terrain.set_editor_property("door_closed_panel", variant)
                has_custom_closed_door = True
            elif slot == "dungeon.door_open":
                dungeon_terrain.set_editor_property("door_open_panel", variant)
                town_terrain.set_editor_property("door_open_panel", variant)
                has_custom_open_door = True
            elif slot == "dungeon.door_broken":
                dungeon_terrain.set_editor_property("door_broken_panel", variant)
                town_terrain.set_editor_property("door_broken_panel", variant)
                has_custom_broken_door = True
            elif slot == "dungeon.stairs_up":
                dungeon_terrain.set_editor_property("stairs_up", variant)
                town_terrain.set_editor_property("stairs_up", variant)
            elif slot == "dungeon.stairs_down":
                dungeon_terrain.set_editor_property("stairs_down", variant)
                town_terrain.set_editor_property("stairs_down", variant)
            elif slot == "dungeon.rubble":
                dungeon_terrain.set_editor_property("rubble", variant)
                town_terrain.set_editor_property("rubble", variant)
            elif slot == "dungeon.trap":
                dungeon_terrain.set_editor_property("trap_marker", variant)
                town_terrain.set_editor_property("trap_marker", variant)
            elif slot == "dungeon.shop":
                dungeon_terrain.set_editor_property("shop_facade", variant)
                town_terrain.set_editor_property("shop_facade", variant)
                has_custom_shop_facade = True
            elif slot == "dungeon.wall_torch":
                dungeon_terrain.set_editor_property("wall_torch_prop", variant)
            elif slot == "dungeon.torch_flame":
                catalog.set_editor_property("torch_flame_mesh", mesh)
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Failed importing terrain {entry['id']}: {exc}")

    dungeon_terrain.set_editor_property("floor_variants", floor_variants)
    dungeon_terrain.set_editor_property("ceiling_variants", ceiling_variants)
    dungeon_terrain.set_editor_property("wall_variants", wall_variants)
    dungeon_terrain.set_editor_property("vein_wall_variants", vein_variants)
    dungeon_terrain.set_editor_property("wall_pillar_variants", [])
    dungeon_terrain.set_editor_property("wall_decor_variants", wall_decor_variants)
    town_terrain.set_editor_property("floor_variants", town_floor_variants or floor_variants)
    town_terrain.set_editor_property("wall_variants", wall_variants)
    town_terrain.set_editor_property("vein_wall_variants", vein_variants)
    town_terrain.set_editor_property("wall_pillar_variants", [])
    town_terrain.set_editor_property("wall_decor_variants", wall_decor_variants)
    if remembered_mat:
        dungeon_terrain.set_editor_property("remembered_material_override", remembered_mat)
        town_terrain.set_editor_property("remembered_material_override", remembered_mat)

    # Photorealistic 2K stone door frames & fallback oak timber doors
    # (Mesh=None lets ABFPDungeonActor build watertight 400x320cm stone frames matching our 2K walls;
    # bespoke steel-banded oak door GLBs & shop_facade are preserved whenever imported above.)
    stone_frame_mat = materials_by_name.get("M_DungeonWall_Ashlar")
    wood_mat = materials_by_name.get("M_DungeonDoor_Wood")
    if stone_frame_mat:
        frame_v = unreal.ABFPMeshVariant()
        frame_v.set_editor_property("material_override", stone_frame_mat)
        dungeon_terrain.set_editor_property("door_frame", frame_v)
        town_terrain.set_editor_property("door_frame", frame_v)
    if wood_mat:
        wood_v = unreal.ABFPMeshVariant()
        wood_v.set_editor_property("material_override", wood_mat)
        if not has_custom_closed_door:
            dungeon_terrain.set_editor_property("door_closed_panel", wood_v)
            town_terrain.set_editor_property("door_closed_panel", wood_v)
        if not has_custom_open_door:
            dungeon_terrain.set_editor_property("door_open_panel", wood_v)
            town_terrain.set_editor_property("door_open_panel", wood_v)
        if not has_custom_broken_door:
            dungeon_terrain.set_editor_property("door_broken_panel", wood_v)
            town_terrain.set_editor_property("door_broken_panel", wood_v)
        if not has_custom_shop_facade:
            dungeon_terrain.set_editor_property("shop_facade", wood_v)
            town_terrain.set_editor_property("shop_facade", wood_v)

    catalog.set_editor_property("dungeon_terrain", dungeon_terrain)
    catalog.set_editor_property("town_terrain", town_terrain)
    if torch_flame_mat:
        catalog.set_editor_property("torch_flame_material", torch_flame_mat)

    # 5. Import Poly Haven Hero Props (Lantern, Sword, Boulder, Goblets)
    item_entries = []
    polyhaven_item_configs = []
    default_item_entry = None
    imported_polyhaven = 0
    failed_polyhaven = []
    for entry in manifest.get("polyhaven_models", []):
        model_dir = raw_root / entry["dest_dir"]
        gltf_file = next(model_dir.glob("*.gltf"), None)
        if not gltf_file:
            failed_polyhaven.append(f"{entry['id']}(missing-gltf)")
            continue
        try:
            import_src = gltf_file
            if needs_multimesh_merge_fn and merge_multimesh_fn and needs_multimesh_merge_fn(gltf_file):
                unified_path = gltf_file.with_name(f"{entry['id']}_unified.glb")
                if merge_multimesh_fn(gltf_file, unified_path):
                    import_src = unified_path
                    unreal.log(f"[ABFP] Merged multi-mesh Poly Haven prop {entry['id']} -> {unified_path.name}")
            unreal.log(f"[ABFP] Importing Poly Haven 3D prop {entry['id']} from {import_src.name}...")
            paths = import_asset(import_src, entry["unreal_dest"], is_skeletal=False)
            hero_mesh = find_asset_in_paths_or_folder(paths, entry["unreal_dest"], unreal.StaticMesh, import_src.stem)
            if not hero_mesh:
                failed_polyhaven.append(f"{entry['id']}(no-mesh)")
                continue
            imported_polyhaven += 1
            if entry["id"] == "Lantern_01":
                catalog.set_editor_property(
                    "first_person_lantern",
                    make_mesh_variant(hero_mesh, scale=(0.76, 0.76, 0.76), loc=(0.0, 2.0, -7.0), rot=(0.0, 180.0, 0.0)),
                )
            elif entry["id"] == "antique_estoc":
                catalog.set_editor_property(
                    "first_person_weapon",
                    make_mesh_variant(hero_mesh, scale=(0.65, 0.65, 0.65), loc=(0.0, 0.0, -6.0), rot=(-25.0, 12.0, 38.0)),
                )
            if "catalog_item" in entry:
                polyhaven_item_configs.append((hero_mesh, entry["catalog_item"]))
                if entry["id"] == "brass_goblets" and default_item_entry is None:
                    di = unreal.ABFPItemVisualEntry()
                    di.set_editor_property("entry_name", "Default_Loot")
                    di.set_editor_property("static_mesh", hero_mesh)
                    di.set_editor_property("scale", unreal.Vector(1.4, 1.4, 1.4))
                    di.set_editor_property("location_offset", unreal.Vector(0.0, 0.0, 4.0))
                    di.set_editor_property("float_and_spin", False)
                    di.set_editor_property("emit_subtle_light", True)
                    di.set_editor_property("accent_light_color", unreal.LinearColor(1.0, 0.80, 0.35, 1.0))
                    default_item_entry = di
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Failed importing Poly Haven prop {entry['id']}: {exc}")
            failed_polyhaven.append(f"{entry['id']}(exc)")

    # 6. Generate & Import Floor Item Meshes + Dynamic First-Person ViewModels
    item_gen_path = repo_root / "tools" / "generate-angband-items.py"
    if item_gen_path.is_file():
        try:
            spec = importlib.util.spec_from_file_location("abfp_gen_items", str(item_gen_path))
            item_mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(item_mod)
            n_items = item_mod.generate_all(raw_root)
            unreal.log(f"[ABFP] Generated {n_items} bespoke Angband item & viewmodel GLBs.")
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Failed generating procedural items: {exc}")

    creature_tex_master = build_creature_textured_master_material()
    item_pbr_master = build_item_pbr_master_material()

    hyperreal_root = repo_root / "assets" / "hyperreal" / "meshes"
    item_meshes_by_id = {}
    failed_items = []
    hyperreal_items_used = 0
    for entry in manifest.get("item_meshes", []):
        hr_item = hyperreal_root / "items" / f"{entry['id']}.glb"
        use_hr_item = hr_item.is_file() and hr_item.stat().st_size > 8192
        src = hr_item if use_hr_item else (raw_root / entry["dest"])
        if not src.exists():
            unreal.log_warning(f"[ABFP] Missing item mesh file: {src}")
            failed_items.append(f"{entry['id']}(missing-file)")
            continue
        try:
            if use_hr_item:
                unreal.log(f"[ABFP] Importing HYPER-REAL PBR item mesh {entry['id']} from {src.name}...")
                dest_sub = f"{entry['unreal_dest']}/Hyperreal/{entry['id']}"
            else:
                unreal.log(f"[ABFP] Importing item mesh {entry['id']}...")
                dest_sub = f"{entry['unreal_dest']}/{entry['id']}"
            paths = import_asset(src, dest_sub, is_skeletal=False)
            mesh = find_asset_in_paths_or_folder(paths, dest_sub, unreal.StaticMesh)
            if not mesh:
                unreal.log_warning(f"[ABFP] No StaticMesh imported for item {entry['id']}")
                failed_items.append(f"{entry['id']}(no-mesh)")
                continue
            if use_hr_item:
                hyperreal_items_used += 1
                # Build automatic 3-tier LODs AND wrap with M_ABFP_ItemPBRMaster so UE 5.8
                # never falls back to WorldGridMaterial on raw Interchange glTF materials.
                decimate_creature_mesh(mesh, entry["id"], lod0_tris=12000, lod1_tris=4000, lod2_tris=1200, is_hyperreal=True)
            if item_pbr_master:
                wrap_item_mesh_with_pbr_materials(mesh, entry, dest_sub, item_pbr_master, is_hyperreal=use_hr_item)
            item_meshes_by_id[entry["id"]] = mesh
            emit_item_visual_entries(item_entries, mesh, entry)
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Failed importing item {entry['id']}: {exc}")
            failed_items.append(f"{entry['id']}(exc)")
    if hyperreal_items_used:
        unreal.log(f"[ABFP] Active hyper-real PBR items imported: {hyperreal_items_used}")

    # Append Poly Haven item rules after specific item_meshes so scoped overrides stay prioritized
    for hero_mesh, ci in polyhaven_item_configs:
        emit_item_visual_entries(item_entries, hero_mesh, ci)

    # Wire dynamic first-person wielded light sources & hero sculpted melee weapons onto DA_DungeonVisualCatalog
    if "abfp_torch_hand" in item_meshes_by_id:
        catalog.set_editor_property(
            "first_person_torch",
            make_mesh_variant(
                item_meshes_by_id["abfp_torch_hand"],
                scale=(0.72, 0.72, 0.72),
                loc=(2.0, 3.0, -15.0),
                rot=(-12.0, 0.0, 6.0),
            ),
        )
    if "abfp_phial" in item_meshes_by_id:
        catalog.set_editor_property(
            "first_person_artifact_light",
            make_mesh_variant(
                item_meshes_by_id["abfp_phial"],
                scale=(0.82, 0.82, 0.82),
                loc=(0.0, 3.0, -5.0),
                rot=(0.0, 0.0, 0.0),
            ),
        )
    if "abfp_dagger" in item_meshes_by_id:
        catalog.set_editor_property(
            "first_person_dagger",
            make_mesh_variant(
                item_meshes_by_id["abfp_dagger"],
                scale=(0.74, 0.74, 0.74),
                loc=(5.0, -3.0, -14.0),
                rot=(-24.0, 16.0, -14.0),
            ),
        )
    if "abfp_axe" in item_meshes_by_id:
        axe_mesh = item_meshes_by_id["abfp_axe"]
        axe_yaw = 12.0
        try:
            if float(axe_mesh.get_bounds().origin.x) < -3.0:
                axe_yaw = 190.0
        except Exception:
            pass
        catalog.set_editor_property(
            "first_person_axe",
            make_mesh_variant(
                axe_mesh,
                scale=(0.62, 0.62, 0.62),
                loc=(4.0, -2.0, -16.0),
                rot=(-22.0, axe_yaw, -14.0),
            ),
        )
    if "abfp_mace" in item_meshes_by_id:
        catalog.set_editor_property(
            "first_person_mace",
            make_mesh_variant(
                item_meshes_by_id["abfp_mace"],
                scale=(0.56, 0.56, 0.56),
                loc=(4.0, -2.0, -14.0),
                rot=(-22.0, 10.0, -14.0),
            ),
        )
    if "abfp_spear" in item_meshes_by_id:
        catalog.set_editor_property(
            "first_person_spear",
            make_mesh_variant(
                item_meshes_by_id["abfp_spear"],
                scale=(0.52, 0.52, 0.52),
                loc=(6.0, -3.0, -26.0),
                rot=(-34.0, -8.0, -10.0),
            ),
        )
    if "abfp_staff" in item_meshes_by_id:
        catalog.set_editor_property(
            "first_person_staff",
            make_mesh_variant(
                item_meshes_by_id["abfp_staff"],
                scale=(0.48, 0.48, 0.48),
                loc=(6.0, -3.0, -30.0),
                rot=(-26.0, -8.0, -10.0),
            ),
        )
    if "abfp_pickaxe" in item_meshes_by_id:
        catalog.set_editor_property(
            "first_person_pickaxe",
            make_mesh_variant(
                item_meshes_by_id["abfp_pickaxe"],
                scale=(0.58, 0.58, 0.58),
                loc=(5.0, -2.0, -14.0),
                rot=(-18.0, -12.0, -12.0),
            ),
        )
    if "abfp_bow" in item_meshes_by_id:
        catalog.set_editor_property(
            "first_person_bow",
            make_mesh_variant(
                item_meshes_by_id["abfp_bow"],
                scale=(0.55, 0.55, 0.55),
                loc=(8.0, -4.0, -8.0),
                rot=(0.0, 90.0, 12.0),
            ),
        )
    if "abfp_crossbow" in item_meshes_by_id:
        catalog.set_editor_property(
            "first_person_crossbow",
            make_mesh_variant(
                item_meshes_by_id["abfp_crossbow"],
                scale=(0.58, 0.58, 0.58),
                loc=(10.0, -4.0, -10.0),
                rot=(-8.0, 0.0, 0.0),
            ),
        )
    if "abfp_sling" in item_meshes_by_id:
        catalog.set_editor_property(
            "first_person_sling",
            make_mesh_variant(
                item_meshes_by_id["abfp_sling"],
                scale=(0.52, 0.52, 0.52),
                loc=(6.0, -3.0, -8.0),
                rot=(-15.0, 15.0, 0.0),
            ),
        )
    if "abfp_projectile_arrow" in item_meshes_by_id:
        catalog.set_editor_property("projectile_arrow_mesh", item_meshes_by_id["abfp_projectile_arrow"])
    if "abfp_projectile_bolt" in item_meshes_by_id:
        catalog.set_editor_property("projectile_spell_mesh", item_meshes_by_id["abfp_projectile_bolt"])

    catalog.set_editor_property("items", item_entries)
    if default_item_entry:
        catalog.set_editor_property("default_item", default_item_entry)

    # 7. Import Creatures (Procedural Angband GLBs + Unified KayKit GLBs + Skeletal/Static + Audio)
    gen_path = repo_root / "tools" / "generate-angband-creatures.py"
    if gen_path.is_file():
        try:
            spec = importlib.util.spec_from_file_location("abfp_gen_creatures", str(gen_path))
            gen_mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(gen_mod)
            n_gen = gen_mod.generate_all(raw_root)
            unreal.log(f"[ABFP] Generated {n_gen} procedural Angband dungeon creature GLBs.")
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Failed generating procedural creatures: {exc}")

    var_gen_path = repo_root / "tools" / "generate-creature-variants.py"
    if var_gen_path.is_file():
        try:
            spec = importlib.util.spec_from_file_location("abfp_gen_variants", str(var_gen_path))
            vmod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(vmod)
            n_var = vmod.generate_all(raw_root)
            unreal.log(f"[ABFP] Generated {n_var} modular kitbashed creature variant GLBs.")
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Failed generating creature variants: {exc}")

    creature_pbr_master = build_creature_pbr_master_material(raw_root)
    if not creature_tex_master:
        creature_tex_master = build_creature_textured_master_material()
    contact_shadow_mat = build_contact_shadow_material()
    if contact_shadow_mat:
        try:
            catalog.set_editor_property("creature_contact_shadow_material", contact_shadow_mat)
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Could not bind creature_contact_shadow_material: {exc}")

    creature_entries = []
    default_creature_entry = None
    default_creature_priority = 999
    default_candidates = {
        "kaykit_rogue_hooded": 0,
        "kaykit_rogue": 1,
        "quaternius_orc": 2,
        "quaternius_demon": 3,
    }
    imported_species = 0
    failed_species = []
    missing_creature_audio = []
    hyperreal_creatures_used = 0
    for entry in manifest.get("creatures", []):
        hr_creature = hyperreal_root / "creatures" / f"{entry['id']}.glb"
        is_hyperreal = hr_creature.is_file() and hr_creature.stat().st_size > 8192
        src = hr_creature if is_hyperreal else (raw_root / entry["dest"])
        if not src.exists():
            failed_species.append(f"{entry['id']}(missing-file)")
            continue
        try:
            import_src = src
            if is_hyperreal:
                is_skeletal = glb_has_skeleton(hr_creature)
                import_dest = f"{entry['unreal_dest']}/Hyperreal"
                hyperreal_creatures_used += 1
                unreal.log(
                    f"[ABFP] Importing HYPER-REAL creature {entry['id']} "
                    f"(skeletal={is_skeletal}) from {import_src.name} -> {import_dest}..."
                )
            else:
                is_skeletal = bool(entry.get("rigged", False))
                if entry.get("merge_kaykit_body"):
                    if is_skeletal and merge_kaykit_rigged_fn is not None:
                        rigged_path = src.with_name(f"{src.stem}_rigged.glb")
                        if merge_kaykit_rigged_fn(src, rigged_path):
                            import_src = rigged_path
                            is_skeletal = True
                            unreal.log(f"[ABFP] Merged rigged KayKit skeleton + 5 clips -> {rigged_path.name}")
                        elif merge_kaykit_fn is not None:
                            merged_path = src.with_name(f"{src.stem}_unified.glb")
                            if merge_kaykit_fn(src, merged_path):
                                import_src = merged_path
                                is_skeletal = False
                    elif merge_kaykit_fn is not None:
                        merged_path = src.with_name(f"{src.stem}_unified.glb")
                        if merge_kaykit_fn(src, merged_path):
                            import_src = merged_path
                            is_skeletal = False
                            unreal.log(f"[ABFP] Merged KayKit body parts -> {merged_path.name}")
                elif (
                    not is_skeletal
                    and needs_multimesh_merge_fn is not None
                    and merge_multimesh_fn is not None
                    and needs_multimesh_merge_fn(src)
                ):
                    merged_path = src.with_name(f"{src.stem}_unified.glb")
                    if merge_multimesh_fn(src, merged_path):
                        import_src = merged_path
                        unreal.log(f"[ABFP] Merged multi-mesh static creature -> {merged_path.name}")
                import_dest = entry["unreal_dest"]
                if is_skeletal and entry["id"].startswith(("abfp_", "kaykit_")):
                    # Dedicated Rigged subfolder prevents UE 5.8 Interchange StaticMesh -> SkeletalMesh
                    # same-name class collision when upgrading an existing project cleanly.
                    import_dest = f"{entry['unreal_dest']}/Rigged"
                unreal.log(f"[ABFP] Importing creature {entry['id']} from {import_src.name} -> {import_dest}...")
            paths = import_asset(import_src, import_dest, is_skeletal=is_skeletal)

            if is_skeletal:
                skel_mesh = find_asset_in_paths_or_folder(paths, import_dest, unreal.SkeletalMesh, import_src.stem)
                static_mesh = None if skel_mesh else find_asset_in_paths_or_folder(paths, import_dest, unreal.StaticMesh, import_src.stem)
            else:
                static_mesh = find_asset_in_paths_or_folder(paths, import_dest, unreal.StaticMesh, import_src.stem)
                skel_mesh = None if static_mesh else find_asset_in_paths_or_folder(paths, import_dest, unreal.SkeletalMesh, import_src.stem)
            if not skel_mesh and not static_mesh:
                unreal.log_warning(f"[ABFP] No mesh found after importing {entry['id']} (paths={paths})")
                failed_species.append(f"{entry['id']}(no-mesh)")
                continue

            imported_species += 1
            decimate_creature_mesh(
                skel_mesh or static_mesh,
                entry["id"],
                lod0_tris=24000,
                lod1_tris=6500,
                lod2_tris=1800,
                is_hyperreal=is_hyperreal,
            )
            idle_anim = walk_anim = attack_anim = hit_anim = death_anim = None
            if skel_mesh:
                idle_anim = find_creature_anim_sequence(
                    paths, import_dest,
                    include_terms=("idle", "idle1", "stand", "flying", "fly", "default"),
                    exclude_terms=("jump_idle", "lie_idle", "sit_", "sleep", "inactive", "pose"),
                )
                walk_anim = find_creature_anim_sequence(
                    paths, import_dest,
                    include_terms=("walk", "walking", "walk1", "roam", "flying", "fly", "run", "running"),
                    exclude_terms=("backwards", "strafe", "pose"),
                )
                attack_anim = find_creature_anim_sequence(
                    paths, import_dest,
                    include_terms=("attack", "bite", "punch", "slash", "chop", "slice", "stab", "weapon"),
                    exclude_terms=("begin", "end", "hold", "block", "ranged"),
                )
                hit_anim = find_creature_anim_sequence(
                    paths, import_dest,
                    include_terms=("hitreact", "hit_a", "hit_b", "damage", "hit"),
                    exclude_terms=("block",),
                )
                death_anim = find_creature_anim_sequence(
                    paths, import_dest,
                    include_terms=("death_a", "death", "dying", "die"),
                    exclude_terms=("pose", "resurrect", "awaken"),
                )
                if any((idle_anim, walk_anim, attack_anim, hit_anim, death_anim)):
                    unreal.log(
                        f"[ABFP] Rigged anims for {entry['id']}: "
                        f"idle={bool(idle_anim)} walk={bool(walk_anim)} atk={bool(attack_anim)} "
                        f"hit={bool(hit_anim)} death={bool(death_anim)}"
                    )
            hit_sound_id = entry.get("hit_sound", "")
            death_sound_id = entry.get("death_sound", "")
            hit_sound = audio_by_id.get(hit_sound_id)
            death_sound = audio_by_id.get(death_sound_id)
            if hit_sound_id and not hit_sound:
                missing_creature_audio.append(f"{entry['id']}.hit={hit_sound_id}")
            if death_sound_id and not death_sound:
                missing_creature_audio.append(f"{entry['id']}.death={death_sound_id}")
            fit_scale, fit_loc = compute_creature_fit(skel_mesh or static_mesh, entry)
            fit_rot = entry.get("rotation_offset", [0.0, -90.0, 0.0])
            unreal_fit_rot = unreal.Rotator(pitch=float(fit_rot[0]), yaw=float(fit_rot[1]), roll=float(fit_rot[2]))

            creature_mat = None
            if is_hyperreal and creature_tex_master:
                wrap_creature_mesh_with_variant_materials(
                    skel_mesh or static_mesh,
                    entry,
                    creature_tex_master,
                    is_hyperreal=True,
                    dest_folder=f"{import_dest}/{entry['id']}",
                )
            elif entry.get("character_texture") and not entry.get("merge_kaykit_body"):
                creature_mat = build_creature_textured_material(
                    entry["id"],
                    raw_root / entry["character_texture"],
                    roughness=float(entry.get("fallback_roughness", 0.80)),
                )
            elif entry.get("fallback_color") or entry.get("use_vertex_color"):
                creature_mat = build_creature_color_material(
                    entry["id"],
                    entry.get("fallback_color", [0.12, 0.08, 0.05]),
                    use_vertex_color=bool(entry.get("use_vertex_color", False)),
                    roughness=float(entry.get("fallback_roughness", 0.80)),
                    master_mat=creature_pbr_master,
                )
            elif creature_tex_master:
                wrap_creature_mesh_with_variant_materials(skel_mesh or static_mesh, entry, creature_tex_master)

            def _bind_creature_anims(target_entry):
                for prop_name, anim_obj in (
                    ("idle_anim", idle_anim),
                    ("walk_anim", walk_anim),
                    ("attack_anim", attack_anim),
                    ("hit_anim", hit_anim),
                    ("death_anim", death_anim),
                ):
                    if anim_obj:
                        try:
                            target_entry.set_editor_property(prop_name, anim_obj)
                        except Exception:
                            pass

            cand_prio = default_candidates.get(entry["id"], 999)
            if cand_prio < default_creature_priority:
                default_creature_priority = cand_prio
                dc = unreal.ABFPCreatureVisualEntry()
                dc.set_editor_property("entry_name", f"Default_{entry['id']}")
                if skel_mesh:
                    dc.set_editor_property("skeletal_mesh", skel_mesh)
                    _bind_creature_anims(dc)
                elif static_mesh:
                    dc.set_editor_property("static_mesh_fallback", static_mesh)
                if creature_mat:
                    dc.set_editor_property("material_override", creature_mat)
                dc.set_editor_property("scale", unreal.Vector(*fit_scale))
                dc.set_editor_property("location_offset", unreal.Vector(*fit_loc))
                dc.set_editor_property("rotation_offset", unreal_fit_rot)
                if hit_sound:
                    dc.set_editor_property("hit_sound", hit_sound)
                if death_sound:
                    dc.set_editor_property("death_sound", death_sound)
                default_creature_entry = dc

            for keyword in entry.get("keywords", []):
                ce = unreal.ABFPCreatureVisualEntry()
                ce.set_editor_property("entry_name", f"{entry['id']}_{keyword}")
                ce.set_editor_property("name_contains", keyword)
                if skel_mesh:
                    ce.set_editor_property("skeletal_mesh", skel_mesh)
                    _bind_creature_anims(ce)
                elif static_mesh:
                    ce.set_editor_property("static_mesh_fallback", static_mesh)
                if creature_mat:
                    ce.set_editor_property("material_override", creature_mat)
                ce.set_editor_property("scale", unreal.Vector(*fit_scale))
                ce.set_editor_property("location_offset", unreal.Vector(*fit_loc))
                ce.set_editor_property("rotation_offset", unreal_fit_rot)
                if hit_sound:
                    ce.set_editor_property("hit_sound", hit_sound)
                if death_sound:
                    ce.set_editor_property("death_sound", death_sound)
                creature_entries.append(ce)
        except Exception as exc:
            unreal.log_warning(f"[ABFP] Failed importing creature {entry['id']}: {exc}")
            failed_species.append(f"{entry['id']}(exc)")

    unreal.log(f"[ABFP] Creature species imported: {imported_species}/{len(manifest.get('creatures', []))} (failed={failed_species})")
    if hyperreal_creatures_used:
        unreal.log(f"[ABFP] Active hyper-real PBR creatures imported: {hyperreal_creatures_used}")

    catalog.set_editor_property("creatures", creature_entries)
    if default_creature_entry:
        catalog.set_editor_property("default_creature", default_creature_entry)
        unreal.log(f"[ABFP] Default creature: {default_creature_entry.get_editor_property('entry_name')}")

    # 8. Set DX11/SM5 non-inverse-square torchlight intensity defaults on the catalog
    catalog.set_editor_property("room_torch_intensity", 5.5)
    catalog.set_editor_property("room_torch_radius", 1850.0)

    # 9. Ensure all terrain and PBR materials have bUsedWithInstancedStaticMeshes=True
    ism_fixed = enable_instanced_mesh_usage_in_folder("/Game/Assets/Terrain")
    ism_fixed += enable_instanced_mesh_usage_in_folder("/Game/Assets/Materials")
    unreal.log(f"[ABFP] Enabled InstancedStaticMeshes usage flag on {ism_fixed} materials.")

    # 9. Wire Global Audio Cues (driven directly from manifest catalog_slot with safe guards)
    for entry in manifest.get("audio", []):
        slot_name = entry.get("catalog_slot")
        sound_obj = audio_by_id.get(entry["id"])
        if slot_name and sound_obj:
            try:
                catalog.set_editor_property(slot_name, sound_obj)
            except Exception as exc:
                unreal.log_warning(f"[ABFP] Could not bind audio slot '{slot_name}': {exc}")

    saved = unreal.EditorAssetLibrary.save_asset(catalog_path, only_if_is_dirty=False)
    unreal.log(
        f"[ABFP] Saved {catalog_path} (ok={saved}): "
        f"{len(materials_by_name)} PBR materials, {len(floor_variants)} floors, {len(wall_variants)} walls, "
        f"{len(creature_entries)} creature rules, {len(item_entries)} item rules, {len(audio_by_id)} sounds."
    )
    unreal.log(
        f"[ABFP] Asset Audit Summary: "
        f"terrain={imported_terrain}/{len(manifest.get('terrain_meshes', []))} (failed={failed_terrain}), "
        f"polyhaven={imported_polyhaven}/{len(manifest.get('polyhaven_models', []))} (failed={failed_polyhaven}), "
        f"items={len(item_meshes_by_id)}/{len(manifest.get('item_meshes', []))} (failed={failed_items}), "
        f"creatures={imported_species}/{len(manifest.get('creatures', []))} (failed={failed_species}), "
        f"audio={len(audio_by_id)}/{len(manifest.get('audio', []))}, "
        f"missing_creature_audio={len(missing_creature_audio)}"
    )
    if missing_creature_audio:
        unreal.log_warning(f"[ABFP] Missing creature audio bindings: {missing_creature_audio}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        unreal.log_error("[ABFP] Fatal error during asset import:\n" + traceback.format_exc())
        raise

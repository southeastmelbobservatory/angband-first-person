#!/usr/bin/env python3
"""Stage 1: Two-Pass Hunyuan3D-2.1 (or 2.0 fallback) Image-to-3D + Full PBR Baking
optimized for 16GB VRAM AMD RX 9060 XT (RDNA 4 / gfx1200) on Ubuntu ROCm.

Why Two-Pass?
  Loading both Hunyuan3D Shape DiT and Hunyuan3D Multi-View PBR Paint simultaneously
  exceeds 16GB VRAM (~22GB combined). Running:
    - Pass 1A: Load Shape pipeline ONCE -> build all untextured meshes -> unload VRAM
    - Pass 1B: Load Paint pipeline ONCE -> bake BaseColor/Metallic/Roughness/Normal
               maps onto every mesh -> unload VRAM
  keeps peak VRAM around ~10-12GB on an RX 9060 XT 16GB AND eliminates per-asset
  model reload latency across all 136 assets!

Outputs:
  - Untextured raw shape: assets/hyperreal/work/raw_meshes/{creatures,items}/<id>.glb
  - Full PBR textured mesh: assets/hyperreal/work/textured/{creatures,items}/<id>.glb
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
import types
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

from rocm_gfx12_fix import apply_gfx12_gemm_fix, configure_rocm_env

DEFAULT_CATALOG = REPO_ROOT / "assets" / "hyperreal" / "concepts" / "catalog.json"


def filter_assets(assets: list[dict], category: str, tier: str, ids: list[str] | None) -> list[dict]:
    tier_order = {"dl0_10": 1, "dl11_25": 2, "dl26_50": 3, "dl51_100": 4, "all": 99}
    max_rank = tier_order[tier]
    id_set = set(ids or [])
    out = []
    for a in assets:
        if id_set and a["id"] not in id_set:
            continue
        if category != "all" and a["category"] != category:
            continue
        if tier != "all" and tier_order.get(a.get("tier", "dl51_100"), 4) > max_rank:
            continue
        out.append(a)
    return out


def detect_hunyuan_version(hy_dir: Path) -> str:
    if (hy_dir / "hy3dshape").is_dir() and (hy_dir / "hy3dpaint").is_dir():
        return "2.1"
    if (hy_dir / "hy3dgen").is_dir():
        return "2.0"
    raise FileNotFoundError(
        f"Could not find Hunyuan3D-2.1 (hy3dshape/ + hy3dpaint/) or Hunyuan3D-2.0 (hy3dgen/) under {hy_dir}"
    )


def prepare_rgba_image(image_path: Path, rembg):
    from PIL import Image

    img = Image.open(image_path).convert("RGB")
    if rembg is not None:
        rgba = rembg(img)
        if rgba.mode != "RGBA":
            rgba = rgba.convert("RGBA")
        return rgba
    return img.convert("RGBA")


def run_pass_shape(
    entries: list[dict],
    hy_dir: Path,
    version: str,
    shape_steps: int,
    octree_res: int,
    target_faces: int,
    force: bool,
) -> list[str]:
    import torch

    pending = []
    for entry in entries:
        concept_path = REPO_ROOT / entry["concept_image"]
        raw_path = REPO_ROOT / entry["raw_mesh_output"]
        if not concept_path.is_file():
            print(f"[Pass 1A] SKIP {entry['id']}: missing concept image {concept_path}")
            continue
        if not force and raw_path.is_file() and raw_path.stat().st_size > 8192:
            continue
        pending.append((entry, concept_path, raw_path))

    print(f"[Pass 1A - Shape] {len(pending)} meshes to build (skipping {len(entries) - len(pending)} existing/missing).")
    if not pending:
        return []

    prev_cwd = os.getcwd()
    os.chdir(hy_dir)
    failed = []
    pipeline_shape = None
    rembg = None
    try:
        if version == "2.1":
            sys.path.insert(0, str(hy_dir / "hy3dshape"))
            from hy3dshape.pipelines import Hunyuan3DDiTFlowMatchingPipeline
            from hy3dshape.rembg import BackgroundRemover

            try:
                from torchvision_fix import apply_fix
                apply_fix()
            except ImportError:
                pass

            rembg = BackgroundRemover()
            pipeline_shape = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained("tencent/Hunyuan3D-2.1")
        else:
            sys.path.insert(0, str(hy_dir))
            from hy3dgen.rembg import BackgroundRemover
            from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline

            rembg = BackgroundRemover()
            pipeline_shape = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained("tencent/Hunyuan3D-2")

        for idx, (entry, concept_path, raw_path) in enumerate(pending, start=1):
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            t0 = time.time()
            print(f"[Pass 1A] ({idx}/{len(pending)}) Building 3D geometry: {entry['id']}...")
            try:
                rgba = prepare_rgba_image(concept_path, rembg)
                rgba_cache = raw_path.with_suffix(".rgba.png")
                rgba.save(rgba_cache)

                gen = torch.Generator(device="cuda").manual_seed(42)
                call_kwargs = {
                    "image": rgba,
                    "num_inference_steps": shape_steps,
                    "octree_resolution": octree_res,
                    "generator": gen,
                }
                try:
                    mesh = pipeline_shape(**call_kwargs)[0]
                except TypeError:
                    mesh = pipeline_shape(image=rgba)[0]

                # Optional face reduction to keep Paint + UniRig fast and clean (~35K-45K faces)
                if target_faces > 0 and hasattr(mesh, "faces") and len(mesh.faces) > target_faces * 1.15:
                    try:
                        mesh = mesh.simplify_quadric_decimation(face_count=target_faces)
                    except TypeError:
                        try:
                            mesh = mesh.simplify_quadric_decimation(target_faces)
                        except Exception:
                            pass
                    except Exception:
                        pass

                mesh.export(str(raw_path))
                print(
                    f"          -> Saved {raw_path.relative_to(REPO_ROOT)} "
                    f"({raw_path.stat().st_size // 1024} KB) in {time.time() - t0:.1f}s"
                )
            except Exception as exc:
                print(f"[Pass 1A] ERROR on {entry['id']}: {exc}", file=sys.stderr)
                failed.append(entry["id"])
            finally:
                gc.collect()
                torch.cuda.empty_cache()
    finally:
        del pipeline_shape
        del rembg
        gc.collect()
        torch.cuda.empty_cache()
        os.chdir(prev_cwd)

    return failed


def install_trimesh_simplify_compat() -> None:
    """In trimesh >= 4.6, `simplify_quadric_decimation(percent, face_count=...)` changed the
    first positional parameter from `face_count` to `percent` (0..1), breaking Hunyuan3D-2.1's
    `simplify_quadric_decimation(40000)` call. Forward positional values > 1.0 as `face_count`."""
    try:
        import trimesh
    except ImportError:
        return
    if getattr(trimesh.Trimesh, "_abfp_sqd_patched", False):
        return
    orig_sqd = trimesh.Trimesh.simplify_quadric_decimation

    def _compat_sqd(self, percent=None, face_count=None, *args, **kwargs):
        if percent is not None and face_count is None:
            try:
                if float(percent) > 1.0:
                    face_count = int(percent)
                    percent = None
            except (TypeError, ValueError):
                pass
        return orig_sqd(self, percent=percent, face_count=face_count, *args, **kwargs)

    trimesh.Trimesh.simplify_quadric_decimation = _compat_sqd
    trimesh.Trimesh._abfp_sqd_patched = True


def ensure_mesh_inpaint_compiled(hy_dir: Path) -> None:
    """Compile hy3dpaint/DifferentiableRenderer/mesh_inpaint_processor for the active venv Python
    (upstream compile_mesh_painter.sh uses system python3-config, which breaks on Ubuntu 26.04)."""
    import sysconfig

    diff_dir = hy_dir / "hy3dpaint" / "DifferentiableRenderer"
    cpp = diff_dir / "mesh_inpaint_processor.cpp"
    if not cpp.is_file():
        return
    ext = sysconfig.get_config_var("EXT_SUFFIX") or ".so"
    target_so = diff_dir / f"mesh_inpaint_processor{ext}"
    if target_so.is_file():
        return
    print(f"[Pass 1B] Compiling {target_so.name} for active Python {sys.version_info.major}.{sys.version_info.minor}...")
    inc_proc = subprocess.run([sys.executable, "-m", "pybind11", "--includes"], capture_output=True, text=True)
    if inc_proc.returncode != 0:
        print(f"[Pass 1B] WARNING: pybind11 --includes failed: {inc_proc.stderr}", file=sys.stderr)
        return
    cmd = ["c++", "-O3", "-Wall", "-shared", "-std=c++11", "-fPIC", *inc_proc.stdout.split(), str(cpp), "-o", str(target_so)]
    proc = subprocess.run(cmd, cwd=str(diff_dir), capture_output=True, text=True)
    if proc.returncode != 0:
        print(f"[Pass 1B] WARNING: mesh_inpaint_processor compile failed:\n{proc.stderr[-500:]}", file=sys.stderr)
    else:
        print(f"[Pass 1B] Built {target_so.name} cleanly.")


def ensure_custom_rasterizer() -> None:
    """Resolve `custom_rasterizer` BEFORE `hy3dpaint/` is placed on `sys.path`.

    Why? `hy3dpaint/` contains a source folder named `custom_rasterizer/` without an
    `__init__.py`, which shadows the real installed `site-packages/custom_rasterizer`
    as an empty namespace package if `hy3dpaint/` is inserted at `sys.path[0]`.
    If the compiled GPU `custom_rasterizer` isn't installed in site-packages, fall back
    seamlessly to our pixel-identical Numba-JIT `pure_rasterizer` module.
    """
    existing = sys.modules.get("custom_rasterizer")
    if existing is not None and not hasattr(existing, "rasterize"):
        del sys.modules["custom_rasterizer"]

    try:
        import custom_rasterizer as cr

        if hasattr(cr, "rasterize") and hasattr(cr, "interpolate"):
            print(f"[Pass 1B] Using compiled GPU custom_rasterizer ({getattr(cr, '__file__', 'site-packages')}).")
            return
        del sys.modules["custom_rasterizer"]
    except Exception:
        sys.modules.pop("custom_rasterizer", None)

    import pure_rasterizer

    sys.modules["custom_rasterizer"] = pure_rasterizer
    print("[Pass 1B] Compiled custom_rasterizer not found in site-packages; using pixel-identical Numba-JIT pure_rasterizer fallback.")


def install_bpy_blender_shim() -> bool:
    """Hunyuan3D-2.1's `hy3dpaint/DifferentiableRenderer/mesh_utils.py` has a hard top-level
    `import bpy` solely for `convert_obj_to_glb()`. On Python 3.12 (where PyPI has no `bpy`
    wheel), inject a tiny stub module and route `convert_obj_to_glb()` through headless
    system `/usr/bin/blender` (with trimesh fallback) so full PBR OBJ->GLB conversion works!"""
    try:
        import bpy  # noqa: F401
        return False
    except ImportError:
        pass

    if "bpy" not in sys.modules:
        sys.modules["bpy"] = types.ModuleType("bpy")

    def _headless_convert_obj_to_glb(
        obj_path: str,
        glb_path: str,
        shade_type: str = "SMOOTH",
        auto_smooth_angle: float = 60,
        merge_vertices: bool = False,
    ) -> bool:
        blender_bin = shutil.which(os.environ.get("ABFP_BLENDER", "blender")) or shutil.which("blender")
        if blender_bin:
            expr = (
                "import bpy, sys\n"
                "obj_p, glb_p = sys.argv[-2], sys.argv[-1]\n"
                "bpy.ops.wm.read_factory_settings(use_empty=True)\n"
                "bpy.ops.wm.obj_import(filepath=obj_p)\n"
                "for o in bpy.context.scene.objects:\n"
                "    if o.type == 'MESH':\n"
                "        o.select_set(True)\n"
                "        bpy.context.view_layer.objects.active = o\n"
                "        try: bpy.ops.object.shade_smooth()\n"
                "        except Exception: pass\n"
                "bpy.ops.export_scene.gltf(filepath=glb_p, export_format='GLB', export_materials='EXPORT')\n"
            )
            proc = subprocess.run(
                [blender_bin, "--background", "--python-expr", expr, "--", str(obj_path), str(glb_path)],
                capture_output=True,
                text=True,
            )
            if proc.returncode == 0 and Path(glb_path).is_file() and Path(glb_path).stat().st_size > 1024:
                return True
            print(f"[Pass 1B] Headless Blender OBJ->GLB fallback warning: {proc.stderr[-300:]}", file=sys.stderr)
        try:
            import trimesh

            scene = trimesh.load(str(obj_path))
            scene.export(str(glb_path))
            return Path(glb_path).is_file()
        except Exception as exc:
            print(f"[Pass 1B] trimesh OBJ->GLB fallback failed: {exc}", file=sys.stderr)
            return False

    import DifferentiableRenderer.mesh_utils as _mu
    _mu.convert_obj_to_glb = _headless_convert_obj_to_glb
    return True


def run_pass_paint(
    entries: list[dict],
    hy_dir: Path,
    version: str,
    max_num_view: int,
    tex_resolution: int,
    force: bool,
) -> list[str]:
    import torch

    pending = []
    for entry in entries:
        concept_path = REPO_ROOT / entry["concept_image"]
        raw_path = REPO_ROOT / entry["raw_mesh_output"]
        tex_path = REPO_ROOT / "assets" / "hyperreal" / "work" / "textured" / f"{entry['category']}s" / f"{entry['id']}.glb"
        if not raw_path.is_file() or not concept_path.is_file():
            continue
        if not force and tex_path.is_file() and tex_path.stat().st_size > 16384:
            continue
        pending.append((entry, concept_path, raw_path, tex_path))

    print(f"[Pass 1B - PBR Paint] {len(pending)} meshes to texture (views={max_num_view}, res={tex_resolution}).")
    if not pending:
        return []

    prev_cwd = os.getcwd()
    os.chdir(hy_dir)
    failed = []
    paint_pipeline = None
    try:
        if version == "2.1":
            # Pre-import site-packages `custom_rasterizer` (or pure_rasterizer fallback)
            # BEFORE adding `hy3dpaint/` to sys.path so `hy3dpaint/custom_rasterizer/`
            # directory never shadows it as an empty namespace package!
            ensure_custom_rasterizer()
            for p in (str(hy_dir), str(hy_dir / "hy3dshape"), str(hy_dir / "hy3dpaint")):
                if p not in sys.path:
                    sys.path.append(p)
            # Compatibility alias for basicsr/realesrgan on torchvision >= 0.18
            try:
                import torchvision.transforms.functional as _tvf

                sys.modules.setdefault("torchvision.transforms.functional_tensor", _tvf)
            except Exception:
                pass
            try:
                from torchvision_fix import apply_fix
                apply_fix()
            except ImportError:
                pass
            ensure_mesh_inpaint_compiled(hy_dir)
            install_trimesh_simplify_compat()
            shimmed_bpy = install_bpy_blender_shim()
            import textureGenPipeline as _tgp
            if shimmed_bpy:
                import DifferentiableRenderer.mesh_utils as _mu
                _tgp.convert_obj_to_glb = _mu.convert_obj_to_glb
                print("[Pass 1B] Using headless system Blender for PBR OBJ -> GLB conversion (no PyPI bpy needed).")
            Hunyuan3DPaintConfig = _tgp.Hunyuan3DPaintConfig
            Hunyuan3DPaintPipeline = _tgp.Hunyuan3DPaintPipeline

            conf = Hunyuan3DPaintConfig(max_num_view, tex_resolution)
            # 1024 render buffers baked onto 2048 PBR texture saves ~4-5 GB VRAM on 16GB RX 9060 XT
            # while keeping full 2K BaseColor/Metallic/Roughness maps sharp.
            # NOTE: Do NOT call enable_attention_slicing() on mv_pipe — hunyuanpaintpbr uses custom
            # SelfAttnProcessor2_0 / RefAttnProcessor2_0 / PoseRoPEAttnProcessor2_0 processors!
            conf.render_size = 1024
            conf.texture_size = 2048
            conf.realesrgan_ckpt_path = "hy3dpaint/ckpt/RealESRGAN_x4plus.pth"
            conf.multiview_cfg_path = "hy3dpaint/cfgs/hunyuan-paint-pbr.yaml"
            conf.custom_pipeline = "hy3dpaint/hunyuanpaintpbr"
            paint_pipeline = Hunyuan3DPaintPipeline(conf)

            # Slice multiview VAE decode to 1 view at a time (12 views -> 1x12 loop):
            # Cuts peak VAE decode spike from 1.50 GiB down to 128 MiB with bit-identical output!
            try:
                mv_vae = paint_pipeline.models["multiview_model"].pipeline.vae
                _orig_vae_decode = mv_vae.decode

                def _chunked_vae_decode(z, return_dict=True, generator=None):
                    if isinstance(z, torch.Tensor) and z.ndim == 4 and z.shape[0] > 1:
                        outs = []
                        for vi in range(z.shape[0]):
                            out_i = _orig_vae_decode(z[vi : vi + 1], return_dict=False, generator=generator)[0]
                            outs.append(out_i)
                        cat = torch.cat(outs, dim=0)
                        if not return_dict:
                            return (cat,)
                        from diffusers.models.autoencoders.vae import DecoderOutput

                        return DecoderOutput(sample=cat)
                    return _orig_vae_decode(z, return_dict=return_dict, generator=generator)

                mv_vae.decode = _chunked_vae_decode
                print("[Pass 1B] Enabled 1-view-at-a-time multiview VAE decoding (12x lower peak VRAM).")
            except Exception as vae_exc:
                print(f"[Pass 1B] Note: could not wrap multiview VAE decode: {vae_exc}")

            # Offload RealESRGAN upscaler to CPU whenever multiview diffusion is running
            # and enable 96px tiling (`upsampler.tile_size` — NOT `upsampler.tile`!).
            # With MIOpen disabled on RDNA 4, slow_conv2d im2col buffers on an untiled
            # 512x512 input reach 906 MiB in RRDB blocks and 4.8 GiB in 4x conv_up2;
            # tile_size=96 (tile_pad=10) cuts peak im2col to <=248 MiB (~20x lower) with
            # zero visible seams, and empty_cache() returns cached UNet blocks first.
            try:
                import contextlib
                import io

                sup = paint_pipeline.models.get("super_model")
                upsampler = getattr(sup, "upsampler", None)
                if upsampler is not None and hasattr(upsampler, "model") and hasattr(upsampler, "enhance"):
                    upsampler.tile_size = 96
                    upsampler.tile_pad = 10
                    upsampler.model.to("cpu")
                    _orig_enhance = upsampler.enhance

                    def _offloaded_enhance(*args, **kwargs):
                        torch.cuda.empty_cache()
                        upsampler.model.to("cuda")
                        try:
                            with contextlib.redirect_stdout(io.StringIO()):
                                return _orig_enhance(*args, **kwargs)
                        finally:
                            upsampler.model.to("cpu")
                            torch.cuda.empty_cache()

                    upsampler.enhance = _offloaded_enhance
                    print(
                        f"[Pass 1B] Enabled tiled (tile_size={upsampler.tile_size}, pad={upsampler.tile_pad}) "
                        "RealESRGAN CPU offload between upscales."
                    )
            except Exception as sup_exc:
                print(f"[Pass 1B] Note: could not wrap RealESRGAN offload: {sup_exc}")

            # Preserve full 2048x2048 baked PBR textures (upstream defaults to downsample=True -> 1024x1024)
            try:
                _orig_save_mesh = paint_pipeline.render.save_mesh

                def _save_mesh_fullres(save_path, downsample=False):
                    return _orig_save_mesh(save_path, downsample=False)

                paint_pipeline.render.save_mesh = _save_mesh_fullres
                print("[Pass 1B] Preserving full 2048x2048 baked PBR textures (downsample=False).")
            except Exception as save_exc:
                print(f"[Pass 1B] Note: could not wrap save_mesh full-res: {save_exc}")
        else:
            sys.path.insert(0, str(hy_dir))
            from hy3dgen.texgen import Hunyuan3DPaintPipeline

            paint_pipeline = Hunyuan3DPaintPipeline.from_pretrained("tencent/Hunyuan3D-2")

        for idx, (entry, concept_path, raw_path, tex_path) in enumerate(pending, start=1):
            tex_path.parent.mkdir(parents=True, exist_ok=True)
            t0 = time.time()
            print(f"[Pass 1B] ({idx}/{len(pending)}) Painting PBR textures: {entry['id']}...")
            try:
                rgba_cache = raw_path.with_suffix(".rgba.png")
                img_in = rgba_cache if rgba_cache.is_file() else concept_path
                if version == "2.1":
                    # Hunyuan3D-2.1 saves OBJ+MTL+textures to `output_mesh_path` (.obj)
                    # and then calls convert_obj_to_glb(obj, obj.replace(".obj", ".glb")).
                    obj_out_path = tex_path.with_suffix(".obj")
                    paint_pipeline(
                        mesh_path=str(raw_path),
                        image_path=str(img_in),
                        output_mesh_path=str(obj_out_path),
                    )
                    if not tex_path.is_file() or tex_path.stat().st_size < 4096:
                        if obj_out_path.is_file():
                            import DifferentiableRenderer.mesh_utils as _mu
                            _mu.convert_obj_to_glb(str(obj_out_path), str(tex_path))
                    if not tex_path.is_file() or tex_path.stat().st_size < 4096:
                        raise RuntimeError(f"Expected textured GLB was not created at {tex_path}")
                else:
                    import trimesh
                    from PIL import Image

                    mesh = trimesh.load(str(raw_path))
                    textured = paint_pipeline(mesh, image=Image.open(img_in))
                    textured.export(str(tex_path))

                print(
                    f"          -> Saved {tex_path.relative_to(REPO_ROOT)} "
                    f"({tex_path.stat().st_size // 1024} KB) in {time.time() - t0:.1f}s"
                )
            except Exception as exc:
                print(f"[Pass 1B] ERROR painting {entry['id']}: {exc}", file=sys.stderr)
                traceback.print_exc()
                failed.append(entry["id"])
                err_s = str(exc).lower()
                if "unspecified launch failure" in err_s or "hiperror" in err_s or "illegal" in err_s:
                    print("[Pass 1B] Aborting current worker after GPU fault so supervisor can restart with a clean HIP context.", file=sys.stderr)
                    break
            finally:
                # Release cached GPU mesh/texture buffers on MeshRender between assets so 16GB VRAM never leaks
                if paint_pipeline is not None and hasattr(paint_pipeline, "render"):
                    rnd = paint_pipeline.render
                    for attr in ("tex", "tex_mr", "vtx_pos", "pos_idx", "vtx_uv", "uv_idx", "mesh", "gb_pos", "gb_normal"):
                        if hasattr(rnd, attr):
                            try:
                                setattr(rnd, attr, None)
                            except Exception:
                                pass
                gc.collect()
                try:
                    torch.cuda.empty_cache()
                    if hasattr(torch.cuda, "ipc_collect"):
                        torch.cuda.ipc_collect()
                except Exception:
                    break
    finally:
        del paint_pipeline
        gc.collect()
        try:
            torch.cuda.empty_cache()
        except Exception:
            pass
        os.chdir(prev_cwd)

    return failed


def main() -> int:
    configure_rocm_env()

    ap = argparse.ArgumentParser(description="Two-pass Hunyuan3D-2.1/2.0 PBR 3D mesh generator for AMD ROCm 16GB GPUs.")
    ap.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    ap.add_argument(
        "--hunyuan-dir",
        type=Path,
        default=Path(os.environ.get("ABFP_HUNYUAN_DIR", Path.home() / "abfp-hyperreal-env" / "Hunyuan3D-2.1")),
        help="Path to cloned Hunyuan3D-2.1 (or Hunyuan3D-2) repository",
    )
    ap.add_argument("--category", choices=("all", "creature", "item"), default="all")
    ap.add_argument("--tier", choices=("dl0_10", "dl11_25", "dl26_50", "dl51_100", "all"), default="all")
    ap.add_argument("--ids", nargs="*", help="Optional explicit asset IDs to render")
    ap.add_argument("--pass-mode", choices=("both", "shape", "paint"), default="both")
    ap.add_argument("--shape-steps", type=int, default=30, help="Flow-matching shape steps (default 30)")
    ap.add_argument("--octree-res", type=int, default=384, help="Marching cubes octree resolution (default 384; 256 for lower VRAM)")
    ap.add_argument("--target-faces", type=int, default=40000, help="Target pre-paint face count (default 40000)")
    ap.add_argument("--views", type=int, default=6, help="Multi-view PBR paint views (6 recommended for 16GB VRAM)")
    ap.add_argument("--tex-res", type=int, default=512, help="Per-view paint resolution (512 recommended for 16GB VRAM; 768 if VRAM permits)")
    ap.add_argument("--force", action="store_true", help="Overwrite existing meshes")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    entries = filter_assets(catalog["assets"], args.category, args.tier, args.ids)
    print(f"[Stage 1] Matched {len(entries)} assets (category={args.category}, tier={args.tier}).")
    if args.dry_run:
        for e in entries:
            print(f"  {e['id']:26s} | {e['category']:8s} | {e['tier']:8s} | rig={e['rig_strategy']}")
        return 0

    import torch

    if not torch.cuda.is_available():
        print("[Stage 1] ERROR: torch.cuda.is_available() is False. Activate your ROCm venv first.", file=sys.stderr)
        return 1

    print(f"[Stage 1] GPU: {torch.cuda.get_device_name(0)}")
    try:
        import transformers

        major = int(str(transformers.__version__).split(".", 1)[0])
        if major >= 5:
            print(
                f"[Stage 1] ERROR: transformers {transformers.__version__} is installed, which breaks "
                "Hunyuan3D-2.1 DINOv2 checkpoint keys.\n"
                "           Run: pip install 'transformers==4.49.0' 'diffusers==0.32.2' 'huggingface-hub==0.30.2'",
                file=sys.stderr,
            )
            return 1
    except Exception:
        pass
    apply_gfx12_gemm_fix()
    version = detect_hunyuan_version(args.hunyuan_dir)
    print(f"[Stage 1] Detected Hunyuan3D-{version} at {args.hunyuan_dir}")

    t_all = time.time()
    failed_shape = []
    failed_paint = []
    if args.pass_mode in ("both", "shape"):
        failed_shape = run_pass_shape(
            entries,
            args.hunyuan_dir,
            version,
            shape_steps=args.shape_steps,
            octree_res=args.octree_res,
            target_faces=args.target_faces,
            force=args.force,
        )
    if args.pass_mode in ("both", "paint"):
        failed_paint = run_pass_paint(
            entries,
            args.hunyuan_dir,
            version,
            max_num_view=args.views,
            tex_resolution=args.tex_res,
            force=args.force,
        )

    print(f"[Stage 1] Complete in {(time.time() - t_all) / 60.0:.1f} min.")
    if failed_shape:
        print(f"[Stage 1] Failed shape ({len(failed_shape)}): {', '.join(failed_shape)}")
    if failed_paint:
        print(f"[Stage 1] Failed paint ({len(failed_paint)}): {', '.join(failed_paint)}")
    return 1 if (failed_shape or failed_paint) else 0


if __name__ == "__main__":
    raise SystemExit(main())

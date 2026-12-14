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
import sys
import time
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
            sys.path.insert(0, str(hy_dir / "hy3dshape"))
            sys.path.insert(0, str(hy_dir / "hy3dpaint"))
            try:
                from torchvision_fix import apply_fix
                apply_fix()
            except ImportError:
                pass
            from textureGenPipeline import Hunyuan3DPaintConfig, Hunyuan3DPaintPipeline

            conf = Hunyuan3DPaintConfig(max_num_view, tex_resolution)
            conf.realesrgan_ckpt_path = "hy3dpaint/ckpt/RealESRGAN_x4plus.pth"
            conf.multiview_cfg_path = "hy3dpaint/cfgs/hunyuan-paint-pbr.yaml"
            conf.custom_pipeline = "hy3dpaint/hunyuanpaintpbr"
            paint_pipeline = Hunyuan3DPaintPipeline(conf)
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
                    out = paint_pipeline(
                        mesh_path=str(raw_path),
                        image_path=str(img_in),
                        output_mesh_path=str(tex_path),
                    )
                    # Hunyuan3D-2.1 sometimes returns an OBJ or GLB path; convert to GLB if needed
                    out_p = Path(out) if out else tex_path
                    if out_p.is_file() and out_p.resolve() != tex_path.resolve():
                        if out_p.suffix.lower() == ".glb":
                            out_p.replace(tex_path)
                        else:
                            import trimesh

                            scene = trimesh.load(str(out_p))
                            scene.export(str(tex_path))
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
                failed.append(entry["id"])
            finally:
                gc.collect()
                torch.cuda.empty_cache()
    finally:
        del paint_pipeline
        gc.collect()
        torch.cuda.empty_cache()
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

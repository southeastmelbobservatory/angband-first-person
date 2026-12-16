#!/usr/bin/env python3
"""Master runner for the Angband First Person Hyper-Realistic 3D + Animation Pipeline
on Ubuntu 24.04 with AMD ROCm (RX 9060 XT 16GB / gfx1200) or CUDA GPUs.

Runs all 4 stages in sequence (fully resumable):
  Stage 0 (concepts): Generate missing 1024x1024 studio 2D concepts locally (FLUX.1-schnell or SDXL)
  Stage 1 (meshes):   Two-pass Hunyuan3D-2.1 (Shape DiT -> unload -> PBR Multi-View Paint)
  Stage 2 (rig):      UniRig automatic skeletal rigging + skinning weights for 82 creatures
  Stage 3 (animate):  Headless Blender 5-clip NLA baking (Idle/Walk/Attack/Hit/Death) + GLB export

Examples:
  # Recommended first test (~20 min): render DL 0-10 creatures + items
  python3 tools/hyperreal/run_pipeline.py --tier dl0_10

  # Render EVERY creature (92) and EVERY item (44) end-to-end (fully resumable!)
  python3 tools/hyperreal/run_pipeline.py --tier all

  # Re-render a single monster after tweaking its concept image
  python3 tools/hyperreal/run_pipeline.py --ids cc0_dragon --force
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[1]
DEFAULT_CATALOG = REPO_ROOT / "assets" / "hyperreal" / "concepts" / "catalog.json"


def print_status(catalog_path: Path) -> None:
    cat = json.loads(catalog_path.read_text(encoding="utf-8"))
    assets = cat["assets"]
    n_tot = len(assets)
    n_concepts = sum(1 for a in assets if (REPO_ROOT / a["concept_image"]).is_file())
    n_raw = sum(1 for a in assets if (REPO_ROOT / a["raw_mesh_output"]).is_file())
    n_tex = sum(
        1
        for a in assets
        if (REPO_ROOT / "assets" / "hyperreal" / "work" / "textured" / f"{a['category']}s" / f"{a['id']}.glb").is_file()
    )
    n_rig = sum(
        1
        for a in assets
        if a.get("rigged_mesh_output") and (REPO_ROOT / a["rigged_mesh_output"]).is_file()
    )
    n_final = sum(1 for a in assets if (REPO_ROOT / a["mesh_output"]).is_file())
    n_rig_target = sum(1 for a in assets if a.get("rig_strategy") == "skeletal_unirig")

    print("\n================ HYPER-REAL ASSET PIPELINE STATUS ================")
    print(f"  Catalog Total : {n_tot} assets (92 creatures, 44 items)")
    print(f"  Stage 0 (2D)  : {n_concepts:3d} / {n_tot} studio concepts ready")
    print(f"  Stage 1A (3D) : {n_raw:3d} / {n_tot} raw shapes built")
    print(f"  Stage 1B (PBR): {n_tex:3d} / {n_tot} PBR-textured GLBs built")
    print(f"  Stage 2 (Rig) : {n_rig:3d} / {n_rig_target} creatures UniRig-rigged")
    print(f"  Stage 3 (Game): {n_final:3d} / {n_tot} final game-ready GLBs in assets/hyperreal/meshes/")
    print("==================================================================\n")


def run_step(cmd: list[str], label: str) -> int:
    print(f"\n>>> [{label}] {' '.join(cmd)}\n")
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT))
    if proc.returncode != 0:
        print(f"[Pipeline] WARNING: stage '{label}' exited with code {proc.returncode}", file=sys.stderr)
    return proc.returncode


def main() -> int:
    ap = argparse.ArgumentParser(description="End-to-end Hyper-Realistic 3D + Animation Pipeline Runner.")
    ap.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    ap.add_argument(
        "--stages",
        default="concepts,meshes,rig,animate",
        help="Comma-separated stages to run: concepts,meshes,rig,animate (default: all four)",
    )
    ap.add_argument("--category", choices=("all", "creature", "item"), default="all")
    ap.add_argument("--tier", choices=("dl0_10", "dl11_25", "dl26_50", "dl51_100", "all"), default="all")
    ap.add_argument("--ids", nargs="*", help="Explicit asset IDs to process")
    ap.add_argument("--concept-model", choices=("sdxl", "flux-lite", "flux-schnell"), default="sdxl")
    ap.add_argument("--hunyuan-dir", type=Path, default=Path(os.environ.get("ABFP_HUNYUAN_DIR", Path.home() / "abfp-hyperreal-env" / "Hunyuan3D-2.1")))
    ap.add_argument("--unirig-dir", type=Path, default=Path(os.environ.get("ABFP_UNIRIG_DIR", Path.home() / "abfp-hyperreal-env" / "UniRig")))
    ap.add_argument("--unirig-venv", type=Path, default=Path(os.environ.get("ABFP_UNIRIG_VENV", Path.home() / "abfp-hyperreal-env" / "unirig-venv")))
    ap.add_argument("--blender", default=os.environ.get("ABFP_BLENDER", "blender"), help="Path to blender binary")
    ap.add_argument("--views", type=int, default=6, help="Hunyuan3D PBR views (6 recommended for 16GB VRAM)")
    ap.add_argument("--tex-res", type=int, default=512, help="Hunyuan3D paint resolution (512 for 16GB VRAM)")
    ap.add_argument(
        "--paint-chunk",
        type=int,
        default=10,
        help="Restart Pass 1B worker every N meshes to keep ROCm HIP VRAM spotless across long batches (default: 10)",
    )
    ap.add_argument(
        "--rig-backend",
        choices=("blender", "unirig", "none"),
        default="blender",
        help="Auto-rigging backend: 'blender' (default, fast mesh-adaptive rig + smooth skinning, zero CUDA deps), 'unirig', or 'none'",
    )
    ap.add_argument("--skip-rig", action="store_true", help="Alias for --rig-backend none (static PBR + UE5 GPU WPO animations)")
    ap.add_argument("--force", action="store_true", help="Rebuild already-completed outputs")
    ap.add_argument("--status", action="store_true", help="Only display current completion status")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.status:
        print_status(args.catalog)
        return 0

    stages = [s.strip().lower() for s in args.stages.split(",") if s.strip()]
    # Auto-select ~/abfp-hyperreal-env/venv/bin/python3 if caller forgot `source .../activate`
    py = sys.executable
    venv_py = Path(os.environ.get("ABFP_ENV_ROOT", Path.home() / "abfp-hyperreal-env")) / "venv" / "bin" / "python3"
    if venv_py.is_file() and Path(py).resolve() != venv_py.resolve():
        try:
            __import__("torch")
        except ImportError:
            print(f"[Pipeline] Auto-selecting ROCm venv Python: {venv_py}")
            py = str(venv_py)
    # Explicitly override expandable_segments:True (which corrupts RDNA 4 gfx1200 virtual memory after OOM/long runs)
    safe_alloc = "garbage_collection_threshold:0.8,max_split_size_mb:256"
    os.environ["PYTORCH_HIP_ALLOC_CONF"] = safe_alloc
    os.environ["PYTORCH_CUDA_ALLOC_CONF"] = safe_alloc
    os.environ.setdefault("HSA_ENABLE_SDMA", "0")
    common_filter = ["--catalog", str(args.catalog), "--category", args.category, "--tier", args.tier]
    if args.ids:
        common_filter += ["--ids", *args.ids]
    if args.force:
        common_filter.append("--force")

    if "concepts" in stages:
        cmd = [py, str(SCRIPT_DIR / "generate_concepts_rocm.py"), *common_filter, "--model", args.concept_model]
        if args.dry_run:
            cmd.append("--dry-run")
        run_step(cmd, "Stage 0: 2D Studio Concepts")

    if "meshes" in stages:
        # Pass 1A (Shape): single fast worker
        cmd_shape = [
            py,
            str(SCRIPT_DIR / "render_hyperreal_assets.py"),
            *common_filter,
            "--pass-mode",
            "shape",
            "--hunyuan-dir",
            str(args.hunyuan_dir),
            "--views",
            str(args.views),
            "--tex-res",
            str(args.tex_res),
        ]
        if args.dry_run:
            cmd_shape.append("--dry-run")
        run_step(cmd_shape, "Stage 1A: Hunyuan3D-2.1 3D Geometry")

        # Pass 1B (PBR Paint): run in fresh subprocess chunks of `--paint-chunk` assets
        # so ROCm HIP memory allocator stays completely fresh across 80-136 asset runs!
        cat_data = json.loads(args.catalog.read_text(encoding="utf-8"))
        tier_order = {"dl0_10": 1, "dl11_25": 2, "dl26_50": 3, "dl51_100": 4, "all": 99}
        max_rank = tier_order[args.tier]
        id_set = set(args.ids or [])
        paint_ids = []
        for a in cat_data["assets"]:
            if id_set and a["id"] not in id_set:
                continue
            if args.category != "all" and a["category"] != args.category:
                continue
            if args.tier != "all" and tier_order.get(a.get("tier", "dl51_100"), 4) > max_rank:
                continue
            raw_p = REPO_ROOT / a["raw_mesh_output"]
            tex_p = REPO_ROOT / "assets" / "hyperreal" / "work" / "textured" / f"{a['category']}s" / f"{a['id']}.glb"
            if not args.dry_run and not raw_p.is_file():
                continue
            if not args.force and tex_p.is_file() and tex_p.stat().st_size > 16384:
                continue
            paint_ids.append(a["id"])

        chunk_sz = max(1, int(args.paint_chunk))
        if not paint_ids:
            print("[Stage 1B] All selected PBR-textured meshes already exist.")
        else:
            n_chunks = (len(paint_ids) + chunk_sz - 1) // chunk_sz
            for ci in range(n_chunks):
                sub_ids = paint_ids[ci * chunk_sz : (ci + 1) * chunk_sz]
                cmd_paint = [
                    py,
                    str(SCRIPT_DIR / "render_hyperreal_assets.py"),
                    "--catalog",
                    str(args.catalog),
                    "--pass-mode",
                    "paint",
                    "--ids",
                    *sub_ids,
                    "--hunyuan-dir",
                    str(args.hunyuan_dir),
                    "--views",
                    str(args.views),
                    "--tex-res",
                    str(args.tex_res),
                ]
                if args.force:
                    cmd_paint.append("--force")
                if args.dry_run:
                    cmd_paint.append("--dry-run")
                run_step(cmd_paint, f"Stage 1B: Hunyuan3D-2.1 PBR Paint (chunk {ci + 1}/{n_chunks}, {len(sub_ids)} meshes)")

    rig_backend = "none" if args.skip_rig else args.rig_backend

    if "rig" in stages and rig_backend == "unirig" and args.category in ("all", "creature"):
        rig_filter = ["--catalog", str(args.catalog), "--tier", args.tier]
        if args.ids:
            rig_filter += ["--ids", *args.ids]
        if args.force:
            rig_filter.append("--force")
        if args.dry_run:
            rig_filter.append("--dry-run")
        cmd = [
            py,
            str(SCRIPT_DIR / "rig_creatures_unirig.py"),
            *rig_filter,
            "--unirig-dir",
            str(args.unirig_dir),
            "--unirig-venv",
            str(args.unirig_venv),
        ]
        run_step(cmd, "Stage 2: UniRig Auto-Rigging")

    if "animate" in stages:
        blender_bin = shutil.which(args.blender) or args.blender
        if args.dry_run:
            print(f"[Stage 3] DRY RUN: would invoke {blender_bin} --background --python tools/hyperreal/blender_bake_anims.py")
        elif not shutil.which(blender_bin) and not Path(blender_bin).is_file():
            print(
                f"[Stage 3] ERROR: Blender binary '{args.blender}' not found. Install via `sudo apt install blender` or snap.",
                file=sys.stderr,
            )
            return 1
        else:
            cmd = [
                blender_bin,
                "--background",
                "--python",
                str(SCRIPT_DIR / "blender_bake_anims.py"),
                "--",
                "--catalog",
                str(args.catalog),
                "--repo-root",
                str(REPO_ROOT),
                "--category",
                args.category,
                "--tier",
                args.tier,
            ]
            if rig_backend == "none":
                cmd.append("--no-auto-rig")
            if args.ids:
                cmd += ["--ids", *args.ids]
            if args.force:
                cmd.append("--force")
            run_step(cmd, "Stage 3: Headless Blender Auto-Rig + 5-Clip Animation Bake & Final GLB Export")

    print_status(args.catalog)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Stage 2: Automatic skeletal rigging & neural skinning weights via UniRig
(VAST-AI-Research/UniRig) for all articulated creatures (`rig_strategy == "skeletal_unirig"`).

Takes PBR-textured creature meshes from:
  assets/hyperreal/work/textured/creatures/<id>.glb
Runs UniRig's 3-step pipeline (generate_skeleton -> generate_skin -> merge) and writes:
  assets/hyperreal/work/rigged/creatures/<id>.glb

Graceful fallback:
  If any creature fails UniRig (e.g., unusual topology), this script logs a warning and
  continues so Stage 3 exports the clean textured static GLB and Unreal Engine's GPU
  WPO vertex-shader animation animates it seamlessly.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[1]
DEFAULT_CATALOG = REPO_ROOT / "assets" / "hyperreal" / "concepts" / "catalog.json"


def filter_assets(assets: list[dict], tier: str, ids: list[str] | None) -> list[dict]:
    tier_order = {"dl0_10": 1, "dl11_25": 2, "dl26_50": 3, "dl51_100": 4, "all": 99}
    max_rank = tier_order[tier]
    id_set = set(ids or [])
    out = []
    for a in assets:
        if a["category"] != "creature":
            continue
        if a.get("rig_strategy") != "skeletal_unirig":
            continue
        if id_set and a["id"] not in id_set:
            continue
        if tier != "all" and tier_order.get(a.get("tier", "dl51_100"), 4) > max_rank:
            continue
        out.append(a)
    return out


def run_bash(cmd: list[str], cwd: Path, env: dict[str, str], label: str, expected_out: Path | None = None) -> bool:
    proc = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True)
    missing = expected_out is not None and (not expected_out.is_file() or expected_out.stat().st_size < 1024)
    if proc.returncode != 0 or missing:
        combined = ((proc.stderr or "") + "\n" + (proc.stdout or "")).strip()
        tail = "\n".join(combined.splitlines()[-15:])
        print(f"          [UniRig:{label}] FAILED (rc={proc.returncode}, missing_out={missing}):\n{tail}")
        return False
    return True


def rig_single_creature(
    entry: dict,
    textured_glb: Path,
    rigged_glb: Path,
    unirig_dir: Path,
    env: dict[str, str],
    seed: int,
) -> bool:
    scratch_dir = REPO_ROOT / "assets" / "hyperreal" / "work" / "unirig_tmp" / entry["id"]
    scratch_dir.mkdir(parents=True, exist_ok=True)
    rigged_glb.parent.mkdir(parents=True, exist_ok=True)

    skel_fbx = scratch_dir / f"{entry['id']}_skeleton.fbx"
    skin_fbx = scratch_dir / f"{entry['id']}_skin.fbx"
    merged_glb = scratch_dir / f"{entry['id']}_rigged.glb"

    # 1. Predict anatomical skeleton hierarchy
    ok = run_bash(
        [
            "bash",
            "launch/inference/generate_skeleton.sh",
            "--input",
            str(textured_glb.resolve()),
            "--output",
            str(skel_fbx.resolve()),
            "--seed",
            str(seed),
        ],
        cwd=unirig_dir,
        env=env,
        label="skeleton",
        expected_out=skel_fbx,
    )
    if not ok:
        return False

    # 2. Predict neural skinning weights
    ok = run_bash(
        [
            "bash",
            "launch/inference/generate_skin.sh",
            "--input",
            str(skel_fbx.resolve()),
            "--output",
            str(skin_fbx.resolve()),
        ],
        cwd=unirig_dir,
        env=env,
        label="skin",
        expected_out=skin_fbx,
    )
    if not ok:
        return False

    # 3. Merge skeleton + skinning weights back onto original PBR-textured GLB
    ok = run_bash(
        [
            "bash",
            "launch/inference/merge.sh",
            "--source",
            str(skin_fbx.resolve()),
            "--target",
            str(textured_glb.resolve()),
            "--output",
            str(merged_glb.resolve()),
        ],
        cwd=unirig_dir,
        env=env,
        label="merge",
        expected_out=merged_glb,
    )
    if not ok:
        return False

    shutil.copy2(merged_glb, rigged_glb)
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description="Auto-rig hyper-real creature GLBs with UniRig.")
    ap.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    ap.add_argument(
        "--unirig-dir",
        type=Path,
        default=Path(os.environ.get("ABFP_UNIRIG_DIR", Path.home() / "abfp-hyperreal-env" / "UniRig")),
        help="Path to cloned VAST-AI-Research/UniRig repository",
    )
    ap.add_argument(
        "--unirig-venv",
        type=Path,
        default=Path(os.environ.get("ABFP_UNIRIG_VENV", Path.home() / "abfp-hyperreal-env" / "unirig-venv")),
        help="Optional dedicated Python venv for UniRig",
    )
    ap.add_argument("--tier", choices=("dl0_10", "dl11_25", "dl26_50", "dl51_100", "all"), default="all")
    ap.add_argument("--ids", nargs="*")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    entries = filter_assets(catalog["assets"], args.tier, args.ids)

    pending = []
    for entry in entries:
        tex_glb = REPO_ROOT / "assets" / "hyperreal" / "work" / "textured" / "creatures" / f"{entry['id']}.glb"
        rig_glb = REPO_ROOT / entry["rigged_mesh_output"]
        if not tex_glb.is_file():
            continue
        if not args.force and rig_glb.is_file() and rig_glb.stat().st_size > 16384:
            continue
        pending.append((entry, tex_glb, rig_glb))

    print(f"[Stage 2 - UniRig] {len(pending)} articulated creatures to rig (out of {len(entries)} selected).")
    if not pending:
        return 0
    if args.dry_run:
        for entry, tex_glb, rig_glb in pending:
            print(f"  WOULD RIG: {entry['id']} ({entry['motion_archetype']}) -> {rig_glb.relative_to(REPO_ROOT)}")
        return 0

    if not (args.unirig_dir / "launch" / "inference" / "generate_skeleton.sh").is_file():
        print(
            f"[Stage 2] WARNING: UniRig not found at {args.unirig_dir}. Skipping skeletal auto-rigging; "
            "Stage 3 will export clean PBR static meshes animated by UE5's GPU WPO shader.",
            file=sys.stderr,
        )
        return 0

    env = os.environ.copy()
    env.setdefault("PYTORCH_HIP_ALLOC_CONF", "expandable_segments:True")
    if (args.unirig_venv / "bin").is_dir():
        env["VIRTUAL_ENV"] = str(args.unirig_venv)
        env["PATH"] = f"{args.unirig_venv / 'bin'}:{env.get('PATH', '')}"

    t_all = time.time()
    succeeded = 0
    failed = []
    for idx, (entry, tex_glb, rig_glb) in enumerate(pending, start=1):
        t0 = time.time()
        print(f"[Stage 2] ({idx}/{len(pending)}) Auto-rigging {entry['id']} ({entry['motion_archetype']})...")
        ok = rig_single_creature(entry, tex_glb, rig_glb, args.unirig_dir, env, args.seed)
        if ok:
            succeeded += 1
            print(f"          -> Rigged {rig_glb.relative_to(REPO_ROOT)} ({rig_glb.stat().st_size // 1024} KB) in {time.time() - t0:.1f}s")
        else:
            failed.append(entry["id"])
            print(f"          -> Falling back to static WPO shader animation for {entry['id']}.")

    print(f"[Stage 2] Finished in {(time.time() - t_all) / 60.0:.1f} min: {succeeded} rigged, {len(failed)} fallback.")
    if failed:
        print(f"[Stage 2] Static-WPO fallback list: {', '.join(failed)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Stage 0: Generate all missing 1024x1024 hyper-realistic studio 2D concept renders
from assets/hyperreal/concepts/catalog.json locally on AMD ROCm (RX 9060 XT 16GB)
or CUDA GPUs with zero API limits.

Already-existing concept images (such as the pre-generated reference concepts in
assets/hyperreal/concepts/creatures/) are preserved unless --force is passed.

Supported models (all ungated / open-weights on HuggingFace):
  - flux-schnell (default): black-forest-labs/FLUX.1-schnell (Apache 2.0, 4 steps,
    sharpest anatomy & PBR material fidelity; uses sequential/model CPU offload to fit
    cleanly in 16GB VRAM + 32GB system RAM).
  - sdxl: RunDiffusion/Juggernaut-XL-v9 (SDXL 1024x1024, ~6.5GB VRAM, ~3s/image,
    great fast alternative if you prefer lower RAM usage).
"""

from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

from rocm_gfx12_fix import apply_gfx12_gemm_fix, configure_rocm_env

DEFAULT_CATALOG = REPO_ROOT / "assets" / "hyperreal" / "concepts" / "catalog.json"

SDXL_NEGATIVE = (
    "chibi, cartoon, anime, lowpoly, clay, plastic, blurry, watermark, text, label, "
    "pedestal, plinth, base, stand, dungeon wall, background clutter, dramatic black shadows, "
    "cropped, cut off, extra limbs, multiple characters, split view, turnaround sheet, collage"
)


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


def load_pipeline(model_key: str, model_id: str | None):
    import torch
    from diffusers import FluxPipeline, StableDiffusionXLPipeline

    if model_key == "sdxl":
        repo_id = model_id or "RunDiffusion/Juggernaut-XL-v9"
        print(f"[Stage 0] Loading ungated SDXL ({repo_id}) in float16 (GPU UNet + exact CPU float32 VAE)...")
        pipe = StableDiffusionXLPipeline.from_pretrained(
            repo_id,
            torch_dtype=torch.float16,
            variant="fp16",
            use_safetensors=True,
        )
        # Detach VAE onto CPU in exact float32 (setting pipe.vae = None so pipe.device
        # resolves to cuda:0 from text_encoder/unet). Keeps UNet+CLIP on GPU (~6.8 GB VRAM,
        # full speed) and eliminates BOTH SDXL FP16 VAE NaNs (black images) AND RDNA 4
        # (gfx1200) ROCm VAE conv2d illegal-instruction crashes!
        vae_cpu = pipe.vae.to("cpu", dtype=torch.float32)
        vae_cpu.eval()
        pipe._abfp_vae_cpu = vae_cpu
        pipe.vae = None
        pipe.unet.to("cuda", dtype=torch.float16)
        pipe.text_encoder.to("cuda", dtype=torch.float16)
        if getattr(pipe, "text_encoder_2", None) is not None:
            pipe.text_encoder_2.to("cuda", dtype=torch.float16)
        return pipe, "sdxl"
    elif model_key == "flux-lite":
        repo_id = model_id or "Freepik/flux.1-lite-8B-alpha"
        print(f"[Stage 0] Loading ungated FLUX.1-lite ({repo_id}) in bfloat16 with CPU offload...")
        pipe = FluxPipeline.from_pretrained(repo_id, torch_dtype=torch.bfloat16)
        pipe.enable_model_cpu_offload()
        if hasattr(pipe, "vae") and hasattr(pipe.vae, "enable_tiling"):
            pipe.vae.enable_tiling()
        return pipe, "flux-lite"
    elif model_key == "flux-schnell":
        repo_id = model_id or "black-forest-labs/FLUX.1-schnell"
        print(f"[Stage 0] Loading FLUX.1-schnell ({repo_id}) in bfloat16 with CPU offload...")
        pipe = FluxPipeline.from_pretrained(repo_id, torch_dtype=torch.bfloat16)
        pipe.enable_model_cpu_offload()
        if hasattr(pipe, "vae") and hasattr(pipe.vae, "enable_tiling"):
            pipe.vae.enable_tiling()
        return pipe, "flux"
    else:
        raise ValueError(f"Unknown --model {model_key}")


def main() -> int:
    configure_rocm_env()

    ap = argparse.ArgumentParser(description="Generate missing hyper-realistic 2D concept renders locally on ROCm/CUDA.")
    ap.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    ap.add_argument("--category", choices=("all", "creature", "item"), default="all")
    ap.add_argument("--tier", choices=("dl0_10", "dl11_25", "dl26_50", "dl51_100", "all"), default="all")
    ap.add_argument("--ids", nargs="*", help="Optional explicit asset IDs to generate")
    ap.add_argument("--model", choices=("sdxl", "flux-lite", "flux-schnell"), default="sdxl")
    ap.add_argument("--model-id", default=None, help="Optional custom HuggingFace repo ID override")
    ap.add_argument("--size", type=int, default=1024, help="Square resolution (default 1024)")
    ap.add_argument("--steps", type=int, default=0, help="Inference steps (0 = auto: 30 SDXL, 24 flux-lite, 4 flux-schnell)")
    ap.add_argument("--seed", type=int, default=1337, help="Base deterministic seed")
    ap.add_argument("--force", action="store_true", help="Regenerate even if concept image already exists")
    ap.add_argument("--dry-run", action="store_true", help="Print pending assets and exit")
    args = ap.parse_args()

    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    selected = filter_assets(catalog["assets"], args.category, args.tier, args.ids)
    pending = []
    for entry in selected:
        out_path = REPO_ROOT / entry["concept_image"]
        if args.force or not out_path.is_file() or out_path.stat().st_size < 16384:
            pending.append((entry, out_path))

    print(f"[Stage 0] Selected {len(selected)} assets; {len(selected) - len(pending)} already exist; {len(pending)} to generate.")
    if not pending:
        return 0
    if args.dry_run:
        for entry, out_path in pending:
            print(f"  WOULD GENERATE: {entry['id']} -> {out_path.relative_to(REPO_ROOT)}")
        return 0

    import torch

    if not torch.cuda.is_available():
        print("[Stage 0] ERROR: PyTorch cannot see a GPU (torch.cuda.is_available() is False).", file=sys.stderr)
        print("           Check your ROCm installation (`rocminfo`) and PyTorch ROCm venv.", file=sys.stderr)
        return 1

    print(f"[Stage 0] GPU detected: {torch.cuda.get_device_name(0)}")
    apply_gfx12_gemm_fix()

    pipe, kind = load_pipeline(args.model, args.model_id)
    default_steps = {"sdxl": 30, "flux-lite": 24, "flux": 4}[kind]
    steps = args.steps if args.steps > 0 else default_steps

    t_start = time.time()
    for idx, (entry, out_path) in enumerate(pending, start=1):
        out_path.parent.mkdir(parents=True, exist_ok=True)
        asset_seed = args.seed + (abs(hash(entry["id"])) % 100000)
        gen = torch.Generator(device="cpu").manual_seed(asset_seed)
        t0 = time.time()
        print(f"[Stage 0] ({idx}/{len(pending)}) Generating concept: {entry['id']} ({entry['category']}, {entry['tier']})...")
        try:
            if kind == "flux":
                img = pipe(
                    prompt=entry["prompt"],
                    width=args.size,
                    height=args.size,
                    num_inference_steps=steps,
                    guidance_scale=0.0,
                    max_sequence_length=256,
                    generator=gen,
                ).images[0]
            elif kind == "flux-lite":
                img = pipe(
                    prompt=entry["prompt"],
                    width=args.size,
                    height=args.size,
                    num_inference_steps=steps,
                    guidance_scale=3.5,
                    generator=gen,
                ).images[0]
            else:
                # Put critical Image-to-3D studio cues FIRST and fit BOTH CLIP tokenizers <= 75 tokens
                pose_hint = "wings spread wide" if entry.get("is_flying") else "neutral open A-pose"
                if entry["category"] == "item":
                    prefix = "3D UE5 PBR RPG item render, solid light-gray studio background, no pedestal, no shadow, centered: "
                else:
                    prefix = f"full-body 3D UE5 PBR render, solid light-gray studio background, no pedestal, no shadow, {pose_hint}: "
                subject = entry["subject"]
                words = subject.split()
                tokenizers = [t for t in (getattr(pipe, "tokenizer", None), getattr(pipe, "tokenizer_2", None)) if t is not None]
                while len(words) > 6 and any(len(t.encode(prefix + " ".join(words))) > 75 for t in tokenizers):
                    words.pop()
                sdxl_prompt = prefix + " ".join(words)

                # Run diffusion on RX 9060 XT GPU -> decode latent in exact float32 on CPU
                with torch.inference_mode():
                    latents = pipe(
                        prompt=sdxl_prompt,
                        negative_prompt=SDXL_NEGATIVE,
                        width=args.size,
                        height=args.size,
                        num_inference_steps=steps,
                        guidance_scale=6.5,
                        generator=gen,
                        output_type="latent",
                    ).images
                    vae_cpu = pipe._abfp_vae_cpu
                    latents_cpu = latents.detach().to("cpu", dtype=torch.float32) / vae_cpu.config.scaling_factor
                    decoded = vae_cpu.decode(latents_cpu, return_dict=False)[0]
                    img = pipe.image_processor.postprocess(decoded, output_type="pil")[0]
            import numpy as np

            arr = np.asarray(img.convert("RGB"), dtype=np.float32)
            if not np.isfinite(arr).all() or float(arr.std()) < 4.0:
                raise RuntimeError(f"Decoded image failed sanity check (std={float(arr.std()):.2f}); not saving blank frame.")
            img.convert("RGB").save(out_path, format="JPEG", quality=93, subsampling=0)
            dt = time.time() - t0
            print(f"          -> Saved {out_path.relative_to(REPO_ROOT)} ({out_path.stat().st_size // 1024} KB) in {dt:.1f}s")
        except Exception as exc:
            print(f"[Stage 0] ERROR generating {entry['id']}: {exc}", file=sys.stderr)
        finally:
            gc.collect()
            torch.cuda.empty_cache()

    del pipe
    gc.collect()
    torch.cuda.empty_cache()
    print(f"[Stage 0] Done in {(time.time() - t_start) / 60.0:.1f} min.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

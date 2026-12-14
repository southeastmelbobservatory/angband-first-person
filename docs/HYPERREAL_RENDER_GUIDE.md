# Hyper-Realistic 3D Bestiary & Item Render Guide (Ubuntu 24.04 + AMD RX 9060 XT 16GB)

This guide walks you through rendering **all 92 Angband bestiary creatures** (including automatic skeletal rigging and 5 baked animations: `Idle`, `Walk`, `Attack`, `Hit`, `Death`) and **all 44 item meshes** into hyper-realistic PBR `.glb` assets on your **AMD Radeon RX 9060 XT 16GB (`gfx1200`) + 32GB RAM** machine, then importing them straight into Unreal Engine 5.8 with one command.

> **Why Ubuntu 24.04 LTS instead of Windows?**
> Running Hunyuan3D-2.1 and UniRig on an RDNA 4 AMD card (`gfx1200`) is dramatically smoother and faster on **Ubuntu 24.04 LTS + ROCm** than on Windows: HIP C++ extensions (`custom_rasterizer`, `mesh_inpaint_processor`) compile natively with `hipcc`, UniRig runs natively on PyTorch ROCm, and headless Blender installs with a single `apt` command. Once rendered, you simply copy `assets/hyperreal/meshes/` to your Windows Unreal machine and run `.\tools\setup-assets.ps1 -AutoImport`.

---

## 1. Repository Layout

| Path | Tracked in Git? | Purpose |
| :--- | :---: | :--- |
| `assets/hyperreal/concepts/catalog.json` | Yes | Master manifest for all **136 assets** (92 creatures + 44 items): bespoke studio Image-to-3D prompts, dungeon tiers, `target_height_cm` / `target_span_m`, rig strategy (`skeletal_unirig` vs `wpo_shader`), and animation archetype. |
| `assets/hyperreal/concepts/creatures/` | Yes | 1024×1024 neutral-studio 2D concept renders (`9` gold-standard reference renders are already committed; Stage 0 generates the remaining `83` creatures locally on your GPU). |
| `assets/hyperreal/concepts/items/` | Yes | 1024×1024 neutral-studio 2D concept renders for all `44` items (generated locally by Stage 0). |
| `assets/hyperreal/work/` | No (`.gitignore`) | Resumable intermediate outputs (`raw_meshes/`, `textured/`, `rigged/`, `unirig_tmp/`). |
| `assets/hyperreal/meshes/` | No (`.gitignore`) | **Final game-ready `.glb` files** (`creatures/<id>.glb`, `items/<id>.glb`) automatically picked up by UE 5.8's `import-assets-to-unreal.py`. |
| `tools/hyperreal/` | Yes | Setup script + 4-stage resumable ROCm render, rigging, and Blender animation pipeline. |

---

## 2. How the 4-Stage Pipeline Works (Tuned for 16GB VRAM + 32GB RAM)

All four stages are orchestrated by `tools/hyperreal/run_pipeline.py` and are **100% resumable** (already-completed files are automatically skipped unless `--force` is passed):

1. **Stage 0 — Local 2D Studio Concepts (`generate_concepts_rocm.py`)**
   - Generates all missing 1024×1024 shadowless studio concept renders from `assets/hyperreal/concepts/catalog.json` (preserving the 9 reference renders already in the repo and any custom concept you drop in).
   - Default model: **FLUX.1-schnell** (Apache 2.0, ungated HuggingFace download, 4 steps, ~5s/image with CPU offload inside 16GB VRAM + 32GB RAM → **~10 min for all 127 remaining concepts**).
   - Fast low-RAM alternative: `--concept-model sdxl` (**Juggernaut-XL-v9**, ~6.5GB VRAM, ~3s/image).
2. **Stage 1 — Two-Pass Hunyuan3D-2.1 3D + Full PBR Baking (`render_hyperreal_assets.py`)**
   - **Why two passes?** Loading Shape DiT + PBR Paint simultaneously needs ~22GB VRAM. Our script runs **Pass 1A (Shape DiT)** across the batch, explicitly unloads VRAM, then runs **Pass 1B (Multi-View PBR Paint)** to bake full **BaseColor + Normal + Roughness + Metallic** maps — keeping peak VRAM at **~10–12GB** on your RX 9060 XT 16GB.
   - Automatically applies `tools/hyperreal/rocm_gfx12_fix.py`, which chunks oversized FP32 GEMMs (>262,144 rows) to prevent the known RDNA 4 (`gfx1200`) ROCm large-matmul texture-shattering bug.
3. **Stage 2 — Automatic Skeletal Rigging (`rig_creatures_unirig.py`)**
   - Runs **UniRig** (`VAST-AI-Research/UniRig`) on all **82 articulated creatures** (`biped`, `quadruped`, `winged_biped`, `winged_avian`, `winged_dragon`, `serpent`, `arachnid_insect`, `tentacle_multi`) to predict anatomical skeletons and neural skinning weights.
   - The **10 amorphous/fungal/floating creatures** (`abfp_floating_eye`, `abfp_gelatinous_cube`, `abfp_slime_jelly`, `abfp_vortex`, `abfp_mold`, `abfp_mushroom_patch`, `abfp_worm_mass`, `abfp_quylthulg`, `kk_creeping_coins`, `cc0_mimic`) intentionally stay static so Unreal's zero-overhead GPU WPO vertex shader animates their wobble/hover/pulse smoothly.
   - If UniRig fails on any exotic mesh, the pipeline gracefully falls back to clean static PBR + UE5 GPU WPO animation without stopping the batch.
4. **Stage 3 — Headless Blender 5-Clip Animation Baking & Export (`blender_bake_anims.py`)**
   - Normalizes every creature to its exact `target_height_cm` with feet grounded at `Z = 0`, and normalizes every item to its exact `target_span_m` so weapons fit first-person hands and loot sits properly on dungeon tiles.
   - Classifies every UniRig skeleton's bones automatically by topology & geometry and bakes **5 named NLA skeletal animations** directly into the exported `.glb`:
     - **`Idle`** (2.5s seamless loop: breathing, head look, wing hover / tail sway)
     - **`Walk`** (1.0s seamless loop: biped stride, quadruped trot, 8-leg spider scuttle, avian/dragon wingbeat, serpentine S-wave, tentacle writhing)
     - **`Attack`** (0.75s strike: wind-up coil → forward lunge / weapon slash / bite / wing buffet → recovery)
     - **`Hit`** (0.50s knockback recoil & recovery)
     - **`Death`** (1.17s stagger & clean collapse onto the floor)

---

## 3. One-Time Ubuntu 24.04 + ROCm Setup

### Step 3.1 — Install AMD ROCm for RX 9060 XT (`gfx1200`)
If ROCm is not yet installed on your Ubuntu 24.04 LTS system, install the latest AMD ROCm 6.4+ / 7.x driver & toolkit from AMD's official Ubuntu 24.04 repo:

```bash
# 1. Download & install the latest AMD amdgpu-install package for your Ubuntu release (noble / resolute)
UBUNTU_CODENAME=$(lsb_release -cs)
DEB_NAME=$(curl -fsSL "https://repo.radeon.com/amdgpu-install/latest/ubuntu/${UBUNTU_CODENAME}/" | grep -oE 'amdgpu-install_[^"]+_all\.deb' | head -n 1)
wget "https://repo.radeon.com/amdgpu-install/latest/ubuntu/${UBUNTU_CODENAME}/${DEB_NAME}"
sudo apt update
sudo apt install -y "./${DEB_NAME}"

# 2. Install ROCm compute stack + kernel driver
sudo amdgpu-install -y --usecase=graphics,rocm

# 3. Grant your user GPU compute permissions, then REBOOT
sudo usermod -aG render,video "$USER"
sudo reboot
```

After reboot, verify your RX 9060 XT shows up as `gfx1200`:

```bash
rocminfo | grep -E "Name:|Marketing Name:"
```

### Step 3.2 — Clone the Repo & Run the Automated Environment Installer

```bash
git clone <your-repo-url> angband-first-person
cd angband-first-person
git pull

# Installs Python 3.12 venvs, PyTorch ROCm, Diffusers/FLUX, Hunyuan3D-2.1, UniRig & Blender
# under ~/abfp-hyperreal-env (needs ~45 GB free disk space for AI weights + caches)
bash tools/hyperreal/setup_ubuntu_rocm.sh
```

> **Note for RDNA 4 (`gfx1200`) PyTorch wheels:** If `torch.cuda.is_available()` prints `False` with the default `rocm6.4` wheel index on your ROCm version, re-run with AMD's RDNA 4 wheel index:
> ```bash
> ABFP_PYTORCH_ROCM_INDEX="https://rocm.nightlies.amd.com/v2/gfx120X-all/" \
>   bash tools/hyperreal/setup_ubuntu_rocm.sh
> ```

---

## 4. Running the Render & Animation Pipeline

First activate the environment and set the two RDNA 4 ROCm stability variables:

```bash
cd ~/angband-first-person
source ~/abfp-hyperreal-env/venv/bin/activate
export PYTORCH_HIP_ALLOC_CONF=expandable_segments:True
export HSA_ENABLE_SDMA=0
```

### Recommended Step A — 3-Minute Smoke Test (1 Creature + 1 Item)
Verify all 4 stages end-to-end on `cc0_dragon` (concept already committed in repo!) and `abfp_torch_hand` before launching a large batch:

```bash
python3 tools/hyperreal/run_pipeline.py --ids cc0_dragon abfp_torch_hand
```

Check the output in `assets/hyperreal/meshes/creatures/cc0_dragon.glb` and `assets/hyperreal/meshes/items/abfp_torch_hand.glb` (you can preview them directly in Blender or any glTF viewer to verify the PBR textures and all 5 skeletal animations!).

### Recommended Step B — Render All DL 0–10 Creatures & Items First (~1.5–2 hrs)
This upgrades every single monster and item you see from Town through Dungeon Level 10:

```bash
python3 tools/hyperreal/run_pipeline.py --tier dl0_10
```

### Recommended Step C — Render the Entire Bestiary (92) + All Items (44) Overnight (~3–4 hrs)
Because every stage is resumable, this automatically skips everything completed in Steps A & B and finishes all 136 assets:

```bash
python3 tools/hyperreal/run_pipeline.py --tier all
```

### Useful Pipeline Commands

```bash
# Check progress across all 136 assets at any time
python3 tools/hyperreal/run_pipeline.py --status

# Generate ONLY the 2D concepts first so you can visually inspect them before 3D baking (~10 min)
python3 tools/hyperreal/run_pipeline.py --stages concepts --tier all

# Faster / lighter-RAM 2D concept generation with SDXL Juggernaut-XL instead of FLUX.1-schnell
python3 tools/hyperreal/run_pipeline.py --stages concepts --concept-model sdxl --tier all

# Re-generate a single monster (or item) after tweaking its concept image or prompt
python3 tools/hyperreal/run_pipeline.py --ids abfp_kobold --force

# Fast mode: skip UniRig skeletal rigging (uses UE5's zero-overhead GPU WPO animations instead)
python3 tools/hyperreal/run_pipeline.py --tier dl0_10 --skip-rig
```

---

## 5. Importing Into Unreal Engine 5.8 (Windows)

Once your rendered `.glb` files are in `assets/hyperreal/meshes/` on Ubuntu:

1. **Copy `assets/hyperreal/meshes/` to your Windows repo** (e.g., via USB drive, Windows file share, or `scp -r`):
   ```text
   <windows-repo>\assets\hyperreal\meshes\creatures\*.glb
   <windows-repo>\assets\hyperreal\meshes\items\*.glb
   ```
   *(You can copy a partial batch — e.g., just DL 0–10 — at any time! Any monster or item without a `.glb` in `assets/hyperreal/meshes/` automatically falls back to its existing asset in `assets/raw/`.)*

2. **Pull latest scripts & run the UE 5.8 importer on Windows PowerShell:**
   ```powershell
   git pull
   .\tools\setup-assets.ps1 -AutoImport
   ```

3. **What `import-assets-to-unreal.py` does automatically:**
   - Detects every `.glb` in `assets/hyperreal/meshes/creatures/` and `assets/hyperreal/meshes/items/`.
   - Auto-inspects each `.glb` header to detect whether it contains a UniRig skeleton (`SkeletalMesh`) or is a static WPO/item mesh (`StaticMesh`), importing into dedicated `/Hyperreal` subfolders so existing assets never collide.
   - Extracts and wires **full PBR maps** (`BaseColor` + `Normal` + `Metallic/Roughness ORM`) into `M_ABFP_CreatureTexturedMaster` while preserving Angband species color tinting, boss Fresnel rim lighting, and GPU WPO motion.
   - Automatically builds **3-tier LODs** (`24K → 6.5K → 1.8K` tris for creatures, `12K → 4K → 1.2K` for items) so the game runs smoothly with zero GPU stalls.
   - Automatically binds all 5 baked skeletal clips (`Idle`, `Walk`, `Attack`, `Hit`, `Death`) to `DA_DungeonVisualCatalog.uasset`.

4. **Launch & play!** (Or run `.\tools\build-unreal-client.ps1` if you haven't rebuilt since the latest C++ commit.)

---

## 6. Troubleshooting on RX 9060 XT (`gfx1200`)

- **Out of VRAM during Stage 1B (PBR Paint):** Lower multi-view paint memory slightly with `--views 4 --tex-res 512` (or `--octree-res 256` during Pass 1A):
  ```bash
  python3 tools/hyperreal/run_pipeline.py --stages meshes --views 4 --tex-res 512
  ```
- **Shattered / speckled PBR textures:** Ensure `tools/hyperreal/rocm_gfx12_fix.py` printed `[ABFP-ROCm] Enabled RDNA 4 ... FP32 large-GEMM safety chunking`. You can force-enable it explicitly via `export ABFP_FORCE_GFX12_GEMM_FIX=1`.
- **`custom_rasterizer` failed to compile during setup:** Re-run with explicit ROCm compiler paths:
  ```bash
  export ROCM_PATH=/opt/rocm
  export PYTORCH_ROCM_ARCH=gfx1200
  export PATH=$ROCM_PATH/bin:$PATH
  cd ~/abfp-hyperreal-env/Hunyuan3D-2.1/hy3dpaint/custom_rasterizer
  ~/abfp-hyperreal-env/venv/bin/pip install --no-build-isolation .
  ```
- **UniRig dependency issue on a specific creature:** UniRig runs in its own isolated venv (`~/abfp-hyperreal-env/unirig-venv`). If a specific creature fails auto-rigging, Stage 2 automatically logs it and Stage 3 exports the clean PBR static mesh so UE 5.8 animates it smoothly via the GPU WPO vertex shader. You can also pass `--skip-rig` at any time to render static PBR meshes immediately and run `--stages rig,animate` later.

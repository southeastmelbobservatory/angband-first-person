#!/usr/bin/env bash
# One-shot Ubuntu 24.04 LTS setup for AMD Radeon RX 9060 XT 16GB (RDNA 4 / gfx1200)
# Installs isolated Python 3.12 environments under ~/abfp-hyperreal-env for:
#   - PyTorch ROCm (gfx1200)
#   - FLUX.1-schnell / SDXL (Stage 0 local 2D studio concept generator)
#   - Tencent Hunyuan3D-2.1 + HIP-compiled custom_rasterizer (Stage 1 3D + PBR)
#   - VAST UniRig in an isolated venv (Stage 2 automatic skeletal rigging)
#   - Headless Blender (Stage 3 5-clip animation baking & GLB export)

set -euo pipefail

ENV_ROOT="${ABFP_ENV_ROOT:-$HOME/abfp-hyperreal-env}"
ROCM_ARCH="${PYTORCH_ROCM_ARCH:-gfx1200}"
PYTORCH_INDEX="${ABFP_PYTORCH_ROCM_INDEX:-https://download.pytorch.org/whl/rocm7.2}"
INSTALL_UNIRIG="${ABFP_INSTALL_UNIRIG:-1}"

echo "=================================================================="
echo "  Angband First Person — Ubuntu 24.04 AMD ROCm (RX 9060 XT) Setup"
echo "  Target root : $ENV_ROOT"
echo "  ROCm arch   : $ROCM_ARCH"
echo "=================================================================="

# 1. System packages (works on Ubuntu 24.04 Noble AND Ubuntu 26.04 Resolute)
echo "[1/6] Installing Ubuntu build tools, Blender, and graphics libraries..."
sudo apt-get update
sudo apt-get install -y \
  build-essential cmake ninja-build git git-lfs wget curl ffmpeg \
  python3-venv python3-dev \
  libgl1 libopengl0 libglib2.0-0 libxi6 libxrender1 libxkbcommon0 libsm6 libxext6 \
  blender

# Provision an exact Python version (3.12 for Hunyuan3D/FLUX, 3.11 for UniRig+bpy) via uv
create_py_venv() {
  local target_dir="$1"
  local py_ver="$2"
  if [ -x "$target_dir/bin/python" ]; then
    local cur_ver
    cur_ver=$("$target_dir/bin/python" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || echo "")
    if [ "$cur_ver" = "$py_ver" ]; then
      echo "      Reusing existing Python $py_ver virtual environment at $target_dir"
      return 0
    else
      echo "      Replacing Python $cur_ver venv at $target_dir with Python $py_ver..."
      rm -rf "$target_dir"
    fi
  fi
  export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
  if command -v "python${py_ver}" >/dev/null 2>&1; then
    "python${py_ver}" -m venv "$target_dir"
    return 0
  fi
  if ! command -v uv >/dev/null 2>&1; then
    echo "      Installing standalone uv to provision Python $py_ver (with headers)..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
  fi
  uv venv --python "$py_ver" --seed "$target_dir"
}

# 2. Verify ROCm sees the RX 9060 XT
echo "[2/6] Checking AMD ROCm GPU visibility..."
if command -v rocminfo >/dev/null 2>&1; then
  rocminfo | grep -E "Name:|Marketing Name:" | head -n 12 || true
else
  echo "WARNING: 'rocminfo' not found yet. Install AMD ROCm 7.x for your Ubuntu release first (see docs/HYPERREAL_RENDER_GUIDE.md)."
fi

mkdir -p "$ENV_ROOT"
cd "$ENV_ROOT"

# 3. Main venv for FLUX.1-schnell + Hunyuan3D-2.1
echo "[3/6] Creating Python 3.12 virtual environment ($ENV_ROOT/venv)..."
create_py_venv "$ENV_ROOT/venv" "3.12"
# shellcheck disable=SC1091
source "$ENV_ROOT/venv/bin/activate"
python -m pip install --upgrade pip setuptools wheel

echo "[4/6] Installing PyTorch ROCm + Diffusers (Stage 0) + 3D tools..."
pip install torch torchvision torchaudio --index-url "$PYTORCH_INDEX"
# Pin transformers 4.x + diffusers 0.32 + huggingface-hub 0.30 so Hunyuan3D-2.1 DINOv2
# checkpoint keys match (transformers 5.x renamed DINOv2 attention layers).
pip install \
  "transformers==4.49.0" "diffusers==0.32.2" "huggingface-hub==0.30.2" \
  accelerate sentencepiece protobuf safetensors \
  pillow numpy scipy trimesh fast-simplification pymeshlab pygltflib einops omegaconf timm opencv-python \
  rembg onnxruntime xatlas open3d imageio scikit-image pyyaml configargparse \
  pytorch-lightning pybind11 ninja tqdm psutil pandas
pip install --no-deps realesrgan basicsr || true

python -c "import torch; print('PyTorch:', torch.__version__, '| GPU available:', torch.cuda.is_available(), '| Device:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'NONE')"

# 4. Clone & install Hunyuan3D-2.1 + compile HIP custom_rasterizer
echo "[5/6] Cloning & installing Tencent Hunyuan3D-2.1..."
if [ ! -d "$ENV_ROOT/Hunyuan3D-2.1" ]; then
  git clone --depth=1 https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1.git "$ENV_ROOT/Hunyuan3D-2.1"
fi
cd "$ENV_ROOT/Hunyuan3D-2.1"
# Filter out nvidia/torch/incompatible pins (e.g. numpy==1.24.4, tb_nightly, bpy) so ROCm PyTorch & Py3.12 stay clean
grep -viE '^(#|--extra-index-url|torch|torchvision|torchaudio|xformers|flash[-_]attn|bpy|numpy|tb_nightly|pymeshlab|open3d|realesrgan|basicsr|diffusers|transformers|accelerate|huggingface[-_]hub|safetensors)([=<>!~ ]|$)' requirements.txt > /tmp/hy3d_req_rocm.txt || true
pip install -r /tmp/hy3d_req_rocm.txt || true

mkdir -p hy3dpaint/ckpt
if [ ! -f hy3dpaint/ckpt/RealESRGAN_x4plus.pth ]; then
  wget -q --show-progress -O hy3dpaint/ckpt/RealESRGAN_x4plus.pth \
    https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth
fi

export ROCM_PATH="${ROCM_PATH:-/opt/rocm}"
export PYTORCH_ROCM_ARCH="$ROCM_ARCH"
export PATH="$ROCM_PATH/bin:$PATH"

if [ -d hy3dpaint/custom_rasterizer ]; then
  echo "      Building custom_rasterizer for ROCm ($PYTORCH_ROCM_ARCH)..."
  (cd hy3dpaint/custom_rasterizer && pip install --no-build-isolation .) || \
    echo "WARNING: custom_rasterizer HIP build failed — see docs/HYPERREAL_RENDER_GUIDE.md for pure-PyTorch fallback."
fi
if [ -d hy3dpaint/DifferentiableRenderer ]; then
  echo "      Compiling DifferentiableRenderer mesh_inpaint_processor for venv Python..."
  (
    cd hy3dpaint/DifferentiableRenderer
    EXT_SUFFIX=$(python -c "import sysconfig; print(sysconfig.get_config_var('EXT_SUFFIX'))")
    PYBIND_INC=$(python -m pybind11 --includes)
    # shellcheck disable=SC2086
    c++ -O3 -Wall -shared -std=c++11 -fPIC $PYBIND_INC mesh_inpaint_processor.cpp -o "mesh_inpaint_processor${EXT_SUFFIX}"
  ) || echo "WARNING: mesh_inpaint_processor compile failed — check compiler output if PBR seam inpainting errors."
fi

# 5. Optional UniRig in a separate clean Python 3.11 venv (required by bpy==4.2 wheels)
if [ "$INSTALL_UNIRIG" = "1" ]; then
  echo "[6/6] Cloning & installing VAST-AI-Research/UniRig (Stage 2 auto-rigging, Python 3.11)..."
  deactivate || true
  if [ ! -d "$ENV_ROOT/UniRig" ]; then
    git clone --depth=1 https://github.com/VAST-AI-Research/UniRig.git "$ENV_ROOT/UniRig"
  fi
  create_py_venv "$ENV_ROOT/unirig-venv" "3.11"
  # shellcheck disable=SC1091
  source "$ENV_ROOT/unirig-venv/bin/activate"
  python -m pip install --upgrade pip setuptools wheel
  pip install torch torchvision torchaudio --index-url "$PYTORCH_INDEX"
  cd "$ENV_ROOT/UniRig"
  if [ -f requirements.txt ]; then
    grep -viE '^(torch|torchvision|torchaudio|flash[-_]attn)([=<>!~ ]|$)' requirements.txt > /tmp/unirig_req_rocm.txt || true
    pip install -r /tmp/unirig_req_rocm.txt || true
  fi
  deactivate || true
fi

echo ""
echo "=================================================================="
echo "  Setup complete!"
echo "  Activate before running the pipeline:"
echo "    source $ENV_ROOT/venv/bin/activate"
echo "    export PYTORCH_HIP_ALLOC_CONF=expandable_segments:True"
echo "    export HSA_ENABLE_SDMA=0"
echo "  Then run (from your angband-first-person repo root):"
echo "    python3 tools/hyperreal/run_pipeline.py --tier dl0_10"
echo "=================================================================="

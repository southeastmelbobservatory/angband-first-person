"""AMD RDNA 4 (RX 9060 XT / RX 9070 / gfx1200 / gfx1201) ROCm runtime safety helpers.

Two known issues affect RDNA 4 cards under ROCm when running 3D diffusion / neural
texturing models (Hunyuan3D-2.0 / 2.1, UniRig):
1. Large FP32 GEMM calls (> 524,288 rows) in `F.linear`, `torch.mm`, `torch.addmm`,
   `torch.matmul`, or `torch.bmm` can silently corrupt outputs on some ROCm builds,
   causing shattered UV textures. Chunking oversized FP32 matmuls along the row
   dimension eliminates the corruption with negligible overhead.
2. Fragmented multi-stage VRAM allocations (shape DiT -> mesh marching cubes ->
   delighter -> multi-view paint -> baking) benefit strongly from expandable HIP
   memory segments and disabling SDMA when needed.
"""

from __future__ import annotations

import os


def configure_rocm_env() -> None:
    """Apply safe default environment variables before heavy GPU work.

    NOTE: Avoid `expandable_segments:True` on ROCm 7.2 + RDNA 4 (gfx1200) — its virtual
    memory mapping (`hipMemMap`) can silently corrupt GPU memory reads after an OOM or long
    run (producing zeroed tensors or garbage int64 indices). Use standard GC + split capping.
    """
    safe_alloc = "garbage_collection_threshold:0.8,max_split_size_mb:256"
    for key in ("PYTORCH_HIP_ALLOC_CONF", "PYTORCH_CUDA_ALLOC_CONF"):
        cur = os.environ.get(key, "")
        if not cur or "expandable_segments" in cur:
            os.environ[key] = safe_alloc
    os.environ.setdefault("TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL", "1")


def apply_gfx12_gemm_fix(max_rows: int = 262144) -> bool:
    """Monkeypatch PyTorch FP32 GEMM ops on AMD RDNA 4 (gfx12xx) GPUs so calls with
    more than `max_rows` rows are transparently chunked into safe sub-blocks."""
    try:
        import torch
        import torch.nn.functional as F
    except ImportError:
        return False

    if not torch.cuda.is_available() or getattr(torch.version, "hip", None) is None:
        return False

    dev_name = torch.cuda.get_device_name(0).lower()
    props = torch.cuda.get_device_properties(0)
    gcn_arch = str(getattr(props, "gcnArchName", "")).lower()
    is_rdna4 = (
        "gfx12" in gcn_arch
        or "9060" in dev_name
        or "9070" in dev_name
        or os.environ.get("ABFP_FORCE_GFX12_GEMM_FIX", "0") == "1"
    )
    if not is_rdna4:
        return False

    # Bypass MIOpen's unstable RDNA 4 (gfx1200) Conv2D shader compilation/cache
    # (which triggers HSA_STATUS_ERROR_ILLEGAL_INSTRUCTION / Empty code object path
    # in SDXL & Hunyuan3D Paint UNets). PyTorch still runs conv2d 100% on GPU via
    # native HIP rocBLAS/im2col kernels. Set ABFP_ENABLE_MIOPEN=1 to opt back in.
    if os.environ.get("ABFP_ENABLE_MIOPEN", "0") != "1":
        torch.backends.cudnn.enabled = False
        print(f"[ABFP-ROCm] Disabled MIOpen Conv2D on RDNA 4 ({gcn_arch or dev_name}) to avoid gfx1200 illegal-instruction crashes (using native HIP GPU kernels).")

    if getattr(F, "_abfp_gfx12_patched", False):
        return True

    _orig_linear = F.linear
    _orig_mm = torch.mm
    _orig_addmm = torch.addmm

    def _safe_linear(input, weight, bias=None):
        if (
            input.is_cuda
            and input.dtype == torch.float32
            and input.ndim >= 2
            and (input.numel() // max(1, input.shape[-1])) > max_rows
        ):
            orig_shape = input.shape
            flat = input.reshape(-1, orig_shape[-1])
            chunks = [
                _orig_linear(flat[i : i + max_rows], weight, bias)
                for i in range(0, flat.shape[0], max_rows)
            ]
            return torch.cat(chunks, dim=0).reshape(*orig_shape[:-1], weight.shape[0])
        return _orig_linear(input, weight, bias)

    def _safe_mm(mat1, mat2):
        if mat1.is_cuda and mat1.dtype == torch.float32 and mat1.shape[0] > max_rows:
            return torch.cat(
                [_orig_mm(mat1[i : i + max_rows], mat2) for i in range(0, mat1.shape[0], max_rows)],
                dim=0,
            )
        return _orig_mm(mat1, mat2)

    def _safe_addmm(bias, mat1, mat2, *, beta=1, alpha=1):
        if mat1.is_cuda and mat1.dtype == torch.float32 and mat1.shape[0] > max_rows:
            return torch.cat(
                [
                    _orig_addmm(bias, mat1[i : i + max_rows], mat2, beta=beta, alpha=alpha)
                    for i in range(0, mat1.shape[0], max_rows)
                ],
                dim=0,
            )
        return _orig_addmm(bias, mat1, mat2, beta=beta, alpha=alpha)

    F.linear = _safe_linear
    torch.mm = _safe_mm
    torch.addmm = _safe_addmm
    F._abfp_gfx12_patched = True
    print(f"[ABFP-ROCm] Enabled RDNA 4 ({gcn_arch or dev_name}) FP32 large-GEMM safety chunking (max_rows={max_rows}).")
    return True

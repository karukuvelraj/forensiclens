"""
Error Level Analysis (ELA) — v2
Supports JPEG, PNG, WebP, BMP formats.

For JPEG: classical re-compression ELA (most reliable)
For PNG/WebP/BMP: uses noise residual + edge inconsistency analysis
as a substitute since these formats have no lossy compression history.
"""

import io
import base64
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter


# ── JPEG ELA (original method) ────────────────────────────────────────────────
def _ela_jpeg(image: Image.Image, quality: int = 90, amplify: int = 10) -> tuple:
    """Classical ELA for JPEG images."""
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=quality)
    buffer.seek(0)
    recompressed = Image.open(buffer).convert("RGB")

    orig_arr   = np.array(image,        dtype=np.float32)
    recomp_arr = np.array(recompressed, dtype=np.float32)
    diff       = np.abs(orig_arr - recomp_arr)

    ela_visual = np.clip(diff * amplify, 0, 255).astype(np.uint8)
    ela_img    = ImageEnhance.Brightness(Image.fromarray(ela_visual)).enhance(1.5)

    high_error_mask  = diff > (255 / amplify * 0.3)
    high_error_ratio = float(np.mean(high_error_mask))
    std_signal       = float(np.std(diff)) / 255.0
    score            = min(1.0, (high_error_ratio * 3.0 + std_signal * 2.0) / 5.0)

    details = (
        f"High-error pixel ratio: {high_error_ratio:.2%}. "
        f"Noise std: {std_signal:.4f}. "
        f"JPEG ELA verdict: {'suspicious' if score > 0.35 else 'likely authentic'}."
    )
    return score, ela_img, details


# ── PNG/WebP/BMP — Noise Residual ELA ────────────────────────────────────────
def _ela_lossless(image: Image.Image, amplify: int = 12) -> tuple:
    """
    For lossless formats (PNG, WebP lossless, BMP):
    Uses a Gaussian blur residual as a substitute for compression error.

    Authentic images: smooth, low residual everywhere.
    Tampered images: spliced/pasted regions have different noise textures,
    showing up as high-residual inconsistencies.

    Additionally checks for blockiness (signs of JPEG→PNG re-save).
    """
    from scipy.ndimage import gaussian_filter, uniform_filter

    arr = np.array(image.convert("RGB"), dtype=np.float32)

    # ── Method 1: Gaussian noise residual ─────────────────────────────────
    sigma      = 1.5
    smoothed   = np.stack([gaussian_filter(arr[:,:,c], sigma=sigma) for c in range(3)], axis=2)
    residual   = np.abs(arr - smoothed)

    # Normalise residual per-channel to remove brightness bias
    for c in range(3):
        ch_max = residual[:,:,c].max()
        if ch_max > 0:
            residual[:,:,c] /= ch_max

    residual_mean = float(np.mean(residual))
    residual_std  = float(np.std(residual))

    # High CV (std/mean) = inconsistent noise = suspicious
    cv = residual_std / (residual_mean + 1e-6)

    # ── Method 2: Block inconsistency (detects JPEG→PNG re-save) ──────────
    gray      = np.array(image.convert("L"), dtype=np.float32)
    h, w      = gray.shape
    block     = 8
    bh, bw    = h // block, w // block
    block_var = []
    for y in range(bh):
        for x in range(bw):
            b = gray[y*block:(y+1)*block, x*block:(x+1)*block]
            block_var.append(float(np.var(b)))
    block_var     = np.array(block_var)
    block_var_cv  = float(np.std(block_var) / (np.mean(block_var) + 1e-6))

    # ── Method 3: Edge map inconsistency ──────────────────────────────────
    # Spliced regions often have unnaturally sharp or blurred edges
    pil_gray = image.convert("L")
    edges    = np.array(pil_gray.filter(ImageFilter.FIND_EDGES), dtype=np.float32)
    edge_std = float(np.std(edges)) / 255.0

    # ── Combined score ─────────────────────────────────────────────────────
    # cv > 1.5: highly variable noise = suspicious
    # block_var_cv > 2.0: inconsistent block structure = suspicious (JPEG artifact)
    # Normalise each signal to 0-1 range
    sig_cv       = min(1.0, cv / 3.0)
    sig_block    = min(1.0, block_var_cv / 4.0)
    sig_edge     = min(1.0, edge_std * 2.0)

    score = sig_cv * 0.45 + sig_block * 0.35 + sig_edge * 0.20

    # ── Build visualisation: amplified residual map ────────────────────────
    vis = np.clip(residual * amplify * 255, 0, 255).astype(np.uint8)
    ela_img = Image.fromarray(vis)

    details = (
        f"Noise residual CV: {cv:.3f}. "
        f"Block variance CV: {block_var_cv:.3f}. "
        f"Edge std: {edge_std:.4f}. "
        f"Lossless ELA verdict: {'suspicious' if score > 0.35 else 'likely authentic'}."
    )
    return score, ela_img, details


# ── Multi-quality JPEG ELA (extra sensitivity) ────────────────────────────────
def _ela_multi_quality(image: Image.Image) -> float:
    """
    Run ELA at 3 quality levels and take the max score.
    Reduces false negatives from quality-level mismatch.
    """
    scores = []
    for q in [70, 80, 90]:
        s, _, _ = _ela_jpeg(image, quality=q)
        scores.append(s)
    return max(scores)


# ── Main entry point ─────────────────────────────────────────────────────────
def run_ela(image_path: str, quality: int = 90, amplify: int = 10) -> dict:
    """
    Perform ELA on any image format.
    - JPEG: classical re-compression ELA + multi-quality check
    - PNG/WebP/BMP: noise residual + block inconsistency + edge analysis

    Returns:
        dict: score, ela_image_b64, details, verdict, format_used
    """
    try:
        from scipy.ndimage import gaussian_filter
    except ImportError:
        return {"score": 0.0, "ela_image_b64": None,
                "details": "scipy not installed. Run: pip install scipy",
                "verdict": "error", "format_used": "unknown"}

    try:
        original = Image.open(image_path).convert("RGB")
        fmt      = Image.open(image_path).format or ""
        fmt      = fmt.upper()

        # ── Choose method based on format ─────────────────────────────────
        if fmt in ("JPEG", "JPG", "MPO"):
            # Classical JPEG ELA + multi-quality
            score_single, ela_img, details = _ela_jpeg(original, quality, amplify)
            score_multi  = _ela_multi_quality(original)
            score        = max(score_single, score_multi * 0.8)
            format_used  = "JPEG (re-compression ELA)"

        elif fmt in ("PNG", "WEBP", "BMP", "TIFF", "GIF"):
            score, ela_img, details = _ela_lossless(original, amplify)
            format_used = f"{fmt} (noise residual ELA)"

        else:
            # Unknown format — try JPEG ELA first, fallback to lossless
            try:
                score, ela_img, details = _ela_jpeg(original, quality, amplify)
                format_used = "unknown→JPEG ELA"
            except Exception:
                score, ela_img, details = _ela_lossless(original, amplify)
                format_used = "unknown→lossless ELA"

        # ── Encode ELA image to base64 ────────────────────────────────────
        buf = io.BytesIO()
        ela_img.save(buf, format="PNG")
        ela_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")

        score   = round(min(1.0, max(0.0, score)), 4)
        verdict = "suspicious" if score > 0.35 else "likely authentic"

        return {
            "score":         score,
            "ela_image_b64": ela_b64,
            "details":       details,
            "verdict":       verdict,
            "format_used":   format_used,
        }

    except Exception as e:
        return {
            "score": 0.0, "ela_image_b64": None,
            "details": f"ELA error: {e}",
            "verdict": "error", "format_used": "error",
        }

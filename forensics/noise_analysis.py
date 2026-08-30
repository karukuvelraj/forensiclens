"""
Noise Inconsistency Analysis
Natural images have consistent camera sensor noise patterns.
Spliced or manipulated regions often exhibit different noise profiles.
Uses block-based noise variance analysis to detect inconsistencies.
"""

import numpy as np
from PIL import Image


def estimate_noise(channel: np.ndarray) -> float:
    """Estimate noise level using Laplacian-based method."""
    from scipy.ndimage import laplace
    laplacian = laplace(channel.astype(np.float32))
    sigma = np.std(laplacian) / np.sqrt(2)
    return float(sigma)


def run_noise_analysis(image_path: str, block_size: int = 64) -> dict:
    """
    Analyze noise variance across image blocks.
    Inconsistent noise levels between blocks may indicate splicing.

    Returns:
        dict with keys:
          - score (float 0-1): suspicion level
          - details (str): findings
          - noise_map_stats (dict): statistics about noise distribution
          - verdict (str)
    """
    try:
        from scipy.ndimage import laplace

        img = Image.open(image_path).convert("L")  # grayscale
        arr = np.array(img, dtype=np.float32)

        h, w = arr.shape
        if h < block_size * 2 or w < block_size * 2:
            return {
                "score": 0.0,
                "details": "Image too small for block-based noise analysis",
                "noise_map_stats": {},
                "verdict": "inconclusive",
            }

        # Compute noise per block
        noise_values = []
        for y in range(0, h - block_size, block_size):
            for x in range(0, w - block_size, block_size):
                block = arr[y:y + block_size, x:x + block_size]
                lap = laplace(block)
                sigma = float(np.std(lap))
                noise_values.append(sigma)

        noise_values = np.array(noise_values)
        mean_noise = float(np.mean(noise_values))
        std_noise = float(np.std(noise_values))
        cv = std_noise / (mean_noise + 1e-6)  # coefficient of variation

        # Detect outlier blocks (noise > 2.5 std from mean)
        outlier_blocks = int(np.sum(np.abs(noise_values - mean_noise) > 2.5 * std_noise))
        outlier_ratio = outlier_blocks / len(noise_values)

        # Scoring: high CV or many outlier blocks = suspicious
        score = min(1.0, cv * 0.4 + outlier_ratio * 2.5)
        verdict = "suspicious" if score > 0.35 else "likely authentic"

        details = (
            f"Mean block noise: {mean_noise:.2f}, Std: {std_noise:.2f}, "
            f"Coefficient of variation: {cv:.3f}. "
            f"Outlier blocks: {outlier_blocks}/{len(noise_values)} ({outlier_ratio:.1%}). "
            f"{'Inconsistent noise pattern detected.' if score > 0.35 else 'Noise pattern appears consistent.'}"
        )

        return {
            "score": round(score, 4),
            "details": details,
            "noise_map_stats": {
                "mean": round(mean_noise, 3),
                "std": round(std_noise, 3),
                "cv": round(cv, 4),
                "outlier_blocks": outlier_blocks,
                "total_blocks": len(noise_values),
            },
            "verdict": verdict,
        }

    except ImportError:
        return {
            "score": 0.0,
            "details": "scipy not installed. Run: pip install scipy",
            "noise_map_stats": {},
            "verdict": "error",
        }
    except Exception as e:
        return {"score": 0.0, "details": f"Noise analysis error: {e}", "noise_map_stats": {}, "verdict": "error"}

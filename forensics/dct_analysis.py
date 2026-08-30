"""
DCT / Frequency Analysis — v2
Supports JPEG, PNG, WebP, BMP formats.

For JPEG : classical DCT double-compression histogram analysis
For PNG/WebP/BMP : FFT frequency spectrum inconsistency analysis
  — Authentic images have smooth, predictable frequency decay
  — Tampered/re-saved images show spectral anomalies:
      * Checkerboard pattern in FFT (sign of JPEG→PNG re-save)
      * Abnormal high-frequency energy (spliced region)
      * Periodic spectral peaks (copy-move artifacts)
"""

import numpy as np
from PIL import Image


# ── JPEG: classical DCT double-compression ───────────────────────────────────
def _dct_jpeg(image_path: str) -> tuple:
    """
    Detect double JPEG compression via DCT coefficient histogram.
    Returns (score, dip_score, details)
    """
    try:
        from scipy.fftpack import dct
        from scipy.signal import find_peaks

        img  = Image.open(image_path).convert("L")
        arr  = np.array(img, dtype=np.float32)
        h, w = arr.shape
        h8   = (h // 8) * 8
        w8   = (w // 8) * 8
        arr  = arr[:h8, :w8] - 128.0

        # Compute DCT coefficients for all 8x8 blocks
        coeffs = []
        for y in range(0, h8, 8):
            for x in range(0, w8, 8):
                block     = arr[y:y+8, x:x+8]
                dct_block = dct(dct(block.T, norm='ortho').T, norm='ortho')
                coeffs.append(dct_block.flatten())
        coeffs = np.array(coeffs).flatten()

        # AC coefficient histogram
        ac_coeffs = coeffs[coeffs != 0]
        hist, _   = np.histogram(ac_coeffs, bins=200, range=(-50, 50))
        hist      = hist.astype(np.float32)
        hist_norm = hist / (hist.max() + 1e-6)

        # Detect periodic dips (inverted peaks)
        inverted        = 1.0 - hist_norm
        peaks, _        = find_peaks(inverted, height=0.3, distance=3)
        dip_count       = len(peaks)
        periodic_score  = 0.0

        if dip_count >= 4:
            spacings       = np.diff(peaks)
            spacing_cv     = np.std(spacings) / (np.mean(spacings) + 1e-6)
            periodic_score = max(0.0, 1.0 - spacing_cv)

        dip_score = min(1.0, dip_count / 15.0)
        score     = dip_score * 0.5 + periodic_score * 0.5

        details = (
            f"DCT histogram dips detected: {dip_count}. "
            f"Periodicity score: {periodic_score:.3f}. "
            f"{'Double JPEG compression pattern detected — image was likely re-saved after editing.' if score > 0.3 else 'No strong double-compression signature found.'}"
        )
        return score, dip_score, details

    except Exception as e:
        return 0.0, 0.0, f"JPEG DCT error: {e}"


# ── PNG/WebP/BMP: FFT frequency spectrum analysis ────────────────────────────
def _fft_lossless(image_path: str) -> tuple:
    """
    FFT-based frequency analysis for lossless formats.

    Detects:
    1. Checkerboard artifact in FFT spectrum — signature of JPEG→PNG re-save
    2. Abnormal high-frequency energy ratio — spliced/sharpened regions
    3. Periodic spectral peaks — copy-move or tiling artifacts
    4. Power spectrum slope anomaly — authentic images follow 1/f² law;
       tampered images deviate from this
    """
    try:
        from scipy.signal import find_peaks

        img  = Image.open(image_path).convert("L")
        arr  = np.array(img, dtype=np.float32)
        h, w = arr.shape

        # ── FFT ───────────────────────────────────────────────────────────
        fft      = np.fft.fft2(arr)
        fft_shift= np.fft.fftshift(fft)
        magnitude= np.abs(fft_shift)
        # Log magnitude for better visualisation
        log_mag  = np.log1p(magnitude)

        # ── Signal 1: Checkerboard detection ─────────────────────────────
        # JPEG re-saved as PNG leaves 8x8 block grid in FFT
        # Check energy at 8-pixel-period frequency bins
        cx, cy   = w // 2, h // 2
        # Frequencies corresponding to 8-pixel period
        f8_x     = int(w / 8)
        f8_y     = int(h / 8)
        # Energy at 8x8 grid frequencies vs surrounding
        grid_energy    = float(np.mean(magnitude[cy-2:cy+2, cx+f8_x-2:cx+f8_x+2]))
        local_energy   = float(np.mean(magnitude[cy-8:cy+8, cx+f8_x-8:cx+f8_x+8]))
        checkerboard_ratio = grid_energy / (local_energy + 1e-6)
        sig_checkerboard   = min(1.0, max(0.0, (checkerboard_ratio - 1.5) / 3.0))

        # ── Signal 2: High-frequency energy ratio ────────────────────────
        # Natural images: most energy in low frequencies
        # Tampered (sharpened/spliced): excess high-frequency energy
        total_energy = float(np.sum(magnitude ** 2)) + 1e-6
        # High-frequency ring: outer 30% of spectrum
        Y, X        = np.ogrid[-cy:h-cy, -cx:w-cx]
        radius      = np.sqrt(X**2 + Y**2)
        max_radius  = min(cx, cy)
        hf_mask     = radius > (max_radius * 0.70)
        hf_energy   = float(np.sum(magnitude[hf_mask] ** 2))
        hf_ratio    = hf_energy / total_energy
        # Natural images: hf_ratio typically 0.05–0.20
        # Tampered images: can exceed 0.25+
        sig_hf      = min(1.0, max(0.0, (hf_ratio - 0.20) / 0.20))

        # ── Signal 3: Power spectrum slope (1/f law) ──────────────────────
        # Authentic natural images follow E(f) ∝ 1/f²
        # Compute radial average of power spectrum
        radial_bins  = 20
        bin_edges    = np.linspace(1, max_radius * 0.8, radial_bins + 1)
        radial_power = []
        for i in range(radial_bins):
            mask  = (radius >= bin_edges[i]) & (radius < bin_edges[i+1])
            if mask.sum() > 0:
                radial_power.append(float(np.mean(magnitude[mask] ** 2)))

        slope_anomaly = 0.0
        if len(radial_power) >= 5:
            rp    = np.array(radial_power)
            freqs = np.arange(1, len(rp) + 1, dtype=np.float32)
            # Expected: log(power) decreases linearly with log(freq)
            log_f = np.log(freqs)
            log_p = np.log(rp + 1e-6)
            # Fit linear regression
            coeffs    = np.polyfit(log_f, log_p, 1)
            slope     = coeffs[0]  # should be ~-2 for natural images
            residuals = log_p - np.polyval(coeffs, log_f)
            residual_std = float(np.std(residuals))
            # High residual std = spectrum deviates from 1/f law = suspicious
            slope_anomaly = min(1.0, residual_std / 1.5)

        # ── Signal 4: Periodic spectral peaks (copy-move) ────────────────
        # Take horizontal slice through FFT centre
        h_slice  = log_mag[cy, cx+5:]   # skip DC component
        h_slice  = h_slice / (h_slice.max() + 1e-6)
        peaks, _ = find_peaks(h_slice, height=0.6, distance=5)
        periodic_peaks = min(1.0, len(peaks) / 8.0)

        # ── Combined score ─────────────────────────────────────────────────
        score = (
            sig_checkerboard * 0.35 +
            sig_hf           * 0.25 +
            slope_anomaly    * 0.25 +
            periodic_peaks   * 0.15
        )
        score = round(min(1.0, max(0.0, score)), 4)

        fmt    = Image.open(image_path).format or "lossless"
        verdict_text = "suspicious" if score > 0.3 else "likely authentic"
        details = (
            f"FFT checkerboard ratio: {checkerboard_ratio:.2f} (sig={sig_checkerboard:.2f}). "
            f"High-freq energy ratio: {hf_ratio:.3f} (sig={sig_hf:.2f}). "
            f"Spectrum slope anomaly: {slope_anomaly:.3f}. "
            f"Periodic peaks: {len(peaks)}. "
            f"{fmt} frequency analysis verdict: {verdict_text}."
        )
        return score, score, details

    except Exception as e:
        return 0.0, 0.0, f"FFT analysis error: {e}"


# ── Main entry point ─────────────────────────────────────────────────────────
def run_dct_analysis(image_path: str) -> dict:
    """
    Run DCT/frequency analysis on any image format.
    - JPEG: classical DCT double-compression histogram
    - PNG/WebP/BMP: FFT spectrum anomaly detection

    Returns:
        dict: score, details, histogram_dip_score, verdict, method
    """
    try:
        from scipy.signal import find_peaks
    except ImportError:
        return {"score": 0.0, "details": "scipy not installed.",
                "histogram_dip_score": 0.0, "verdict": "error", "method": "error"}

    try:
        img = Image.open(image_path)
        fmt = (img.format or "").upper()

        if fmt in ("JPEG", "JPG", "MPO"):
            score, dip_score, details = _dct_jpeg(image_path)
            method  = "JPEG DCT histogram"
            verdict = "suspicious" if score > 0.3 else "likely authentic"

        elif fmt in ("PNG", "WEBP", "BMP", "TIFF", "GIF"):
            score, dip_score, details = _fft_lossless(image_path)
            method  = f"{fmt} FFT spectrum"
            verdict = "suspicious" if score > 0.3 else "likely authentic"

        else:
            # Try JPEG first, fallback to FFT
            try:
                score, dip_score, details = _dct_jpeg(image_path)
                method = "auto→JPEG DCT"
            except Exception:
                score, dip_score, details = _fft_lossless(image_path)
                method = "auto→FFT"
            verdict = "suspicious" if score > 0.3 else "likely authentic"

        return {
            "score":               round(score, 4),
            "details":             details,
            "histogram_dip_score": round(dip_score, 4),
            "verdict":             verdict,
            "method":              method,
        }

    except Exception as e:
        return {
            "score": 0.0,
            "details": f"DCT/FFT analysis error: {e}",
            "histogram_dip_score": 0.0,
            "verdict": "error",
            "method": "error",
        }

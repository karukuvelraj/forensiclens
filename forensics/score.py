"""
Forensic Score Aggregator — v2
Weighted scoring with smart boosting rules:
- If 3+ modules agree suspicious → boost overall score
- If EXIF detects editing software → strong signal, boost applied
- If ELA fails (near zero) but other modules fire → don't let ELA drag score down
"""

from typing import Optional

WEIGHTS = {
    "ela":       0.25,
    "exif":      0.25,
    "copy_move": 0.28,
    "noise":     0.12,
    "dct":       0.10,
}

RISK_LEVELS = [
    (0.00, 0.25, "Authentic",                   "No significant signs of manipulation detected.",                          "green"),
    (0.25, 0.45, "Low suspicion",               "Minor anomalies found. Image may have been lightly edited.",              "yellow"),
    (0.45, 0.62, "Moderate suspicion",          "Multiple forensic signals suggest possible manipulation.",                "orange"),
    (0.62, 0.80, "High suspicion",              "Strong evidence of image manipulation or forgery.",                       "red"),
    (0.80, 1.01, "Almost certainly manipulated","Forensic analysis strongly indicates this image has been altered.",       "darkred"),
]


def aggregate_scores(
    ela:        Optional[dict] = None,
    exif:       Optional[dict] = None,
    copy_move:  Optional[dict] = None,
    noise:      Optional[dict] = None,
    dct:        Optional[dict] = None,
) -> dict:

    modules = {
        "ela":       ela,
        "exif":      exif,
        "copy_move": copy_move,
        "noise":     noise,
        "dct":       dct,
    }

    weighted_sum = 0.0
    weight_total = 0.0
    breakdown    = []
    active_scores = {}   # name → score for boost logic

    for name, result in modules.items():
        weight = WEIGHTS[name]
        if result is None:
            continue

        score   = result.get("score", 0.0)
        verdict = result.get("verdict", "unknown")
        details = result.get("details", "")

        if verdict == "error":
            breakdown.append({
                "module": name.upper().replace("_", " "),
                "score": None, "score_pct": "—",
                "verdict": "Error — skipped", "details": details, "weight": weight,
            })
            continue

        if verdict == "not applicable":
            breakdown.append({
                "module": name.upper().replace("_", " "),
                "score": None, "score_pct": "—",
                "verdict": "Not applicable", "details": details, "weight": weight,
            })
            continue

        if verdict == "inconclusive":
            breakdown.append({
                "module": name.upper().replace("_", " "),
                "score": round(score, 4), "score_pct": f"{score*100:.1f}%",
                "verdict": "Inconclusive", "details": details, "weight": weight,
            })
            weighted_sum += score * weight * 0.5
            weight_total += weight * 0.5
            active_scores[name] = score * 0.5
            continue

        weighted_sum += score * weight
        weight_total += weight
        active_scores[name] = score

        breakdown.append({
            "module":    name.upper().replace("_", " "),
            "score":     round(score, 4),
            "score_pct": f"{score * 100:.1f}%",
            "verdict":   verdict,
            "details":   details,
            "weight":    weight,
        })

    # ── Base score ─────────────────────────────────────────────────────────
    base_score = (weighted_sum / weight_total) if weight_total > 0 else 0.0

    # ── Smart boost rules ──────────────────────────────────────────────────
    boost = 0.0

    # Rule 1: Count how many modules are "suspicious" (score > 0.35)
    suspicious_modules = [n for n, s in active_scores.items() if s > 0.35]
    n_suspicious = len(suspicious_modules)

    if n_suspicious >= 4:
        boost = max(boost, 0.20)   # 4+ modules agree → strong boost
    elif n_suspicious == 3:
        boost = max(boost, 0.12)   # 3 modules agree → moderate boost
    elif n_suspicious == 2:
        boost = max(boost, 0.05)   # 2 modules agree → small boost

    # Rule 2: EXIF detected editing software (Photoshop, GIMP etc.) → strong signal
    exif_score = active_scores.get("exif", 0.0)
    exif_flags = (exif.get("flags", []) if exif else [])
    has_editing_sw = any("editing software" in f.lower() for f in exif_flags)
    if has_editing_sw:
        boost = max(boost, 0.18)

    # Rule 3: ELA near zero BUT other strong signals exist
    # ELA fails on high-quality saves — don't let it mask other detections
    ela_score = active_scores.get("exif", 0.0)
    ela_raw   = (ela.get("score", 0.0) if ela else 0.0)
    other_suspicious = [n for n, s in active_scores.items()
                        if n != "ela" and s > 0.40]
    if ela_raw < 0.05 and len(other_suspicious) >= 2:
        # ELA blind spot — trust the other modules more
        boost = max(boost, 0.10)

    # Rule 4: Copy-move + DCT both suspicious → likely edited and re-saved
    cm_score  = active_scores.get("copy_move", 0.0)
    dct_score = active_scores.get("dct",       0.0)
    if cm_score > 0.35 and dct_score > 0.50:
        boost = max(boost, 0.08)

    # Rule 5: EXIF + DCT both suspicious → editing software + re-save = strong case
    if exif_score > 0.35 and dct_score > 0.50:
        boost = max(boost, 0.10)

    # Apply boost
    overall_score = min(1.0, base_score + boost)
    overall_score = round(overall_score, 4)

    # ── Risk level ─────────────────────────────────────────────────────────
    risk_label = "Unknown"
    risk_message = ""
    risk_color   = "gray"
    for low, high, label, message, color in RISK_LEVELS:
        if low <= overall_score < high:
            risk_label   = label
            risk_message = message
            risk_color   = color
            break

    # ── Recommendations ─────────────────────────────────────────────────────
    recommendations = []
    for item in breakdown:
        if item.get("score") is not None and item["score"] > 0.4:
            name = item["module"]
            if name == "ELA":
                recommendations.append("Review ELA heatmap for regions of unusually high error.")
            elif name == "EXIF":
                recommendations.append("Editing software detected in metadata — image was processed with a photo editor.")
            elif name == "COPY MOVE":
                recommendations.append("Duplicated regions found — possible copy-paste manipulation.")
            elif name == "NOISE":
                recommendations.append("Inconsistent noise pattern — possible image splicing from multiple sources.")
            elif name == "DCT":
                recommendations.append("Double JPEG compression detected — image was likely re-saved after editing.")

    if has_editing_sw:
        sw = next((f for f in exif_flags if "editing software" in f.lower()), "")
        recommendations.insert(0, f"⚠ {sw}")

    if not recommendations:
        recommendations.append("No specific follow-up actions required.")

    return {
        "overall_score":     overall_score,
        "overall_score_pct": f"{overall_score * 100:.1f}%",
        "risk_level":        risk_label,
        "risk_message":      risk_message,
        "risk_color":        risk_color,
        "breakdown":         breakdown,
        "recommendations":   recommendations,
        "boost_applied":     round(boost, 4),
    }

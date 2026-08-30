"""
Copy-Move Forgery Detection — v2
SIFT + RANSAC with strict verified-match threshold.
The key insight: RANSAC-verified matches must be significantly
above a minimum count before flagging as suspicious.
A natural image may have a few coincidental matches — 
a forged image with a duplicated region will have many more.
"""

import cv2
import numpy as np


def _sift_ransac(gray: np.ndarray) -> tuple:
    """
    SIFT keypoint matching + RANSAC geometric verification.
    Returns (sift_raw, ransac_verified, detail_str)
    """
    try:
        sift = cv2.SIFT_create(nfeatures=3000, contrastThreshold=0.04)
        kp, des = sift.detectAndCompute(gray, None)
        if des is None or len(kp) < 8:
            return 0, 0, "Not enough keypoints for SIFT."

        index_params  = dict(algorithm=1, trees=8)
        search_params = dict(checks=100)
        flann = cv2.FlannBasedMatcher(index_params, search_params)
        matches = flann.knnMatch(des, des, k=4)

        MIN_DIST_PX       = 30
        DESCRIPTOR_THRESH = 180

        seen, unique = set(), []
        for match_list in matches:
            for m in match_list:
                if m.queryIdx == m.trainIdx:
                    continue
                if m.distance > DESCRIPTOR_THRESH:
                    continue
                pt1 = np.array(kp[m.queryIdx].pt)
                pt2 = np.array(kp[m.trainIdx].pt)
                if np.linalg.norm(pt1 - pt2) < MIN_DIST_PX:
                    continue
                key = (min(m.queryIdx, m.trainIdx), max(m.queryIdx, m.trainIdx))
                if key not in seen:
                    seen.add(key)
                    unique.append((m.queryIdx, m.trainIdx))

        raw_count = len(unique)
        verified  = 0

        if raw_count >= 4:
            src = np.float32([kp[q].pt for q, t in unique]).reshape(-1,1,2)
            dst = np.float32([kp[t].pt for q, t in unique]).reshape(-1,1,2)
            _, mask = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)
            if mask is not None:
                verified = int(mask.sum())

        return raw_count, verified, f"SIFT raw={raw_count}, RANSAC verified={verified}"

    except Exception as e:
        return 0, 0, f"SIFT error: {e}"


def _orb_match(gray: np.ndarray) -> int:
    try:
        orb = cv2.ORB_create(nfeatures=1500)
        kp, des = orb.detectAndCompute(gray, None)
        if des is None or len(kp) < 10:
            return 0
        bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        matches = bf.match(des, des)
        count, seen = 0, set()
        for m in matches:
            if m.queryIdx == m.trainIdx:
                continue
            key = (min(m.queryIdx, m.trainIdx), max(m.queryIdx, m.trainIdx))
            if key in seen:
                continue
            seen.add(key)
            pt1 = np.array(kp[m.queryIdx].pt)
            pt2 = np.array(kp[m.trainIdx].pt)
            if np.linalg.norm(pt1 - pt2) > 30 and m.distance < 38:
                count += 1
        return count
    except Exception:
        return 0


def run_copy_move(image_path: str) -> dict:
    try:
        img = cv2.imread(image_path)
        if img is None:
            return {"score": 0.0, "details": "Could not read image.",
                    "match_count": 0, "verdict": "likely authentic"}

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        h, w = gray.shape
        if max(h, w) > 1200:
            scale = 1200 / max(h, w)
            gray  = cv2.resize(gray, (int(w * scale), int(h * scale)))

        sift_raw, verified, sift_detail = _sift_ransac(gray)
        orb_count = _orb_match(gray)

        # ── Strict scoring ────────────────────────────────────────────────
        # RANSAC verified >= 10 → strong forgery signal
        # RANSAC verified 5-9  → moderate signal
        # RANSAC verified < 5  → likely natural texture / no forgery
        if verified >= 10:
            score = min(1.0, 0.65 + (verified - 10) * 0.025)
        elif verified >= 5:
            score = 0.30 + (verified - 5) * 0.07
        else:
            # Low verified: only flag if ORB also agrees strongly
            score = min(0.20, (verified * 0.03) + (orb_count * 0.005))

        verdict = "suspicious" if score > 0.35 else "likely authentic"

        if score > 0.35:
            conclusion = "⚠ Copy-move forgery detected — duplicated region found."
        else:
            conclusion = "No significant copy-move patterns found."

        return {
            "score":       round(score, 4),
            "details":     f"{sift_detail} | ORB matches: {orb_count}. {conclusion}",
            "match_count": sift_raw + orb_count,
            "verdict":     verdict,
        }

    except Exception as e:
        return {"score": 0.0, "details": f"Copy-move error: {e}",
                "match_count": 0, "verdict": "likely authentic"}

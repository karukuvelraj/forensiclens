"""
EXIF Metadata Analysis
Inspects image metadata for signs of manipulation, editing software,
missing fields, or inconsistencies typical of social media reposts.
"""

from PIL import Image
from PIL.ExifTags import TAGS
import re


# Known editing software signatures
EDITING_SOFTWARE = [
    "photoshop", "gimp", "lightroom", "affinity", "pixelmator",
    "paint.net", "canva", "snapseed", "facetune", "meitu", "picsart",
    "adobe", "corel", "capture one", "darktable", "rawtherapee"
]

# Known social media processing strings
SOCIAL_MEDIA_MARKERS = [
    "instagram", "facebook", "twitter", "whatsapp", "telegram",
    "tiktok", "snapchat", "pinterest", "tumblr", "reddit"
]


def run_exif_analysis(image_path: str) -> dict:
    """
    Analyze EXIF metadata for forensic signals.

    Returns:
        dict with keys:
          - score (float 0-1): suspicion level
          - details (str): findings summary
          - flags (list[str]): specific issues found
          - raw_exif (dict): key EXIF fields extracted
    """
    try:
        img = Image.open(image_path)
        exif_data = img._getexif() if hasattr(img, "_getexif") else None

        flags = []
        raw_exif = {}
        score = 0.0

        if exif_data is None:
            flags.append("No EXIF data found — likely stripped by social media or editing tool")
            score += 0.3
        else:
            # Extract readable EXIF
            for tag_id, value in exif_data.items():
                tag = TAGS.get(tag_id, tag_id)
                if isinstance(value, bytes):
                    try:
                        value = value.decode("utf-8", errors="ignore").strip()
                    except Exception:
                        value = str(value)
                raw_exif[tag] = str(value)[:200]  # cap length

            # Check for editing software
            software = raw_exif.get("Software", "").lower()
            make = raw_exif.get("Make", "").lower()
            model = raw_exif.get("Model", "").lower()
            image_description = raw_exif.get("ImageDescription", "").lower()
            user_comment = raw_exif.get("UserComment", "").lower()

            combined_text = f"{software} {image_description} {user_comment}"

            for sw in EDITING_SOFTWARE:
                if sw in combined_text:
                    flags.append(f"Editing software detected: {raw_exif.get('Software', sw)}")
                    score += 0.4
                    break

            for sm in SOCIAL_MEDIA_MARKERS:
                if sm in combined_text:
                    flags.append(f"Social media processing marker found: {sm}")
                    score += 0.25
                    break

            # Missing camera fields despite being a photo
            if not make and not model:
                flags.append("No camera make/model in EXIF (common in screenshots or reposts)")
                score += 0.2

            # DateTime inconsistency: DateTimeOriginal vs DateTime
            dt_original = raw_exif.get("DateTimeOriginal", "")
            dt_modified = raw_exif.get("DateTime", "")
            if dt_original and dt_modified and dt_original != dt_modified:
                flags.append(f"Timestamp mismatch: original={dt_original}, modified={dt_modified}")
                score += 0.3

            # GPS present but no camera — suspicious
            gps = raw_exif.get("GPSInfo", "")
            if gps and not make:
                flags.append("GPS data present but no camera info — possible metadata injection")
                score += 0.15

            # Thumbnail inconsistency (if embedded thumbnail differs from main image)
            try:
                thumb_data = exif_data.get(0x0112)  # Orientation
                if thumb_data and int(thumb_data) not in range(1, 9):
                    flags.append("Invalid orientation value in EXIF")
                    score += 0.1
            except Exception:
                pass

        if not flags:
            flags.append("No suspicious metadata patterns detected")

        score = min(1.0, score)
        verdict = "suspicious" if score > 0.35 else "likely authentic"

        return {
            "score": round(score, 4),
            "details": "; ".join(flags),
            "flags": flags,
            "raw_exif": raw_exif,
            "verdict": verdict,
        }

    except Exception as e:
        return {
            "score": 0.0,
            "details": f"EXIF analysis error: {e}",
            "flags": [f"Error: {e}"],
            "raw_exif": {},
            "verdict": "error",
        }

# 🔍 ForensicLens — Image Forensics Against Online Social Media

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi)
![OpenCV](https://img.shields.io/badge/OpenCV-4.9-5C3EE8?logo=opencv)
![License](https://img.shields.io/badge/License-MIT-green)
![Accuracy](https://img.shields.io/badge/Detection%20Accuracy-60--70%25-orange)
![Status](https://img.shields.io/badge/Status-Active-brightgreen)

> A web-based multi-technique image forensics system for detecting manipulation, tampering, and forgery in images shared on online social media platforms.

---

## 📸 What is ForensicLens?

ForensicLens is a **Final Year Project** that lets you upload any image and run a comprehensive forensic analysis to detect signs of manipulation. It uses **5 complementary classical techniques** and combines them into a single weighted confidence score.

**No GPU required. No cloud dependency. Runs entirely on your machine.**

---

## ✨ Features

| Feature | Description |
|---|---|
| 🎯 **Multi-technique analysis** | 5 independent forensic modules working together |
| 📊 **Weighted scoring** | Intelligent aggregation with 5-level risk classification |
| 🖼️ **ELA Heatmap** | Visual heatmap highlighting suspicious regions |
| 📋 **EXIF inspection** | Detects editing software, missing metadata, timestamp mismatches |
| 🔁 **Copy-move detection** | Finds duplicated regions using ORB keypoint matching |
| 📡 **JSON API** | Programmatic access via REST endpoint |
| 🌐 **Web interface** | Clean drag-and-drop upload UI, no installation for end users |
| ⚡ **Fast** | Typical analysis time: 3–8 seconds per image |

---

## 🧪 Forensic Modules

```
┌─────────────────────────────────────────────────────────┐
│                  ForensicLens Pipeline                  │
├──────────────┬──────────────────────────────┬───────────┤
│ Module       │ Technique                    │ Weight    │
├──────────────┼──────────────────────────────┼───────────┤
│ ELA          │ Error Level Analysis          │   35%     │
│ EXIF         │ Metadata inspection           │   25%     │
│ Copy-Move    │ ORB keypoint matching         │   20%     │
│ Noise        │ Block noise inconsistency     │   10%     │
│ DCT          │ Double JPEG compression       │   10%     │
└──────────────┴──────────────────────────────┴───────────┘
                          │
                          ▼
               Weighted Score Aggregator
                          │
                          ▼
         ┌────────────────────────────────┐
         │ Risk Levels                    │
         │  0–25%   → ✅ Authentic        │
         │  25–45%  → 🟡 Low suspicion   │
         │  45–65%  → 🟠 Moderate        │
         │  65–85%  → 🔴 High suspicion  │
         │  85–100% → ⛔ Near certain    │
         └────────────────────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.12 or higher
- pip

### Installation

```bash
# 1. Clone the repository
git clone [https://github.com/yourusername/forensiclens.git](https://github.com/karukuvelraj/forensiclens.git)
cd forensiclens

# 2. (Optional) Create a virtual environment
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the server
python app.py

# 5. Open in browser
# → http://localhost:8000
```

The server will start at `http://localhost:8000` with hot-reload enabled.

---

## 📦 Project Structure

```
forensiclens/
│
├── app.py                      # FastAPI application (routes, upload, API)
├── requirements.txt            # Python dependencies
│
├── forensics/                  # 🔬 Forensic analysis modules
│   ├── __init__.py
│   ├── ela.py                  # Error Level Analysis
│   ├── exif_analysis.py        # EXIF metadata inspection
│   ├── copy_move.py            # Copy-move detection (ORB)
│   ├── noise_analysis.py       # Block-level noise inconsistency
│   ├── dct_analysis.py         # DCT double compression detection
│   └── score.py                # Weighted score aggregator & risk classifier
│
├── templates/                  # Jinja2 HTML templates
│   ├── upload.html             # Upload page UI
│   └── result.html             # Forensic report page
│
├── static/                     # Frontend assets
│   ├── css/style.css           # Stylesheet
│   └── js/upload.js            # Drag-and-drop & form logic
│
└── uploads/                    # Temporary uploaded images (auto-created)
```

---

## 🌐 API Reference

### Web Interface
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Upload page |
| `POST` | `/analyze` | Analyse image → returns HTML report |

### JSON API
```http
POST /api/analyze
Content-Type: multipart/form-data
```

**Request body:**
```
file: <image binary>
```

**Response:**
```json
{
  "filename": "photo.jpg",
  "report": {
    "overall_score": 0.62,
    "overall_score_pct": "62.0%",
    "risk_level": "Moderate suspicion",
    "risk_color": "orange",
    "breakdown": [
      { "module": "ELA", "score": 0.71, "verdict": "suspicious", "details": "..." },
      { "module": "EXIF", "score": 0.45, "verdict": "suspicious", "details": "..." }
    ],
    "recommendations": ["Review ELA heatmap for tampered regions."]
  },
  "modules": {
    "ela":        { "score": 0.71, "details": "...", "verdict": "suspicious" },
    "exif":       { "score": 0.45, "flags": [...], "raw_exif": {...} },
    "copy_move":  { "score": 0.10, "match_count": 2 },
    "noise":      { "score": 0.28, "noise_map_stats": {...} },
    "dct":        { "score": 0.55, "histogram_dip_score": 0.48 }
  }
}
```

**Error responses:**
| Code | Reason |
|---|---|
| `400` | Unsupported file type or file > 10 MB |
| `422` | No file provided |
| `500` | Internal analysis error |

---

## 🖼️ Supported Formats

| Format | ELA | EXIF | Copy-Move | Noise | DCT |
|---|---|---|---|---|---|
| JPEG / JPG | ✅ | ✅ | ✅ | ✅ | ✅ |
| PNG | ⚠️ Limited | ✅ | ✅ | ✅ | ➖ N/A |
| WebP | ⚠️ Limited | ✅ | ✅ | ✅ | ➖ N/A |
| BMP | ⚠️ Limited | ➖ | ✅ | ✅ | ➖ N/A |
| TIFF | ⚠️ Limited | ✅ | ✅ | ✅ | ➖ N/A |

> ✅ Full support · ⚠️ Limited · ➖ Not applicable

---

## 📊 Detection Accuracy

| Forgery Type | Accuracy |
|---|---|
| JPEG re-save / light editing | 65–75% |
| Editing software traces (EXIF) | 70–80% |
| Copy-move within image | 55–65% |
| Image splicing | 50–60% |
| **Overall (all modules combined)** | **60–70%** |

> Evaluated on CASIA v1.0 and Columbia Uncompressed Image Splicing datasets.

---

## 📋 Requirements

```txt
fastapi
uvicorn[standard]
python-multipart
jinja2
Pillow
opencv-python-headless
numpy
scipy
```

---

## 🔮 Roadmap: Achieving >90% Accuracy

The current v1.0 uses classical methods only. The roadmap to >90% accuracy:

| Version | Improvement | Target Accuracy |
|---|---|---|
| **v1.0** (current) | Classical methods | 60–70% |
| **v1.5** | Adaptive ELA, SIFT+RANSAC, Wavelet noise | 70–78% |
| **v2.0** | EfficientNet-B4 fine-tuned on CASIA v2.0 | 82–87% |
| **v2.5** | MantraNet + MVSS-Net pixel localisation | 87–92% |
| **v3.0** | Hybrid ensemble + LightGBM meta-learner | >92% |

See [`docs/Future_Improvements.docx`](docs/) for the full technical roadmap.

### Fastest upgrade to >85% (no training required):
```bash
# 1. Clone MantraNet
git clone https://github.com/ISICV/MantraNet

# 2. Download pre-trained weights (MantraNetv4.pt)

# 3. Add forensics/ml_mantranet.py module
# 4. Update weights in forensics/score.py
#    MantraNet: 40%, ELA: 20%, EXIF: 15%, Copy-Move: 15%, Noise: 5%, DCT: 5%
```

---

## 🧑‍💻 Development

### Running with hot reload
```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

### Adding a new forensic module

Each module must return a dict with this interface:
```python
def run_my_module(image_path: str) -> dict:
    return {
        "score": 0.0,           # float 0.0–1.0 (suspicion level)
        "details": "...",       # human-readable explanation
        "verdict": "likely authentic",  # or "suspicious" / "error" / "not applicable"
    }
```

Then register it in `app.py` and add its weight to `forensics/score.py`.

### Running tests (coming in v1.5)
```bash
pytest tests/ -v
```

---

## ⚠️ Disclaimer

ForensicLens is an academic research tool intended for educational purposes. Detection results are probabilistic, not definitive. A **"likely authentic"** result does **not** guarantee that an image has not been modified. Do not use this tool as the sole basis for legal, journalistic, or enforcement decisions.

---

## 🙏 Acknowledgements

- [CASIA Image Tampering Detection Dataset](http://forensics.idealtest.org/) — Chinese Academy of Sciences
- [MantraNet](https://github.com/ISICV/MantraNet) — Wu et al., CVPR 2019
- [MVSS-Net](https://github.com/dong03/MVSS-Net) — Dong et al., IEEE TPAMI 2022
- [OpenCV](https://opencv.org/) — Open Source Computer Vision Library
- [FastAPI](https://fastapi.tiangolo.com/) — Modern Python web framework

---

## 👨‍🎓 Project Info

> **Final Year Project** — Master of Computer Application, Computer Application  
> Academic Year: 2022 – 2024

---

<p align="center">Built with using FastAPI · OpenCV · Pillow · SciPy</p>

"""
Image Forensics Web App — FastAPI Backend v1.1
Accepts image uploads OR image URLs, runs all forensic modules,
and returns a combined report.
"""

import uuid
from pathlib import Path
from fastapi import FastAPI, File, UploadFile, Request, HTTPException, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from forensics.ela import run_ela
from forensics.exif_analysis import run_exif_analysis
from forensics.copy_move import run_copy_move
from forensics.noise_analysis import run_noise_analysis
from forensics.dct_analysis import run_dct_analysis
from forensics.score import aggregate_scores
from forensics.url_fetcher import download_image

# ── App setup ─────────────────────────────────────────────────────────────────
app = FastAPI(title="ForensicLens", version="1.1.0")

BASE_DIR   = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

app.mount("/static",  StaticFiles(directory=str(BASE_DIR / "static")),  name="static")
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)),            name="uploads")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}
MAX_FILE_SIZE_MB   = 10


# ── Shared analysis runner ────────────────────────────────────────────────────
def run_all_modules(image_path: str):
    ela_result   = run_ela(image_path)
    exif_result  = run_exif_analysis(image_path)
    cm_result    = run_copy_move(image_path)
    noise_result = run_noise_analysis(image_path)
    dct_result   = run_dct_analysis(image_path)
    report       = aggregate_scores(
        ela=ela_result,
        exif=exif_result,
        copy_move=cm_result,
        noise=noise_result,
        dct=dct_result,
    )
    return ela_result, exif_result, cm_result, noise_result, dct_result, report


# ── Home page ─────────────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("upload.html", {
        "request": request,
        "url_error": None,
        "url_input": "",
    })


# ── Analyze: file upload ──────────────────────────────────────────────────────
@app.post("/analyze", response_class=HTMLResponse)
async def analyze_upload(request: Request, file: UploadFile = File(...)):
    # Validate extension
    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {suffix}")

    # Save file
    file_id   = str(uuid.uuid4())
    save_path = UPLOAD_DIR / f"{file_id}{suffix}"
    content   = await file.read()
    if len(content) > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 10 MB)")
    save_path.write_bytes(content)

    # Run analysis
    ela, exif, copy_move, noise, dct, report = run_all_modules(str(save_path))

    return templates.TemplateResponse("result.html", {
        "request":    request,
        "filename":   file.filename,
        "image_url":  f"/uploads/{file_id}{suffix}",
        "source":     "upload",
        "source_url": None,
        "platform":   None,
        "warning":    None,
        "report":     report,
        "ela":        ela,
        "exif":       exif,
        "copy_move":  copy_move,
        "noise":      noise,
        "dct":        dct,
    })


# ── Analyze: URL input ────────────────────────────────────────────────────────
@app.post("/analyze/url", response_class=HTMLResponse)
async def analyze_url(request: Request, image_url: str = Form(...)):
    # Download image from URL
    dl = download_image(image_url.strip(), str(UPLOAD_DIR))

    if not dl["success"]:
        return templates.TemplateResponse("upload.html", {
            "request":   request,
            "url_error": dl["error"],
            "url_input": image_url,
        })

    # Run analysis
    ela, exif, copy_move, noise, dct, report = run_all_modules(dl["file_path"])

    return templates.TemplateResponse("result.html", {
        "request":    request,
        "filename":   Path(dl["file_path"]).name,
        "image_url":  dl["image_url"],
        "source":     "url",
        "source_url": dl["original_url"],
        "platform":   dl["platform"],
        "warning":    dl.get("warning"),
        "report":     report,
        "ela":        ela,
        "exif":       exif,
        "copy_move":  copy_move,
        "noise":      noise,
        "dct":        dct,
    })


# ── JSON API: file upload ─────────────────────────────────────────────────────
@app.post("/api/analyze")
async def api_analyze_upload(file: UploadFile = File(...)):
    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    file_id   = str(uuid.uuid4())
    save_path = UPLOAD_DIR / f"{file_id}{suffix}"
    save_path.write_bytes(await file.read())

    ela, exif, copy_move, noise, dct, report = run_all_modules(str(save_path))
    ela.pop("ela_image_b64", None)

    return JSONResponse({
        "filename":   file.filename,
        "source":     "upload",
        "report":     report,
        "modules":    {"ela": ela, "exif": exif, "copy_move": copy_move, "noise": noise, "dct": dct},
    })


# ── JSON API: URL ─────────────────────────────────────────────────────────────
@app.post("/api/analyze/url")
async def api_analyze_url(image_url: str = Form(...)):
    dl = download_image(image_url.strip(), str(UPLOAD_DIR))
    if not dl["success"]:
        raise HTTPException(status_code=400, detail=dl["error"])

    ela, exif, copy_move, noise, dct, report = run_all_modules(dl["file_path"])
    ela.pop("ela_image_b64", None)

    return JSONResponse({
        "filename":    Path(dl["file_path"]).name,
        "source":      "url",
        "platform":    dl["platform"],
        "original_url": dl["original_url"],
        "report":      report,
        "modules":     {"ela": ela, "exif": exif, "copy_move": copy_move, "noise": noise, "dct": dct},
    })


# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)

from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .pipeline import (
    decode_image_bytes,
    ekstraksi_histogram_ycbcr_t2,
    encode_image_to_data_url,
    segmentasi_hsv_opening,
)
from .predictor import TomatoModelPredictor

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BASE_DIR.parent
MODEL_PATH = BASE_DIR / "models" / "model_knn_opening_tugas2.joblib"
SAMPLES_DIR = REPO_ROOT / "samples"
FRONTEND_DIR = REPO_ROOT / "frontend"

app = FastAPI(
    title="Tomato Ripeness Classifier API",
    description="API pengolahan citra (HSV + Morfologi Opening + Histogram YCbCr) dan klasifikasi KNN.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

predictor = TomatoModelPredictor(MODEL_PATH)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


@app.get("/api/health")
def health_check() -> dict:
    return {
        "status": "ok",
        "model_loaded": predictor.is_loaded,
    }


@app.get("/api/model-info")
def model_info() -> dict:
    return predictor.get_metadata()


@app.get("/api/samples")
def list_samples() -> dict:
    if not SAMPLES_DIR.exists():
        return {"samples": []}

    items = []
    for path in sorted(SAMPLES_DIR.iterdir()):
        if path.is_file() and path.suffix.lower() in ALLOWED_EXTENSIONS:
            label_hint = "MATANG" if "matang" in path.stem.lower() else "MENTAH"
            items.append(
                {
                    "name": path.name,
                    "label_hint": label_hint,
                    "url": f"/samples/{path.name}",
                }
            )
    return {"samples": items}


@app.post("/api/predict")
async def predict_tomato(
    file: Optional[UploadFile] = File(default=None),
    sample_name: Optional[str] = Form(default=None),
    kernel_size: int = Form(default=5),
    morph_method: str = Form(default="opening"),
) -> dict:
    if kernel_size not in (3, 5, 7):
        raise HTTPException(status_code=400, detail="Ukuran kernel harus 3, 5, atau 7.")
    if morph_method not in ("opening", "closing"):
        raise HTTPException(status_code=400, detail="Metode morfologi harus 'opening' atau 'closing'.")

    if file is not None:
        image_bytes = await file.read()
        source_name = file.filename or "uploaded_image"
    elif sample_name:
        safe_name = Path(sample_name).name
        sample_path = SAMPLES_DIR / safe_name
        if not sample_path.exists():
            raise HTTPException(status_code=404, detail=f"Sampel '{safe_name}' tidak ditemukan.")
        image_bytes = sample_path.read_bytes()
        source_name = safe_name
    else:
        raise HTTPException(status_code=400, detail="Kirimkan file gambar atau pilih salah satu gambar contoh.")

    try:
        gambar_rgb = decode_image_bytes(image_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    meta = predictor.get_metadata()
    bins = int(meta.get("jumlah_bin", 32))
    denoise_method = str(meta.get("metode_denoising", "none"))

    seg = segmentasi_hsv_opening(
        gambar_rgb,
        ukuran_kernel=kernel_size,
        morph_method=morph_method,
        denoise_method=denoise_method,
    )

    if seg["foreground_pixels"] == 0:
        raise HTTPException(
            status_code=422,
            detail="Mask segmentasi kosong. Objek tomat tidak terdeteksi pada kanal Saturation HSV.",
        )

    fitur, hist_channels = ekstraksi_histogram_ycbcr_t2(
        gambar_rgb,
        seg["mask_final"],
        bins=bins,
    )

    if not predictor.is_loaded:
        raise HTTPException(
            status_code=503,
            detail=f"Model belum tersedia di {MODEL_PATH}. Letakkan file model_knn_opening_tugas2.joblib terlebih dahulu.",
        )

    pred_result = predictor.predict(fitur)

    return {
        "source_name": source_name,
        "prediction": pred_result["prediction"],
        "nearest_distance": pred_result["nearest_distance"],
        "parameters": {
            "kernel_size": kernel_size,
            "morph_method": morph_method,
            "bins": bins,
            "total_features": int(bins * 3),
            "is_default_config": kernel_size == 5 and morph_method == "opening",
        },
        "metrics": {
            "otsu_threshold": seg["threshold"],
            "contour_count": seg["jumlah_kontur"],
            "foreground_ratio": seg["foreground_ratio"],
            "foreground_pixels": seg["foreground_pixels"],
        },
        "stages": {
            "original": encode_image_to_data_url(seg["gambar_proses"], is_rgb=True),
            "saturation": encode_image_to_data_url(seg["saturation"], is_rgb=False),
            "mask_otsu": encode_image_to_data_url(seg["mask_otsu"], is_rgb=False),
            "mask_final": encode_image_to_data_url(seg["mask_final"], is_rgb=False),
            "segmented": encode_image_to_data_url(seg["hasil_segmentasi"], is_rgb=True),
        },
        "histogram_ycbcr": hist_channels,
    }


if SAMPLES_DIR.exists():
    app.mount("/samples", StaticFiles(directory=str(SAMPLES_DIR)), name="samples")

if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

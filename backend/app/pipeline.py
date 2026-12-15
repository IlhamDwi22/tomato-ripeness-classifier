import base64
from typing import Any

import cv2
import numpy as np


def decode_image_bytes(image_bytes: bytes) -> np.ndarray:
    """Decode raw image bytes into an RGB uint8 numpy array resized to 128x128."""
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError("Gambar tidak valid atau tidak dapat dibaca.")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    return cv2.resize(rgb, (128, 128))


def segmentasi_hsv_opening(
    gambar_rgb: np.ndarray,
    ukuran_kernel: int = 5,
    morph_method: str = "opening",
    denoise_method: str = "none",
) -> dict[str, Any]:
    """Segment tomato region using HSV Saturation, Otsu threshold, and morphology."""
    if denoise_method == "median":
        gambar_proses = cv2.medianBlur(gambar_rgb, 3)
    elif denoise_method == "gaussian":
        gambar_proses = cv2.GaussianBlur(gambar_rgb, (3, 3), 0)
    elif denoise_method == "bilateral":
        gambar_proses = cv2.bilateralFilter(gambar_rgb, 5, 40, 40)
    else:
        gambar_proses = gambar_rgb.copy()

    hsv = cv2.cvtColor(gambar_proses, cv2.COLOR_RGB2HSV)
    saturation = hsv[:, :, 1]

    threshold_value, mask_otsu = cv2.threshold(
        saturation,
        0,
        255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU,
    )

    kernel = np.ones((ukuran_kernel, ukuran_kernel), np.uint8)
    mask_opening = cv2.morphologyEx(mask_otsu, cv2.MORPH_OPEN, kernel)
    mask_closing = cv2.morphologyEx(mask_otsu, cv2.MORPH_CLOSE, kernel)

    mask_final = mask_opening.copy() if morph_method == "opening" else mask_closing.copy()

    hasil_segmentasi = cv2.bitwise_and(
        gambar_proses,
        gambar_proses,
        mask=mask_final,
    )

    kontur, _ = cv2.findContours(
        mask_final.copy(),
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE,
    )

    total_pixels = int(mask_final.shape[0] * mask_final.shape[1])
    fg_pixels = int(cv2.countNonZero(mask_final))

    return {
        "gambar_proses": gambar_proses,
        "saturation": saturation,
        "mask_otsu": mask_otsu,
        "mask_opening": mask_opening,
        "mask_closing": mask_closing,
        "mask_final": mask_final,
        "hasil_segmentasi": hasil_segmentasi,
        "threshold": float(threshold_value),
        "jumlah_kontur": len(kontur),
        "foreground_ratio": round(fg_pixels / total_pixels, 4) if total_pixels else 0.0,
        "foreground_pixels": fg_pixels,
    }


def ekstraksi_histogram_ycbcr_t2(
    gambar_rgb: np.ndarray,
    mask: np.ndarray,
    bins: int = 32,
) -> tuple[np.ndarray, dict[str, list[float]]]:
    """Extract normalized Y, Cb, Cr histograms within the segmented mask."""
    gambar_ycbcr = cv2.cvtColor(gambar_rgb, cv2.COLOR_RGB2YCrCb)

    kanal_y = gambar_ycbcr[:, :, 0]
    kanal_cr = gambar_ycbcr[:, :, 1]
    kanal_cb = gambar_ycbcr[:, :, 2]

    fitur: list[float] = []
    hist_per_channel: dict[str, list[float]] = {}

    for nama, kanal in [("Y", kanal_y), ("Cb", kanal_cb), ("Cr", kanal_cr)]:
        histogram = cv2.calcHist([kanal], [0], mask, [bins], [0, 256])
        histogram = cv2.normalize(histogram, histogram)
        flat = histogram.flatten().tolist()
        hist_per_channel[nama] = [round(float(v), 5) for v in flat]
        fitur.extend(flat)

    return np.array(fitur, dtype=np.float32), hist_per_channel


def encode_image_to_data_url(image: np.ndarray, is_rgb: bool = True) -> str:
    """Encode an RGB or grayscale numpy array into a base64 PNG data URL."""
    if is_rgb:
        to_encode = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    else:
        to_encode = image
    ok, buffer = cv2.imencode(".png", to_encode)
    if not ok:
        raise ValueError("Gagal melakukan encoding citra ke PNG.")
    b64 = base64.b64encode(buffer.tobytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"

from pathlib import Path
from typing import Any

import joblib
import numpy as np


class TomatoModelPredictor:
    """Wrapper around the saved scikit-learn KNN pipeline package."""

    def __init__(self, model_path: Path) -> None:
        self.model_path = model_path
        self.package: dict[str, Any] | None = None
        self.load_error: str | None = None
        self._load()

    def _load(self) -> None:
        if not self.model_path.exists():
            self.load_error = f"File model tidak ditemukan di {self.model_path}"
            return
        try:
            self.package = joblib.load(self.model_path)
            self.load_error = None
        except Exception as exc:
            self.package = None
            self.load_error = str(exc)

    @property
    def is_loaded(self) -> bool:
        return self.package is not None

    def get_metadata(self) -> dict[str, Any]:
        if not self.package:
            return {
                "model_loaded": False,
                "error": self.load_error,
                "expected_path": str(self.model_path),
            }
        return {
            "model_loaded": True,
            "jumlah_bin": int(self.package.get("jumlah_bin", 32)),
            "nilai_k": int(self.package.get("nilai_k", 1)),
            "kernel": int(self.package.get("kernel", 5)),
            "kelas": list(self.package.get("kelas", ["MATANG", "MENTAH"])),
            "akurasi_testing": float(self.package.get("akurasi_testing", 0.0)),
            "metode_segmentasi": self.package.get("metode_segmentasi", "HSV Saturation + Otsu + Morphology"),
            "metode_morfologi": self.package.get("metode_morfologi", "opening"),
            "metode_denoising": self.package.get("metode_denoising", "none"),
            "metode_ekstraksi": self.package.get("metode_ekstraksi", "Histogram YCbCr"),
        }

    def predict(self, features: np.ndarray) -> dict[str, Any]:
        if not self.package:
            raise RuntimeError(self.load_error or "Model belum dimuat.")

        pipeline = self.package["model"]
        x = features.reshape(1, -1)
        prediction = str(pipeline.predict(x)[0])

        scaler = pipeline.named_steps.get("scaler")
        knn = pipeline.named_steps.get("knn")
        nearest_distance = None
        if scaler is not None and knn is not None:
            x_scaled = scaler.transform(x)
            distances, _ = knn.kneighbors(x_scaled, n_neighbors=knn.n_neighbors)
            nearest_distance = round(float(distances[0][0]), 4)

        return {
            "prediction": prediction,
            "nearest_distance": nearest_distance,
        }

# Klasifikasi Kematangan Tomat (HSV + Morfologi Opening + YCbCr KNN)

Aplikasi web interaktif untuk mengklasifikasikan tingkat kematangan buah tomat (**MATANG** vs **MENTAH**) menggunakan pipeline pengolahan citra klasik dan algoritma **K-Nearest Neighbors (KNN)**, dibangun dengan arsitektur monorepo **FastAPI + HTML/CSS/JS**.

## Arsitektur Pipeline

1. **Pra-pemrosesan:** Konversi BGR ke RGB dan resize citra ke `128 × 128` piksel.
2. **Segmentasi HSV & Morfologi:**
   - Ekstraksi kanal *Saturation* (`S`) dari ruang warna HSV.
   - *Thresholding* otomatis menggunakan metode **Otsu**.
   - Operasi morfologi **Opening** dengan kernel `5 × 5` untuk membersihkan noise latar belakang.
3. **Ekstraksi Fitur Warna:**
   - Konversi citra ke ruang warna **YCbCr** (`Y`, `Cb`, `Cr`).
   - Perhitungan histogram ternormalisasi **32 bin** per kanal pada area objek tersegmentasi (total **96 fitur**).
4. **Klasifikasi:**
   - `StandardScaler` + `KNeighborsClassifier(n_neighbors=1, metric="euclidean")`.

### Performa Model (dari Notebook Evaluasi)

| Metrik | Hasil |
| :--- | :--- |
| CV F1 Macro (Internal) | **96.18%** (± 3.75%) |
| Testing Internal (80:20) | **97.50%** (39 / 40) |
| Testing Eksternal | **91.67%** (11 / 12) |

![Tahapan Morfologi Opening](assets/pipeline_opening.png)

## Struktur Monorepo

```text
tomato-ripeness-classifier/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI server, API endpoints, & static hosting
│   │   ├── pipeline.py      # Segmentasi HSV + Morfologi & Ekstraksi Histogram YCbCr
│   │   └── predictor.py     # Loader model .joblib & inferensi KNN
│   ├── models/
│   │   └── model_knn_opening_tugas2.joblib
│   └── requirements.txt
├── frontend/
│   ├── index.html           # Antarmuka web single-page
│   ├── styles.css           # Styling responsif
│   └── app.js               # Interaksi API & visualisasi histogram YCbCr (Canvas)
├── samples/                 # Gambar contoh siap uji (Matang & Mentah)
├── notebooks/               # Notebook eksperimen & pelatihan model
├── assets/                  # Dokumentasi visual hasil evaluasi
└── README.md
```

## Menjalankan Secara Lokal

1. Masuk ke folder `backend`:
   ```bash
   cd backend
   ```
2. (Opsional) Buat virtual environment dan instal dependensi:
   ```bash
   pip install -r requirements.txt
   ```
3. Jalankan server FastAPI:
   ```bash
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
4. Buka browser dan akses:
   - Aplikasi UI: `http://127.0.0.1:8000`
   - Dokumentasi API (Swagger): `http://127.0.0.1:8000/docs`

## Endpoint API

- `GET /api/health` — Status server dan kesiapan model.
- `GET /api/model-info` — Metadata konfigurasi model terlatih.
- `GET /api/samples` — Daftar gambar contoh bawaan.
- `POST /api/predict` — Menerima `file` (gambar unggahan) atau `sample_name`, serta `kernel_size` (`3`, `5`, `7`) dan `morph_method` (`opening`, `closing`). Mengembalikan label prediksi, jarak KNN, metrik segmentasi, citra setiap tahap (Base64 PNG), dan histogram YCbCr.

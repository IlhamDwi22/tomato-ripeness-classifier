# Design Direction — Klasifikasi Kematangan Tomat

**Design Read:** Reading this as: interactive computer-vision portfolio lab for recruiters and lecturers, in a warm botanical-agritech editorial style, dial **ENERGY 2 / RHYTHM 2 / MOTION 1**.

## Three Dials

- **ENERGY: 2 (Balanced)** — Hangat, hidup, dan terarah tanpa efek berlebihan.
- **RHYTHM: 2 (Consistent with intentional breaks)** — Panel input dan hasil terstruktur, namun tahapan segmentasi menonjolkan hasil ROI akhir dibanding langkah perantara.
- **MOTION: 1 (Hover & focus states only)** — Transisi halus pada interaksi pengguna; tanpa animasi loop atau dekorasi bergerak.

---

## Color System

Palet dibatasi pada **2 warna inti buah tomat + 1 aksen Computer Vision/AI** di atas dasar netral hangat:

| Token | Light Mode | Dark Mode | Peran & Alasan |
| :--- | :--- | :--- | :--- |
| `--bg` | `#fbf7f0` | `#171411` | Latar belakang krem hangat (botanical paper) agar terasa organik dan ramah mata |
| `--surface` | `#ffffff` | `#211c17` | Permukaan panel utama |
| `--surface-muted` | `#f2ebe0` | `#2b251f` | Permukaan sekunder (dropzone, statistik) |
| `--border` | `#e2d7c5` | `#3a3228` | Garis pemisah hangat |
| `--text` | `#1f1b16` | `#f5efe6` | Teks utama (kontras >= 4.5:1) |
| `--text-muted` | `#5c5246` | `#b9ad9e` | Teks sekunder (kontras >= 4.5:1) |
| `--ripe` *(Core 1)* | `#c83728` | `#f26b5b` | Merepresentasikan kelas tomat **MATANG** |
| `--unripe` *(Core 2)* | `#247a3f` | `#52c278` | Merepresentasikan kelas tomat **MENTAH** |
| `--accent-cv` *(Accent)* | `#3b4cca` | `#7c8cff` | Aksen **Computer Vision / AI** (kobalt-indigo) khusus untuk CTA utama, fokus ring, dan indikator model aktif |

---

## Typography

- **Heading (`h1`, `h2`):** `"Georgia", "Times New Roman", serif` — Memberi karakter editorial agrikultur yang hangat dan membedakan dari tampilan dashboard AI generik.
- **UI & Body:** `system-ui, -apple-system, "Segoe UI", Roboto, sans-serif` — Keterbacaan tinggi pada kontrol, label, dan metrik.
- **Angka Metrik:** `font-variant-numeric: tabular-nums` — Menjaga perataan angka akurasi, jarak Euclidean, dan threshold Otsu tetap rapi tanpa monospace raksasa.

---

## Layout, Radii & Elevation

- **Radii:** Kartu `14px`, tombol & input `10px`, tag status `6px` (variasi radius untuk membedakan peran komponen).
- **Elevation:** Permukaan rata dengan border hangat; hanya kartu hasil prediksi utama (`.prediction-card`) yang memiliki shadow lembut sebagai titik fokus layar.
- **Pipeline Visual:** 4 langkah awal (`Citra Asli`, `Saturation`, `Otsu`, `Morfologi`) tampil ringkas, sedangkan langkah ke-5 (`Hasil Segmentasi ROI`) diberi ukuran dan sorotan lebih besar sebagai keluaran utama sebelum ekstraksi fitur YCbCr.

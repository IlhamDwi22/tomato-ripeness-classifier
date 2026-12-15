// Set API_BASE to "" when served from FastAPI, or "http://127.0.0.1:8000" if frontend is hosted separately
const API_BASE = "";

const htmlRoot = document.documentElement;
const themeToggle = document.getElementById("themeToggle");
const modelDot = document.getElementById("modelDot");
const modelText = document.getElementById("modelText");

const dropzone = document.getElementById("dropzone");
const fileInput = document.getElementById("fileInput");
const dropzoneEmpty = document.getElementById("dropzoneEmpty");
const inputPreview = document.getElementById("inputPreview");
const selectedMeta = document.getElementById("selectedMeta");
const selectedName = document.getElementById("selectedName");
const clearInputBtn = document.getElementById("clearInputBtn");
const sampleGrid = document.getElementById("sampleGrid");
const morphSelect = document.getElementById("morphSelect");
const kernelSelect = document.getElementById("kernelSelect");
const configHint = document.getElementById("configHint");
const predictBtn = document.getElementById("predictBtn");
const errorBox = document.getElementById("errorBox");

const resultPlaceholder = document.getElementById("resultPlaceholder");
const loadingState = document.getElementById("loadingState");
const resultContent = document.getElementById("resultContent");
const predBadge = document.getElementById("predBadge");
const predSource = document.getElementById("predSource");
const statDistance = document.getElementById("statDistance");
const statOtsu = document.getElementById("statOtsu");
const statArea = document.getElementById("statArea");
const statContours = document.getElementById("statContours");

const stageOriginal = document.getElementById("stageOriginal");
const stageSaturation = document.getElementById("stageSaturation");
const stageOtsu = document.getElementById("stageOtsu");
const stageMask = document.getElementById("stageMask");
const stageMaskCaption = document.getElementById("stageMaskCaption");
const stageSegmented = document.getElementById("stageSegmented");
const histCanvas = document.getElementById("histCanvas");

let selectedFile = null;
let selectedSample = null;
let lastHistogramData = null;

function applyTheme(theme) {
  const isDark = theme === "dark";
  htmlRoot.setAttribute("data-theme", isDark ? "dark" : "light");
  themeToggle.setAttribute("aria-pressed", String(isDark));
  themeToggle.textContent = isDark ? "Mode Terang" : "Mode Gelap";
  localStorage.setItem("tomato-theme", isDark ? "dark" : "light");
  if (lastHistogramData) {
    drawHistogram(lastHistogramData);
  }
}

function initTheme() {
  const saved = localStorage.getItem("tomato-theme");
  const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  applyTheme(saved || (prefersDark ? "dark" : "light"));
}

themeToggle.addEventListener("click", () => {
  const current = htmlRoot.getAttribute("data-theme");
  applyTheme(current === "dark" ? "light" : "dark");
});

async function loadModelInfo() {
  try {
    const res = await fetch(`${API_BASE}/api/model-info`);
    const data = await res.json();
    if (data.model_loaded) {
      const acc = (data.akurasi_testing * 100).toFixed(2);
      modelDot.className = "status-dot ready";
      modelText.textContent = `KNN (K=${data.nilai_k}) · ${data.jumlah_bin} Bin YCbCr · Akurasi ${acc}%`;
    } else {
      modelDot.className = "status-dot offline";
      modelText.textContent = "Model .joblib belum dimuat";
    }
  } catch {
    modelDot.className = "status-dot offline";
    modelText.textContent = "Backend belum terhubung";
  }
}

async function loadSamples() {
  sampleGrid.innerHTML = `<p class="muted">Memuat daftar sampel...</p>`;
  try {
    const res = await fetch(`${API_BASE}/api/samples`);
    const data = await res.json();
    if (!data.samples || data.samples.length === 0) {
      sampleGrid.innerHTML = `<p class="muted">Belum ada gambar sampel tersedia.</p>`;
      return;
    }

    sampleGrid.innerHTML = "";
    data.samples.forEach((sample) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sample-btn";
      btn.dataset.name = sample.name;
      btn.innerHTML = `
        <img src="${API_BASE}${sample.url}" width="80" height="56" alt="Contoh tomat ${sample.label_hint}" loading="lazy" />
        <span>${sample.label_hint}</span>
      `;
      btn.addEventListener("click", () => selectSample(sample, btn));
      sampleGrid.appendChild(btn);
    });
  } catch {
    sampleGrid.innerHTML = `
      <div class="muted">
        <p>Gagal memuat sampel dari server.</p>
        <button type="button" class="btn-link" id="retrySamplesBtn">Coba Lagi</button>
      </div>
    `;
    const retryBtn = document.getElementById("retrySamplesBtn");
    if (retryBtn) retryBtn.addEventListener("click", loadSamples);
  }
}

function clearSelection() {
  selectedFile = null;
  selectedSample = null;
  fileInput.value = "";
  inputPreview.src = "";
  inputPreview.classList.add("hidden");
  dropzoneEmpty.classList.remove("hidden");
  selectedMeta.classList.add("hidden");
  predictBtn.disabled = true;
  document.querySelectorAll(".sample-btn.active").forEach((b) => b.classList.remove("active"));
  hideError();
}

function selectFile(file) {
  if (!file) return;
  clearSelection();
  selectedFile = file;
  const reader = new FileReader();
  reader.onload = (e) => {
    inputPreview.src = e.target.result;
    inputPreview.classList.remove("hidden");
    dropzoneEmpty.classList.add("hidden");
  };
  reader.readAsDataURL(file);
  selectedName.textContent = file.name;
  selectedMeta.classList.remove("hidden");
  predictBtn.disabled = false;
}

function selectSample(sample, btnEl) {
  clearSelection();
  selectedSample = sample.name;
  btnEl.classList.add("active");
  inputPreview.src = `${API_BASE}${sample.url}`;
  inputPreview.classList.remove("hidden");
  dropzoneEmpty.classList.add("hidden");
  selectedName.textContent = `Sampel: ${sample.name}`;
  selectedMeta.classList.remove("hidden");
  predictBtn.disabled = false;
}

function updateConfigHint() {
  const isDefault = morphSelect.value === "opening" && kernelSelect.value === "5";
  if (isDefault) {
    configHint.textContent = "Menggunakan konfigurasi terlatih (Opening 5x5).";
    configHint.classList.remove("warn");
  } else {
    configHint.textContent = `Mode eksperimen (${morphSelect.value} ${kernelSelect.value}x${kernelSelect.value}). Model dilatih pada Opening 5x5.`;
    configHint.classList.add("warn");
  }
}

function showError(msg) {
  errorBox.textContent = msg;
  errorBox.classList.remove("hidden");
}

function hideError() {
  errorBox.classList.add("hidden");
  errorBox.textContent = "";
}

async function runPrediction() {
  hideError();
  predictBtn.disabled = true;
  predictBtn.textContent = "Memproses citra...";
  resultPlaceholder.classList.add("hidden");
  resultContent.classList.add("hidden");
  loadingState.classList.remove("hidden");

  try {
    const formData = new FormData();
    if (selectedFile) {
      formData.append("file", selectedFile);
    } else if (selectedSample) {
      formData.append("sample_name", selectedSample);
    }
    formData.append("kernel_size", kernelSelect.value);
    formData.append("morph_method", morphSelect.value);

    const res = await fetch(`${API_BASE}/api/predict`, {
      method: "POST",
      body: formData,
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || "Terjadi kesalahan saat memproses citra.");
    }

    renderResult(data);
  } catch (err) {
    loadingState.classList.add("hidden");
    resultPlaceholder.classList.remove("hidden");
    showError(err.message);
  } finally {
    predictBtn.disabled = false;
    predictBtn.textContent = "Analisis & Klasifikasi";
  }
}

function renderResult(data) {
  loadingState.classList.add("hidden");
  resultPlaceholder.classList.add("hidden");
  resultContent.classList.remove("hidden");

  const label = data.prediction.toUpperCase();
  predBadge.textContent = label;
  predBadge.className = `pred-badge ${label === "MATANG" ? "matang" : "mentah"}`;
  predSource.textContent = data.source_name;

  statDistance.textContent = data.nearest_distance !== null ? data.nearest_distance : "-";
  statOtsu.textContent = data.metrics.otsu_threshold;
  statArea.textContent = `${(data.metrics.foreground_ratio * 100).toFixed(1)}%`;
  statContours.textContent = data.metrics.contour_count;

  stageOriginal.src = data.stages.original;
  stageSaturation.src = data.stages.saturation;
  stageOtsu.src = data.stages.mask_otsu;
  stageMask.src = data.stages.mask_final;
  stageSegmented.src = data.stages.segmented;

  const morphLabel = data.parameters.morph_method === "opening" ? "Opening" : "Closing";
  stageMaskCaption.textContent = `4. ${morphLabel} (${data.parameters.kernel_size}x${data.parameters.kernel_size})`;

  lastHistogramData = data.histogram_ycbcr;
  drawHistogram(lastHistogramData);
}

function drawHistogram(histData) {
  const styles = getComputedStyle(htmlRoot);
  const gridColor = styles.getPropertyValue("--hist-grid").trim() || "#e5ddd0";
  const axisColor = styles.getPropertyValue("--hist-axis").trim() || "#5c5246";
  const colorY = styles.getPropertyValue("--hist-y").trim() || "#3b332b";
  const colorCb = styles.getPropertyValue("--hist-cb").trim() || "#2563eb";
  const colorCr = styles.getPropertyValue("--hist-cr").trim() || "#c83728";

  const ctx = histCanvas.getContext("2d");
  const w = histCanvas.width;
  const h = histCanvas.height;
  const pad = { top: 18, right: 16, bottom: 28, left: 44 };
  const plotW = w - pad.left - pad.right;
  const plotH = h - pad.top - pad.bottom;

  ctx.clearRect(0, 0, w, h);

  const channels = [
    { key: "Y", color: colorY },
    { key: "Cb", color: colorCb },
    { key: "Cr", color: colorCr },
  ];

  let maxVal = 0.01;
  channels.forEach(({ key }) => {
    (histData[key] || []).forEach((v) => {
      if (v > maxVal) maxVal = v;
    });
  });

  ctx.strokeStyle = gridColor;
  ctx.lineWidth = 1;
  ctx.font = "11px sans-serif";
  ctx.fillStyle = axisColor;

  for (let i = 0; i <= 4; i++) {
    const y = pad.top + (plotH * i) / 4;
    ctx.beginPath();
    ctx.moveTo(pad.left, y);
    ctx.lineTo(w - pad.right, y);
    ctx.stroke();

    const tickVal = (maxVal * (1 - i / 4)).toFixed(2);
    ctx.fillText(tickVal, 6, y + 4);
  }

  const bins = (histData.Y || []).length || 32;
  [0, 8, 16, 24, bins - 1].forEach((b) => {
    const x = pad.left + (b / (bins - 1)) * plotW;
    ctx.fillText(String(b), x - 5, h - 8);
  });

  channels.forEach(({ key, color }) => {
    const values = histData[key] || [];
    if (!values.length) return;
    ctx.beginPath();
    ctx.strokeStyle = color;
    ctx.lineWidth = 2.4;
    values.forEach((v, idx) => {
      const x = pad.left + (idx / (values.length - 1)) * plotW;
      const y = pad.top + plotH - (v / maxVal) * plotH;
      if (idx === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();
  });
}

dropzone.addEventListener("click", () => fileInput.click());
dropzone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropzone.classList.add("dragover");
});
dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropzone.classList.remove("dragover");
  if (e.dataTransfer.files.length > 0) {
    selectFile(e.dataTransfer.files[0]);
  }
});
fileInput.addEventListener("change", () => {
  if (fileInput.files.length > 0) {
    selectFile(fileInput.files[0]);
  }
});
clearInputBtn.addEventListener("click", clearSelection);
morphSelect.addEventListener("change", updateConfigHint);
kernelSelect.addEventListener("change", updateConfigHint);
predictBtn.addEventListener("click", runPrediction);

initTheme();
loadModelInfo();
loadSamples();
updateConfigHint();

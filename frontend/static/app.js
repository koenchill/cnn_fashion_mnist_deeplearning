const apiBase = (
  document.querySelector('meta[name="api-base"]')?.getAttribute("content") || "/api"
).replace(/\/$/, "");

const fileInput = document.getElementById("file-input");
const dropLabel = document.getElementById("drop-label");
const preview = document.getElementById("preview");
const predictBtn = document.getElementById("predict");
const statusEl = document.getElementById("status");
const resultEl = document.getElementById("result");
const resultLabel = document.getElementById("result-label");
const resultMeta = document.getElementById("result-meta");

let selectedFile = null;

function setStatus(message) {
  if (statusEl) statusEl.textContent = message || "";
}

function formatDetail(detail) {
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail) && detail.length) {
    const first = detail[0];
    if (typeof first === "string") return first;
    if (first && typeof first.msg === "string") return first.msg;
  }
  return "";
}

function drawPreview(file) {
  const url = URL.createObjectURL(file);
  const img = new Image();
  img.onload = () => {
    const ctx = preview.getContext("2d");
    if (!ctx) {
      URL.revokeObjectURL(url);
      setStatus("Preview is unavailable in this browser.");
      return;
    }
    ctx.fillStyle = "#efe4d6";
    ctx.fillRect(0, 0, preview.width, preview.height);
    ctx.drawImage(img, 0, 0, preview.width, preview.height);
    URL.revokeObjectURL(url);
  };
  img.onerror = () => {
    URL.revokeObjectURL(url);
    selectedFile = null;
    predictBtn.disabled = true;
    setStatus("Could not preview that file.");
  };
  img.src = url;
}

const allowedTypes = new Set(["image/png", "image/jpeg", "image/webp"]);

function onFile(file) {
  if (!file || !allowedTypes.has(file.type)) {
    setStatus("Choose a PNG, JPEG, or WebP image.");
    return;
  }
  selectedFile = file;
  dropLabel.textContent = file.name;
  predictBtn.disabled = false;
  resultEl.hidden = true;
  setStatus("");
  drawPreview(file);
}

fileInput.addEventListener("change", (event) => {
  onFile(event.target.files[0]);
});

document.querySelector(".drop").addEventListener("dragover", (event) => {
  event.preventDefault();
});

document.querySelector(".drop").addEventListener("drop", (event) => {
  event.preventDefault();
  onFile(event.dataTransfer.files[0]);
});

predictBtn.addEventListener("click", async () => {
  if (!selectedFile) return;
  predictBtn.disabled = true;
  setStatus("Finding your piece…");
  resultEl.hidden = true;

  const body = new FormData();
  body.append("file", selectedFile, selectedFile.name);

  try {
    const response = await fetch(`${apiBase}/predict`, {
      method: "POST",
      body,
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(formatDetail(payload.detail) || `Request failed (${response.status})`);
    }
    if (typeof payload.prediction !== "string" || typeof payload.class_id !== "number") {
      throw new Error("Backend returned an incomplete prediction.");
    }
    const percent = Math.round((payload.confidence ?? 0) * 1000) / 10;
    resultLabel.textContent = payload.prediction;
    resultMeta.textContent = `${percent}% sure`;
    resultEl.hidden = false;
    document.querySelectorAll(".classes li").forEach((item) => {
      item.classList.toggle("is-match", item.dataset.label === payload.prediction);
    });
    setStatus("");
  } catch (error) {
    setStatus(error.message || "Prediction failed.");
  } finally {
    predictBtn.disabled = false;
  }
});

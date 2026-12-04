import {
  renderReportCard,
  updateReportPortrait,
} from "./components/reportCard.js";

const ALLOWED_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);
const MAX_FILE_BYTES = 10 * 1024 * 1024;
const THEME_STORAGE_KEY = "theme";
const LOADING_STAGES = [
  { label: "Analyzing facial lighting & skin undertone...", progress: 34 },
  { label: "Matching natural hair, eyes & contrast...", progress: 68 },
  { label: "Building your custom seasonal palette...", progress: 100 },
];

const form = document.getElementById("analysis-form");
const analyzeBtn = document.getElementById("analyze-btn");
const statusMessage = document.getElementById("status-message");
const validationAlert = document.getElementById("validation-alert");
const validationAlertMessage = document.getElementById("validation-alert-message");
const tryAnotherPhotoBtn = document.getElementById("try-another-photo-btn");
const toggleGuides = document.getElementById("toggle-center-guides");
const loadingPanel = document.getElementById("loading-panel");
const loadingActiveLabel = document.getElementById("loading-active-label");
const loadingProgressBar = document.getElementById("loading-progress-bar");
const loadingStepEls = Array.from(document.querySelectorAll("#loading-steps .loading-step"));

const modeUploadTab = document.getElementById("mode-upload-tab");
const modeCameraTab = document.getElementById("mode-camera-tab");
const openCameraBtn = document.getElementById("open-camera-btn");
const cameraPanel = document.getElementById("camera-panel");
const cameraVideo = document.getElementById("camera-video");
const cameraStatusBadge = document.getElementById("camera-status-badge");
const capturePhotoBtn = document.getElementById("capture-photo-btn");
const cancelCameraBtn = document.getElementById("cancel-camera-btn");

const resultsDashboard = document.getElementById("results-dashboard");
const navDossierLink = document.getElementById("nav-dossier-link");
const reportCardEl = document.getElementById("report-card");
const downloadReportBtn = document.getElementById("download-report-btn");
const startNewAnalysisBtn = document.getElementById("start-new-analysis-btn");
const exportStatusEl = document.getElementById("export-status");

let activeSeasonLabel = "Report";
let activeCameraStream = null;

function getCurrentTheme() {
  const docTheme = document.documentElement.getAttribute("data-theme");
  const bodyTheme = document.body?.getAttribute("data-theme");
  return docTheme === "dark" || bodyTheme === "dark" ? "dark" : "light";
}

function applyTheme(theme, persist = true) {
  const normalized = theme === "dark" ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", normalized);
  if (document.body) {
    document.body.setAttribute("data-theme", normalized);
  }

  const isDark = normalized === "dark";
  const toggleBtn = document.getElementById("theme-toggle") || document.querySelector(".theme-toggle-btn");
  const actionLabel = isDark ? "Switch to Light Mode" : "Switch to Dark Mode";

  if (toggleBtn) {
    toggleBtn.setAttribute("aria-pressed", String(isDark));
    toggleBtn.setAttribute("aria-label", actionLabel);
    toggleBtn.setAttribute("title", actionLabel);
  }

  if (persist) {
    try {
      localStorage.setItem(THEME_STORAGE_KEY, normalized);
    } catch {
      // Ignore storage failures in restricted contexts
    }
  }
}

function setupThemeToggle() {
  let initialTheme = getCurrentTheme();
  try {
    const saved = localStorage.getItem(THEME_STORAGE_KEY) || localStorage.getItem("chromatone-theme");
    if (saved === "dark" || saved === "light") {
      initialTheme = saved;
    }
  } catch {
    // Ignore storage read failures
  }

  applyTheme(initialTheme, false);
}

// Event delegation on document ensures theme toggle fires regardless of script/DOM timing
document.addEventListener("click", (event) => {
  const toggleTrigger = event.target?.closest?.("#theme-toggle, #theme-toggle-btn, .theme-toggle-btn");
  if (!toggleTrigger) return;
  event.preventDefault();
  const nextTheme = getCurrentTheme() === "dark" ? "light" : "dark";
  applyTheme(nextTheme, true);
});

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", setupThemeToggle);
} else {
  setupThemeToggle();
}

function setStatus(message, isError = false) {
  statusMessage.textContent = message;
  statusMessage.style.color = isError ? "var(--danger)" : "var(--muted)";
}

function showValidationAlert(message) {
  if (!validationAlert || !validationAlertMessage) return;
  validationAlertMessage.textContent = message;
  validationAlert.classList.remove("is-hidden");
}

function hideValidationAlert() {
  if (!validationAlert || !validationAlertMessage) return;
  validationAlertMessage.textContent = "";
  validationAlert.classList.add("is-hidden");
}

function showResultsDashboard() {
  resultsDashboard?.classList.remove("is-hidden");
  resultsDashboard?.setAttribute("aria-hidden", "false");
  navDossierLink?.classList.remove("is-hidden");
}

function hideResultsDashboard() {
  resultsDashboard?.classList.add("is-hidden");
  resultsDashboard?.setAttribute("aria-hidden", "true");
  navDossierLink?.classList.add("is-hidden");
  updateReportPortrait(null);
  activeSeasonLabel = "Report";
}

function stopCameraStream() {
  if (activeCameraStream) {
    activeCameraStream.getTracks().forEach((track) => track.stop());
    activeCameraStream = null;
  }
  if (cameraVideo) {
    cameraVideo.srcObject = null;
  }
}

function setModeTabs(mode) {
  const isCamera = mode === "camera";
  modeUploadTab?.classList.toggle("is-active", !isCamera);
  modeUploadTab?.setAttribute("aria-selected", String(!isCamera));
  modeCameraTab?.classList.toggle("is-active", isCamera);
  modeCameraTab?.setAttribute("aria-selected", String(isCamera));
}

function createSelfieSlot() {
  const dropzone = document.getElementById("selfie-dropzone");
  const input = document.getElementById("selfie-input");
  const previewCard = document.getElementById("selfie-preview-card");
  const previewFrame = document.getElementById("selfie-preview-frame");
  const previewImg = document.getElementById("selfie-preview-img");
  const zoomInput = document.getElementById("selfie-zoom");
  const recenterBtn = document.getElementById("selfie-recenter-btn");
  const removeBtn = document.getElementById("remove-selfie-btn");
  const checkBadge = document.getElementById("selfie-check-badge");

  const state = {
    file: null,
    objectUrl: null,
    zoom: 1,
    x: 0,
    y: 0,
  };

  function updateAnalyzeState() {
    analyzeBtn.disabled = !state.file;
  }

  function applyTransform() {
    previewImg.style.setProperty("--img-zoom", String(state.zoom));
    previewImg.style.setProperty("--img-x", `${state.x}px`);
    previewImg.style.setProperty("--img-y", `${state.y}px`);
  }

  function resetFraming() {
    state.zoom = 1;
    state.x = 0;
    state.y = 0;
    zoomInput.value = "1";
    applyTransform();
  }

  function clearFile() {
    stopCameraStream();
    cameraPanel?.classList.add("is-hidden");
    setModeTabs("upload");

    if (state.objectUrl) {
      URL.revokeObjectURL(state.objectUrl);
      state.objectUrl = null;
    }
    state.file = null;
    input.value = "";
    previewImg.removeAttribute("src");
    previewCard.classList.add("is-hidden");
    dropzone.classList.remove("is-hidden");
    resetFraming();
    updateAnalyzeState();
    hideResultsDashboard();
    hideValidationAlert();
  }

  function loadFile(file, sourceLabel = "uploaded") {
    if (!file) return;

    if (!ALLOWED_TYPES.has(file.type)) {
      setStatus("Please upload a JPG, PNG, or WebP image.", true);
      return;
    }

    if (file.size > MAX_FILE_BYTES) {
      setStatus("Image exceeds the 10 MB size limit.", true);
      return;
    }

    stopCameraStream();
    cameraPanel?.classList.add("is-hidden");
    setModeTabs("upload");
    hideResultsDashboard();
    hideValidationAlert();

    if (state.objectUrl) {
      URL.revokeObjectURL(state.objectUrl);
    }

    state.file = file;
    state.objectUrl = URL.createObjectURL(file);
    resetFraming();

    previewImg.onload = () => {
      const { naturalWidth, naturalHeight } = previewImg;
      if (naturalWidth < 360 || naturalHeight < 360) {
        checkBadge.textContent = "Low Res — Use Clearer Photo";
      } else if (naturalWidth > naturalHeight * 1.15) {
        checkBadge.textContent = "Wide Crop — Drag to Center";
      } else {
        checkBadge.textContent = sourceLabel === "camera" ? "Live Selfie Captured" : "Centered & Clear";
      }
    };

    previewImg.src = state.objectUrl;
    dropzone.classList.add("is-hidden");
    previewCard.classList.remove("is-hidden");

    updateAnalyzeState();
    setStatus("Selfie ready. Click Analyze My Colors & Style to generate your personalized report.");
  }

  dropzone.addEventListener("click", (event) => {
    if (event.target.closest("#open-camera-btn")) return;
    input.click();
  });

  dropzone.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      input.click();
    }
  });

  dropzone.addEventListener("dragover", (event) => {
    event.preventDefault();
    dropzone.classList.add("is-dragover");
  });

  dropzone.addEventListener("dragleave", () => {
    dropzone.classList.remove("is-dragover");
  });

  dropzone.addEventListener("drop", (event) => {
    event.preventDefault();
    dropzone.classList.remove("is-dragover");
    const [droppedFile] = event.dataTransfer.files;
    loadFile(droppedFile);
  });

  input.addEventListener("change", (event) => {
    const [selectedFile] = event.target.files;
    loadFile(selectedFile);
  });

  zoomInput.addEventListener("input", () => {
    state.zoom = Number(zoomInput.value);
    applyTransform();
  });

  recenterBtn.addEventListener("click", resetFraming);
  removeBtn.addEventListener("click", () => {
    clearFile();
    setStatus("Upload or capture a front-facing selfie to begin.");
  });

  // Pointer drag-to-pan for crop & center check
  let isDragging = false;
  let startX = 0;
  let startY = 0;
  let originX = 0;
  let originY = 0;

  previewFrame.addEventListener("pointerdown", (event) => {
    isDragging = true;
    startX = event.clientX;
    startY = event.clientY;
    originX = state.x;
    originY = state.y;
    previewFrame.setPointerCapture(event.pointerId);
  });

  previewFrame.addEventListener("pointermove", (event) => {
    if (!isDragging) return;
    const maxOffset = 90;
    state.x = Math.max(-maxOffset, Math.min(maxOffset, originX + (event.clientX - startX)));
    state.y = Math.max(-maxOffset, Math.min(maxOffset, originY + (event.clientY - startY)));
    applyTransform();
  });

  const endDrag = () => {
    isDragging = false;
  };
  previewFrame.addEventListener("pointerup", endDrag);
  previewFrame.addEventListener("pointercancel", endDrag);

  state.loadFile = loadFile;
  state.clear = clearFile;
  state.showCurrentOrDropzone = () => {
    cameraPanel?.classList.add("is-hidden");
    if (state.file) {
      previewCard.classList.remove("is-hidden");
      dropzone.classList.add("is-hidden");
    } else {
      previewCard.classList.add("is-hidden");
      dropzone.classList.remove("is-hidden");
    }
  };

  return state;
}

const selfieSlot = createSelfieSlot();

async function openLiveCamera() {
  if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== "function") {
    setStatus("Camera capture is not supported in this browser. Please upload a photo instead.", true);
    return;
  }

  stopCameraStream();
  setModeTabs("camera");
  document.getElementById("selfie-dropzone")?.classList.add("is-hidden");
  document.getElementById("selfie-preview-card")?.classList.add("is-hidden");
  cameraPanel?.classList.remove("is-hidden");
  if (cameraStatusBadge) cameraStatusBadge.textContent = "Starting Camera...";
  capturePhotoBtn.disabled = true;

  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: {
        facingMode: "user",
        width: { ideal: 1280 },
        height: { ideal: 1600 },
      },
      audio: false,
    });

    activeCameraStream = stream;
    cameraVideo.srcObject = stream;
    await cameraVideo.play();
    capturePhotoBtn.disabled = false;
    if (cameraStatusBadge) cameraStatusBadge.textContent = "Camera Live";
    setStatus("Center your face in natural light and click Capture Photo.");
  } catch (error) {
    console.error("Camera initialization failed:", error);
    stopCameraStream();
    setModeTabs("upload");
    selfieSlot.showCurrentOrDropzone();
    const message =
      error?.name === "NotAllowedError"
        ? "Camera permission was denied. Allow camera access or upload a selfie file."
        : "Unable to access camera. Check that a webcam is connected or upload a selfie file.";
    setStatus(message, true);
  }
}

function switchToUploadMode() {
  stopCameraStream();
  setModeTabs("upload");
  selfieSlot.showCurrentOrDropzone();
  setStatus(
    selfieSlot.file
      ? "Selfie ready. Click Analyze My Colors & Style to generate your personalized report."
      : "Upload or capture a front-facing selfie to begin."
  );
}

function captureCameraFrame() {
  if (!cameraVideo || !cameraVideo.videoWidth || !cameraVideo.videoHeight) {
    setStatus("Camera frame is not ready yet. Please wait a moment and try again.", true);
    return;
  }

  const width = cameraVideo.videoWidth;
  const height = cameraVideo.videoHeight;
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;

  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  // Match the mirrored live selfie preview
  ctx.translate(width, 0);
  ctx.scale(-1, 1);
  ctx.drawImage(cameraVideo, 0, 0, width, height);

  stopCameraStream();

  canvas.toBlob(
    (blob) => {
      if (!blob) {
        setStatus("Failed to capture photo from camera. Please try again.", true);
        switchToUploadMode();
        return;
      }
      const capturedFile = new File([blob], "live-selfie.jpg", {
        type: "image/jpeg",
        lastModified: Date.now(),
      });
      selfieSlot.loadFile(capturedFile, "camera");
    },
    "image/jpeg",
    0.92
  );
}

openCameraBtn?.addEventListener("click", (event) => {
  event.stopPropagation();
  openLiveCamera();
});
modeCameraTab?.addEventListener("click", openLiveCamera);
modeUploadTab?.addEventListener("click", switchToUploadMode);
cancelCameraBtn?.addEventListener("click", switchToUploadMode);
capturePhotoBtn?.addEventListener("click", captureCameraFrame);
window.addEventListener("beforeunload", stopCameraStream);

toggleGuides.addEventListener("change", () => {
  form.classList.toggle("guides-hidden", !toggleGuides.checked);
});

function setLoadingStage(stageIndex) {
  const stage = LOADING_STAGES[stageIndex];
  loadingActiveLabel.textContent = stage.label;
  loadingProgressBar.style.width = `${stage.progress}%`;

  loadingStepEls.forEach((stepEl, idx) => {
    stepEl.classList.toggle("is-done", idx < stageIndex);
    stepEl.classList.toggle("is-active", idx === stageIndex);
  });
}

function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function runMultiStepLoader(apiPromise) {
  loadingPanel.classList.remove("is-hidden");

  const safeApiPromise = apiPromise.then(
    (data) => ({ ok: true, data }),
    (error) => ({ ok: false, error })
  );

  for (let i = 0; i < LOADING_STAGES.length; i += 1) {
    setLoadingStage(i);
    await wait(650);
  }

  const outcome = await safeApiPromise;
  if (!outcome.ok) {
    throw outcome.error;
  }

  loadingStepEls.forEach((stepEl) => {
    stepEl.classList.remove("is-active");
    stepEl.classList.add("is-done");
  });
  await wait(220);
  return outcome.data;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!selfieSlot.file) return;

  analyzeBtn.disabled = true;
  analyzeBtn.querySelector(".btn-label").textContent = "Analyzing...";
  setStatus("Analyzing your selfie with Vision AI...");
  hideResultsDashboard();
  hideValidationAlert();

  const formData = new FormData();
  formData.append("file", selfieSlot.file);

  const apiRequest = fetch("/api/analyze", {
    method: "POST",
    body: formData,
  }).then(async (response) => {
    if (!response.ok) {
      let errBody = {};
      try {
        errBody = await response.json();
      } catch {
        errBody = {};
      }
      const message = errBody.error || errBody.detail || "Analysis request failed.";
      const err = new Error(message);
      err.isValidationError = response.status === 400;
      throw err;
    }
    return response.json();
  });

  try {
    const result = await runMultiStepLoader(apiRequest);
    renderReportCard(result, {
      portraitUrl: selfieSlot.objectUrl || null,
      isSample: false,
    });
    activeSeasonLabel = result.season || "Report";
    hideValidationAlert();
    showResultsDashboard();
    setStatus(`Analysis complete: ${result.season}`);
    resultsDashboard?.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    hideResultsDashboard();
    if (error.isValidationError) {
      showValidationAlert(error.message);
      setStatus("Please try another well-lit, front-facing selfie.", true);
    } else {
      setStatus(error.message, true);
    }
  } finally {
    loadingPanel.classList.add("is-hidden");
    loadingProgressBar.style.width = "0%";
    analyzeBtn.querySelector(".btn-label").textContent = "Analyze My Colors & Style";
    analyzeBtn.disabled = !selfieSlot.file;
  }
});

function setExportStatus(message, isError = false) {
  if (!exportStatusEl) return;
  exportStatusEl.textContent = message;
  exportStatusEl.style.color = isError ? "var(--danger)" : "var(--muted)";
}

function triggerDownloadUrl(url, filename) {
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
}

async function exportReportAsPng() {
  if (!reportCardEl || !downloadReportBtn) return;

  if (typeof window.html2canvas !== "function") {
    setExportStatus(
      "PNG export library (html2canvas) failed to load. Check your network connection and retry.",
      true
    );
    return;
  }

  const labelEl = downloadReportBtn.querySelector("span");
  const originalLabel = labelEl ? labelEl.textContent : "";

  downloadReportBtn.disabled = true;
  if (labelEl) labelEl.textContent = "Generating High-Res PNG...";
  setExportStatus("Rendering 2x high-DPI infographic card...");

  try {
    if (document.fonts?.ready) {
      await document.fonts.ready;
    }

    const activeTheme = getCurrentTheme();
    const isDark = activeTheme === "dark";
    const exportBackground = isDark ? "#131A2A" : "#FFFFFF";

    const canvas = await window.html2canvas(reportCardEl, {
      scale: 2,
      useCORS: true,
      allowTaint: false,
      backgroundColor: exportBackground,
      logging: false,
      scrollX: 0,
      scrollY: -window.scrollY,
      onclone: (clonedDoc) => {
        clonedDoc.documentElement.setAttribute("data-theme", activeTheme);
        if (clonedDoc.body) {
          clonedDoc.body.setAttribute("data-theme", activeTheme);
        }
        const clonedCard = clonedDoc.getElementById("report-card");
        if (clonedCard) {
          clonedCard.style.backgroundColor = exportBackground;
          clonedCard.style.boxShadow = "none";
        }
      },
    });

    const slug = String(activeSeasonLabel || "report")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "");
    const filename = `personal-color-analysis-${slug || "report"}.png`;

    await new Promise((resolve) => {
      if (typeof canvas.toBlob === "function") {
        canvas.toBlob(
          (blob) => {
            if (blob) {
              const blobUrl = URL.createObjectURL(blob);
              triggerDownloadUrl(blobUrl, filename);
              setTimeout(() => URL.revokeObjectURL(blobUrl), 2000);
            } else {
              triggerDownloadUrl(canvas.toDataURL("image/png"), filename);
            }
            resolve();
          },
          "image/png",
          1.0
        );
      } else {
        triggerDownloadUrl(canvas.toDataURL("image/png"), filename);
        resolve();
      }
    });

    setExportStatus(`Downloaded ${filename} (2x HD PNG). Ready for Instagram or WhatsApp!`);
  } catch (error) {
    console.error("PNG export failed:", error);
    setExportStatus("Could not export PNG. Please ensure all images loaded cleanly and retry.", true);
  } finally {
    downloadReportBtn.disabled = false;
    if (labelEl) labelEl.textContent = originalLabel;
  }
}

function resetAnalysisSession() {
  selfieSlot.clear();
  hideResultsDashboard();
  hideValidationAlert();
  setStatus("Upload or capture a front-facing selfie to begin.");
  setExportStatus("High-resolution 2× PNG ready for Instagram or WhatsApp.");
  document.getElementById("upload-studio")?.scrollIntoView({ behavior: "smooth", block: "start" });
}

tryAnotherPhotoBtn?.addEventListener("click", () => {
  selfieSlot.clear();
  hideValidationAlert();
  setStatus("Upload or capture a well-lit, front-facing selfie.");
  document.getElementById("selfie-dropzone")?.focus();
});

downloadReportBtn?.addEventListener("click", exportReportAsPng);
startNewAnalysisBtn?.addEventListener("click", resetAnalysisSession);

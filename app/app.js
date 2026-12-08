const API_ENDPOINT = 'http://localhost:8000/predict';

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function formatFileSize(bytes) {
  if (bytes < 1024 * 1024) {
    return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function fileToCompressedDataUrl(file, maxDim = 900) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error('Failed to read image file'));
    reader.onload = () => {
      const img = new Image();
      img.onerror = () => resolve(reader.result);
      img.onload = () => {
        let { width, height } = img;
        if (width > maxDim || height > maxDim) {
          const ratio = Math.min(maxDim / width, maxDim / height);
          width = Math.round(width * ratio);
          height = Math.round(height * ratio);
        }
        const canvas = document.createElement('canvas');
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(img, 0, 0, width, height);
        resolve(canvas.toDataURL('image/jpeg', 0.88));
      };
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  });
}

function dataUrlToBlob(dataUrl) {
  const [header, base64] = dataUrl.split(',');
  const mime = header.match(/:(.*?);/)[1];
  const bin = atob(base64);
  const arr = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) {
    arr[i] = bin.charCodeAt(i);
  }
  return new Blob([arr], { type: mime });
}

// ==================== PAGE: HOME ====================
function initHomePage() {
  const sampleCard = document.getElementById('heroSampleCard');
  const sampleName = document.getElementById('heroSampleName');
  const sampleConf = document.getElementById('heroSampleConf');
  const sampleBadge = document.getElementById('heroSampleBadge');
  const sampleBar = document.getElementById('heroSampleBar');
  const dots = document.querySelectorAll('.sample-dot');

  const featuredSamples = [
    { id: 'bkl', conf: 87 },
    { id: 'nv', conf: 91 },
    { id: 'akiec', conf: 78 }
  ];

  let idx = 0;
  let paused = false;

  function renderSampleCard(index) {
    const item = featuredSamples[index];
    const cond = SKIN_CONDITIONS[item.id];
    sampleCard.href = `results.html?sample=${item.id}&conf=${item.conf}`;
    sampleName.textContent = cond.shortName;
    sampleConf.textContent = `${item.conf}% confidence`;
    sampleBadge.textContent = cond.riskLevel;
    sampleBadge.className = cond.riskBadgeClass;
    if (sampleBar) sampleBar.style.width = `${item.conf}%`;
    dots.forEach((d, i) => d.classList.toggle('active', i === index));
  }

  dots.forEach((dot) => {
    dot.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      idx = Number(dot.dataset.sampleIdx);
      renderSampleCard(idx);
    });
  });

  sampleCard.addEventListener('mouseenter', () => { paused = true; });
  sampleCard.addEventListener('mouseleave', () => { paused = false; });

  setInterval(() => {
    if (paused) return;
    idx = (idx + 1) % featuredSamples.length;
    renderSampleCard(idx);
  }, 4000);

  // Cursor-reactive spotlight inside Hero card
  const heroCard = document.querySelector('.hero-card');
  if (heroCard) {
    heroCard.addEventListener('mousemove', (e) => {
      const rect = heroCard.getBoundingClientRect();
      heroCard.style.setProperty('--mx', `${e.clientX - rect.left}px`);
      heroCard.style.setProperty('--my', `${e.clientY - rect.top}px`);
    });
  }

  // Subtle 3D tilt & click-to-upload on oval cards
  document.querySelectorAll('.step-oval-card').forEach((card) => {
    card.addEventListener('mousemove', (e) => {
      const rect = card.getBoundingClientRect();
      const x = (e.clientX - rect.left) / rect.width - 0.5;
      const y = (e.clientY - rect.top) / rect.height - 0.5;
      card.style.transform = `perspective(700px) rotateY(${x * 8}deg) rotateX(${-y * 8}deg) translateY(-6px) scale(1.02)`;
    });

    card.addEventListener('mouseleave', () => {
      card.style.transform = '';
    });

    card.addEventListener('click', () => {
      window.location.href = 'upload.html';
    });
  });
}

// ==================== PAGE: UPLOAD ====================
async function loadAssetSampleFile(assetPath, filename) {
  const response = await fetch(encodeURI(assetPath));
  if (!response.ok) throw new Error(`Failed to load sample image: ${assetPath}`);
  const blob = await response.blob();
  return new File([blob], filename, { type: blob.type || 'image/jpeg' });
}

function initUploadPage() {
  const dropzone = document.getElementById('dropzone');
  const dropzoneEmpty = document.getElementById('dropzoneEmpty');
  const dropzonePreview = document.getElementById('dropzonePreview');
  const changePhotoBtn = document.getElementById('changePhotoBtn');
  const fileInput = document.getElementById('fileInput');
  const cameraFallbackInput = document.getElementById('cameraFallbackInput');
  const takePhotoBtn = document.getElementById('takePhotoBtn');
  const chooseGalleryBtn = document.getElementById('chooseGalleryBtn');
  const selectedThumb = document.getElementById('selectedThumb');
  const selectedFileName = document.getElementById('selectedFileName');
  const selectedFileSize = document.getElementById('selectedFileSize');
  const removeFileBtn = document.getElementById('removeFileBtn');
  const consentCheckbox = document.getElementById('consentCheckbox');
  const analyzeNowBtn = document.getElementById('analyzeNowBtn');
  const analyzeHelperText = document.getElementById('analyzeHelperText');
  const qualityPills = document.querySelectorAll('[data-quality-pill]');
  const quickSampleBtns = document.querySelectorAll('.btn-quick-sample');

  const cameraModal = document.getElementById('cameraModal');
  const cameraVideo = document.getElementById('cameraVideo');
  const cameraCanvas = document.getElementById('cameraCanvas');
  const closeCameraBtn = document.getElementById('closeCameraBtn');
  const cancelCameraBtn = document.getElementById('cancelCameraBtn');
  const capturePhotoBtn = document.getElementById('capturePhotoBtn');

  let selectedFile = null;
  let selectedPreviewUrl = null;
  let cameraStream = null;

  const tipItems = document.querySelectorAll('.tip-item[data-tip-index]');

  function toggleQualityPill(pill, forceState) {
    const label = pill.dataset.label || pill.textContent.replace(/^✓\s*/, '').trim();
    pill.dataset.label = label;
    const next = typeof forceState === 'boolean' ? forceState : !pill.classList.contains('checked');
    pill.classList.toggle('checked', next);
    pill.textContent = next ? `✓ ${label}` : label;

    const pillIndex = Array.from(qualityPills).indexOf(pill);
    if (tipItems[pillIndex]) {
      tipItems[pillIndex].classList.toggle('active', next);
    }
  }

  qualityPills.forEach((pill) => {
    pill.dataset.label = pill.textContent.trim();
    pill.addEventListener('click', () => toggleQualityPill(pill));
  });

  function updateAnalyzeButtonState() {
    const hasFile = Boolean(selectedFile);
    const hasConsent = consentCheckbox.checked;
    analyzeNowBtn.disabled = !(hasFile && hasConsent);

    if (!hasFile && !hasConsent) {
      analyzeHelperText.textContent = 'Upload a photo and check the consent box to enable analysis.';
    } else if (!hasFile) {
      analyzeHelperText.textContent = 'Please upload a photo to enable analysis.';
    } else if (!hasConsent) {
      analyzeHelperText.textContent = 'Check the consent box to enable analysis.';
    } else {
      analyzeHelperText.textContent = 'Ready for AI analysis.';
    }
  }

  function handleFileSelected(file, activeSampleBtn = null) {
    if (!file) return;
    if (file.size > 10 * 1024 * 1024) {
      alert('File size exceeds 10 MB. Please choose a smaller image.');
      return;
    }

    if (selectedPreviewUrl) URL.revokeObjectURL(selectedPreviewUrl);
    selectedFile = file;
    selectedPreviewUrl = URL.createObjectURL(file);

    selectedThumb.src = selectedPreviewUrl;
    selectedFileName.textContent = file.name || 'skin-photo.jpg';
    selectedFileSize.textContent = `Photo selected · ${formatFileSize(file.size)}`;

    dropzone.classList.add('has-file');
    dropzoneEmpty.classList.add('hidden');
    dropzonePreview.classList.remove('hidden');

    quickSampleBtns.forEach((b) => b.classList.toggle('active', b === activeSampleBtn));
    qualityPills.forEach((p) => toggleQualityPill(p, true));
    updateAnalyzeButtonState();
  }

  function clearSelectedFile() {
    if (selectedPreviewUrl) URL.revokeObjectURL(selectedPreviewUrl);
    selectedFile = null;
    selectedPreviewUrl = null;
    fileInput.value = '';
    cameraFallbackInput.value = '';

    dropzone.classList.remove('has-file');
    dropzonePreview.classList.add('hidden');
    dropzoneEmpty.classList.remove('hidden');

    quickSampleBtns.forEach((b) => b.classList.remove('active'));
    qualityPills.forEach((p) => toggleQualityPill(p, false));
    updateAnalyzeButtonState();
  }

  quickSampleBtns.forEach((btn) => {
    btn.addEventListener('click', async () => {
      try {
        const sampleFile = await loadAssetSampleFile(
          btn.dataset.samplePath,
          btn.dataset.sampleFile
        );
        handleFileSelected(sampleFile, btn);
      } catch (err) {
        alert('Could not load sample image from Assets folder.');
      }
    });
  });

  if (changePhotoBtn) {
    changePhotoBtn.addEventListener('click', () => fileInput.click());
  }

  chooseGalleryBtn.addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', (e) => handleFileSelected(e.target.files[0]));
  cameraFallbackInput.addEventListener('change', (e) => handleFileSelected(e.target.files[0]));
  removeFileBtn.addEventListener('click', clearSelectedFile);
  consentCheckbox.addEventListener('change', updateAnalyzeButtonState);

  ['dragenter', 'dragover'].forEach((evt) => {
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.add('dragover');
    });
  });

  ['dragleave', 'drop'].forEach((evt) => {
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.remove('dragover');
    });
  });

  dropzone.addEventListener('drop', (e) => {
    const file = e.dataTransfer.files[0];
    if (file && file.type.startsWith('image/')) {
      handleFileSelected(file);
    }
  });

  function stopCameraStream() {
    if (cameraStream) {
      cameraStream.getTracks().forEach((t) => t.stop());
      cameraStream = null;
    }
    cameraVideo.srcObject = null;
  }

  function closeCameraModal() {
    stopCameraStream();
    cameraModal.classList.add('hidden');
  }

  takePhotoBtn.addEventListener('click', async () => {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      cameraFallbackInput.click();
      return;
    }

    try {
      cameraStream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment' }
      });
      cameraVideo.srcObject = cameraStream;
      cameraModal.classList.remove('hidden');
    } catch (err) {
      cameraFallbackInput.click();
    }
  });

  closeCameraBtn.addEventListener('click', closeCameraModal);
  cancelCameraBtn.addEventListener('click', closeCameraModal);

  capturePhotoBtn.addEventListener('click', () => {
    const width = cameraVideo.videoWidth || 640;
    const height = cameraVideo.videoHeight || 480;
    cameraCanvas.width = width;
    cameraCanvas.height = height;
    const ctx = cameraCanvas.getContext('2d');
    ctx.drawImage(cameraVideo, 0, 0, width, height);

    cameraCanvas.toBlob(
      (blob) => {
        if (blob) {
          const capturedFile = new File([blob], `camera-lesion-${Date.now()}.jpg`, {
            type: 'image/jpeg'
          });
          handleFileSelected(capturedFile);
        }
        closeCameraModal();
      },
      'image/jpeg',
      0.92
    );
  });

  analyzeNowBtn.addEventListener('click', async () => {
    if (!selectedFile || !consentCheckbox.checked) return;
    analyzeNowBtn.disabled = true;
    analyzeNowBtn.textContent = 'Preparing...';

    try {
      const imageDataUrl = await fileToCompressedDataUrl(selectedFile);
      sessionStorage.setItem(
        STORAGE_KEYS.PENDING_UPLOAD,
        JSON.stringify({
          imageDataUrl,
          filename: selectedFile.name || 'skin-photo.jpg',
          fileSize: selectedFile.size
        })
      );
      window.location.href = 'analyzing.html';
    } catch (err) {
      alert('Could not process this image. Please try another photo.');
      analyzeNowBtn.disabled = false;
      analyzeNowBtn.textContent = 'Analyze Now';
    }
  });

  updateAnalyzeButtonState();
}

// ==================== PAGE: ANALYZING ====================
async function classifyPendingUpload(pending) {
  if (API_ENDPOINT) {
    const formData = new FormData();
    formData.append('image', dataUrlToBlob(pending.imageDataUrl), pending.filename);
    const response = await fetch(API_ENDPOINT, { method: 'POST', body: formData });
    if (!response.ok) throw new Error('Classification API request failed');
    const data = await response.json();
    const sorted = [...data.predictions].sort((a, b) => b.confidence - a.confidence);
    return {
      isSample: false,
      imageDataUrl: pending.imageDataUrl,
      filename: pending.filename,
      primaryId: sorted[0].id,
      confidence: Math.round(sorted[0].confidence),
      others: sorted.slice(1, 3).map((p) => ({
        id: p.id,
        confidence: Math.round(p.confidence)
      }))
    };
  }

  // Named quick samples map predictably; uploaded photos use deterministic hash across all 7 diseases
  let primaryId = null;
  let confidence = 87;
  const lowerName = (pending.filename || '').toLowerCase();
  if (lowerName.includes('seborrheic')) {
    primaryId = 'bkl';
    confidence = 87;
  } else if (lowerName.includes('melanoma')) {
    primaryId = 'mel';
    confidence = 82;
  } else {
    const seedStr = `${pending.filename}-${pending.fileSize}`;
    let hash = 0;
    for (let i = 0; i < seedStr.length; i++) {
      hash = (hash * 31 + seedStr.charCodeAt(i)) >>> 0;
    }
    primaryId = CONDITION_ORDER[hash % CONDITION_ORDER.length];
    const isLow = hash % 5 === 0;
    confidence = isLow ? 52 + (hash % 15) : 76 + (hash % 17);
  }

  return {
    isSample: false,
    imageDataUrl: pending.imageDataUrl,
    filename: pending.filename,
    primaryId,
    confidence,
    others: buildRunnerUps(primaryId, confidence)
  };
}

function setStepPillState(el, mode, label) {
  el.classList.remove('done', 'active');
  if (mode === 'done') {
    el.classList.add('done');
    el.innerHTML = `<span class="pill-indicator">✓</span> ${label}`;
  } else if (mode === 'active') {
    el.classList.add('active');
    el.innerHTML = `<span class="pill-indicator">•</span> ${label}`;
  } else {
    el.innerHTML = `<span class="pill-indicator">•</span> ${label}`;
  }
}

async function initAnalyzingPage() {
  const rawPending = sessionStorage.getItem(STORAGE_KEYS.PENDING_UPLOAD);
  if (!rawPending) {
    window.location.replace('upload.html');
    return;
  }

  const pending = JSON.parse(rawPending);
  const stepLighting = document.getElementById('stepLighting');
  const stepFocus = document.getElementById('stepFocus');
  const stepPatterns = document.getElementById('stepPatterns');
  const progressFill = document.getElementById('analyzingProgressFill');
  const analyzingThumb = document.getElementById('analyzingThumb');
  const analyzingFileName = document.getElementById('analyzingFileName');

  analyzingThumb.src = pending.imageDataUrl;
  analyzingFileName.textContent = pending.filename;

  setStepPillState(stepLighting, 'active', 'Checking lighting');
  setStepPillState(stepFocus, 'pending', 'Checking focus');
  setStepPillState(stepPatterns, 'pending', 'Comparing patterns');
  if (progressFill) progressFill.style.width = '28%';

  const predictionPromise = classifyPendingUpload(pending);

  await delay(650);
  setStepPillState(stepLighting, 'done', 'Checking lighting');
  setStepPillState(stepFocus, 'active', 'Checking focus');
  if (progressFill) progressFill.style.width = '64%';

  await delay(650);
  setStepPillState(stepFocus, 'done', 'Checking focus');
  setStepPillState(stepPatterns, 'active', 'Comparing patterns');
  if (progressFill) progressFill.style.width = '92%';

  const [result] = await Promise.all([predictionPromise, delay(750)]);
  if (progressFill) progressFill.style.width = '100%';
  sessionStorage.setItem(STORAGE_KEYS.ANALYSIS_RESULT, JSON.stringify(result));
  window.location.replace('results.html');
}

// ==================== PAGE: RESULTS ====================
function animateConfidenceCounter(el, target) {
  const duration = 700;
  const start = performance.now();
  function frame(now) {
    const progress = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - progress, 3);
    el.textContent = `${Math.round(target * eased)}%`;
    if (progress < 1) requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}

function initResultsPage() {
  const params = new URLSearchParams(window.location.search);
  const sampleId = params.get('sample');
  const sampleConfParam = Number(params.get('conf'));

  let result = null;

  if (sampleId && SKIN_CONDITIONS[sampleId]) {
    const conf = Number.isFinite(sampleConfParam) && sampleConfParam > 0 ? sampleConfParam : 87;
    result = {
      isSample: true,
      imageDataUrl: getSampleImageUrl(sampleId),
      filename: conf < LOW_CONFIDENCE_THRESHOLD ? 'skin-photo-low-res.jpg' : 'skin-photo.jpg',
      primaryId: sampleId,
      confidence: conf,
      others: buildRunnerUps(sampleId, conf)
    };
  } else {
    const rawResult = sessionStorage.getItem(STORAGE_KEYS.ANALYSIS_RESULT);
    if (rawResult) {
      result = JSON.parse(rawResult);
    } else {
      result = {
        isSample: true,
        imageDataUrl: getSampleImageUrl('bkl'),
        filename: 'seborrheic keratosis.webp',
        primaryId: 'bkl',
        confidence: 87,
        others: buildRunnerUps('bkl', 87)
      };
    }
  }

  const resultSubLabel = document.getElementById('resultSubLabel');
  const resultTypeBadge = document.getElementById('resultTypeBadge');
  const resultImageFrame = document.getElementById('resultImageFrame');
  const resultImage = document.getElementById('resultImage');
  const resultZoomHint = document.getElementById('resultZoomHint');
  const resultFilenamePill = document.getElementById('resultFilenamePill');
  const highConfidenceBox = document.getElementById('highConfidenceBox');
  const lowConfidenceBox = document.getElementById('lowConfidenceBox');
  const resultDiseaseTitle = document.getElementById('resultDiseaseTitle');
  const resultRiskBadge = document.getElementById('resultRiskBadge');
  const resultConfidencePercent = document.getElementById('resultConfidencePercent');
  const confidenceTrack = document.getElementById('confidenceTrack');
  const confidenceFill = document.getElementById('confidenceFill');
  const otherConditionsBlock = document.getElementById('otherConditionsBlock');
  const otherConditionsList = document.getElementById('otherConditionsList');
  const tabButtons = document.querySelectorAll('.tab-btn');
  const tabPanelContent = document.getElementById('tabPanelContent');
  const doctorRecText = document.getElementById('doctorRecText');
  const printReportBtn = document.getElementById('printReportBtn');

  const cond = SKIN_CONDITIONS[result.primaryId];
  const isLowConfidence = result.confidence < LOW_CONFIDENCE_THRESHOLD;

  resultSubLabel.textContent = result.isSample ? 'SAMPLE RESULT' : 'ANALYSIS RESULT';
  resultTypeBadge.textContent = result.isSample ? 'EXAMPLE' : 'AI ESTIMATE';

  resultImage.src = result.imageDataUrl;
  resultFilenamePill.textContent = result.filename;

  // Interactive Zoom & Pan on Lesion Image
  if (resultImageFrame) {
    resultImageFrame.addEventListener('click', () => {
      const zoomed = resultImageFrame.classList.toggle('zoomed');
      if (resultZoomHint) {
        resultZoomHint.textContent = zoomed ? 'Click to reset' : 'Click to zoom';
      }
      if (!zoomed) {
        resultImage.style.transformOrigin = 'center center';
      }
    });

    resultImageFrame.addEventListener('mousemove', (e) => {
      if (!resultImageFrame.classList.contains('zoomed')) return;
      const rect = resultImageFrame.getBoundingClientRect();
      const x = ((e.clientX - rect.left) / rect.width) * 100;
      const y = ((e.clientY - rect.top) / rect.height) * 100;
      resultImage.style.transformOrigin = `${x}% ${y}%`;
    });
  }

  highConfidenceBox.classList.toggle('hidden', isLowConfidence);
  lowConfidenceBox.classList.toggle('hidden', !isLowConfidence);

  resultDiseaseTitle.innerHTML = `${cond.namePrefix} <strong>${cond.nameBold}</strong>`;
  resultRiskBadge.textContent = cond.riskLevel;
  resultRiskBadge.className = cond.riskBadgeClass;

  confidenceTrack.setAttribute('aria-valuenow', String(result.confidence));
  animateConfidenceCounter(resultConfidencePercent, result.confidence);
  requestAnimationFrame(() => {
    setTimeout(() => {
      confidenceFill.style.width = `${result.confidence}%`;
    }, 60);
  });

  otherConditionsList.innerHTML = '';
  if (result.others && result.others.length > 0 && !isLowConfidence) {
    otherConditionsBlock.classList.remove('hidden');
    result.others.forEach((item) => {
      const otherCond = SKIN_CONDITIONS[item.id];
      const pill = document.createElement('a');
      pill.href = `results.html?sample=${item.id}&conf=${item.confidence}`;
      pill.className = 'other-cond-pill';
      pill.title = `View details for ${otherCond.fullName}`;
      pill.innerHTML = `
        <span>${otherCond.shortName}</span>
        <span class="other-cond-pct">${item.confidence}%</span>
      `;
      otherConditionsList.appendChild(pill);
    });
  } else {
    otherConditionsBlock.classList.toggle('hidden', isLowConfidence);
  }

  if (isLowConfidence) {
    doctorRecText.textContent =
      'Because the AI analysis shows high uncertainty, it is critical to have this skin area examined by a professional. Early detection of any potential issues is key to effective treatment. A dermatologist can use dermoscopy for a precise evaluation.';
  } else {
    doctorRecText.textContent = cond.doctorRecommendation;
  }

  function setActiveTab(tabKey) {
    tabButtons.forEach((btn) => {
      const isActive = btn.dataset.tab === tabKey;
      btn.classList.toggle('active', isActive);
      btn.setAttribute('aria-selected', String(isActive));
    });

    // Re-trigger subtle entrance animation on tab switch
    tabPanelContent.style.animation = 'none';
    tabPanelContent.offsetHeight;
    tabPanelContent.style.animation = '';

    const source = isLowConfidence && cond.lowConfidence ? cond.lowConfidence : cond;

    if (tabKey === 'description') {
      tabPanelContent.textContent = source.description;
    } else if (tabKey === 'causes') {
      tabPanelContent.textContent = source.causes;
    } else if (tabKey === 'firstSteps') {
      const steps = Array.isArray(source.firstSteps) ? source.firstSteps : [source.firstSteps];
      const ul = document.createElement('ul');
      ul.className = 'first-steps-list';
      steps.forEach((stepText) => {
        const li = document.createElement('li');
        li.textContent = stepText;
        ul.appendChild(li);
      });
      tabPanelContent.innerHTML = '';
      tabPanelContent.appendChild(ul);
    }
  }

  const causesTabBtn = document.querySelector('.tab-btn[data-tab="causes"]');
  if (causesTabBtn) {
    causesTabBtn.textContent = isLowConfidence ? 'Causes (why uncertain)' : 'Causes';
  }

  tabButtons.forEach((btn) => {
    btn.addEventListener('click', () => setActiveTab(btn.dataset.tab));
  });

  if (printReportBtn) {
    printReportBtn.addEventListener('click', () => window.print());
  }

  setActiveTab('description');
}

// ==================== ROUTER INIT ====================
document.addEventListener('DOMContentLoaded', () => {
  const page = document.body.dataset.page;
  if (page === 'home') initHomePage();
  else if (page === 'upload') initUploadPage();
  else if (page === 'analyzing') initAnalyzingPage();
  else if (page === 'results') initResultsPage();
});





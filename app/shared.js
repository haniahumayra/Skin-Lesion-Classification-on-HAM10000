const LOW_CONFIDENCE_THRESHOLD = 70;
const STORAGE_KEYS = {
  PENDING_UPLOAD: 'skincheck_pending_upload',
  ANALYSIS_RESULT: 'skincheck_analysis_result'
};

const SAMPLE_ASSET_MAP = {
  bkl: 'Assets/seborrheic keratosis.webp',
  mel: 'Assets/melanoma.jpg'
};

function getSampleImageUrl(conditionId) {
  return SAMPLE_ASSET_MAP[conditionId] || createSampleLesionDataUrl();
}

function createSampleLesionDataUrl() {
  const svg = `
    <svg xmlns="http://www.w3.org/2000/svg" width="500" height="500" viewBox="0 0 500 500">
      <defs>
        <radialGradient id="skinBg" cx="50%" cy="50%" r="70%">
          <stop offset="0%" stop-color="#f5cdb0" />
          <stop offset="100%" stop-color="#eab896" />
        </radialGradient>
        <radialGradient id="lesionGrad" cx="45%" cy="42%" r="55%">
          <stop offset="0%" stop-color="#5a3836" />
          <stop offset="55%" stop-color="#482c2c" />
          <stop offset="85%" stop-color="#6b443e" stop-opacity="0.85" />
          <stop offset="100%" stop-color="#eab896" stop-opacity="0" />
        </radialGradient>
      </defs>
      <rect width="500" height="500" fill="url(#skinBg)" />
      <circle cx="245" cy="215" r="88" fill="url(#lesionGrad)" />
      <ellipse cx="235" cy="210" rx="52" ry="44" fill="#3f2526" opacity="0.45" />
      <ellipse cx="260" cy="225" rx="38" ry="30" fill="#63403a" opacity="0.35" />
    </svg>
  `.trim();
  return 'data:image/svg+xml;charset=UTF-8,' + encodeURIComponent(svg);
}

function buildRunnerUps(primaryId, primaryConf) {
  const remaining = Math.max(0, 100 - primaryConf);
  const candidates = CONDITION_ORDER.filter((id) => id !== primaryId);
  const firstPct = Math.max(1, Math.round(remaining * 0.65));
  const secondPct = Math.max(1, remaining - firstPct);

  return [
    { id: candidates[0], confidence: firstPct },
    { id: candidates[1], confidence: secondPct }
  ];
}

function injectSharedModals() {
  if (document.getElementById('conditionsModal')) return;

  const modalContainer = document.createElement('div');
  modalContainer.innerHTML = `
    <!-- MODAL: 7 SKIN CONDITIONS -->
    <div class="modal-backdrop hidden" id="conditionsModal" role="dialog" aria-modal="true" aria-labelledby="conditionsModalTitle">
      <div class="modal-card modal-wide">
        <div class="modal-header">
          <div>
            <span class="sub-label">7-CLASS CLASSIFICATION</span>
            <h2 class="modal-title" id="conditionsModalTitle">Supported Skin Conditions</h2>
          </div>
          <button type="button" class="modal-close-btn" data-close-modal="conditionsModal" aria-label="Close">&times;</button>
        </div>
        <p class="modal-intro">
          SkinCheck classifies lesions across 7 dermatological categories, each with its risk level and clinical overview.
        </p>
        <div class="conditions-grid" id="conditionsModalGrid"></div>
      </div>
    </div>

    <!-- MODAL: ABOUT -->
    <div class="modal-backdrop hidden" id="aboutModal" role="dialog" aria-modal="true" aria-labelledby="aboutModalTitle">
      <div class="modal-card">
        <div class="modal-header">
          <div>
            <span class="sub-label">ABOUT SKINCHECK</span>
            <h2 class="modal-title" id="aboutModalTitle">AI-Assisted Skin Awareness</h2>
          </div>
          <button type="button" class="modal-close-btn" data-close-modal="aboutModal" aria-label="Close">&times;</button>
        </div>
        <div class="about-body">
          <p>
            <strong>SkinCheck</strong> is an educational dermatological screening interface designed to help users evaluate skin lesions across 7 clinical categories—from common benign skin spots like seborrheic keratosis and melanocytic nevi to high-risk lesions like melanoma and basal cell carcinoma.
          </p>
          <p>
            Each classification provides a confidence score, differential possibilities, and structured guidance covering <strong>Description</strong>, <strong>Causes</strong>, and <strong>First Steps</strong>.
          </p>
          <div class="about-note">
            <strong>Medical Disclaimer:</strong> SkinCheck does not replace a licensed dermatologist. Always seek professional medical evaluation for concerning or changing skin lesions.
          </div>
        </div>
      </div>
    </div>
  `;
  document.body.appendChild(modalContainer);
}

function initSharedNavAndModals() {
  injectSharedModals();

  const conditionsModal = document.getElementById('conditionsModal');
  const aboutModal = document.getElementById('aboutModal');
  const conditionsModalGrid = document.getElementById('conditionsModalGrid');

  // Populate 7 conditions
  conditionsModalGrid.innerHTML = '';
  CONDITION_ORDER.forEach((id) => {
    const cond = SKIN_CONDITIONS[id];
    const item = document.createElement('div');
    item.className = 'condition-modal-item';
    item.innerHTML = `
      <div>
        <div class="condition-modal-top">
          <div class="condition-modal-name">${cond.fullName}</div>
          <span class="${cond.riskBadgeClass}">${cond.riskLevel}</span>
        </div>
        <p class="condition-modal-desc" style="margin-top: 8px;">${cond.description}</p>
      </div>
    `;
    conditionsModalGrid.appendChild(item);
  });

  // Navbar modal triggers
  document.querySelectorAll('[data-open-modal]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = document.getElementById(btn.dataset.openModal);
      if (target) target.classList.remove('hidden');
    });
  });

  document.querySelectorAll('[data-close-modal]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = document.getElementById(btn.dataset.closeModal);
      if (target) target.classList.add('hidden');
    });
  });

  [conditionsModal, aboutModal].forEach((backdrop) => {
    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop) backdrop.classList.add('hidden');
    });
  });
}

document.addEventListener('DOMContentLoaded', initSharedNavAndModals);
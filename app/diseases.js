/**
 * 7-Class Skin Lesion Classification Data (HAM10000 / ISIC Standard)
 * Includes both standard (high-confidence) and low-confidence copy
 * for Description, Causes, and First Steps.
 */

const SKIN_CONDITIONS = {
  bkl: {
    id: 'bkl',
    namePrefix: 'Seborrheic',
    nameBold: 'keratosis',
    fullName: 'Seborrheic keratosis',
    shortName: 'Seborrheic keratosis',
    riskLevel: 'BENIGN',
    riskBadgeClass: 'badge-benign',
    description:
      'Seborrheic keratosis is one of the most common noncancerous skin growths in older adults. It usually appears as a brown, black or light tan growth on the face, chest, shoulders or back. The growth has a waxy, scaly, slightly elevated appearance.',
    causes: 'Natural skin aging. Family history. Cumulative sun exposure.',
    firstSteps: [
      'Treatment is usually not needed.',
      'Keep an eye on changes in color, shape or size.',
      'See a doctor if the spot becomes itchy, bleeds or changes quickly.'
    ],
    doctorRecommendation:
      'Based on the analysis, this growth appears to be a common benign lesion. However, we recommend a routine dermatological skin check once a year to monitor all skin changes. If the spot starts to bleed, itch, or change shape rapidly, please see a specialist sooner.',
    lowConfidence: {
      description:
        "The model's closest guess is a benign keratosis-like lesion such as seborrheic keratosis, but its confidence is too low to confirm it. These are usually harmless, waxy or scaly brown spots, but some look similar to moles or melanoma. Treat this as a possibility, not a diagnosis.",
      causes:
        'Dark seborrheic keratoses can look like moles or melanoma. The surface texture may be hard to see because of lighting or distance. The photo may be blurry or the spot not centered. The lesion may have an uncommon color or shape.',
      firstSteps: [
        'Retake the photo in natural light from about 10 to 15 cm away, with the spot in the center.',
        'Do not assume it is harmless based on this result.',
        'Check for changes in color, shape or size.',
        'See a dermatologist if the spot is dark, has uneven edges, bleeds, itches or changes quickly.'
      ]
    }
  },

  nv: {
    id: 'nv',
    namePrefix: 'Common',
    nameBold: 'mole',
    fullName: 'Common mole (Melanocytic nevi)',
    shortName: 'Common mole',
    riskLevel: 'BENIGN',
    riskBadgeClass: 'badge-benign',
    description:
      'Brown to black spots or bumps made of clustered pigment cells (melanocytic nevi). Almost everyone has some, and most are harmless.',
    causes:
      'Genetics. Sun exposure in childhood. Hormonal changes during puberty and pregnancy.',
    firstSteps: [
      'Check your moles regularly using the ABCDE rule: Asymmetry, Border irregularity, Color variation, Diameter over 6 mm, Evolving.',
      'Take photos every few months.',
      'See a doctor if a mole changes, itches or bleeds.'
    ],
    doctorRecommendation:
      'Common moles are harmless in the vast majority of cases. Continue routine annual skin checks and consult a dermatologist promptly if a mole changes in color, grows rapidly, develops irregular borders, or begins to itch or bleed.',
    lowConfidence: {
      description:
        "The model's closest guess is a common mole, but its confidence is too low to confirm it. Most moles are harmless, but a few can look like melanoma. Treat this as a possibility, not a diagnosis.",
      causes:
        'Some moles have uneven color or borders that make them look like melanoma. Hair, shadows or glare can hide the edges of the mole. The photo may be blurry or the mole too small in the frame. The mole may look different from the typical examples the model has learned.',
      firstSteps: [
        'Retake the photo in natural light from about 10 to 15 cm away, with the mole in the center.',
        'Check it with the ABCDE rule: Asymmetry, Border irregularity, Color variation, Diameter over 6 mm, Evolving.',
        'Take a photo every few months to track changes.',
        'See a dermatologist if the mole changes, itches, bleeds or looks different from your other moles.'
      ]
    }
  },

  mel: {
    id: 'mel',
    namePrefix: 'Cutaneous',
    nameBold: 'melanoma',
    fullName: 'Melanoma',
    shortName: 'Melanoma',
    riskLevel: 'HIGH RISK',
    riskBadgeClass: 'badge-danger',
    description:
      'A skin cancer that starts in pigment cells (melanocytes). It is the most dangerous type because it can spread to other organs. When found early, the chance of cure is very high.',
    causes:
      'UV exposure and history of sunburns. Many moles, or unusual-looking moles. Family history of melanoma. Fair skin and a weakened immune system.',
    firstSteps: [
      'See a dermatologist as soon as possible, ideally within a few days.',
      'Do not wait for it to hurt.',
      'Do not scratch, apply creams to, or try to remove the lesion.',
      'Bring older photos of it if you have any.'
    ],
    doctorRecommendation:
      'Because this pattern shares visual characteristics with melanoma, an urgent in-person evaluation by a dermatologist is strongly recommended. Early detection and timely clinical biopsy are critical for the best possible outcome.',
    lowConfidence: {
      description:
        "The model's closest guess is melanoma, but its confidence is too low to confirm it. Melanoma is a serious skin cancer that is easiest to treat when found early. This is not a diagnosis, but it should not be ignored.",
      causes:
        'Early melanoma can look almost identical to a normal mole. Uneven color and borders can be hard to capture in one photo. Glare, shadows or blur can hide important details. The model may be unsure between melanoma and a harmless mole.',
      firstSteps: [
        'Do not wait for a better result. Book a dermatologist appointment as soon as you can.',
        'Retake the photo in natural light from about 10 to 15 cm away, and bring both photos to the appointment.',
        'Do not scratch, apply creams to, or try to remove the spot.',
        'Check it with the ABCDE rule: Asymmetry, Border irregularity, Color variation, Diameter over 6 mm, Evolving.'
      ]
    }
  },

  bcc: {
    id: 'bcc',
    namePrefix: 'Basal cell',
    nameBold: 'carcinoma',
    fullName: 'Basal cell carcinoma',
    shortName: 'Basal cell carcinoma',
    riskLevel: 'HIGH RISK',
    riskBadgeClass: 'badge-danger',
    description:
      'The most common type of skin cancer. It usually looks like a shiny, pearly bump or a sore that does not heal. It grows slowly and rarely spreads, but it can damage the surrounding tissue.',
    causes:
      'Long-term UV exposure. History of severe sunburns, especially in childhood. Fair skin with light hair or eyes. Exposure to radiation or arsenic.',
    firstSteps: [
      'See a dermatologist for an exam, which usually includes a biopsy.',
      'Take photos of the lesion from the same distance to track changes.',
      'Protect the area from the sun and do not pick at it.'
    ],
    doctorRecommendation:
      'Although basal cell carcinoma grows slowly and rarely spreads, it requires professional medical treatment to prevent local tissue damage. Please consult a dermatologist for dermoscopy and definitive management.',
    lowConfidence: {
      description:
        "The model's closest guess is basal cell carcinoma, but its confidence is too low to confirm it. Basal cell carcinoma is the most common skin cancer and often looks like a shiny bump or a sore that does not heal. Treat this as a possibility, not a diagnosis.",
      causes:
        'Early basal cell carcinoma can look like a pimple, a scar, or a patch of dry skin. The pearly or shiny look is hard to capture in a photo with glare or shadows. The image may be out of focus or the lesion may be too small in the frame. It may resemble actinic keratosis or a benign mole.',
      firstSteps: [
        'Retake the photo in natural light from about 10 to 15 cm away, with the lesion in the center.',
        'Do not pick at the spot or try to remove it.',
        'Take a new photo every week to track changes.',
        'See a dermatologist soon, especially if it bleeds, crusts over, or has not healed in a few weeks.'
      ]
    }
  },

  akiec: {
    id: 'akiec',
    namePrefix: 'Actinic',
    nameBold: 'keratosis',
    fullName: 'Actinic keratosis',
    shortName: 'Actinic keratosis',
    riskLevel: 'PRE-MALIGNANT',
    riskBadgeClass: 'badge-warning',
    description:
      'Rough, scaly, reddish patches that appear on skin with long-term sun exposure. They are not cancer yet, but some can develop into squamous cell carcinoma if left untreated.',
    causes:
      'Repeated UV exposure over many years. Fair skin that burns easily. Age over 50. Weakened immune system, for example after an organ transplant.',
    firstSteps: [
      'Avoid direct sun and use SPF 30+ sunscreen.',
      'Do not pick or scratch the patch.',
      'Book an appointment with a dermatologist in the coming weeks.'
    ],
    doctorRecommendation:
      'Actinic keratoses are early warning signs of cumulative sun damage. A dermatologist can easily examine and treat these spots before they progress further. Schedule a non-urgent dermatology visit for a full skin check.',
    lowConfidence: {
      description:
        "The model's closest guess is actinic keratosis, but its confidence is too low to confirm it. Actinic keratosis is a rough, scaly patch caused by sun damage that can sometimes turn into skin cancer. Treat this as a possibility, not a diagnosis.",
      causes:
        'Scaly patches can look very similar to basal cell carcinoma, seborrheic keratosis, or eczema. The photo may be blurry, too dark or too bright. Scales and redness can be hard for the model to separate from normal skin texture. The lesion may be partly covered by hair or not centered.',
      firstSteps: [
        'Retake the photo in natural light from about 10 to 15 cm away, with the patch in the center.',
        'Do not pick or scratch the area.',
        'Use SPF 30+ sunscreen on the spot.',
        'See a dermatologist, especially if the patch is rough, keeps coming back, or does not heal.'
      ]
    }
  },

  vasc: {
    id: 'vasc',
    namePrefix: 'Vascular',
    nameBold: 'lesion',
    fullName: 'Vascular lesion',
    shortName: 'Vascular lesion',
    riskLevel: 'BENIGN',
    riskBadgeClass: 'badge-benign',
    description:
      'A group of lesions that come from blood vessels, such as angiomas, angiokeratomas and pyogenic granulomas. They look red, purple or bluish and can bleed easily.',
    causes:
      'Widening or overgrowth of small blood vessels. Increasing age. Skin injury. Hormonal changes, including pregnancy.',
    firstSteps: [
      'If it bleeds, press gently with a clean cloth for about 10 minutes.',
      'Do not pick or scratch it.',
      'See a doctor if it bleeds repeatedly or grows quickly.'
    ],
    doctorRecommendation:
      'This lesion appears consistent with a benign vascular growth. Routine monitoring is usually sufficient; however, consult a clinician if it bleeds spontaneously, becomes painful, or changes rapidly in appearance.',
    lowConfidence: {
      description:
        "The model's closest guess is a vascular lesion, but its confidence is too low to confirm it. Vascular lesions come from blood vessels and look red, purple or bluish. Most are harmless, but they can bleed easily. Treat this as a possibility, not a diagnosis.",
      causes:
        'Red or purple spots can look like a bruise, a blood blister or a rash. Camera color and lighting can change how red a lesion looks. Some lesions that bleed can look like other skin growths. The photo may be blurry or the lesion not centered.',
      firstSteps: [
        'Retake the photo in natural light from about 10 to 15 cm away, with the lesion in the center.',
        'If it bleeds, press gently with a clean cloth for about 10 minutes.',
        'Do not pick or scratch it.',
        'See a doctor if it bleeds repeatedly, grows quickly or you are unsure what it is.'
      ]
    }
  },

  df: {
    id: 'df',
    namePrefix: 'Dermato',
    nameBold: 'fibroma',
    fullName: 'Dermatofibroma',
    shortName: 'Dermatofibroma',
    riskLevel: 'BENIGN',
    riskBadgeClass: 'badge-benign',
    description:
      'A small, firm bump that is brown or pink, most often on the legs. When pinched, it tends to dimple inward. It is harmless and does not turn into cancer.',
    causes:
      'The exact cause is unknown. Thought to be a skin reaction to minor injuries such as insect bites or shaving cuts. More common in adults, especially women.',
    firstSteps: [
      'Do not squeeze, scratch or shave over the bump.',
      'Watch its size and color.',
      'See a doctor if it grows fast, becomes painful or changes shape.'
    ],
    doctorRecommendation:
      'Dermatofibromas are benign fibrous nodules that generally stay stable for years. If the bump becomes tender, grows noticeably, or you want a confirmed diagnosis, a dermatologist can evaluate it with a simple clinical exam.',
    lowConfidence: {
      description:
        "The model's closest guess is dermatofibroma, but its confidence is too low to confirm it. Dermatofibroma is a small, firm, harmless bump, often on the legs. Treat this as a possibility, not a diagnosis.",
      causes:
        'It can look like a mole, a scar or a seborrheic keratosis. It is a fairly rare class, so the model sees fewer examples of it. The firmness and dimple sign cannot be seen in a photo. The image may be blurry or poorly lit.',
      firstSteps: [
        'Retake the photo in natural light from about 10 to 15 cm away, with the bump in the center.',
        'Do not squeeze, scratch or shave over it.',
        'Note whether it feels firm and dimples when pinched, and tell your doctor.',
        'See a dermatologist if it grows fast, hurts, bleeds or changes color.'
      ]
    }
  }
};

const CONDITION_ORDER = ['bkl', 'nv', 'mel', 'bcc', 'akiec', 'vasc', 'df'];

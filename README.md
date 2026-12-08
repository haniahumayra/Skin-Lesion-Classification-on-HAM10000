# SkinCheck — 7-Class Skin Lesion Classification

A deep learning project and interactive web application (**SkinCheck**) for classifying skin lesions into 7 clinical categories (based on the HAM10000 dermatology standard):

1. `akiec` — Actinic keratosis
2. `bcc` — Basal cell carcinoma
3. `bkl` — Benign keratosis-like lesions (Seborrheic keratosis)
4. `df` — Dermatofibroma
5. `mel` — Melanoma
6. `nv` — Melanocytic nevi (Common mole)
7. `vasc` — Vascular lesions

## Repository Structure

```text
├── data/               # Raw and preprocessed datasets (do not commit large datasets)
├── notebooks/          # Exploratory data analysis & model experiments
├── src/                # Core training, evaluation, and data loading modules
├── config/             # Experiment hyperparameters and class configuration
├── outputs/            # Saved models, training logs, and evaluation plots
├── app/                # SkinCheck web application (frontend UI + backend integration)
├── report/             # Final project report (PDF)
├── requirements.txt    # Project-wide Python dependencies
├── .gitignore          # Files and folders excluded from Git tracking
└── LICENSE             # MIT License
```

## Running the Web UI (`app/`)

```bash
cd app
python -m http.server 8080
```

Then open `http://localhost:8080` in your browser. See [`app/README.md`](app/README.md) for backend model integration details.

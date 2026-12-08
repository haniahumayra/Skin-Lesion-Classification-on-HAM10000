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

## Running the Web App (`app/`)

The app needs two servers running at the same time: the backend (model inference) and the frontend (UI).

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Add the model checkpoint

Place the trained KD student checkpoint (MobileNetV2) at:

```text
outputs/models/student_kd_best.pt
```

The checkpoint is not stored in the repository, so ask the maintainers for the file.

### 3. Start the backend (port 8000)

```bash
cd app
python app.py
```

### 4. Start the frontend (port 8080)

Open a second terminal:

```bash
cd app
python -m http.server 8080
```

Then open `http://localhost:8080` in your browser. See [`app/README.md`](app/README.md) for the backend API contract.

> **Disclaimer:** SkinCheck is a student project for demonstration only and is not a diagnostic tool.

## License

MIT License. See [`LICENSE`](LICENSE).

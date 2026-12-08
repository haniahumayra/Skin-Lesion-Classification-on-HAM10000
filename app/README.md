# SkinCheck Web App (`app/`)

This folder contains the multi-page SkinCheck web interface (`index.html`, `upload.html`, `analyzing.html`, `results.html`) and is ready for backend ML integration (`app.py`, `model_loader.py`).

## Run Frontend Locally

```bash
cd app
python -m http.server 8080
```

Open `http://localhost:8080` in your browser.

## Backend API Contract (`app.js`)

Set `API_ENDPOINT` at the top of `app/app.js` (e.g., `'http://localhost:8000/predict'`).

- **Request**: `POST` `multipart/form-data` with field `image`
- **Expected Response JSON**:
  ```json
  {
    "predictions": [
      { "id": "bkl", "confidence": 87 },
      { "id": "nv", "confidence": 9 },
      { "id": "akiec", "confidence": 4 }
    ]
  }
  ```
- **Supported Class IDs**: `akiec`, `bcc`, `bkl`, `df`, `mel`, `nv`, `vasc`

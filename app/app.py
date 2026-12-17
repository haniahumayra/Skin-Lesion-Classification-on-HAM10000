import io

import torch
from flask import Flask, jsonify, request
from flask_cors import CORS
from PIL import Image

from model_loader import device, load_model, preprocess

app = Flask(__name__)
CORS(app)
model, CLASSES = load_model()


@app.route("/predict", methods=["POST"])
def predict():
    if "image" not in request.files:
        return jsonify({"error": "field 'image' tidak ada"}), 400

    img = Image.open(io.BytesIO(request.files["image"].read()))
    x = preprocess(img).to(device)

    with torch.no_grad():
        probs = torch.softmax(model(x), dim=1)[0]

    top = torch.topk(probs, 3)
    predictions = [
        {"id": CLASSES[i], "confidence": round(p.item() * 100, 1)}
        for p, i in zip(top.values, top.indices)
    ]
    return jsonify({"predictions": predictions})


if __name__ == "__main__":
    app.run(port=8000)
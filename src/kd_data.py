import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
IMAGE_DIR = DATA_DIR / "images"
SPLIT_CSV = DATA_DIR / "split.csv"
OUT_DIR = ROOT / "hasil"

IMG_SIZE = 224
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}
SPLIT_ALIAS = {
    "train": "train", "training": "train",
    "val": "val", "valid": "val", "validation": "val",
    "test": "test", "testing": "test",
}


def _pick_column(df, candidates, description):
    for name in candidates:
        if name in df.columns:
            return name
    raise SystemExit(
        f"Kolom {description} tidak ditemukan di split.csv. "
        f"Kolom yang ada: {list(df.columns)}"
    )


def read_split():
    """Membaca split.csv dan mengembalikan DataFrame: image_id, label_name, split."""
    if not SPLIT_CSV.exists():
        raise SystemExit(f"File tidak ditemukan: {SPLIT_CSV}")
    raw = pd.read_csv(SPLIT_CSV)
    col_image = _pick_column(raw, ["image_id", "image", "filename", "file"], "id gambar")
    col_label = _pick_column(raw, ["dx", "label", "class"], "label")
    col_split = _pick_column(raw, ["split", "set", "subset", "partition"], "split")

    image_id = raw[col_image].astype(str).str.replace(
        r"\.(jpg|jpeg|png)$", "", regex=True, case=False
    )
    split = raw[col_split].astype(str).str.strip().str.lower().map(SPLIT_ALIAS)
    if split.isna().any():
        unknown = sorted(raw[col_split][split.isna()].astype(str).unique())
        raise SystemExit(f"Nilai kolom split tidak dikenali: {unknown}. Harus train, val, atau test.")

    return pd.DataFrame({
        "image_id": image_id,
        "label_name": raw[col_label].astype(str),
        "split": split,
    })


def _build_cache(df, path):
    files = {
        p.stem: p for p in IMAGE_DIR.rglob("*")
        if p.suffix.lower() in IMAGE_SUFFIXES
    }
    missing = [i for i in df.image_id if i not in files]
    if missing:
        raise SystemExit(
            f"{len(missing)} gambar tidak ditemukan di {IMAGE_DIR}. Contoh: {missing[:3]}"
        )

    print(f"Membuat cache gambar {IMG_SIZE}x{IMG_SIZE} ({len(df)} gambar). Hanya dilakukan sekali.")
    tmp = path.with_suffix(".tmp")
    cache = np.lib.format.open_memmap(
        tmp, mode="w+", dtype=np.uint8, shape=(len(df), IMG_SIZE, IMG_SIZE, 3)
    )
    for n, image_id in enumerate(df.image_id):
        with Image.open(files[image_id]) as img:
            img = img.convert("RGB").resize((IMG_SIZE, IMG_SIZE), Image.BILINEAR)
            cache[n] = np.asarray(img, dtype=np.uint8)
        if (n + 1) % 1000 == 0:
            print(f"  {n + 1}/{len(df)}")
    cache.flush()
    del cache
    os.replace(tmp, path)


def get_splits(small=False):
    """Mengembalikan ({'train'|'val'|'test': (X uint8 NHWC, y int64)}, daftar kelas)."""
    df = read_split()
    key = hashlib.md5("|".join(df.image_id).encode()).hexdigest()[:8]
    path = DATA_DIR / f"cache_{IMG_SIZE}_{key}.npy"
    if not path.exists():
        _build_cache(df, path)
    cache = np.load(path, mmap_mode="r")

    classes = sorted(df.label_name.unique())
    class_index = {name: i for i, name in enumerate(classes)}
    splits = {}
    for name in ("train", "val", "test"):
        idx = np.where(df.split.values == name)[0]
        if small:
            idx = idx[:96]
        x = np.ascontiguousarray(cache[idx])
        y = np.array([class_index[c] for c in df.label_name.values[idx]], dtype=np.int64)
        splits[name] = (x, y)
    return splits, classes


def confusion_matrix(y_true, y_pred, num_classes):
    flat = y_true.astype(np.int64) * num_classes + y_pred.astype(np.int64)
    return np.bincount(flat, minlength=num_classes * num_classes).reshape(num_classes, num_classes)


def summarize(cm, classes):
    """Metrik ringkas dan tabel per kelas dari confusion matrix."""
    cm = cm.astype(np.float64)
    tp = np.diag(cm)
    support = cm.sum(axis=1)
    predicted = cm.sum(axis=0)

    precision = np.divide(tp, predicted, out=np.zeros_like(tp), where=predicted > 0)
    recall = np.divide(tp, support, out=np.zeros_like(tp), where=support > 0)
    total = precision + recall
    f1 = np.divide(2 * precision * recall, total, out=np.zeros_like(tp), where=total > 0)
    weight = support / support.sum()

    summary = {
        "accuracy": float(tp.sum() / cm.sum()),
        "precision_weighted": float((precision * weight).sum()),
        "recall_weighted": float((recall * weight).sum()),
        "f1_weighted": float((f1 * weight).sum()),
        "precision_macro": float(precision.mean()),
        "recall_macro": float(recall.mean()),
        "f1_macro": float(f1.mean()),
    }
    for name, value in zip(classes, recall):
        summary[f"recall_{name}"] = float(value)

    report = pd.DataFrame({
        "kelas": classes,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "jumlah": support.astype(int),
    })
    return summary, report


def _import_pyplot():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        return plt
    except ImportError:
        print("matplotlib belum terpasang, grafik dilewati. Pasang dengan: pip install matplotlib")
        return None


def plot_curves(history, path):
    plt = _import_pyplot()
    if plt is None:
        return
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].plot(history.epoch, history.train_loss, label="train")
    axes[0].plot(history.epoch, history.val_loss, label="val")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Loss")
    axes[0].set_title("Loss")
    axes[0].legend()
    axes[1].plot(history.epoch, history.train_acc, label="train")
    axes[1].plot(history.epoch, history.val_acc, label="val")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Akurasi")
    axes[1].set_title("Akurasi")
    axes[1].legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_confusion(cm, classes, path):
    plt = _import_pyplot()
    if plt is None:
        return
    row_sum = cm.sum(axis=1, keepdims=True)
    norm = np.divide(cm, row_sum, out=np.zeros(cm.shape, dtype=np.float64), where=row_sum > 0)
    fig, ax = plt.subplots(figsize=(7, 6))
    image = ax.imshow(norm, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(classes)))
    ax.set_yticks(range(len(classes)))
    ax.set_xticklabels(classes, rotation=45, ha="right")
    ax.set_yticklabels(classes)
    ax.set_xlabel("Prediksi")
    ax.set_ylabel("Label sebenarnya")
    ax.set_title("Confusion matrix (angka = jumlah, warna = proporsi per baris)")
    for i in range(len(classes)):
        for j in range(len(classes)):
            color = "white" if norm[i, j] > 0.5 else "black"
            ax.text(j, i, int(cm[i, j]), ha="center", va="center", color=color, fontsize=8)
    fig.colorbar(image, ax=ax, fraction=0.046)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_recall(report, path):
    plt = _import_pyplot()
    if plt is None:
        return
    fig, ax = plt.subplots(figsize=(7, 4))
    bars = ax.bar(report.kelas, report.recall)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Recall")
    ax.set_title("Recall per kelas (test)")
    for bar, value in zip(bars, report.recall):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 0.01, f"{value:.2f}", ha="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def write_run_outputs(run_dir, classes, history, y_test, test_logits, val_summary, info):
    """Menyimpan seluruh hasil akhir satu run. File hasil_test.json ditulis paling akhir."""
    run_dir = Path(run_dir)
    k = len(classes)
    pred = test_logits.argmax(axis=1)
    cm = confusion_matrix(y_test, pred, k)
    summary, report = summarize(cm, classes)

    np.save(run_dir / "test_logits.npy", test_logits)
    report.to_csv(run_dir / "laporan_klasifikasi.csv", index=False)
    pd.DataFrame(cm, index=classes, columns=classes).to_csv(run_dir / "confusion_matrix.csv")

    plot_curves(history, run_dir / "kurva.png")
    plot_confusion(cm, classes, run_dir / "confusion_matrix.png")
    plot_recall(report, run_dir / "recall_per_kelas.png")

    result = {"test": summary, "val": val_summary, **info}
    tmp = run_dir / "hasil_test.json.tmp"
    tmp.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, run_dir / "hasil_test.json")
    return summary

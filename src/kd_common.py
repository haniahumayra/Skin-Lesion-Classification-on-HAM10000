import json
import math
import os
import random
import time
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision import models

from kd_data import (
    OUT_DIR,
    confusion_matrix,
    get_splits,
    summarize,
    write_run_outputs,
)

MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)


@dataclass
class Config:
    name: str
    arch: str
    seed: int
    epochs: int
    l2: float
    sched_factor: float
    sched_patience: int
    lr: float = 0.001
    momentum: float = 0.95
    micro_batch: int = 16
    accum_steps: int = 2
    amp: bool = True
    pretrained: bool = True
    kd: bool = False
    kd_lambda: float = 0.6
    kd_temperature: float = 4.0
    kd_use_t2: bool = True
    teacher_path: str = ""
    small: bool = False
    select_by: str = "val_loss"   # BARU: "val_loss" atau "accuracy"
    stop_patience: int = 0        # BARU: 0 = tanpa early stopping


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


class Net(nn.Module):
    """Backbone, GAP, FC 256 (ReLU), Dropout 0,5, lalu lapisan output."""

    def __init__(self, backbone, feature_dim, num_classes):
        super().__init__()
        self.backbone = backbone
        self.fc1 = nn.Linear(feature_dim, 256)
        self.dropout = nn.Dropout(0.5)
        self.out = nn.Linear(256, num_classes)

    def forward(self, x):
        h = F.relu(self.fc1(self.backbone(x)))
        return self.out(self.dropout(h))

    def l2_penalty(self, lam):
        """Penalti L2 pada kernel dan bias FC 256, setara regularizer Keras."""
        return lam * ((self.fc1.weight ** 2).sum() + (self.fc1.bias ** 2).sum())


def build_model(arch, num_classes, pretrained=True):
    if arch == "regnet":
        weights = models.RegNet_Y_32GF_Weights.IMAGENET1K_V1 if pretrained else None
        backbone = models.regnet_y_32gf(weights=weights)
        feature_dim = backbone.fc.in_features
        backbone.fc = nn.Identity()
    elif arch == "mobilenet":
        weights = models.MobileNet_V2_Weights.IMAGENET1K_V1 if pretrained else None
        backbone = models.mobilenet_v2(weights=weights)
        feature_dim = backbone.classifier[1].in_features
        backbone.classifier = nn.Identity()
    else:
        raise ValueError(f"Arsitektur tidak dikenal: {arch}")
    return Net(backbone, feature_dim, num_classes)


def to_float(batch_uint8, device):
    x = batch_uint8.to(device, non_blocking=True)
    return x.permute(0, 3, 1, 2).float().div_(255.0)


def normalize(x):
    mean = torch.tensor(MEAN, device=x.device).view(1, 3, 1, 1)
    std = torch.tensor(STD, device=x.device).view(1, 3, 1, 1)
    return (x - mean) / std


def augment(x):
    """Augmentasi acak per gambar di GPU: flip horizontal, rotasi 30 derajat,
    zoom 0,7 sampai 1,3, geser 0,3, brightness 0,6 sampai 1,4. Piksel kosong diisi piksel tepi."""
    n = x.size(0)
    dev = x.device
    angle = (torch.rand(n, device=dev) * 2 - 1) * math.radians(30)
    zoom = 0.7 + torch.rand(n, device=dev) * 0.6
    shift_x = (torch.rand(n, device=dev) * 2 - 1) * 0.3 * 2
    shift_y = (torch.rand(n, device=dev) * 2 - 1) * 0.3 * 2
    flip = 1.0 - 2.0 * (torch.rand(n, device=dev) < 0.5).float()

    cos = torch.cos(angle) / zoom
    sin = torch.sin(angle) / zoom
    theta = torch.stack([
        torch.stack([cos * flip, -sin, shift_x], dim=1),
        torch.stack([sin * flip, cos, shift_y], dim=1),
    ], dim=1)
    grid = F.affine_grid(theta, list(x.shape), align_corners=False)
    out = F.grid_sample(x, grid, mode="bilinear", padding_mode="border", align_corners=False)

    brightness = (0.6 + torch.rand(n, device=dev) * 0.8).view(n, 1, 1, 1)
    return (out * brightness).clamp_(0.0, 1.0)


def autocast(device, enabled):
    return torch.autocast(device_type=device.type, dtype=torch.float16,
                          enabled=enabled and device.type == "cuda")


def make_scaler(enabled):
    try:
        return torch.amp.GradScaler("cuda", enabled=enabled)
    except (AttributeError, TypeError):
        return torch.cuda.amp.GradScaler(enabled=enabled)


def kd_loss(student_logits, teacher_logits, temperature, use_t2):
    """KL divergence antara softmax teacher dan student dengan temperatur T."""
    log_p_student = F.log_softmax(student_logits / temperature, dim=1)
    p_teacher = F.softmax(teacher_logits / temperature, dim=1)
    loss = F.kl_div(log_p_student, p_teacher, reduction="batchmean")
    return loss * temperature * temperature if use_t2 else loss


@torch.no_grad()
def predict(model, x_uint8, device, use_amp, batch_size=64):
    model.eval()
    outputs = []
    for i in range(0, len(x_uint8), batch_size):
        x = normalize(to_float(x_uint8[i:i + batch_size], device))
        with autocast(device, use_amp):
            logits = model(x)
        outputs.append(logits.float().cpu())
    return torch.cat(outputs)


def train_one_epoch(model, teacher, optimizer, scaler, x_train, y_train, cfg, device):
    model.train()
    n = len(x_train)
    order = torch.randperm(n)
    num_batches = math.ceil(n / cfg.micro_batch)
    optimizer.zero_grad(set_to_none=True)

    loss_sum = 0.0
    correct = 0
    seen = 0
    for b in range(num_batches):
        idx = order[b * cfg.micro_batch:(b + 1) * cfg.micro_batch]
        if len(idx) < 2:
            continue
        x = normalize(augment(to_float(x_train[idx], device)))
        y = y_train[idx].to(device)

        with autocast(device, cfg.amp):
            logits = model(x)
            if teacher is not None:
                with torch.no_grad():
                    teacher_logits = teacher(x)
        logits = logits.float()
        ce = F.cross_entropy(logits, y)
        if teacher is not None:
            kd = kd_loss(logits, teacher_logits.float(), cfg.kd_temperature, cfg.kd_use_t2)
            main_loss = (1.0 - cfg.kd_lambda) * ce + cfg.kd_lambda * kd
        else:
            main_loss = ce
        total = main_loss + model.l2_penalty(cfg.l2)

        scaler.scale(total / cfg.accum_steps).backward()
        if (b + 1) % cfg.accum_steps == 0 or b == num_batches - 1:
            scaler.step(optimizer)
            scaler.update()
            optimizer.zero_grad(set_to_none=True)

        loss_sum += main_loss.item() * len(idx)
        correct += (logits.argmax(dim=1) == y).sum().item()
        seen += len(idx)
    return loss_sum / seen, correct / seen


def _atomic_save(obj, path):
    tmp = str(path) + ".tmp"
    torch.save(obj, tmp)
    os.replace(tmp, path)


def _capture_rng():
    state = {
        "python": random.getstate(),
        "numpy": np.random.get_state(),
        "torch": torch.get_rng_state(),
    }
    if torch.cuda.is_available():
        state["cuda"] = torch.cuda.get_rng_state()
    return state


def _restore_rng(state):
    random.setstate(state["python"])
    np.random.set_state(state["numpy"])
    torch.set_rng_state(state["torch"].cpu())
    if "cuda" in state and torch.cuda.is_available():
        torch.cuda.set_rng_state(state["cuda"].cpu())


def load_teacher(path, num_classes, device):
    checkpoint = torch.load(path, map_location=device, weights_only=False)
    teacher = build_model("regnet", num_classes, pretrained=False)
    teacher.load_state_dict(checkpoint["model"])
    teacher.to(device).eval()
    for p in teacher.parameters():
        p.requires_grad_(False)
    return teacher


def _format_duration(seconds):
    seconds = int(seconds)
    return f"{seconds // 3600} jam {(seconds % 3600) // 60} mnt"


def run_experiment(cfg):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type != "cuda":
        print("Peringatan: GPU tidak terdeteksi. Training di CPU akan sangat lambat.")
    torch.backends.cudnn.benchmark = True

    run_name = f"{'uji_' if cfg.small else ''}{cfg.name}_seed{cfg.seed}"
    run_dir = OUT_DIR / run_name
    run_dir.mkdir(parents=True, exist_ok=True)

    if (run_dir / "hasil_test.json").exists():
        print(f"{run_name} sudah selesai. Hasil ada di {run_dir}")
        return

    set_seed(cfg.seed)
    splits, classes = get_splits(cfg.small)
    x_train, y_train = torch.from_numpy(splits["train"][0]), torch.from_numpy(splits["train"][1])
    x_val, y_val = torch.from_numpy(splits["val"][0]), torch.from_numpy(splits["val"][1])
    x_test, y_test = torch.from_numpy(splits["test"][0]), torch.from_numpy(splits["test"][1])
    num_classes = len(classes)
    print(f"Data: train {len(x_train)}, val {len(x_val)}, test {len(x_test)}, kelas {classes}")

    model = build_model(cfg.arch, num_classes, cfg.pretrained).to(device)
    optimizer = torch.optim.SGD(model.parameters(), lr=cfg.lr, momentum=cfg.momentum, nesterov=True)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode="min", factor=cfg.sched_factor, patience=cfg.sched_patience,
        threshold=1e-4, threshold_mode="abs",
    )
    scaler = make_scaler(cfg.amp and device.type == "cuda")

    teacher = None
    if cfg.kd:
        if not cfg.teacher_path or not os.path.exists(cfg.teacher_path):
            raise SystemExit(f"File teacher tidak ditemukan: {cfg.teacher_path}")
        teacher = load_teacher(cfg.teacher_path, num_classes, device)
        print(f"Teacher dimuat dari {cfg.teacher_path}")

    (run_dir / "config.json").write_text(json.dumps(asdict(cfg), indent=2), encoding="utf-8")

    history = []
    best_score = float("inf")   # semakin kecil semakin baik (val loss, atau -akurasi)
    best_epoch = 0
    start_epoch = 1
    last_path = run_dir / "last.pt"
    best_path = run_dir / "best.pt"

    if last_path.exists():
        ck = torch.load(last_path, map_location=device, weights_only=False)
        model.load_state_dict(ck["model"])
        optimizer.load_state_dict(ck["optimizer"])
        scheduler.load_state_dict(ck["scheduler"])
        scaler.load_state_dict(ck["scaler"])
        history = ck["history"]
        best_score = ck["best_val"]
        best_epoch = ck["best_epoch"]
        start_epoch = ck["epoch"] + 1
        _restore_rng(ck["rng"])
        print(f"Melanjutkan dari epoch {start_epoch} (epoch terbaik sejauh ini: {best_epoch})")

    use_amp = cfg.amp and device.type == "cuda"
    epoch_times = []
    try:
        for epoch in range(start_epoch, cfg.epochs + 1):
            t0 = time.time()
            lr = optimizer.param_groups[0]["lr"]
            train_loss, train_acc = train_one_epoch(
                model, teacher, optimizer, scaler, x_train, y_train, cfg, device
            )

            val_logits = predict(model, x_val, device, use_amp)
            val_loss = F.cross_entropy(val_logits, y_val).item()
            val_cm = confusion_matrix(y_val.numpy(), val_logits.argmax(dim=1).numpy(), num_classes)
            val_summary, _ = summarize(val_cm, classes)

            # Kriteria pemilihan epoch terbaik
            score = -val_summary["accuracy"] if cfg.select_by == "accuracy" else val_loss
            is_best = score < best_score
            if is_best:
                best_score = score
                best_epoch = epoch
                _atomic_save({
                    "model": model.state_dict(), "epoch": epoch, "val_loss": val_loss,
                    "val_acc": val_summary["accuracy"],
                    "classes": classes, "arch": cfg.arch,
                }, best_path)

            scheduler.step(val_loss)
            elapsed = time.time() - t0
            history.append({
                "epoch": epoch, "lr": lr,
                "train_loss": train_loss, "train_acc": train_acc,
                "val_loss": val_loss, "val_acc": val_summary["accuracy"],
                "val_f1_weighted": val_summary["f1_weighted"],
                "val_f1_macro": val_summary["f1_macro"],
                "detik": elapsed,
            })
            pd.DataFrame(history).to_csv(run_dir / "log.csv", index=False)

            _atomic_save({
                "model": model.state_dict(), "optimizer": optimizer.state_dict(),
                "scheduler": scheduler.state_dict(), "scaler": scaler.state_dict(),
                "history": history, "best_val": best_score, "best_epoch": best_epoch,
                "epoch": epoch, "rng": _capture_rng(),
            }, last_path)

            epoch_times.append(elapsed)
            remaining = np.mean(epoch_times[-5:]) * (cfg.epochs - epoch)
            print(
                f"Epoch {epoch:3d}/{cfg.epochs} | lr {lr:.1e} | "
                f"train loss {train_loss:.4f} acc {train_acc:.4f} | "
                f"val loss {val_loss:.4f} acc {val_summary['accuracy']:.4f} "
                f"f1w {val_summary['f1_weighted']:.4f} | "
                f"{elapsed / 60:.1f} mnt | sisa sekitar {_format_duration(remaining)}"
                f"{' | terbaik' if is_best else ''}"
            )

            # Early stopping
            if cfg.stop_patience and epoch - best_epoch >= cfg.stop_patience:
                print(f"Early stop di epoch {epoch} (terbaik di epoch {best_epoch})")
                break
    except KeyboardInterrupt:
        print("\nDihentikan. Jalankan perintah yang sama untuk melanjutkan dari epoch terakhir yang selesai.")
        raise SystemExit(130)

    best = torch.load(best_path, map_location=device, weights_only=False)
    model.load_state_dict(best["model"])

    val_logits = predict(model, x_val, device, use_amp)
    val_cm = confusion_matrix(y_val.numpy(), val_logits.argmax(dim=1).numpy(), num_classes)
    val_summary, _ = summarize(val_cm, classes)
    val_summary["loss"] = F.cross_entropy(val_logits, y_val).item()

    test_logits = predict(model, x_test, device, use_amp).numpy()
    history_df = pd.DataFrame(history)
    info = {
        "nama": cfg.name,
        "seed": cfg.seed,
        "epoch_terbaik": int(best["epoch"]),
        "val_loss_terbaik": float(best["val_loss"]),
        "val_acc_terbaik": float(best.get("val_acc", val_summary["accuracy"])),
        "kriteria_pilih": cfg.select_by,
        "jumlah_epoch": cfg.epochs,
        "epoch_berjalan": int(len(history)),
        "total_detik_training": float(history_df["detik"].sum()),
    }
    summary = write_run_outputs(run_dir, classes, history_df, y_test.numpy(), test_logits, val_summary, info)

    print(f"\nSelesai {run_name}. Model terbaik dari epoch {best['epoch']}.")
    print(
        f"TEST | akurasi {summary['accuracy']:.4f} | f1 weighted {summary['f1_weighted']:.4f} | "
        f"f1 macro {summary['f1_macro']:.4f}"
    )
    print("Recall per kelas: " + ", ".join(f"{c} {summary['recall_' + c]:.3f}" for c in classes))
    print(f"Semua hasil tersimpan di {run_dir}")

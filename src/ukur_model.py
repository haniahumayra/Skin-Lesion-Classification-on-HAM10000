import argparse
import io
import os
import platform
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from kd_data import OUT_DIR

OUT_RINGKASAN = OUT_DIR / "ringkasan"
INPUT_SHAPE = (1, 3, 224, 224)


def muat_model(path):
    import torch
    from kd_common import build_model

    ck = torch.load(path, map_location="cpu", weights_only=False)
    jumlah_kelas = len(ck["classes"]) if "classes" in ck else 7
    model = build_model(ck["arch"], jumlah_kelas, pretrained=False)
    model.load_state_dict(ck["model"])
    model.eval()
    return model


def ukuran_state_dict_mb(model):
    import torch

    buffer = io.BytesIO()
    torch.save(model.state_dict(), buffer)
    return buffer.getbuffer().nbytes / (1024 * 1024)


def jumlah_parameter(model):
    return sum(p.numel() for p in model.parameters())


def waktu_torch(model, device, runs, warmup):
    import torch

    model = model.to(device)
    x = torch.randn(*INPUT_SHAPE, device=device)
    pakai_cuda = device.type == "cuda"
    hasil = []
    with torch.no_grad():
        for _ in range(warmup):
            model(x)
        if pakai_cuda:
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
        for _ in range(runs):
            if pakai_cuda:
                torch.cuda.synchronize()
            t0 = time.perf_counter()
            model(x)
            if pakai_cuda:
                torch.cuda.synchronize()
            hasil.append((time.perf_counter() - t0) * 1000.0)
    memori = torch.cuda.max_memory_allocated() / (1024 * 1024) if pakai_cuda else None
    return np.array(hasil), memori


def ekspor_onnx(model, path):
    import torch

    x = torch.randn(*INPUT_SHAPE)
    argumen = dict(input_names=["input"], output_names=["output"], opset_version=17)
    try:
        torch.onnx.export(model, x, str(path), dynamo=False, **argumen)
    except TypeError:
        torch.onnx.export(model, x, str(path), **argumen)


def waktu_onnx(path, runs, warmup):
    import onnxruntime as ort

    sesi = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    x = np.random.randn(*INPUT_SHAPE).astype(np.float32)
    for _ in range(warmup):
        sesi.run(None, {"input": x})
    hasil = []
    for _ in range(runs):
        t0 = time.perf_counter()
        sesi.run(None, {"input": x})
        hasil.append((time.perf_counter() - t0) * 1000.0)
    return np.array(hasil)


def ukur_satu(nama, path, runs, pakai_gpu, pakai_onnx, folder_onnx, hapus_onnx):
    import torch

    print(f"\nMengukur {nama} dari {path}")
    model = muat_model(path)
    baris = {
        "nama": nama,
        "parameter": jumlah_parameter(model),
        "ukuran_mb": ukuran_state_dict_mb(model),
        "gpu_mem_mb": None, "gpu_ms_mean": None, "gpu_ms_std": None,
        "cpu_ms_mean": None, "cpu_ms_std": None,
        "onnx_mb": None, "onnx_cpu_ms_mean": None, "onnx_cpu_ms_std": None,
    }

    cpu = torch.device("cpu")
    waktu, _ = waktu_torch(model, cpu, runs, warmup=3)
    baris["cpu_ms_mean"], baris["cpu_ms_std"] = waktu.mean(), waktu.std(ddof=1)
    print(f"  CPU: {waktu.mean():.1f} ± {waktu.std(ddof=1):.1f} ms")

    if pakai_gpu:
        gpu = torch.device("cuda")
        waktu, memori = waktu_torch(model, gpu, runs, warmup=20)
        baris["gpu_ms_mean"], baris["gpu_ms_std"] = waktu.mean(), waktu.std(ddof=1)
        baris["gpu_mem_mb"] = memori
        print(f"  GPU: {waktu.mean():.2f} ± {waktu.std(ddof=1):.2f} ms, memori puncak {memori:.0f} MB")
        model = model.to(cpu)
        torch.cuda.empty_cache()

    if pakai_onnx:
        try:
            folder_onnx.mkdir(parents=True, exist_ok=True)
            file_onnx = folder_onnx / f"{nama.lower().replace(' ', '_')}.onnx"
            ekspor_onnx(model, file_onnx)
            baris["onnx_mb"] = file_onnx.stat().st_size / (1024 * 1024)
            print(f"  ONNX: {baris['onnx_mb']:.1f} MB")
            try:
                waktu = waktu_onnx(file_onnx, runs, warmup=3)
                baris["onnx_cpu_ms_mean"], baris["onnx_cpu_ms_std"] = waktu.mean(), waktu.std(ddof=1)
                print(f"  ONNX CPU: {waktu.mean():.1f} ± {waktu.std(ddof=1):.1f} ms")
            except ImportError:
                print("  onnxruntime belum terpasang, waktu ONNX dilewati. Pasang dengan: pip install onnxruntime")
            if hapus_onnx:
                file_onnx.unlink()
        except Exception as error:
            print(f"  Ekspor ONNX gagal dan dilewati: {error}")
    return baris


def info_perangkat(pakai_gpu, runs):
    import torch

    info = {
        "tanggal": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "sistem": f"{platform.system()} {platform.release()}",
        "cpu": platform.processor() or "tidak diketahui",
        "jumlah_cpu_logis": os.cpu_count(),
        "thread_torch_cpu": torch.get_num_threads(),
        "gpu": torch.cuda.get_device_name(0) if pakai_gpu else "tidak dipakai",
        "torch": torch.__version__,
        "input": "1 x 3 x 224 x 224, batch 1, FP32",
        "jumlah_percobaan": runs,
    }
    return info


def _fmt(nilai, desimal=1):
    return "-" if nilai is None or (isinstance(nilai, float) and np.isnan(nilai)) else f"{nilai:.{desimal}f}"


def _fmt_ms(mean, std, desimal=1):
    return "-" if mean is None else f"{mean:.{desimal}f} ± {std:.{desimal}f}"


def _rasio(a, b):
    if a is None or b is None or b == 0:
        return None
    return a / b


def buat_tabel_teks(baris, info):
    teacher, student = baris[0], baris[1]
    tabel = pd.DataFrame([
        {
            "Model": b["nama"],
            "Parameter": f"{b['parameter']:,}",
            "Ukuran (MB)": _fmt(b["ukuran_mb"]),
            "Ukuran (KB)": f"{b['ukuran_mb'] * 1024:,.0f}",
            "Memori GPU puncak (MB)": _fmt(b["gpu_mem_mb"], 0),
            "Waktu GPU (ms)": _fmt_ms(b["gpu_ms_mean"], b["gpu_ms_std"], 2),
            "Waktu CPU (ms)": _fmt_ms(b["cpu_ms_mean"], b["cpu_ms_std"], 1),
            "ONNX (MB)": _fmt(b["onnx_mb"]),
            "Waktu ONNX CPU (ms)": _fmt_ms(b["onnx_cpu_ms_mean"], b["onnx_cpu_ms_std"], 1),
        }
        for b in baris
    ])
    rasio = {
        "parameter": _rasio(teacher["parameter"], student["parameter"]),
        "ukuran": _rasio(teacher["ukuran_mb"], student["ukuran_mb"]),
        "waktu GPU": _rasio(teacher["gpu_ms_mean"], student["gpu_ms_mean"]),
        "waktu CPU": _rasio(teacher["cpu_ms_mean"], student["cpu_ms_mean"]),
        "waktu ONNX CPU": _rasio(teacher["onnx_cpu_ms_mean"], student["onnx_cpu_ms_mean"]),
    }
    teks = [
        "Pengukuran deployment, diukur di laptop (bukan di HP)",
        "",
        "Perangkat dan pengaturan:",
        *[f"  {k}: {v}" for k, v in info.items()],
        "",
        tabel.T.to_string(header=False),
        "",
        "Rasio teacher dibanding student (berapa kali lebih besar atau lebih lambat):",
        *[f"  {k}: {_fmt(v)} kali" for k, v in rasio.items() if v is not None],
        "",
        "Catatan: student dengan KD dan tanpa KD berarsitektur sama, sehingga ukuran dan kecepatannya identik.",
        "Waktu inferensi adalah rata-rata ± std dari seluruh percobaan, setelah pemanasan.",
    ]
    return "\n".join(teks), tabel, rasio


def buat_grafik(baris, path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib belum terpasang, grafik dilewati.")
        return
    nama = [b["nama"] for b in baris]
    panel = [
        ("Ukuran model (MB)", [b["ukuran_mb"] for b in baris], None),
        ("Waktu inferensi GPU (ms)", [b["gpu_ms_mean"] for b in baris], [b["gpu_ms_std"] for b in baris]),
        ("Waktu inferensi CPU (ms)", [b["cpu_ms_mean"] for b in baris], [b["cpu_ms_std"] for b in baris]),
    ]
    panel = [p for p in panel if all(v is not None for v in p[1])]
    fig, axes = plt.subplots(1, len(panel), figsize=(4.2 * len(panel), 4))
    axes = np.atleast_1d(axes)
    for ax, (judul, nilai, galat) in zip(axes, panel):
        bars = ax.bar(nama, nilai, yerr=galat, capsize=4)
        ax.set_title(judul)
        for bar, v in zip(bars, nilai):
            ax.text(bar.get_x() + bar.get_width() / 2, v, f"{v:,.1f}", ha="center", va="bottom", fontsize=9)
        ax.set_ylim(0, max(nilai) * 1.15)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def tulis_laporan(baris, info):
    OUT_RINGKASAN.mkdir(parents=True, exist_ok=True)
    teks, tabel, rasio = buat_tabel_teks(baris, info)
    (OUT_RINGKASAN / "deployment.txt").write_text(teks, encoding="utf-8")
    pd.DataFrame(baris).to_csv(OUT_RINGKASAN / "deployment.csv", index=False)
    buat_grafik(baris, OUT_RINGKASAN / "deployment.png")
    return teks


def main():
    import torch
    from pilih_teacher import pilih_teacher

    parser = argparse.ArgumentParser(description="Ukuran model dan waktu inferensi teacher vs student")
    parser.add_argument("--runs", type=int, default=100, help="jumlah percobaan waktu (default 100)")
    parser.add_argument("--teacher", type=str, default="", help="path best.pt teacher (default: teacher terpilih)")
    parser.add_argument("--student", type=str, default="", help="path best.pt student (default: student_kd_seed1)")
    parser.add_argument("--threads", type=int, default=None, help="jumlah thread CPU torch")
    parser.add_argument("--onnx", action="store_true", help="ekspor ONNX dan ukur juga")
    parser.add_argument("--simpan-onnx-teacher", action="store_true", help="jangan hapus file ONNX teacher")
    args = parser.parse_args()

    if args.threads:
        torch.set_num_threads(args.threads)
    pakai_gpu = torch.cuda.is_available()
    if not pakai_gpu:
        print("GPU tidak terdeteksi, hanya CPU yang diukur.")

    path_teacher = args.teacher or pilih_teacher(final=True)["path"]
    path_student = args.student or str(OUT_DIR / "student_kd_seed1" / "best.pt")
    for path in (path_teacher, path_student):
        if not Path(path).exists():
            raise SystemExit(f"File tidak ditemukan: {path}")

    folder_onnx = OUT_RINGKASAN / "onnx"
    baris = [
        ukur_satu("Teacher", path_teacher, args.runs, pakai_gpu, args.onnx, folder_onnx,
                  hapus_onnx=not args.simpan_onnx_teacher),
        ukur_satu("Student", path_student, args.runs, pakai_gpu, args.onnx, folder_onnx, hapus_onnx=False),
    ]
    teks = tulis_laporan(baris, info_perangkat(pakai_gpu, args.runs))
    print("\n" + teks)
    print(f"\nFile tersimpan di {OUT_RINGKASAN}")


if __name__ == "__main__":
    main()

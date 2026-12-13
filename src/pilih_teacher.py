import json

from kd_data import OUT_DIR

TEACHER_FILE = OUT_DIR / "teacher_terpilih.json"


def kandidat_teacher():
    hasil = []
    for folder in sorted(OUT_DIR.glob("teacher_seed*")):
        file_hasil = folder / "hasil_test.json"
        if file_hasil.exists() and (folder / "best.pt").exists():
            data = json.loads(file_hasil.read_text(encoding="utf-8"))
            if "val_acc_terbaik" not in data:
                continue  # run lama (dipilih dengan val loss), dilewati
            hasil.append({
                "seed": int(data["seed"]),
                "val_acc": float(data["val_acc_terbaik"]),
                "path": str(folder / "best.pt"),
            })
    return hasil


def pilih_teacher(final=True, jumlah_wajib=3):
    if final and TEACHER_FILE.exists():
        data = json.loads(TEACHER_FILE.read_text(encoding="utf-8"))
        if "val_acc" not in data:
            raise SystemExit(
                "teacher_terpilih.json berasal dari versi lama (val loss). "
                f"Hapus file {TEACHER_FILE} lalu jalankan lagi."
            )
        path = OUT_DIR / f"teacher_seed{data['seed']}" / "best.pt"
        if not path.exists():
            raise SystemExit(f"Teacher terpilih (seed {data['seed']}) tidak ditemukan di {path}")
        return {"seed": data["seed"], "val_acc": data["val_acc"], "path": str(path)}

    kandidat = kandidat_teacher()
    if not kandidat:
        raise SystemExit("Belum ada teacher yang selesai di folder hasil.")
    if final and len(kandidat) < jumlah_wajib:
        raise SystemExit(
            f"Teacher yang selesai baru {len(kandidat)} dari {jumlah_wajib}. "
            "Selesaikan semua seed teacher dulu agar pemilihan teacher adil."
        )

    terbaik = max(kandidat, key=lambda k: k["val_acc"])
    if final:
        TEACHER_FILE.write_text(json.dumps({
            "seed": terbaik["seed"],
            "val_acc": terbaik["val_acc"],
            "kandidat": [{"seed": k["seed"], "val_acc": k["val_acc"]} for k in kandidat],
            "aturan": "teacher dengan akurasi val terbaik tertinggi di antara seluruh seed",
        }, indent=2), encoding="utf-8")
    return terbaik


if __name__ == "__main__":
    for k in kandidat_teacher():
        print(f"teacher seed {k['seed']}: akurasi val terbaik {k['val_acc']:.4f}")
    pilihan = pilih_teacher(final=False)
    print(f"Terpilih untuk KD: seed {pilihan['seed']}")

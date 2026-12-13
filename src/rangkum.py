import json

import numpy as np
import pandas as pd

from kd_data import OUT_DIR

KONDISI = [
    ("teacher", "Teacher"),
    ("student_tanpa_kd", "Student tanpa KD"),
    ("student_kd", "Student dengan KD"),
]
METRIK = [
    ("accuracy", "Akurasi"),
    ("precision_weighted", "Precision (weighted)"),
    ("recall_weighted", "Recall (weighted)"),
    ("f1_weighted", "F1 (weighted)"),
    ("precision_macro", "Precision (macro)"),
    ("recall_macro", "Recall (macro)"),
    ("f1_macro", "F1 (macro)"),
]
GRAFIK_METRIK = ["accuracy", "f1_weighted", "f1_macro", "recall_macro"]
BUKAN_KELAS = {"recall_weighted", "recall_macro"}
OUT_RINGKASAN = OUT_DIR / "ringkasan"


def muat_semua():
    baris = []
    for kunci, label in KONDISI:
        for folder in sorted(OUT_DIR.glob(f"{kunci}_seed*")):
            file_hasil = folder / "hasil_test.json"
            if not file_hasil.exists():
                continue
            data = json.loads(file_hasil.read_text(encoding="utf-8"))
            baris.append({"kondisi": kunci, "label": label, "seed": data["seed"], **data["test"]})
    return pd.DataFrame(baris)


def nama_kelas(df):
    return sorted(
        c.replace("recall_", "") for c in df.columns
        if c.startswith("recall_") and c not in BUKAN_KELAS
    )


def mean_std(df, kolom):
    hasil = {}
    for kunci, label in KONDISI:
        sub = df[df.kondisi == kunci]
        if sub.empty:
            continue
        ddof = 1 if len(sub) > 1 else 0
        hasil[kunci] = {
            "label": label,
            "n": len(sub),
            "mean": sub[kolom].mean(),
            "std": sub[kolom].std(ddof=ddof) if len(sub) > 1 else 0.0,
        }
    return hasil


def tabel_ringkasan(df, kolom_daftar):
    baris = []
    for kunci, label in KONDISI:
        sub = df[df.kondisi == kunci]
        if sub.empty:
            continue
        item = {"Kondisi": label, "n run": len(sub)}
        for kolom, judul in kolom_daftar:
            std = sub[kolom].std(ddof=1) if len(sub) > 1 else 0.0
            item[judul] = f"{sub[kolom].mean() * 100:.2f} ± {std * 100:.2f}"
        baris.append(item)
    return pd.DataFrame(baris)


def selisih_kd(df, kolom_daftar):
    tanpa = df[df.kondisi == "student_tanpa_kd"]
    dengan = df[df.kondisi == "student_kd"]
    if tanpa.empty or dengan.empty:
        return None
    baris = []
    for kolom, judul in kolom_daftar:
        baris.append({
            "Metrik": judul,
            "Tanpa KD": f"{tanpa[kolom].mean() * 100:.2f}",
            "Dengan KD": f"{dengan[kolom].mean() * 100:.2f}",
            "Selisih (poin persen)": f"{(dengan[kolom].mean() - tanpa[kolom].mean()) * 100:+.2f}",
        })
    return pd.DataFrame(baris)


def import_pyplot():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        return plt
    except ImportError:
        print("matplotlib belum terpasang, grafik dilewati.")
        return None


def grafik_grup(plt, df, kolom_daftar, judul_kolom, judul, path, ukuran):
    kondisi_ada = [(k, l) for k, l in KONDISI if not df[df.kondisi == k].empty]
    jumlah = len(kondisi_ada)
    lebar = 0.8 / jumlah
    posisi = np.arange(len(kolom_daftar))

    fig, ax = plt.subplots(figsize=ukuran)
    for i, (kunci, label) in enumerate(kondisi_ada):
        sub = df[df.kondisi == kunci]
        rata = [sub[k].mean() for k in kolom_daftar]
        simpang = [sub[k].std(ddof=1) if len(sub) > 1 else 0.0 for k in kolom_daftar]
        ax.bar(posisi + i * lebar - 0.4 + lebar / 2, rata, lebar, yerr=simpang, capsize=3, label=label)
    ax.set_xticks(posisi)
    ax.set_xticklabels(judul_kolom)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Nilai (mean ± std)")
    ax.set_title(judul)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    df = muat_semua()
    if df.empty:
        raise SystemExit(f"Belum ada hasil yang selesai di {OUT_DIR}")
    OUT_RINGKASAN.mkdir(parents=True, exist_ok=True)

    kelas = nama_kelas(df)
    kolom_kelas = [(f"recall_{c}", f"Recall {c}") for c in kelas]

    df.sort_values(["kondisi", "seed"]).to_csv(OUT_RINGKASAN / "semua_run.csv", index=False)

    ringkas = tabel_ringkasan(df, METRIK)
    per_kelas = tabel_ringkasan(df, kolom_kelas)
    ringkas.to_csv(OUT_RINGKASAN / "ringkasan_metrik.csv", index=False)
    per_kelas.to_csv(OUT_RINGKASAN / "ringkasan_recall_kelas.csv", index=False)

    bagian = [
        "Hasil test, dalam persen, mean ± std (std sampel, ddof = 1)",
        "",
        ringkas.to_string(index=False),
        "",
        "Recall per kelas",
        "",
        per_kelas.to_string(index=False),
    ]
    selisih = selisih_kd(df, METRIK + kolom_kelas)
    if selisih is not None:
        selisih.to_csv(OUT_RINGKASAN / "selisih_kd.csv", index=False)
        bagian += ["", "Student dengan KD dibanding tanpa KD (rata-rata)", "", selisih.to_string(index=False)]
    teks = "\n".join(bagian)
    (OUT_RINGKASAN / "ringkasan.txt").write_text(teks, encoding="utf-8")
    print(teks)

    plt = import_pyplot()
    if plt is not None:
        judul_metrik = [dict(METRIK)[k] for k in GRAFIK_METRIK]
        grafik_grup(plt, df, GRAFIK_METRIK, judul_metrik,
                    "Perbandingan metrik test", OUT_RINGKASAN / "perbandingan_metrik.png", (9, 4.5))
        grafik_grup(plt, df, [k for k, _ in kolom_kelas], kelas,
                    "Recall per kelas pada data test", OUT_RINGKASAN / "perbandingan_recall_kelas.png", (11, 4.5))
    print(f"\nSemua file ringkasan tersimpan di {OUT_RINGKASAN}")


if __name__ == "__main__":
    main()

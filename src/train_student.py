import argparse

from kd_common import Config, run_experiment
from pilih_teacher import pilih_teacher


def main():
    parser = argparse.ArgumentParser(description="Training student MobileNetV2")
    parser.add_argument("--seed", type=int, required=True, help="seed run, misalnya 1, 2, atau 3")
    parser.add_argument("--kd", action="store_true", help="aktifkan knowledge distillation dari teacher")
    parser.add_argument("--epochs", type=int, default=None, help="jumlah epoch (default 100, uji 2, cek 8)")
    parser.add_argument("--uji", action="store_true", help="uji kode: data kecil, hasil ke folder uji_*")
    parser.add_argument("--cek", action="store_true", help="cek belajar: data penuh, 8 epoch, hasil ke folder cek_*")
    parser.add_argument("--l2", type=float, default=0.5, help="nilai L2 pada FC 256 (paper: 0.5)")
    parser.add_argument("--suhu", type=float, default=4.0, help="temperatur T untuk KD")
    parser.add_argument("--lambda-kd", type=float, default=0.6, help="bobot loss KD")
    parser.add_argument("--tanpa-t2", action="store_true", help="KD tanpa faktor T kuadrat (persis rumus paper)")
    parser.add_argument("--tanpa-amp", action="store_true", help="matikan mixed precision")
    parser.add_argument("--teacher", type=str, default="", help="path best.pt teacher (default: dipilih otomatis)")
    parser.add_argument("--pilih", choices=["accuracy", "val_loss"], default="accuracy",
                        help="kriteria pilih epoch terbaik (default: accuracy, sama dengan teacher)")
    parser.add_argument("--patience", type=int, default=25,
                        help="early stopping: berhenti jika kriteria tidak membaik selama N epoch (0 = mati)")
    args = parser.parse_args()

    if args.uji and args.cek:
        parser.error("Pilih salah satu: --uji atau --cek")

    name = "student_kd" if args.kd else "student_tanpa_kd"
    if args.cek:
        name = "cek_" + name

    if args.epochs is not None:
        epochs = args.epochs
    elif args.uji:
        epochs = 2
    elif args.cek:
        epochs = 8
    else:
        epochs = 100

    teacher_path = ""
    if args.kd:
        if args.teacher:
            teacher_path = args.teacher
        else:
            pilihan = pilih_teacher(final=not (args.uji or args.cek))
            teacher_path = pilihan["path"]
            print(f"Teacher untuk KD: seed {pilihan['seed']} (val acc terbaik {pilihan['val_acc']:.4f})")

    # Student tanpa KD dan dengan KD memakai kriteria dan early stopping yang sama
    # (juga sama dengan teacher), supaya perbandingannya adil.
    cfg = Config(
        name=name,
        arch="mobilenet",
        seed=args.seed,
        epochs=epochs,
        l2=args.l2,
        sched_factor=0.3,
        sched_patience=15,
        amp=not args.tanpa_amp,
        kd=args.kd,
        kd_lambda=args.lambda_kd,
        kd_temperature=args.suhu,
        kd_use_t2=not args.tanpa_t2,
        teacher_path=teacher_path,
        small=args.uji,
        select_by=args.pilih,
        stop_patience=args.patience,
    )
    run_experiment(cfg)


if __name__ == "__main__":
    main()

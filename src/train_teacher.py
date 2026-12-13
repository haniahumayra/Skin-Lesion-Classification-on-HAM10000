import argparse

from kd_common import Config, run_experiment


def main():
    parser = argparse.ArgumentParser(description="Training teacher RegNetY-32GF")
    parser.add_argument("--seed", type=int, required=True, help="seed run, misalnya 1, 2, atau 3")
    parser.add_argument("--epochs", type=int, default=None, help="jumlah epoch (default 50, mode uji 2)")
    parser.add_argument("--uji", action="store_true", help="uji cepat: data kecil, hasil ke folder uji_*")
    parser.add_argument("--tanpa-amp", action="store_true", help="matikan mixed precision")
    parser.add_argument("--patience", type=int, default=15, help="early stopping: berhenti jika akurasi val tidak membaik selama N epoch (0 = mati)")
    args = parser.parse_args()

    cfg = Config(
        name="teacher",
        arch="regnet",
        seed=args.seed,
        epochs=args.epochs if args.epochs is not None else (2 if args.uji else 50),
        l2=0.01,
        sched_factor=0.1,
        sched_patience=10,
        amp=not args.tanpa_amp,
        small=args.uji,
        select_by="accuracy",
        stop_patience=args.patience,
    )
    run_experiment(cfg)


if __name__ == "__main__":
    main()

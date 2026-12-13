from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

# Folder data = folder "data" di samping file ini (tidak perlu ubah path lagi)
DATA_DIR = Path(__file__).resolve().parent / "data"
meta = pd.read_csv(DATA_DIR / "HAM10000_metadata.csv")

sgkf = StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=42)
folds = [te for _, te in sgkf.split(meta, meta["dx"], groups=meta["lesion_id"])]

meta["split"] = "train"
meta.loc[meta.index[folds[0]], "split"] = "test"   # ~14%
meta.loc[meta.index[folds[1]], "split"] = "val"    # ~14%

meta.to_csv(DATA_DIR / "split.csv", index=False)

print(meta["split"].value_counts())
print("\nDistribusi kelas per split:")
print(pd.crosstab(meta["split"], meta["dx"]))

# Cek tidak ada lesi yang muncul di dua split
g = meta.groupby("lesion_id")["split"].nunique()
print("\nLesi yang bocor antar split:", int((g > 1).sum()), "(harus 0)")

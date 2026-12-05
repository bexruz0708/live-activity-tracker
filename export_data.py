#!/usr/bin/env python
"""export_data.py: bazadagi ma'lumotni Google Colab / pandas uchun CSV qilib chiqaradi.

    python export_data.py          # exports/windows.csv va exports/features.csv

windows.csv  : xom oynalar (samples_json ustunida [[t_ms, x, y, z], ...])
features.csv : har oyna uchun 31 ta feature (ml/features.py)
Ikkalasida 'role' ustuni bor: Colab'da tahlil va tanlov uchun FAQAT role == "train" qatorlarini ishlating.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from backend import config, database
from ml import data as mldata
from ml.features import FEATURE_NAMES, WindowFeatures


def export(out_dir=None, db_path=None) -> tuple[Path, Path] | None:
    if db_path:
        config.DB_PATH = str(db_path)
        config.DATABASE_URL = ""
    out = Path(out_dir or config.EXPORT_DIR)
    database.init_db()
    df = mldata.load_windows()
    if df.empty:
        print("The database has no windows yet.")
        return None
    df["role"] = df["user_id"].map(mldata.ensure_roles(df)).fillna("unassigned")
    out.mkdir(parents=True, exist_ok=True)

    meta = ["id", "created_at", "user_id", "session_id", "label", "sample_rate", "phone_model", "role"]
    raw = df[meta].copy()
    raw["samples_json"] = [json.dumps(s.round(4).tolist()) for s in df["samples"]]
    raw_path = out / "windows.csv"
    raw.to_csv(raw_path, index=False)

    feats = pd.DataFrame(WindowFeatures().transform(df["samples"].tolist()), columns=FEATURE_NAMES)
    feat_path = out / "features.csv"
    pd.concat([df[meta].reset_index(drop=True), feats], axis=1).to_csv(feat_path, index=False)
    print(f"{len(df)} windows -> {raw_path}, {feat_path}")
    return raw_path, feat_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--db")
    parser.add_argument("--out")
    a = parser.parse_args()
    sys.exit(0 if export(a.out, a.db) or True else 1)

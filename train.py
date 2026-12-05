#!/usr/bin/env python
"""train.py: modelni bazadan BITTA komanda bilan qayta o'qitadi.

    python train.py            # ishlab chiqish rejimi: odamlar bo'yicha CV, yangi versiya saqlanadi.
                               # Test odamlariga TEGILMAYDI.
    python train.py --release  # xuddi shu + yakuniy test BIR MARTA hisoblanib model_vN.json ga yoziladi

Nima qiladi:
  1. Bazadan xom oynalarni o'qiydi va tekshiradi.
  2. Odamlarni 'train' / 'test' ga ajratadi (bir marta belgilanadi va saqlanadi; ml/split.py).
  3. Faqat 'train' odamlarida, odamlar bo'yicha cross-validation bilan hamma variantni (2 baseline + kNN,
     decision tree, Gaussian NB) solishtiradi. Har bir sinov docs/experiment_log.csv ga qator bo'lib yoziladi.
  4. Eng yaxshisini BITTA Pipeline (WindowFeatures -> scaler -> model) qilib o'qitadi.
  5. models/model_vN.joblib va models/model_vN.json (metrikalar) saqlaydi.
  6. docs/error_analysis_vN.csv ga eng yomon 20 ta xatoni yozadi (qo'lda to'ldirish uchun).

Haqiqiy ma'lumot yetarli bo'lmasa, kodni sun'iy ma'lumot bilan sinash mumkin:
    python -m tests.synthetic --db fake.db
    python train.py --db fake.db --models-dir fake_models --no-log
"""
import argparse
import csv
import json
import platform
import subprocess
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone

from backend import config, database
from ml import data as mldata
from ml import evaluation, modeling, registry
from ml.features import FEATURE_NAMES, WindowFeatures

LOG_HEADER = ["#", "Date", "What changed", "Why we tried it", "CV score", "Kept?"]


class TrainingError(Exception):
    """O'qitib bo'lmaydigan holat (ma'lumot yetarli emas va h.k.). Xabar foydalanuvchiga ko'rsatiladi."""


def _git_commit() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=config.BASE_DIR,
                             capture_output=True, text=True, timeout=5)
        return out.stdout.strip() or None
    except Exception:  # noqa: BLE001
        return None


def _append_experiment_log(path: Path, rows: list[list[str]]) -> None:
    """Jurnalga qator qo'shadi. Hech qachon o'chirmaydi va qayta yozmaydi (handbook talabi)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = 0
    if path.exists() and path.stat().st_size > 0:
        with open(path, newline="", encoding="utf-8") as f:
            existing = max(0, sum(1 for _ in csv.reader(f)) - 1)
    write_header = not path.exists() or path.stat().st_size == 0
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow(LOG_HEADER)
        for i, row in enumerate(rows, start=existing + 1):
            writer.writerow([i, *row])


def run(db_path=None, models_dir=None, log_dir=None, release=False, version=None,
        write_logs=True, force=False, quiet=False) -> dict:
    """O'qitishning to'liq jarayoni. Metrikalar lug'atini (model_vN.json mazmuni) qaytaradi."""
    say = (lambda *args: None) if quiet else print
    if db_path:
        config.DB_PATH = str(db_path)
        config.DATABASE_URL = ""          # --db berilsa, har doim shu SQLite fayl (Postgres emas)
    models_dir = Path(models_dir or config.MODELS_DIR)
    log_dir = Path(log_dir or config.DOCS_DIR)
    database.init_db()

    # ---- 1. ma'lumot ----
    df = mldata.load_windows()
    problems, warnings = mldata.check_dataset(df)
    if problems:
        raise TrainingError("\n".join(problems))
    for warning in warnings:
        say("WARNING:", warning)

    # ---- 2. odamlar bo'yicha bo'linish ----
    roles = mldata.ensure_roles(df)
    df["role"] = df["user_id"].map(roles)
    train_df = df[df["role"] == "train"].reset_index(drop=True)
    test_df = df[df["role"] == "test"].reset_index(drop=True)
    n_train_users = train_df["user_id"].nunique()
    if n_train_users < 2:
        raise TrainingError("Fewer than 2 training people. Record data from more people.")
    if release and test_df.empty:
        raise TrainingError("No held-out test people yet; cannot do a release evaluation.")

    version = version or registry.next_version(models_dir)
    model_path, meta_path = registry.paths(models_dir, version)
    if model_path.exists() and not force:
        raise TrainingError(
            f"model_v{version} already exists. A released version never changes: train a new version "
            f"(omit --version) or pass --force if you really mean to overwrite it.")

    say(f"\nData: {len(df)} windows from {df['user_id'].nunique()} people "
        f"(train: {len(train_df)} windows / {n_train_users} people; held-out test: "
        f"{len(test_df)} windows / {test_df['user_id'].nunique()} people, not touched until --release)")

    # ---- 3. feature'lar va odamlar bo'yicha CV (faqat o'quv odamlarida) ----
    train_samples = train_df["samples"].tolist()
    X_train = WindowFeatures().transform(train_samples)
    y_train = train_df["label"].to_numpy()
    groups = train_df["user_id"].to_numpy()
    n_splits = min(5, n_train_users)
    cands = modeling.candidates()

    cv = {name: evaluation.group_cv(c.estimator, X_train, y_train, groups, n_splits) for name, c in cands.items()}
    eligible = [name for name in cands if name != "dummy"]       # dummy 'model' sifatida chiqarilmaydi
    best_name = max(eligible, key=lambda name: cv[name]["macro_f1_mean"])
    best = cands[best_name]

    table = pd.DataFrame([
        {"candidate": name, "cv macro F1": f"{r['macro_f1_mean']:.3f} ± {r['macro_f1_std']:.3f}",
         "cv accuracy": f"{r['accuracy_mean']:.3f}", "selected": "<--" if name == best_name else ""}
        for name, r in cv.items()
    ])
    say(f"\nCross-validation by person ({n_splits} folds, training people only):")
    say(table.to_string(index=False))
    if best.is_baseline:
        say("\nNOTE: the smart baseline beat every course model. Report this honestly; it is allowed.")

    random_f1 = evaluation.random_split_f1(best.estimator, X_train, y_train)
    say(f"\nBest = {best_name}. Random window split macro F1 = {random_f1:.3f} (too optimistic) "
        f"vs by-person CV = {cv[best_name]['macro_f1_mean']:.3f} (the honest one).")

    # ---- 4. yakuniy model: BITTA Pipeline, faqat o'quv odamlarida o'qitiladi ----
    pipeline = modeling.full_pipeline(clone(best.estimator)).fit(train_samples, y_train)

    # Himoya: Pipeline (xom oyna) va feature massivi ustidagi model bir xil javob berishi shart
    probe = slice(0, min(200, len(y_train)))
    tail = clone(best.estimator).fit(X_train, y_train)
    if not (tail.predict(X_train[probe]) == pipeline.predict(train_samples[: probe.stop])).all():
        raise TrainingError("Pipeline and feature-matrix model disagree: training-serving skew bug.")

    # ---- 5. yakuniy test: faqat --release da va faqat BIR MARTA ----
    test = test_all = None
    if release:
        test_samples = test_df["samples"].tolist()
        y_test = test_df["label"].to_numpy()
        test = evaluation.scores(y_test, pipeline.predict(test_samples))     # aynan joylanadigan model
        X_test = WindowFeatures().transform(test_samples)
        test_all = {name: evaluation.scores(y_test, clone(c.estimator).fit(X_train, y_train).predict(X_test))
                    for name, c in cands.items()}
        say(f"\nHELD-OUT TEST (evaluated once, {test_df['user_id'].nunique()} people never seen in training):")
        say(pd.DataFrame([{"candidate": n, "test macro F1": f"{s['macro_f1']:.3f}",
                           "test accuracy": f"{s['accuracy']:.3f}"} for n, s in test_all.items()]).to_string(index=False))

    # ---- 6. saqlash ----
    meta = {
        "version": version,
        "created_at": database.now_iso(),
        "status": "release" if release else "dev",
        "model": {
            "name": best_name,
            "description": best.what,
            "pipeline_steps": [name for name, _ in pipeline.steps],
            "classes": [str(c) for c in pipeline.classes_],
            "features": list(FEATURE_NAMES),
        },
        "data": {
            "n_windows": int(len(df)),
            "n_people": int(df["user_id"].nunique()),
            "n_sessions": int(df["session_id"].nunique()),
            "date_range": [str(df["created_at"].min()), str(df["created_at"].max())],
            "windows_per_activity": {k: int(v) for k, v in df["label"].value_counts().items()},
            "phone_models": {k: int(v) for k, v in df["phone_model"].value_counts().items()},
            "sample_rate_hz": {"min": float(df["sample_rate"].min()), "max": float(df["sample_rate"].max())},
            "train_windows": int(len(train_df)), "train_people": int(n_train_users),
            "test_windows": int(len(test_df)), "test_people": int(test_df["user_id"].nunique()),
        },
        "split": "by person; roles assigned once and stored in the database (user_split); the model is "
                 "trained on 'train' people only",
        "cv": {
            "method": f"GroupKFold by person, {n_splits} folds, training people only",
            "selected": best_name,
            "results": {name: {k: r[k] for k in ("macro_f1_mean", "macro_f1_std", "accuracy_mean", "n_splits")}
                        for name, r in cv.items()},
        },
        "random_split_macro_f1": random_f1,
        "test": test,
        "test_all_candidates": test_all,
        "environment": {"python": platform.python_version(), "scikit-learn": sklearn.__version__,
                        "numpy": np.__version__, "pandas": pd.__version__},
        "git_commit": _git_commit(),
    }
    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, model_path)
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    say(f"\nSaved {model_path} and {meta_path}")
    if not registry.has_pointer(models_dir):
        registry.set_current(models_dir, version)
        say(f"v{version} is the first model, so it is now the live version (models/current.json).")
    else:
        say(f"Live version unchanged (v{registry.current_version(models_dir)}). A new version goes live only "
            f"after you promote it deliberately.")

    # ---- 7. jurnal va xatolar tahlili varag'i ----
    if write_logs:
        today = database.now_iso()[:10]
        rows = []
        for name, c in cands.items():
            r = cv[name]
            kept = "Yes (reference)" if c.is_baseline else ("Yes" if name == best_name else "No")
            rows.append([today, f"{c.what} [{len(train_df)} windows, {n_train_users} people]", c.why,
                         f"{r['macro_f1_mean']:.3f} ± {r['macro_f1_std']:.3f} macro F1 (CV by person)", kept])
        _append_experiment_log(log_dir / "experiment_log.csv", rows)

        worst = evaluation.worst_predictions(train_df, y_train, cv[best_name]["oof_pred"],
                                             cv[best_name]["oof_proba"], cv[best_name]["classes"], n=20)
        worst.to_csv(log_dir / f"error_analysis_v{version}.csv", index=False)
        say(f"Appended {len(rows)} rows to {log_dir / 'experiment_log.csv'}; "
            f"wrote {log_dir / f'error_analysis_v{version}.csv'} (fill in Cause and Note by hand).")
    return meta


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Rebuild the model from the database.")
    parser.add_argument("--db", help="boshqa baza fayli (masalan sun'iy ma'lumot bilan sinash uchun)")
    parser.add_argument("--models-dir", help="modellar papkasi (standart: models/)")
    parser.add_argument("--release", action="store_true", help="yakuniy testni BIR MARTA hisoblab JSON ga yozadi")
    parser.add_argument("--version", type=int, help="versiya raqami (standart: keyingi bo'sh raqam)")
    parser.add_argument("--force", action="store_true", help="mavjud versiyani ustidan yozadi (odatda KERAK EMAS)")
    parser.add_argument("--no-log", action="store_true", help="tajriba jurnali va xatolar varag'ini yozmaydi")
    args = parser.parse_args(argv)
    try:
        run(db_path=args.db, models_dir=args.models_dir, release=args.release, version=args.version,
            write_logs=not args.no_log, force=args.force)
    except TrainingError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Model versiyalari: models/model_v1.joblib + model_v1.json, ... va qaysi biri 'jonli' ekani.

Jonli versiya tanlash tartibi:
  1. MODEL_VERSION muhit o'zgaruvchisi (masalan MODEL_VERSION=1),
  2. models/current.json faylidagi "version",
  3. eng katta raqamli versiya.
Yangi versiya o'qitilganda u avtomatik jonliga chiqmaydi (faqat birinchi model chiqadi): v2 ni v1 ning
o'rniga qo'yish alohida, ongli qadam bo'lishi kerak (promotion gate).
"""
import json
import os
import re
from pathlib import Path

import joblib

_FILE = re.compile(r"^model_v(\d+)\.joblib$")


def paths(models_dir, version: int) -> tuple[Path, Path]:
    folder = Path(models_dir)
    return folder / f"model_v{version}.joblib", folder / f"model_v{version}.json"


def list_versions(models_dir) -> list[int]:
    folder = Path(models_dir)
    if not folder.is_dir():
        return []
    return sorted(int(m.group(1)) for f in folder.iterdir() if (m := _FILE.match(f.name)))


def next_version(models_dir) -> int:
    versions = list_versions(models_dir)
    return versions[-1] + 1 if versions else 1


def current_version(models_dir) -> int | None:
    env = os.getenv("MODEL_VERSION", "").strip().lstrip("vV")
    if env:
        return int(env)
    pointer = Path(models_dir) / "current.json"
    if pointer.exists():
        return int(json.loads(pointer.read_text(encoding="utf-8"))["version"])
    versions = list_versions(models_dir)
    return versions[-1] if versions else None


def has_pointer(models_dir) -> bool:
    return (Path(models_dir) / "current.json").exists()


def set_current(models_dir, version: int) -> None:
    Path(models_dir).mkdir(parents=True, exist_ok=True)
    (Path(models_dir) / "current.json").write_text(json.dumps({"version": version}), encoding="utf-8")


def load(models_dir, version: int):
    """(pipeline, meta) qaytaradi. meta = model_vN.json mazmuni (bo'lmasa bo'sh lug'at)."""
    model_path, meta_path = paths(models_dir, version)
    pipeline = joblib.load(model_path)
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    return pipeline, meta

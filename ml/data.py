"""Bazadan ma'lumot o'qish va uni tekshirish (pandas)."""
import json

import numpy as np
import pandas as pd

from backend import database, devices
from ml import ACTIVITIES, split

COLUMNS = ["id", "created_at", "user_id", "session_id", "label", "sample_rate", "user_agent", "phone_model", "samples"]


def load_windows() -> pd.DataFrame:
    """Hamma xom oynalar: bir qator = bir oyna. 'samples' ustunida (n, 4) massiv."""
    rows = database.load_windows()
    if not rows:
        return pd.DataFrame(columns=COLUMNS)
    df = pd.DataFrame(rows)
    df["samples"] = df["samples_json"].map(lambda text: np.asarray(json.loads(text), dtype=float))
    # Eski yozuvlarda phone_model bo'sh bo'lishi mumkin: user-agent'dan tiklaymiz
    df["phone_model"] = [
        pm if isinstance(pm, str) and pm else devices.phone_model(ua)
        for pm, ua in zip(df["phone_model"], df["user_agent"])
    ]
    return df.drop(columns="samples_json")[COLUMNS]


def ensure_roles(df: pd.DataFrame) -> dict[str, str]:
    """Hamma odam uchun 'train'/'test' rolini qaytaradi; yangi odamlarga rol berib bazaga saqlaydi."""
    existing = database.get_split()
    new = split.assign_new_roles(df["user_id"].unique(), existing)
    if new:
        database.save_split(new)
    return {**existing, **new}


def check_dataset(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Ma'lumotni tekshiradi. (muammolar, ogohlantirishlar): muammo bo'lsa o'qitib bo'lmaydi."""
    problems, warnings = [], []
    if df.empty:
        return ["The database has no windows yet. Record data on the /record page first."], []

    n_users = df["user_id"].nunique()
    if n_users < split.MIN_PEOPLE:
        problems.append(
            f"Need at least {split.MIN_PEOPLE} people (2 to train on, 1 held out for the final test); found {n_users}.")
    if df["label"].nunique() < 2:
        problems.append("Need at least 2 different activities in the data.")

    missing = [a for a in ACTIVITIES if a not in set(df["label"])]
    if missing:
        warnings.append("No data for: " + ", ".join(missing))
    sessions = df.groupby("label")["session_id"].nunique()
    thin = [f"{label} ({count})" for label, count in sessions.items() if count < 5]
    if thin:
        warnings.append("Fewer than 5 sessions (handbook minimum): " + ", ".join(thin))
    one_class_users = (df.groupby("user_id")["label"].nunique() == 1).sum()
    if one_class_users:
        warnings.append(f"{one_class_users} person(s) recorded only one activity.")
    return problems, warnings

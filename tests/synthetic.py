"""SUN'IY ma'lumot yaratgich. FAQAT kodni sinash uchun: haqiqiy sensor ma'lumoti emas!

Maqsad: haqiqiy odamlar yetarli yozmasdan oldin train.py, ilova va testlar ishlashini tekshirish.
Bunday ma'lumotdan chiqqan natijani hisobotga YOZMANG va uni haqiqiy bazaga aralashtirmang:
alohida fayl ishlating.

    python -m tests.synthetic --db fake.db --people 8
    python train.py --db fake.db --models-dir fake_models --no-log
"""
import argparse
import uuid

import numpy as np

from backend import config, database, devices
from ml import ACTIVITIES

USER_AGENTS = [
    "Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 11; Redmi Note 9) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 Version/17.1 Mobile Safari/604.1",
]

# faoliyat -> (odim chastotasi Hz, vertikal amplituda m/s^2, telefon qiyaligi o'zgarishi gradusda)
MOTION = {
    "sitting": (0.0, 0.0, 12.0),
    "standing": (0.0, 0.0, -4.0),
    "walking": (1.9, 2.6, 4.0),
    "stairs_up": (1.55, 3.0, 8.0),
    "stairs_down": (2.15, 4.2, 0.0),
}


def _person(rng):
    return {
        "cadence": rng.uniform(0.85, 1.15),      # odim tezligi odamdan odamga farq qiladi
        "amp": rng.uniform(0.8, 1.25),           # harakat kuchi ham
        "noise": rng.uniform(0.04, 0.12),
        "pitch": np.deg2rad(rng.normal(40, 12)), # telefonni qanday ushlashi
        "roll": np.deg2rad(rng.normal(0, 8)),
        "rate": int(rng.choice([30, 50, 60, 100])),
        "ua": USER_AGENTS[int(rng.integers(len(USER_AGENTS)))],
    }


def _gravity_axes(pitch, roll):
    g = np.array([np.sin(roll), np.sin(pitch), np.cos(pitch) * np.cos(roll)])
    g /= np.linalg.norm(g)
    e1 = np.cross(g, [0.0, 1.0, 0.0]) if abs(g[1]) < 0.9 else np.cross(g, [1.0, 0.0, 0.0])
    e1 /= np.linalg.norm(e1)
    return g, e1, np.cross(g, e1)


def _signal(activity, t, person, phase, rng):
    """t sekundlarda (mutlaq vaqt). (n, 3) tezlanish qaytaradi."""
    freq, vert_amp, tilt_deg = MOTION[activity]
    g, e1, e2 = _gravity_axes(person["pitch"] + np.deg2rad(tilt_deg), person["roll"])
    if freq == 0.0:  # sitting / standing: deyarli qimirlamaydi, ozgina chayqalish
        sway = 0.03 if activity == "sitting" else 0.09
        vertical = sway * np.sin(2 * np.pi * 0.3 * t + phase)
        side1, side2 = sway * np.sin(2 * np.pi * 0.5 * t + phase), sway * np.cos(2 * np.pi * 0.2 * t)
    else:
        w = 2 * np.pi * freq * person["cadence"] * t + phase
        a = vert_amp * person["amp"]
        if activity == "stairs_up":
            vertical = a * (np.sin(w) + 0.55 * np.sin(2 * w + 0.8))
        elif activity == "stairs_down":
            vertical = a * (np.sin(w) - 0.45 * np.sin(2 * w)) + 1.5 * person["amp"] * np.maximum(0, np.sin(2 * w)) ** 3
        else:
            vertical = a * (np.sin(w) + 0.25 * np.sin(2 * w))
        side1, side2 = 0.9 * person["amp"] * np.sin(w / 2), 0.5 * person["amp"] * np.sin(w + 1.0)
    a_xyz = (9.81 + vertical)[:, None] * g + side1[:, None] * e1 + side2[:, None] * e2
    return a_xyz + rng.normal(0, person["noise"], a_xyz.shape)


def make_windows(n_people=6, sessions=3, windows_per_session=15, seed=0):
    """Qaytaradi: [{user_id, session_id, label, samples, sample_rate, user_agent, phone_model}, ...]"""
    rng = np.random.default_rng(seed)
    rows = []
    for p in range(n_people):
        person = _person(rng)
        user_id = f"u_FAKE{p:06d}"
        for activity in ACTIVITIES:
            for _ in range(sessions):
                session_id = str(uuid.UUID(int=int(rng.integers(0, 2**63)) << 32 | int(rng.integers(0, 2**32))))
                phase = rng.uniform(0, 2 * np.pi)
                clock0 = rng.uniform(1e4, 1e6)  # event.timeStamp brauzerda sahifa ochilgandan beri ms
                for k in range(windows_per_session):
                    n = int(2.0 * person["rate"])
                    dt = 1.0 / person["rate"]
                    t = np.sort(np.arange(n) * dt + rng.uniform(-0.1, 0.1, n) * dt) + k * 2.0   # biroz tebranish (jitter)
                    xyz = _signal(activity, t, person, phase, rng)
                    samples = np.column_stack([clock0 + t * 1000.0, xyz]).round(4).tolist()
                    rows.append({
                        "user_id": user_id, "session_id": session_id, "label": activity, "samples": samples,
                        "sample_rate": float(person["rate"]), "user_agent": person["ua"],
                        "phone_model": devices.phone_model(person["ua"]),
                    })
    return rows


def write_db(db_path, **kwargs) -> int:
    """Sun'iy oynalarni (alohida) bazaga yozadi. Nechta oyna yozilganini qaytaradi."""
    config.DB_PATH = str(db_path)
    config.DATABASE_URL = ""   # sun'iy ma'lumot hech qachon Postgres'ga yozilmasin
    database.init_db()
    rows = make_windows(**kwargs)
    for r in rows:
        database.insert_window(r["user_id"], r["session_id"], r["label"], r["samples"],
                               r["sample_rate"], r["user_agent"], r["phone_model"])
    return len(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--db", default="fake.db", help="yoziladigan baza fayli (haqiqiy data.db EMAS)")
    parser.add_argument("--people", type=int, default=8)
    parser.add_argument("--sessions", type=int, default=3, help="har odam, har faoliyat uchun sessiyalar")
    parser.add_argument("--windows", type=int, default=15, help="har sessiyada oynalar")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    count = write_db(args.db, n_people=args.people, sessions=args.sessions, windows_per_session=args.windows, seed=args.seed)
    print(f"{count} synthetic windows written to {args.db}  (FAKE data: for testing the code only)")

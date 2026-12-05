"""Sozlamalar. Boshqa fayllar o'zgarmas qiymatlarni shu yerdan oladi.

Maxfiy yoki muhitga bog'liq narsalar (DB yo'li, port) `.env` faylidan yoki
muhit o'zgaruvchisidan olinadi. `.env` git'ga tushmaydi.
"""
import os
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# --- Joylashuv ---
STATIC_DIR = BASE_DIR / "static"
MODELS_DIR = Path(os.getenv("MODELS_DIR", str(BASE_DIR / "models")))  # model_v1.joblib, model_v1.json
DOCS_DIR = BASE_DIR / "docs"                                          # experiment_log.csv va boshqa hujjatlar
EXPORT_DIR = BASE_DIR / "exports"                                     # Colab uchun CSV eksportlar

_db_path = Path(os.getenv("DB_PATH", "data.db"))
DB_PATH = str(_db_path if _db_path.is_absolute() else BASE_DIR / _db_path)

# Postgres (ixtiyoriy). Bo'sh bo'lsa SQLite (DB_PATH) ishlatiladi. Render'da shu o'zgaruvchini qo'yasiz.
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

# --- Vaqt: handbook talabi bo'yicha hamma vaqt Toshkent vaqtida yoziladi ---
TZ = ZoneInfo("Asia/Tashkent")

# --- Kirish ---
TOKEN_TTL_DAYS = 30  # token shuncha kundan keyin eskiradi, qaytadan kirish kerak

# --- Sensor oynasi chegaralari (input checks) ---
MIN_SAMPLES = 20          # bitta oynada kamida shuncha o'lchov
MAX_SAMPLES = 1000        # ... va ko'pi bilan (katta so'rovdan himoya)
MIN_WINDOW_MS = 1000      # oyna uzunligi: 1 soniyadan
MAX_WINDOW_MS = 5000      # ... 5 soniyagacha
MIN_RATE_HZ = 5           # sensor kamida sekundiga 5 marta o'lchashi kerak
MAX_ABS_VALUE = 200       # tezlanish (m/s^2) moduli shundan oshmasligi kerak

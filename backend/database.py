"""Baza: jadvallar va barcha SQL so'rovlar shu yerda. Boshqa fayllarda SQL yo'q.

Ikki xil baza qo'llab-quvvatlanadi:
  * SQLite (standart): lokal ishlash va testlar. Fayl: DB_PATH (data.db).
  * Postgres: muhitda DATABASE_URL bo'lsa shu ishlatiladi (Render'da ma'lumot o'chib ketmasligi uchun).
SQL matni bir xil yoziladi (so'rov belgisi `?`); Postgres uchun kichik o'giruvchi `_to_postgres` ishlaydi.

Jadvallar:
  windows      - sensor oynalari (model shundan o'qitiladi)
  users        - akkauntlar (username + parol hashi)
  tokens       - kirgan qurilmalar (token hashi)
  user_split   - kim o'qitishga ('train'), kim yakuniy testga ('test') tegishli. Bir marta belgilanadi, o'zgarmaydi
  predictions  - prediction log: model bergan har bir javob va keyinchalik kelgan haqiqiy javob (label)
"""
import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta

from backend import config


class UsernameTaken(Exception):
    pass


def using_postgres() -> bool:
    return bool(config.DATABASE_URL)


def _to_postgres(sql: str) -> str:
    """SQLite uslubidagi so'rovni Postgres'ga o'giradi: `?` -> `%s`."""
    return sql.replace("?", "%s")


def _ddl_for_postgres(sql: str) -> str:
    """CREATE TABLE matnini Postgres turlariga o'giradi."""
    sql = sql.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "BIGSERIAL PRIMARY KEY")
    sql = re.sub(r"\bBLOB\b", "BYTEA", sql)
    return re.sub(r"\bREAL\b", "DOUBLE PRECISION", sql)


class _PostgresConnection:
    """Postgres ulanishi; `db.execute(sql, params)` ko'rinishi SQLite bilan bir xil bo'lishi uchun."""

    def __init__(self, conn):
        self.conn = conn

    def execute(self, sql, params=()):
        return self.conn.execute(_to_postgres(sql), params)

    def executemany(self, sql, rows):
        with self.conn.cursor() as cursor:
            cursor.executemany(_to_postgres(sql), rows)


def _integrity_errors() -> tuple:
    errors = [sqlite3.IntegrityError]
    if using_postgres():
        import psycopg
        errors.append(psycopg.errors.UniqueViolation)
    return tuple(errors)


@contextmanager
def connect():
    """Ulanishni ochadi; xatosiz tugasa saqlaydi (commit), xato bo'lsa bekor qiladi, oxirida yopadi."""
    if using_postgres():
        import psycopg                      # faqat Postgres ishlatilganda kerak
        from psycopg.rows import dict_row
        conn = psycopg.connect(config.DATABASE_URL, row_factory=dict_row, connect_timeout=15)
        wrapper = _PostgresConnection(conn)
    else:
        conn = sqlite3.connect(config.DB_PATH)
        conn.row_factory = sqlite3.Row
        wrapper = conn
    try:
        yield wrapper
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def now_iso() -> str:
    return datetime.now(config.TZ).isoformat(timespec="seconds")


def _ensure_column(db, table: str, column: str, declaration: str) -> None:
    """Eski bazada ustun yo'q bo'lsa qo'shadi (CREATE TABLE IF NOT EXISTS mavjud jadvalni o'zgartirmaydi)."""
    if using_postgres():
        db.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {declaration}")
        return
    existing = [row["name"] for row in db.execute(f"PRAGMA table_info({table})").fetchall()]
    if column not in existing:
        db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}")


def init_db() -> None:
    """Jadvallar yo'q bo'lsa yaratadi. Server ishga tushganda va train.py boshida chaqiriladi."""
    with connect() as db:
        def create(ddl: str) -> None:
            db.execute(_ddl_for_postgres(ddl) if using_postgres() else ddl)

        create(
            """
            CREATE TABLE IF NOT EXISTS windows (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                user_id TEXT NOT NULL,
                session_id TEXT NOT NULL,
                label TEXT NOT NULL,
                n_samples INTEGER NOT NULL,
                sample_rate REAL NOT NULL,
                user_agent TEXT,
                samples_json TEXT NOT NULL
            )
            """
        )
        _ensure_column(db, "windows", "phone_model", "TEXT")
        create(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL UNIQUE,
                username TEXT NOT NULL,
                username_lower TEXT NOT NULL UNIQUE,
                salt BLOB NOT NULL,
                pw_hash BLOB NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        create(
            """
            CREATE TABLE IF NOT EXISTS tokens (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        create(
            """
            CREATE TABLE IF NOT EXISTS user_split (
                user_id TEXT PRIMARY KEY,
                role TEXT NOT NULL CHECK (role IN ('train', 'test')),
                assigned_at TEXT NOT NULL
            )
            """
        )
        # Ustun nomlari handbook'dagi prediction log shabloniga mos: time, input, prediction,
        # confidence, model_version, label, label_time. Qolganlari monitoring uchun.
        create(
            """
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                "time" TEXT NOT NULL,
                user_id TEXT NOT NULL,
                session_id TEXT NOT NULL,
                input TEXT NOT NULL,
                prediction TEXT NOT NULL,
                confidence REAL NOT NULL,
                probabilities TEXT NOT NULL,
                model_version TEXT NOT NULL,
                sample_rate REAL NOT NULL,
                phone_model TEXT,
                latency_ms INTEGER,
                label TEXT,
                label_time TEXT
            )
            """
        )


# ---------- akkauntlar ----------

def create_user(user_id: str, username: str, salt: bytes, pw_hash: bytes) -> None:
    try:
        with connect() as db:
            db.execute(
                "INSERT INTO users (user_id, username, username_lower, salt, pw_hash, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, username, username.lower(), salt, pw_hash, now_iso()),
            )
    except _integrity_errors():
        # username_lower UNIQUE: 'Ali' band bo'lsa 'ali' ham band
        raise UsernameTaken()


def find_user(username: str) -> dict | None:
    with connect() as db:
        row = db.execute(
            "SELECT user_id, username, salt, pw_hash FROM users WHERE username_lower = ?",
            (username.lower(),),
        ).fetchone()
    if not row:
        return None
    user = dict(row)
    user["salt"], user["pw_hash"] = bytes(user["salt"]), bytes(user["pw_hash"])   # Postgres memoryview qaytarishi mumkin
    return user


def save_token(token_hash: str, user_id: str) -> None:
    with connect() as db:
        db.execute(
            "INSERT INTO tokens (token_hash, user_id, created_at) VALUES (?, ?, ?)",
            (token_hash, user_id, now_iso()),
        )


def find_user_by_token(token_hash: str) -> dict | None:
    """Token mavjud va eskirmagan bo'lsa, egasini qaytaradi."""
    # Vaqt formati bir xil (+05:00), shuning uchun matn sifatida solishtirish to'g'ri ishlaydi
    oldest_ok = (datetime.now(config.TZ) - timedelta(days=config.TOKEN_TTL_DAYS)).isoformat(timespec="seconds")
    with connect() as db:
        row = db.execute(
            """
            SELECT u.user_id, u.username
            FROM tokens t JOIN users u ON u.user_id = t.user_id
            WHERE t.token_hash = ? AND t.created_at >= ?
            """,
            (token_hash, oldest_ok),
        ).fetchone()
    return dict(row) if row else None


def delete_token(token_hash: str) -> None:
    with connect() as db:
        db.execute("DELETE FROM tokens WHERE token_hash = ?", (token_hash,))


# ---------- sensor oynalari ----------

def insert_window(user_id: str, session_id: str, label: str, samples: list, sample_rate: float,
                  user_agent: str, phone_model: str) -> None:
    with connect() as db:
        db.execute(
            "INSERT INTO windows "
            "(created_at, user_id, session_id, label, n_samples, sample_rate, user_agent, phone_model, samples_json) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (now_iso(), user_id, session_id, label, len(samples), sample_rate, user_agent, phone_model,
             json.dumps(samples)),
        )


def dataset_stats() -> dict:
    """Hamma foydalanuvchilar bo'yicha: har faoliyatdan nechta oyna/sessiya va nechta odam."""
    with connect() as db:
        rows = db.execute(
            "SELECT label, COUNT(*) AS windows, COUNT(DISTINCT session_id) AS sessions "
            "FROM windows GROUP BY label"
        ).fetchall()
        users = db.execute("SELECT COUNT(DISTINCT user_id) AS n FROM windows").fetchone()["n"]
    by_label = {r["label"]: {"windows": r["windows"], "sessions": r["sessions"]} for r in rows}
    return {"by_label": by_label, "users": users}


def user_sessions(user_id: str, limit: int = 200) -> list[dict]:
    """Bitta odamning sessiyalari (yangisi birinchi): faoliyat, boshlanish vaqti, oynalar soni."""
    with connect() as db:
        rows = db.execute(
            """
            SELECT session_id, label, MIN(created_at) AS started, COUNT(*) AS windows
            FROM windows
            WHERE user_id = ?
            GROUP BY session_id, label
            ORDER BY started DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def load_windows() -> list[dict]:
    """Hamma xom oynalar (o'qitish uchun). Ustunlar: id, created_at, user_id, session_id, label,
    sample_rate, user_agent, phone_model, samples_json."""
    with connect() as db:
        rows = db.execute(
            "SELECT id, created_at, user_id, session_id, label, sample_rate, user_agent, phone_model, samples_json "
            "FROM windows ORDER BY id"
        ).fetchall()
    return [dict(r) for r in rows]


# ---------- o'qitish / test bo'linishi ----------

def get_split() -> dict[str, str]:
    with connect() as db:
        rows = db.execute("SELECT user_id, role FROM user_split").fetchall()
    return {r["user_id"]: r["role"] for r in rows}


def save_split(roles: dict[str, str]) -> None:
    """Yangi belgilashlarni saqlaydi. Mavjud odamning roli HECH QACHON o'zgarmaydi (ON CONFLICT DO NOTHING)."""
    with connect() as db:
        db.executemany(
            "INSERT INTO user_split (user_id, role, assigned_at) VALUES (?, ?, ?) ON CONFLICT (user_id) DO NOTHING",
            [(user_id, role, now_iso()) for user_id, role in roles.items()],
        )


# ---------- prediction log ----------

def insert_prediction(user_id: str, session_id: str, samples: list, sample_rate: float, phone_model: str,
                      prediction: str, confidence: float, probabilities: dict, model_version: str,
                      latency_ms: int) -> int:
    with connect() as db:
        cursor = db.execute(
            "INSERT INTO predictions "
            "(\"time\", user_id, session_id, input, prediction, confidence, probabilities, model_version, "
            " sample_rate, phone_model, latency_ms) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id",
            (now_iso(), user_id, session_id, json.dumps(samples), prediction, confidence,
             json.dumps(probabilities), model_version, sample_rate, phone_model, latency_ms),
        )
        return cursor.fetchone()["id"]


def label_predictions(user_id: str, ids: list[int], label: str) -> int:
    """Faqat shu foydalanuvchining o'z bashoratlariga haqiqiy javobni yozadi. Nechta qator yangilanganini qaytaradi."""
    marks = ",".join("?" for _ in ids)
    with connect() as db:
        cursor = db.execute(
            f"UPDATE predictions SET label = ?, label_time = ? WHERE user_id = ? AND id IN ({marks})",
            (label, now_iso(), user_id, *ids),
        )
        return cursor.rowcount


def live_activity_by_day(user_id: str, limit_days: int = 14) -> list[dict]:
    """Jonli rejimdagi bashoratlar: kun x faoliyat bo'yicha oynalar soni.

    Foydalanuvchi "Aslida: ..." deb tuzatgan bo'lsa, tuzatilgan javob olinadi (label), bo'lmasa modelniki (prediction).
    Vaqt Toshkent bo'yicha yozilgan, kun = vaqtning dastlabki 10 belgisi (YYYY-MM-DD).
    """
    with connect() as db:
        rows = db.execute(
            """
            SELECT substr("time", 1, 10) AS day, COALESCE(label, prediction) AS activity, COUNT(*) AS windows
            FROM predictions
            WHERE user_id = ?
              AND substr("time", 1, 10) IN (
                  SELECT DISTINCT substr("time", 1, 10) FROM predictions WHERE user_id = ?
                  ORDER BY 1 DESC LIMIT ?)
            GROUP BY day, activity
            """,
            (user_id, user_id, limit_days),
        ).fetchall()
    return [dict(r) for r in rows]

"""Parol va tokenlar bilan ishlash. Bu faylda bazaga yoki internetga hech narsa yo'q:
faqat kirish -> chiqish funksiyalari, shuning uchun osongina sinab ko'riladi."""
import hashlib
import hmac
import secrets

PBKDF2_ROUNDS = 200_000
# O, 0, I, 1, L yo'q: ularni bir-biriga adashtirib bo'lmasligi uchun
ID_CHARS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def hash_password(password: str) -> tuple[bytes, bytes]:
    """Parolni tasodifiy 'tuz' bilan hash qiladi. Bazaga (tuz, hash) saqlanadi, parolning o'zi emas."""
    salt = secrets.token_bytes(16)
    return salt, _pbkdf2(password, salt)


def verify_password(password: str, salt: bytes, expected_hash: bytes) -> bool:
    return hmac.compare_digest(_pbkdf2(password, salt), expected_hash)


def _pbkdf2(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ROUNDS)


def new_user_id() -> str:
    """Ichki tasodifiy ID (masalan u_K7M2P9QXRT). ML ma'lumotida faqat shu ishlatiladi, username emas."""
    return "u_" + "".join(secrets.choice(ID_CHARS) for _ in range(10))


def new_token() -> str:
    """Brauzerga beriladigan kirish tokeni."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Bazada tokenning o'zi emas, hashi saqlanadi (baza oqib ketsa ham token ishlatib bo'lmaydi)."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

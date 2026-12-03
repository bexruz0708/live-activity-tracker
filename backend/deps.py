"""'Bu so'rovni kim yubordi?' degan savolga javob beradigan yagona joy.

Himoyalangan endpoint'lar `user=Depends(current_user)` deb yozadi, FastAPI shu funksiyani
avval chaqiradi: token yaroqsiz bo'lsa 401 qaytadi va endpoint umuman ishlamaydi.
"""
from fastapi import Header, HTTPException

from backend import database, security


def read_bearer(authorization: str | None) -> str | None:
    """'Authorization: Bearer <token>' sarlavhasidan tokenni ajratadi."""
    if authorization and authorization.startswith("Bearer "):
        return authorization[len("Bearer "):]
    return None


def current_user(authorization: str | None = Header(default=None)) -> dict:
    token = read_bearer(authorization)
    user = database.find_user_by_token(security.hash_token(token)) if token else None
    if user is None:
        raise HTTPException(status_code=401, detail="unauthorized")
    return user

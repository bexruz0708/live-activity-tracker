"""Akkaunt: ro'yxatdan o'tish, kirish, chiqish.

Xatolar matn emas, KOD sifatida qaytadi (masalan 'username_taken'). Sahifa kodni
foydalanuvchi tanlagan tilga o'giradi, shuning uchun server tilga bog'liq emas.
"""
from fastapi import APIRouter, Depends, Header, HTTPException

from backend import database, security
from backend.deps import current_user, read_bearer
from backend.schemas import Credentials

router = APIRouter(prefix="/api")


def _issue_token(user_id: str) -> str:
    """Yangi token yaratadi: brauzerga tokenning o'zi, bazaga faqat hashi."""
    token = security.new_token()
    database.save_token(security.hash_token(token), user_id)
    return token


@router.post("/register")
def register(c: Credentials):
    user_id = security.new_user_id()
    salt, pw_hash = security.hash_password(c.password)
    try:
        database.create_user(user_id, c.username, salt, pw_hash)
    except database.UsernameTaken:
        raise HTTPException(status_code=409, detail="username_taken")
    return {"token": _issue_token(user_id), "username": c.username}


@router.post("/login")
def login(c: Credentials):
    user = database.find_user(c.username)
    if user is None:
        security.hash_password(c.password)  # topilmagan username ham xuddi shuncha vaqt olsin
        raise HTTPException(status_code=401, detail="bad_credentials")
    if not security.verify_password(c.password, user["salt"], user["pw_hash"]):
        raise HTTPException(status_code=401, detail="bad_credentials")
    return {"token": _issue_token(user["user_id"]), "username": user["username"]}


@router.post("/logout")
def logout(authorization: str | None = Header(default=None)):
    token = read_bearer(authorization)
    if token:
        database.delete_token(security.hash_token(token))
    return {"ok": True}


@router.get("/me")
def me(user: dict = Depends(current_user)):
    """Sahifa token hali yaroqli ekanini shu orqali tekshiradi."""
    return {"username": user["username"]}

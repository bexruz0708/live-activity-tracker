"""Faoliyat ma'lumotlari: oynani saqlash, umumiy statistika, mening sessiyalarim."""
from fastapi import APIRouter, Depends, HTTPException

from backend import database, devices, summary, validation
from backend.deps import current_user
from backend.schemas import WindowIn

router = APIRouter(prefix="/api")


@router.post("/windows")
def save_window(w: WindowIn, user: dict = Depends(current_user)):
    try:
        sample_rate = validation.check_window(w.samples)
        validation.check_label_matches(w.samples, w.label)   # telefon qimirlamayotgan bo'lsa 'zinadan chiqish' yozilmasin
    except validation.InvalidWindow as e:
        raise HTTPException(status_code=400, detail=e.code)

    database.insert_window(user["user_id"], w.session_id, w.label, w.samples, sample_rate,
                           w.user_agent, devices.phone_model(w.user_agent, w.phone_model))
    return {"saved": True, "sample_rate": round(sample_rate, 1)}


@router.get("/stats")
def stats():
    return database.dataset_stats()


@router.get("/my/sessions")
def my_sessions(user: dict = Depends(current_user)):
    return {"sessions": database.user_sessions(user["user_id"])}


@router.get("/my/summary")
def my_summary(user: dict = Depends(current_user)):
    """Jonli rejim xulosasi: kunlar bo'yicha har faoliyat vaqti va taxminiy qadam/masofa."""
    return {"days": summary.summarize(database.live_activity_by_day(user["user_id"]))}

"""Ishga tushirish nuqtasi: `python app.py`

Bu fayl faqat qismlarni ulaydi (baza, sahifalar, API). Haqiqiy ish `backend/` ichida.
Hostingda (masalan Render) buyruq: uvicorn app:app --host 0.0.0.0 --port $PORT
"""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend import config, database, model_service
from backend.routes import activity, auth, pages, predict


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()               # jadvallar yo'q bo'lsa yaratiladi
    model_service.service.load()     # tayyor model bo'lsa xotiraga yuklanadi
    yield


app = FastAPI(title="Live Activity Tracker", lifespan=lifespan)

app.mount("/static", StaticFiles(directory=config.STATIC_DIR), name="static")  # CSS, JS
app.include_router(pages.router)     # HTML sahifalar
app.include_router(auth.router)      # /api/register, /api/login, ...
app.include_router(activity.router)  # /api/windows, /api/stats, ...
app.include_router(predict.router)   # /api/predict, /api/predictions/label, /api/model


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app:app",
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8000")),
    )

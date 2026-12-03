"""Serverga keladigan JSON'ning shakli. FastAPI shu qoidalarga mos kelmagan so'rovni
avtomatik rad etadi (422), mantiqiy tekshiruv esa validation.py da."""
from typing import Literal

from pydantic import BaseModel, Field

from backend import config

Activity = Literal["sitting", "standing", "walking", "stairs_up", "stairs_down"]


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=20, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=6, max_length=100)


class _SensorWindow(BaseModel):
    # user_id yo'q: foydalanuvchini server tokendan o'zi aniqlaydi, mijozga ishonmaymiz
    session_id: str = Field(min_length=8, max_length=64)
    samples: list[list[float]] = Field(min_length=config.MIN_SAMPLES, max_length=config.MAX_SAMPLES)
    user_agent: str = Field(default="", max_length=300)
    phone_model: str = Field(default="", max_length=60)  # brauzer aytgan model (bo'sh bo'lishi mumkin)


class WindowIn(_SensorWindow):
    """Yozish rejimi: foydalanuvchi haqiqiy faoliyatni tanlagan."""
    label: Activity


class PredictIn(_SensorWindow):
    """Jonli rejim: faoliyatni model aniqlaydi."""


class LabelIn(BaseModel):
    """Foydalanuvchi bashoratlarga haqiqiy javobni aytadi."""
    ids: list[int] = Field(min_length=1, max_length=50)
    label: Activity

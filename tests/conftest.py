"""Testlar HECH QACHON haqiqiy (Postgres) bazaga tegmasligi uchun: .env da DATABASE_URL bo'lsa ham o'chiriladi."""
import pytest

from backend import config


@pytest.fixture(autouse=True)
def no_postgres_in_tests(monkeypatch):
    monkeypatch.setattr(config, "DATABASE_URL", "")

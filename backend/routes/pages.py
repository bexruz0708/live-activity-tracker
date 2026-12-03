"""HTML sahifalarni brauzerga beradi. Hech qanday mantiq yo'q."""
from fastapi import APIRouter
from fastapi.responses import FileResponse, RedirectResponse

from backend import config

router = APIRouter()


@router.get("/")
def index():
    return RedirectResponse("/record")


@router.get("/login")
def login_page():
    return FileResponse(config.STATIC_DIR / "login.html")


@router.get("/record")
def record_page():
    return FileResponse(config.STATIC_DIR / "record.html")


@router.get("/live")
def live_page():
    return FileResponse(config.STATIC_DIR / "live.html")


@router.get("/history")
def history_page():
    return FileResponse(config.STATIC_DIR / "history.html")


@router.get("/health")
def health():
    """Hosting va monitoring 'server tirikmi?' deb shu manzildan so'raydi."""
    return {"status": "ok"}

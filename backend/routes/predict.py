"""Jonli rejim: faoliyatni aniqlash va foydalanuvchi tuzatishini qabul qilish."""
import time

from fastapi import APIRouter, Depends, HTTPException

from backend import database, devices, validation
from backend.deps import current_user
from backend.model_service import service
from backend.schemas import LabelIn, PredictIn

router = APIRouter(prefix="/api")


@router.get("/model")
def model_info():
    """Sahifa shu orqali model tayyorligini va versiyasini ko'rsatadi."""
    return service.info()


@router.post("/predict")
def predict(w: PredictIn, user: dict = Depends(current_user)):
    if not service.ready:
        raise HTTPException(status_code=503, detail="model_not_ready")
    try:
        sample_rate = validation.check_window(w.samples)  # yozish rejimidagi bilan bir xil tekshiruv
    except validation.InvalidWindow as e:
        raise HTTPException(status_code=400, detail=e.code)

    started = time.perf_counter()
    result = service.predict(w.samples)
    latency_ms = round((time.perf_counter() - started) * 1000)

    prediction_id = database.insert_prediction(
        user_id=user["user_id"],
        session_id=w.session_id,
        samples=w.samples,
        sample_rate=sample_rate,
        phone_model=devices.phone_model(w.user_agent, w.phone_model),
        prediction=result["activity"],
        confidence=result["confidence"],
        probabilities=result["probabilities"],
        model_version=result["model_version"],
        latency_ms=latency_ms,
    )
    return {"id": prediction_id, "latency_ms": latency_ms, **result}


@router.post("/predictions/label")
def label_predictions(body: LabelIn, user: dict = Depends(current_user)):
    """'Aslida men shu faoliyatni qilyapman' degan javob: bashoratlarga label sifatida yoziladi."""
    updated = database.label_predictions(user["user_id"], body.ids, body.label)
    return {"updated": updated}

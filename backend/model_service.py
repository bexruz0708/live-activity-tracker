"""Tayyor modelni diskdan yuklaydi va bashorat qiladi.

Model bitta sklearn Pipeline: u XOM oynani (vaqt, x, y, z) qabul qilib, ichida feature'larni
o'zi hisoblaydi. Shuning uchun o'qitish va jonli ishlash bir xil kodni ishlatadi (training-serving skew yo'q).
"""
import logging

import numpy as np

from backend import config
from ml import registry

log = logging.getLogger("model_service")


class ModelService:
    def __init__(self):
        self.pipeline = None
        self.meta: dict = {}
        self.version: str | None = None
        self.error: str | None = None

    @property
    def ready(self) -> bool:
        return self.pipeline is not None

    def load(self) -> None:
        """Hozirgi model versiyasini yuklaydi. Model yo'q yoki buzuq bo'lsa, server qulamaydi: 'tayyor emas' holatida qoladi."""
        self.pipeline, self.meta, self.version, self.error = None, {}, None, None
        try:
            version = registry.current_version(config.MODELS_DIR)
            if version is None:
                self.error = "no model file yet"
                return
            self.pipeline, self.meta = registry.load(config.MODELS_DIR, version)
            self.version = f"v{version}"
        except Exception as e:  # noqa: BLE001  (buzuq fayl, sklearn versiyasi mos kelmasligi va h.k.)
            log.warning("could not load model: %s", e)
            self.pipeline, self.version, self.error = None, None, str(e)

    def predict(self, samples: list[list[float]]) -> dict:
        probabilities = self.pipeline.predict_proba([samples])[0]
        classes = [str(c) for c in self.pipeline.classes_]
        best = int(np.argmax(probabilities))
        return {
            "activity": classes[best],
            "confidence": float(probabilities[best]),
            "probabilities": {c: float(p) for c, p in zip(classes, probabilities)},
            "model_version": self.version,
        }

    def info(self) -> dict:
        metrics = None
        if self.ready:
            cv = self.meta.get("cv", {})
            selected = cv.get("selected")
            metrics = {
                "model": self.meta.get("model", {}).get("name"),
                "cv_macro_f1": cv.get("results", {}).get(selected, {}).get("macro_f1_mean"),
                "test_macro_f1": (self.meta.get("test") or {}).get("macro_f1"),
            }
        return {"ready": self.ready, "version": self.version, "metrics": metrics}


service = ModelService()

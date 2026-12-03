"""Sensor oynasini tekshirish (handbook: 'input checks').

Noto'g'ri ma'lumot kelsa, dastur qulamaydi: aniq xato kodi qaytariladi, sahifa uni
foydalanuvchi tilida ko'rsatadi. Bu fayl ham FastAPI'ga bog'liq emas.
"""
import math

from backend import config


class InvalidWindow(ValueError):
    """`code` xato turini bildiradi (sahifa shu kod bo'yicha tarjima qiladi)."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def check_window(samples: list[list[float]]) -> float:
    """Oynani tekshiradi va o'lchash chastotasini (Hz) qaytaradi.

    Har bir o'lchov: [vaqt_ms, x, y, z].
    """
    for s in samples:
        if len(s) != 4:
            raise InvalidWindow("bad_sample_shape")
        if not all(math.isfinite(v) for v in s):
            raise InvalidWindow("value_out_of_range")  # NaN yoki cheksiz son
        if any(abs(v) > config.MAX_ABS_VALUE for v in s[1:]):
            raise InvalidWindow("value_out_of_range")

    times = [s[0] for s in samples]
    if any(b < a for a, b in zip(times, times[1:])):
        raise InvalidWindow("bad_timestamps")

    duration_ms = times[-1] - times[0]
    if not (config.MIN_WINDOW_MS <= duration_ms <= config.MAX_WINDOW_MS):
        raise InvalidWindow("bad_duration")

    # Telefonlar turli chastotada o'lchaydi, shuning uchun uni o'zimiz hisoblab saqlaymiz
    sample_rate = (len(samples) - 1) / (duration_ms / 1000)
    if sample_rate < config.MIN_RATE_HZ:
        raise InvalidWindow("rate_too_low")
    return sample_rate

"""Xom oyna -> feature'lar. Modelning eng muhim qismi.

Kirish: oyna = [[vaqt_ms, x, y, z], ...] (2 soniya, telefon sensori, gravitatsiya bilan).
Chiqish: 31 ta son.

Handbook'dagi ikki tuzoqqa qarshi:
  * Telefonlar turli chastotada o'lchaydi (30, 50, 60, 100 Hz). Shuning uchun oyna avval bir xil
    50 Hz to'rga qayta tanlanadi (resample), keyin feature'lar hisoblanadi.
  * Telefonni qanday ushlash modelga ta'sir qilmasligi uchun "vertikal" va "gorizontal" harakat
    gravitatsiya yo'nalishiga nisbatan hisoblanadi (o'qlarga emas).

WindowFeatures sklearn transformer: Pipeline'ning birinchi qadami. Shu sabab o'qitishda ham,
serverda ham aynan bir xil kod ishlaydi (training-serving skew bo'lmaydi).
"""
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

RESAMPLE_HZ = 50.0
# Chastota diapazonlari (Hz): sekin tebranish, odim, tez odim/zarba, yuqori chastota
BANDS = ((0.5, 1.5), (1.5, 2.5), (2.5, 4.0), (4.0, 10.0))
_BAND_NAMES = [f"vert_band_{lo}_{hi}".replace(".", "_") for lo, hi in BANDS]

FEATURE_NAMES = (
    [f"{axis}_{stat}" for axis in ("x", "y", "z") for stat in ("mean", "std", "min", "max")]   # 12: o'qlar bo'yicha
    + ["mag_mean", "mag_std", "mag_min", "mag_max", "mag_mad"]                                  # 5: umumiy kuch
    + ["corr_xy", "corr_xz", "corr_yz"]                                                         # 3: o'qlar bog'liqligi
    + ["vert_std", "vert_min", "vert_max", "vert_skew", "horiz_mean", "horiz_std"]              # 6: vertikal/gorizontal
    + _BAND_NAMES + ["vert_dom_freq"]                                                           # 5: chastota (odim ritmi)
)
N_FEATURES = len(FEATURE_NAMES)


def _resample(samples) -> tuple[np.ndarray, float]:
    """Oynani bir xil 50 Hz to'rga keltiradi. (n, 3) massiv va haqiqiy chastotani qaytaradi."""
    window = np.asarray(samples, dtype=float)
    if window.ndim != 2 or window.shape[1] != 4 or window.shape[0] < 2:
        raise ValueError("window must be a list of [time_ms, x, y, z] with at least 2 rows")
    seconds = (window[:, 0] - window[0, 0]) / 1000.0
    duration = seconds[-1]
    if duration <= 0:
        raise ValueError("window must span a positive time")
    n = int(round(duration * RESAMPLE_HZ)) + 1
    grid = np.linspace(0.0, duration, n)
    xyz = np.column_stack([np.interp(grid, seconds, window[:, axis]) for axis in (1, 2, 3)])
    return xyz, (n - 1) / duration


def _safe_corr(a: np.ndarray, b: np.ndarray) -> float:
    if a.std() < 1e-9 or b.std() < 1e-9:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


def window_features(samples) -> np.ndarray:
    """Bitta oynadan feature vektori (uzunligi N_FEATURES)."""
    xyz, fs = _resample(samples)
    n = len(xyz)
    out: list[float] = []

    # 1) har o'q bo'yicha: o'rtacha (telefon qanday ushlanganini ham bildiradi), og'ish, min, max
    for axis in range(3):
        v = xyz[:, axis]
        out += [v.mean(), v.std(), v.min(), v.max()]

    # 2) umumiy kuch (magnitude): telefon qanday ushlanganiga bog'liq emas
    mag = np.linalg.norm(xyz, axis=1)
    out += [mag.mean(), mag.std(), mag.min(), mag.max(), np.mean(np.abs(mag - mag.mean()))]

    # 3) o'qlar o'rtasidagi bog'liqlik
    out += [_safe_corr(xyz[:, 0], xyz[:, 1]), _safe_corr(xyz[:, 0], xyz[:, 2]), _safe_corr(xyz[:, 1], xyz[:, 2])]

    # 4) vertikal / gorizontal: gravitatsiya yo'nalishiga nisbatan
    gravity = xyz.mean(axis=0)
    g_norm = float(np.linalg.norm(gravity))
    g_hat = gravity / g_norm if g_norm > 1e-6 else np.array([0.0, 0.0, 1.0])
    along = xyz @ g_hat                                   # gravitatsiya bo'ylab komponent
    vert = along - g_norm                                 # vertikal tezlanish (o'rtachasi ~0)
    horiz = np.linalg.norm(xyz - np.outer(along, g_hat), axis=1)   # gravitatsiyaga perpendikulyar qism
    v_std = float(vert.std())
    skew = float(np.mean((vert - vert.mean()) ** 3) / (v_std ** 3 + 1e-3))  # +1e-3: tinch oynada shovqin kattalashmasin
    out += [v_std, vert.min(), vert.max(), skew, horiz.mean(), horiz.std()]

    # 5) vertikal harakatning chastota tarkibi: odim ritmi shu yerda ko'rinadi
    taper = np.hanning(n)
    n_fft = max(256, 1 << (n - 1).bit_length())           # nol bilan to'ldirish: chastota to'ri zichlashadi (~0.2 Hz),
                                                          # diapazon chegarasiga tasodifan to'g'ri kelish xavfi kamayadi
    spectrum = np.abs(np.fft.rfft((vert - vert.mean()) * taper, n=n_fft)) ** 2 / (np.sum(taper ** 2) * fs)  # quvvat zichligi
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / fs)
    df = freqs[1] - freqs[0]
    band_power = []
    for lo, hi in BANDS:
        mask = (freqs >= lo) & (freqs < hi)
        band_power.append(float(spectrum[mask].sum() * df))
    total = sum(band_power)
    out += [p / (total + 0.05) for p in band_power]       # +0.05: deyarli qimirlamasa ulushlar nolga intiladi
    in_band = (freqs >= BANDS[0][0]) & (freqs < BANDS[-1][1])
    dominant = float(freqs[in_band][np.argmax(spectrum[in_band])]) if total > 0.01 and in_band.any() else 0.0
    out.append(dominant)

    features = np.asarray(out, dtype=float)
    assert features.shape == (N_FEATURES,), features.shape
    return features


class WindowFeatures(BaseEstimator, TransformerMixin):
    """sklearn Pipeline qadami: oynalar ro'yxati -> (n_oyna, 31) massiv. O'rganadigan narsasi yo'q."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return np.vstack([window_features(window) for window in X])

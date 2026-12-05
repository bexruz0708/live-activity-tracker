"""Kunlik xulosa: jonli rejimdagi bashoratlardan "nechi daqiqa yurdingiz, taxminan nechta qadam" kabi ma'lumot.

Muhim: bu ANIQ o'lchov emas, TAXMIN. Model faqat har 2 soniyalik oynaga faoliyat nomini beradi.
Qadam va masofa shundan hisoblanadi: yurish vaqti x o'rtacha qadam chastotasi x o'rtacha qadam uzunligi.
"""
WINDOW_SECONDS = 2.0        # bitta bashorat = 2 soniyalik oyna
STEPS_PER_SECOND = {"walking": 1.8, "stairs_up": 1.6, "stairs_down": 1.8}   # o'rtacha odim chastotasi
STRIDE_METERS = 0.7         # tekis yerda yurishdagi o'rtacha qadam uzunligi (zinada masofa hisoblanmaydi)


def summarize(rows: list[dict]) -> list[dict]:
    """rows: [{day, activity, windows}, ...] -> kunlar ro'yxati (yangisi birinchi)."""
    days: dict[str, dict] = {}
    for r in rows:
        day = days.setdefault(r["day"], {"day": r["day"], "seconds": {}, "steps": 0, "distance_m": 0})
        seconds = r["windows"] * WINDOW_SECONDS
        day["seconds"][r["activity"]] = day["seconds"].get(r["activity"], 0) + seconds
    for day in days.values():
        for activity, per_second in STEPS_PER_SECOND.items():
            day["steps"] += day["seconds"].get(activity, 0) * per_second
        day["distance_m"] = day["seconds"].get("walking", 0) * STEPS_PER_SECOND["walking"] * STRIDE_METERS
        day["steps"] = round(day["steps"])
        day["distance_m"] = round(day["distance_m"])
        day["seconds"] = {k: round(v) for k, v in day["seconds"].items()}
    return sorted(days.values(), key=lambda d: d["day"], reverse=True)

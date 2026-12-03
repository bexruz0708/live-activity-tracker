"""Telefon modelini aniqlash (handbook: prediction log'da 'phone model' bo'lishi kerak).

Ikki manba bor:
  1. Brauzer o'zi aytadi (Android Chrome: navigator.userAgentData, 'model' maydoni), biz uni `hint` deb olamiz.
  2. Bo'lmasa user-agent matnidan topamiz. iPhone model nomini yashiradi, shuning uchun faqat 'iPhone'.
"""
import re

_ANDROID = re.compile(r"Android[ /][\d.]+;\s*([^;)]+)")
_JUNK = re.compile(r"[^A-Za-z0-9 ._+\-]")


def phone_model(user_agent: str = "", hint: str = "") -> str:
    hint = _JUNK.sub("", hint or "").strip()[:40]
    if hint and hint.upper() != "K":  # "K" = Chrome modelni yashirganda qo'yadigan belgi
        return hint

    ua = user_agent or ""
    if "iPhone" in ua:
        return "iPhone"
    if "iPad" in ua:
        return "iPad"
    match = _ANDROID.search(ua)
    if match:
        model = _JUNK.sub("", re.sub(r"\s+Build/.*", "", match.group(1))).strip()[:40]
        if model and model.upper() != "K":
            return model
        return "Android"
    return "unknown"

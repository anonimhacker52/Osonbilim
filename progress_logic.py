"""Seriya (ketma-ket kunlar) va kunlik maqsad mantiqi. Kivy'ga bog'liq emas.

Darslar mazmuni va dars o'tish tartibiga (lesson_logic.py) umuman tegmaydi.
"""
import datetime

DAILY_GOAL = 50  # kuniga necha XP


def today_str():
    return datetime.date.today().isoformat()


def _parse_day(text):
    try:
        return datetime.date.fromisoformat(text)
    except (TypeError, ValueError):
        return None


def ensure_defaults(p):
    """Eski progress.json faylini to'ldiradi (mavjud ma'lumotni o'chirmaydi)."""
    streak = p.setdefault("streak", {})
    streak.setdefault("count", 0)
    streak.setdefault("best", 0)
    streak.setdefault("last_day", "")
    daily = p.setdefault("daily", {})
    daily.setdefault("day", "")
    daily.setdefault("xp", 0)
    return p


def register_activity(p, today=None):
    """Bugun o'qilganini belgilaydi: ketma-ket kunlar sonini yangilaydi."""
    today = today or today_str()
    streak = p["streak"]
    if streak["last_day"] == today:
        return
    last = _parse_day(streak["last_day"])
    now = _parse_day(today)
    if last is not None and now is not None and (now - last).days == 1:
        streak["count"] += 1
    else:
        streak["count"] = 1
    streak["last_day"] = today
    streak["best"] = max(streak["best"], streak["count"])


def current_streak(p, today=None):
    """Kecha yoki bugun o'qilgan bo'lsa seriya saqlanadi, aks holda 0."""
    today = today or today_str()
    last = _parse_day(p["streak"]["last_day"])
    now = _parse_day(today)
    if last is None or now is None:
        return 0
    return p["streak"]["count"] if (now - last).days in (0, 1) else 0


def add_daily_xp(p, xp, today=None):
    today = today or today_str()
    daily = p["daily"]
    if daily["day"] != today:
        daily["day"] = today
        daily["xp"] = 0
    daily["xp"] += xp


def daily_xp(p, today=None):
    today = today or today_str()
    return p["daily"]["xp"] if p["daily"]["day"] == today else 0


def daily_fraction(p, today=None):
    return min(100.0, 100.0 * daily_xp(p, today) / DAILY_GOAL)


def hint_text(english):
    """"Hello, my friend." -> "3 ta so'z: H____ m_ f_____" (har so'zning faqat birinchi harfi)."""
    cleaned = english
    for mark in ",.?!;:":
        cleaned = cleaned.replace(mark, " ")
    words = [w for w in cleaned.split() if w]
    shown = [w[0] + "_" * (len(w) - 1) for w in words]
    return f"{len(words)} ta so'z: " + " ".join(shown)

"""Seriya (ketma-ket kunlar) va kunlik maqsad mantiqi. Kivy'ga bog'liq emas.

Darslar mazmuni va dars o'tish tartibiga (lesson_logic.py) umuman tegmaydi.
"""
import datetime

DAILY_GOAL = 50  # kuniga necha XP

# Hikoyani ovoz chiqarib o'qish uchun ball. O'tkazib yuborilsa ball berilmaydi.
STORY_XP_CLEAN = 30          # talaffuzda xato yo'q
STORY_XP_WITH_MISTAKES = 10  # xatolar bor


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
    p.setdefault("mistakes", {})
    stats = p.setdefault("stats", {})
    stats.setdefault("correct", 0)
    stats.setdefault("wrong", 0)
    p.setdefault("history", {})
    p.setdefault("story_xp", {})
    return p


def story_xp(errors):
    """Hikoya uchun ball: xatosiz o'qilsa katta, xato bo'lsa kichikroq."""
    return STORY_XP_CLEAN if errors == 0 else STORY_XP_WITH_MISTAKES


def record_answer(p, ok):
    """Statistika uchun: to'g'ri/noto'g'ri javoblar soni."""
    key = "correct" if ok else "wrong"
    p["stats"][key] += 1


def accuracy(p):
    """To'g'ri javoblar foizi (hali javob yo'q bo'lsa None)."""
    c, w = p["stats"]["correct"], p["stats"]["wrong"]
    return None if c + w == 0 else round(100.0 * c / (c + w))


def record_xp_history(p, xp, today=None):
    """Kunlar bo'yicha XP (so'nggi 7 kun grafigi uchun)."""
    today = today or today_str()
    h = p["history"]
    h[today] = h.get(today, 0) + xp
    if len(h) > 60:
        for old in sorted(h)[:len(h) - 60]:
            del h[old]


def last_days(p, n=7, today=None):
    """[(sana, xp), ...] eng eskisidan boshlab, oxirgi n kun."""
    now = _parse_day(today or today_str())
    out = []
    for back in range(n - 1, -1, -1):
        d = (now - datetime.timedelta(days=back)).isoformat()
        out.append((d, p["history"].get(d, 0)))
    return out


def mistake_key(example):
    from lesson_logic import clean_text
    return clean_text(example["en"])


def add_mistake(p, lesson_id, example):
    """Xato yozilgan misolni takrorlash ro'yxatiga qo'shadi."""
    key = mistake_key(example)
    item = p["mistakes"].setdefault(
        key, {"uz": example["uz"], "en": example["en"], "lesson": lesson_id, "count": 0})
    item["count"] += 1


def remove_mistake(p, key):
    p["mistakes"].pop(key, None)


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

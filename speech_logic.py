"""O'qilgan matnni hikoya bilan solishtirish (Kivy'ga bog'liq emas, alohida sinash mumkin).

Foydalanuvchi hikoyani ovoz chiqarib o'qiydi, telefon aytilganini matnga aylantiradi.
Bu fayl aytilgan so'zlarni hikoyadagi so'zlar bilan solishtiradi:

- hikoyada umuman yo'q so'z: butun so'z qizil;
- hikoyadagi so'zga o'xshash, lekin noto'g'ri aytilgan so'z: faqat noto'g'ri harflar qizil;
- katta-kichik harf va tinish belgilari e'tiborga olinmaydi (lesson_logic.clean_text);
- hali o'qilmagan so'zlar (hikoyaning oxiri) belgilanmaydi.
"""
from difflib import SequenceMatcher

from lesson_logic import clean_text

RED = "ff3333"

# Hizalash narxlari
INS_COST = 1.0        # aytilgan, lekin hikoyada yo'q ortiqcha so'z
DEL_COST = 1.0        # hikoyada bor, lekin o'qilmay qolgan so'z
NEAR_RATIO = 0.5      # shundan o'xshash bo'lsa: "deyarli to'g'ri" (harf bo'yicha belgilanadi)

OK, NEAR, BAD = "ok", "near", "bad"


def _ratio(a, b):
    return SequenceMatcher(None, a, b).ratio()


def _sub_cost(spoken, story):
    if spoken == story:
        return 0.0
    r = _ratio(spoken, story)
    if r >= NEAR_RATIO:
        return 0.2 + 0.8 * (1.0 - r)
    return 1.0


def align(spoken, story):
    """Aytilgan so'zlarni hikoya so'zlariga moslaydi.

    Qaytaradi: aytilgan so'zlar soniga teng ro'yxat; har bir element hikoyadagi
    so'z indeksi yoki None (ortiqcha so'z). Hikoyaning oxirgi o'qilmagan qismi
    jarimasiz hisoblanadi.
    """
    n, m = len(spoken), len(story)
    cost = [[0.0] * (m + 1) for _ in range(n + 1)]
    for j in range(1, m + 1):
        cost[0][j] = j * DEL_COST
    for i in range(1, n + 1):
        cost[i][0] = i * INS_COST
        for j in range(1, m + 1):
            cost[i][j] = min(
                cost[i - 1][j - 1] + _sub_cost(spoken[i - 1], story[j - 1]),
                cost[i - 1][j] + INS_COST,
                cost[i][j - 1] + DEL_COST,
            )
    end = min(range(m + 1), key=lambda j: (cost[n][j], j))

    result = [None] * n
    i, j = n, end
    eps = 1e-9
    while i > 0:
        if j > 0 and abs(cost[i][j] - (cost[i - 1][j - 1] + _sub_cost(spoken[i - 1], story[j - 1]))) < eps:
            result[i - 1] = j - 1
            i, j = i - 1, j - 1
        elif abs(cost[i][j] - (cost[i - 1][j] + INS_COST)) < eps:
            i -= 1
        else:
            j -= 1
    return result


def wrong_positions(spoken, story):
    """Aytilgan so'zning noto'g'ri harflari indekslari (hikoya so'ziga nisbatan)."""
    marks = set()
    ops = SequenceMatcher(None, story, spoken).get_opcodes()
    for tag, i1, i2, j1, j2 in ops:
        if tag in ("replace", "insert"):
            marks.update(range(j1, j2))
        elif tag == "delete":
            # Harf tushib qolgan: tushgan joydan keyingi harfni (yoki oxirgisini) belgilaymiz
            marks.add(j1 if j1 < len(spoken) else len(spoken) - 1)
    return marks


def compare_reading(story_text, spoken_text, final=True):
    """O'qilgan matnni solishtiradi.

    Qaytaradi: [(so'z, holat, qizil_harf_indekslari), ...] aytilgan tartibda.
    holat: "ok" (to'g'ri), "near" (ba'zi harflar noto'g'ri), "bad" (butunlay xato).
    final=False: matn hali yozilyapti, oxirgi so'z tugamagan bo'lishi mumkin
    (hikoyadagi so'zning boshi bo'lsa, xato deb hisoblanmaydi).
    """
    story = clean_text(story_text).split()
    spoken = clean_text(spoken_text).split()
    if not spoken:
        return []
    links = align(spoken, story)

    items = []
    last = len(spoken) - 1
    for k, word in enumerate(spoken):
        idx = links[k]
        if idx is None:
            items.append((word, BAD, set()))
            continue
        target = story[idx]
        if word == target:
            items.append((word, OK, set()))
        elif not final and k == last and target.startswith(word):
            items.append((word, OK, set()))
        elif _ratio(word, target) >= NEAR_RATIO:
            marks = wrong_positions(word, target)
            items.append((word, NEAR if marks else OK, marks))
        else:
            items.append((word, BAD, set()))
    return items


def reached_end(story_text, spoken_text):
    """Foydalanuvchi hikoyaning oxirgi so'ziga yetib keldimi (hikoya o'qib bo'lindimi)."""
    story = clean_text(story_text).split()
    spoken = clean_text(spoken_text).split()
    if not story or not spoken:
        return False
    return (len(story) - 1) in align(spoken, story)


def has_errors(items):
    return any(status != OK for _, status, _ in items)


def error_count(items):
    return sum(1 for _, status, _ in items if status != OK)


def _escape(text):
    return text.replace("&", "&amp;").replace("[", "&bl;").replace("]", "&br;")


def to_markup(items):
    """Kivy markup: xato joylar qizil."""
    parts = []
    for word, status, marks in items:
        if status == OK:
            parts.append(_escape(word))
        elif status == BAD or not marks:
            parts.append("[color=%s]%s[/color]" % (RED, _escape(word)))
        else:
            chars = []
            for i, ch in enumerate(word):
                if i in marks:
                    chars.append("[color=%s]%s[/color]" % (RED, _escape(ch)))
                else:
                    chars.append(_escape(ch))
            parts.append("".join(chars))
    return " ".join(parts)

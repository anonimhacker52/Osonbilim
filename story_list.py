"""Hikoyalar bo'limi uchun ro'yxat mantiqi (Kivy'ga bog'liq emas, alohida sinash mumkin).

Menyuda chapga surilganda har bir darsning hikoyasi ro'yxat bo'lib ko'rinadi:
"1-dars hikoyasi", "2-dars hikoyasi" va hokazo. Hikoyasi yo'q darslar ham ro'yxatda
turadi; ularni ochganda "Bu darsda hikoya yo'q." xabari chiqadi.
"""

NO_STORY_TEXT = "Bu darsda hikoya yo'q."


def story_text(lesson):
    """Darsning hikoya matni (hikoya yo'q bo'lsa bo'sh qator)."""
    story = lesson.get("story")
    if not isinstance(story, dict):
        return ""
    return (story.get("text") or "").strip()


def story_entries(lessons, story_xp):
    """Har bir dars uchun bitta yozuv, dars tartibida.

    lessons: darslar ro'yxati (har birida 'title' va '_id' bor)
    story_xp: {dars_id: eng yaxshi hikoya bali}
    """
    entries = []
    for index, lesson in enumerate(lessons):
        text = story_text(lesson)
        entries.append({
            "index": index,
            "title": "%s hikoyasi" % lesson["title"],
            "text": text,
            "has_story": bool(text),
            "best_xp": story_xp.get(lesson.get("_id"), 0),
        })
    return entries

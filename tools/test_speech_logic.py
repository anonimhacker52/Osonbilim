"""speech_logic.py ni tekshiradi. Ishga tushirish (repo papkasida):

    python tools/test_speech_logic.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import speech_logic as sl  # noqa: E402
import progress_logic as pl  # noqa: E402

STORY = ("It is late and it is dark, and I see two black cats outside. "
         "His yellow car is outside too. My brother says, 'Do you always walk this late?' "
         "I say, 'Sometimes, but not always.'")


def statuses(spoken, final=True):
    return [(w, s) for w, s, _ in sl.compare_reading(STORY, spoken, final)]


def test_exact_and_partial():
    assert not sl.has_errors(sl.compare_reading(STORY, STORY))
    assert not sl.has_errors(sl.compare_reading(STORY, "it is late and it is dark"))   # oxiri o'qilmagan


def test_case_and_punctuation_ignored():
    assert not sl.has_errors(sl.compare_reading(STORY, "IT IS LATE, and it is DARK!"))


def test_contraction():
    assert not sl.has_errors(sl.compare_reading("I am happy", "I'm happy"))


def test_wrong_letter_marks_only_that_letter():
    items = sl.compare_reading(STORY, "it is late and it is dark and i see two black cets outside")
    bad = [(w, s, m) for w, s, m in items if s != sl.OK]
    assert len(bad) == 1, bad
    assert bad[0][0] == "cets" and bad[0][1] == sl.NEAR and bad[0][2] == {1}, bad
    assert "c[color=ff3333]e[/color]ts" in sl.to_markup(items)


def test_unknown_word_whole_red():
    items = sl.compare_reading(STORY, "it is late and banana")
    assert items[-1][0] == "banana" and items[-1][1] == sl.BAD
    assert "[color=ff3333]banana[/color]" in sl.to_markup(items)


def test_extra_word_in_middle():
    items = sl.compare_reading(STORY, "it is late and really it is dark")
    assert [w for w, s, _ in items if s != sl.OK] == ["really"]


def test_missing_letter_is_flagged():
    items = sl.compare_reading("I sleep at home", "i slep at home")
    assert sl.error_count(items) == 1 and items[1][1] == sl.NEAR and items[1][2]


def test_unfinished_last_word_not_judged_until_final():
    assert not sl.has_errors(sl.compare_reading(STORY, "it is la", final=False))
    assert sl.has_errors(sl.compare_reading(STORY, "it is la", final=True))


def test_empty():
    assert sl.compare_reading(STORY, "") == []
    assert sl.to_markup([]) == ""


def test_markup_is_escaped():
    assert "[" not in sl._escape("a[b]") and "&amp;" in sl._escape("a&b")


def test_real_lesson_story_one_mistake():
    path = os.path.join(ROOT, "darslar", "10-dars.json")
    if not os.path.exists(path):
        return
    import json
    with open(path, encoding="utf-8") as f:
        story = json.load(f)["story"]["text"]
    spoken = story.replace("dark", "dork", 1)
    items = sl.compare_reading(story, spoken)
    assert sl.error_count(items) == 1


def test_reached_end():
    assert sl.reached_end(STORY, STORY)
    assert sl.reached_end(STORY, STORY.replace("always", "olways"))      # oxirgi so'zda xato bo'lsa ham
    assert not sl.reached_end(STORY, "it is late and it is dark")        # hali yarmi
    assert not sl.reached_end(STORY, "")


def test_reading_in_two_parts_accumulates():
    first = "it is late and it is dark and i see"
    both = first + " two black cats outside"
    assert not sl.reached_end(STORY, first)
    assert not sl.has_errors(sl.compare_reading(STORY, both))


def test_story_xp_clean_is_bigger():
    assert pl.story_xp(0) == pl.STORY_XP_CLEAN
    assert pl.story_xp(1) == pl.story_xp(5) == pl.STORY_XP_WITH_MISTAKES
    assert pl.STORY_XP_CLEAN > pl.STORY_XP_WITH_MISTAKES > 0


def test_story_xp_defaults_in_progress():
    p = pl.ensure_defaults({"completed_lessons": [], "total_xp": 0})
    assert p["story_xp"] == {}


def _load_all_lessons():
    import glob
    import json
    lessons = []
    for f in sorted(glob.glob(os.path.join(ROOT, "darslar", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        d["_id"] = os.path.splitext(os.path.basename(f))[0]
        lessons.append(d)
    return lessons


def test_story_list_entries():
    import story_list as st
    lessons = _load_all_lessons()
    assert lessons
    entries = st.story_entries(lessons, {})
    assert len(entries) == len(lessons)
    assert all(e["title"].endswith(" hikoyasi") for e in entries)
    assert all(e["has_story"] == bool(e["text"]) for e in entries)
    assert any(not e["has_story"] for e in entries)      # hikoyasiz darslar ham ro'yxatda
    assert any(e["has_story"] for e in entries)
    assert st.NO_STORY_TEXT == "Bu darsda hikoya yo'q."


def test_story_list_best_xp_and_missing_story():
    import story_list as st
    lessons = [{"title": "1-dars", "_id": "1-dars", "story": {"text": "Hi."}},
               {"title": "2-dars", "_id": "2-dars"}]
    e = st.story_entries(lessons, {"1-dars": 30})
    assert e[0]["best_xp"] == 30 and e[0]["has_story"]
    assert e[1]["best_xp"] == 0 and not e[1]["has_story"] and e[1]["text"] == ""


if __name__ == "__main__":
    names = [n for n in sorted(globals()) if n.startswith("test_")]
    for name in names:
        globals()[name]()
        print("OK  ", name)
    print("\nHammasi o'tdi: %d ta sinov" % len(names))

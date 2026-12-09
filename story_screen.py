"""Hikoya ekrani: hikoya tepada, o'qilgan matn pastda, eng pastda mikrofon tugmasi.

Mikrofon "bosib turganda" ishlaydi: bosib turilganda tinglaydi, qo'yib yuborilganda
to'xtaydi, qayta bosilganda yangi matn oldingisining davomiga qo'shiladi.

Ekranga ikki joydan kiriladi: menyudagi "Hikoyalar" bo'limidan (orqaga tugmasi menyuga
qaytaradi) va dars natijasi ekranidan (natija ekraniga qaytaradi). Hikoyasi yo'q darsda
"Bu darsda hikoya yo'q." xabari chiqadi va mikrofon o'chiq turadi.

Ball: hikoya oxirigacha o'qilsa beriladi. Xatosiz bo'lsa katta, xato bo'lsa kichikroq.
Hikoya o'tkazib yuborilsa ball berilmaydi.

Dizayni osonbilim.kv dagi <StoryScreen> qoidasida. Solishtirish mantig'i
speech_logic.py da, mikrofon bilan ishlash speech_android.py da.
"""
from kivy.core.window import Window
from kivy.properties import BooleanProperty, StringProperty
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen

import progress_logic as pl
import speech_logic as sl
from speech_android import create_recognizer
from story_list import NO_STORY_TEXT

MISTAKE_NOTE = "Xato qilgan joylaringiz qizil rangda belgilandi"
IDLE_HINT = "Mikrofon tugmasini bosib turib, hikoyani o'qing"
LISTENING_TEXT = "Tinglanmoqda... o'qing"


class StoryScreen(MDScreen):
    title_text = StringProperty("Hikoya")
    story_text = StringProperty("")          # solishtirish uchun hikoya matni (hikoya yo'q bo'lsa bo'sh)
    shown_text = StringProperty("")          # yuqoridagi kartada ko'rinadigan matn
    has_story = BooleanProperty(False)
    reading_markup = StringProperty("")      # o'qilgan matn (xatolari qizil)
    mistake_note = StringProperty("")        # xato bo'lsagina matn chiqadi
    status_text = StringProperty(IDLE_HINT)  # ko'rsatma yoki xato xabari
    xp_text = StringProperty("")             # hikoya tugagach ball haqida xabar
    listening = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._recognizer = None
        self._holding = False       # tugma hozir bosib turilibdimi
        self._lesson_id = None
        self._awarded = False       # shu o'qishda ball berilganmi
        self._back_to = 'result'    # orqaga tugmasi qaysi ekranga qaytaradi

    # ---- tashqaridan chaqiriladi ----
    def set_story(self, text, lesson_id=None, back_to='result', title="Hikoya"):
        self._release()
        text = (text or "").strip()
        self.has_story = bool(text)
        self.story_text = text
        self.shown_text = text if text else NO_STORY_TEXT
        self.title_text = title
        self._lesson_id = lesson_id
        self._back_to = back_to
        self._awarded = False
        if self._recognizer is not None:
            self._recognizer.reset()
        self._clear_reading()

    def force_stop(self):
        """Ilova fonga o'tganda yoki yopilganda: tinglashni to'xtatadi va ovozni qaytaradi."""
        self._release()
        if self._recognizer is not None:
            self._recognizer.shutdown()

    # ---- mikrofon tugmasi (bosib turish) ----
    def mic_down(self):
        if not self.has_story:
            return
        if self._holding:                 # oldingi qo'yib yuborish o'tkazib yuborilgan bo'lsa
            self._release()
        self._holding = True
        Window.bind(on_touch_up=self._on_touch_up)
        if self._recognizer is None:
            self._recognizer = create_recognizer(self._on_text, self._on_state, self._on_error)
        self.status_text = LISTENING_TEXT
        self._recognizer.start()

    def _on_touch_up(self, *args):
        self._release()

    def _release(self):
        Window.unbind(on_touch_up=self._on_touch_up)
        if self._holding:
            self._holding = False
            if self._recognizer is not None:
                self._recognizer.stop()
        self.listening = False
        if self.status_text == LISTENING_TEXT:
            self.status_text = IDLE_HINT

    def go_back(self):
        self.manager.current = self._back_to

    def on_leave(self, *args):
        self._release()

    # ---- ichki ----
    def _clear_reading(self):
        self.reading_markup = ""
        self.mistake_note = ""
        self.xp_text = ""
        self.status_text = IDLE_HINT if self.has_story else ""

    def _on_state(self, listening):
        self.listening = listening
        self.status_text = LISTENING_TEXT if listening else IDLE_HINT

    def _on_error(self, message):
        Window.unbind(on_touch_up=self._on_touch_up)
        self.listening = False
        self._holding = False
        self.status_text = message

    def _on_text(self, text, final):
        items = sl.compare_reading(self.story_text, text, final=final)
        self.reading_markup = sl.to_markup(items)
        errors = sl.error_count(items)
        self.mistake_note = MISTAKE_NOTE if errors else ""
        if final and not self._awarded and sl.reached_end(self.story_text, text):
            self._award(errors)

    def _award(self, errors):
        """Hikoya oxirigacha o'qildi: ball beradi (eng yaxshi natijadan oshgan qismi)."""
        self._awarded = True
        xp = pl.story_xp(errors)
        gained, best = 0, xp
        menu = MDApp.get_running_app().menu_screen
        if self._lesson_id is not None:
            progress = menu.progress_data
            best = progress["story_xp"].get(self._lesson_id, 0)
            gained = max(0, xp - best)
            if gained > 0:
                progress["story_xp"][self._lesson_id] = xp
                pl.register_activity(progress)
                pl.add_daily_xp(progress, gained)
                best = xp
            menu.recalc_total()
            menu.refresh_summary()
            menu.save_progress()
        if errors == 0:
            head = "Ajoyib! Hikoyani xatosiz o'qidingiz."
        else:
            head = "Hikoya o'qildi, lekin xatolar bor. Xatosiz o'qib, ko'proq ball oling."
        if gained > 0:
            self.xp_text = f"{head} +{gained} XP"
        else:
            self.xp_text = f"{head} Ball oshmadi (eng yaxshi natija: {best} XP)"

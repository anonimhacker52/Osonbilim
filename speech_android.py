"""Mikrofondan ingliz tilida nutqni matnga aylantirish (Android SpeechRecognizer).

Ishlatilishi:
    rec = create_recognizer(on_text, on_state, on_error)
    rec.start()      # tinglashni boshlaydi (birinchi marta mikrofon ruxsatini so'raydi)
    rec.stop()       # to'xtatadi

Qaytariladigan funksiyalar (hammasi Kivy oqimida chaqiriladi):
    on_text(matn, tugagan)   - hozirgacha aytilgan butun matn; tugagan=True bo'lsa jumla yakunlangan
    on_state(tinglayapti)    - True/False
    on_error(xabar)          - foydalanuvchiga ko'rsatiladigan xato matni

Mikrofon "bosib turganda" ishlaydi: tugma bosilganda start(), qo'yib yuborilganda stop().
Qayta bosilganda yangi matn oldingisining davomiga qo'shiladi (reset() hikoya almashganda).
Android tanish xizmati jim qolganda o'zi to'xtaydi, shuning uchun tugma bosib
turilgan paytda qayta ishga tushirib turamiz.
Kompyuterda mikrofon yo'q: UnavailableRecognizer faqat tushuntirish xabarini beradi.
"""
from kivy.clock import Clock
from kivy.utils import platform

LANGUAGE = "en-US"
MAX_IDLE_RESTARTS = 6        # ketma-ket shuncha marta hech narsa eshitilmasa, to'xtaymiz
SILENCE_MS = 4000            # jim qolish chegarasi (hamma telefon e'tiborga olmaydi)
MUTE_BEEP = True             # tinglash boshlanishi/tugashidagi "tiq" ovozini o'chirish (False = o'chirmaslik)

ERROR_TEXTS = {
    1: "Internet sekin. Qayta urinib ko'ring.",
    2: "Ovoz tanish uchun internet kerak. Internetni tekshiring.",
    3: "Mikrofonda xato. Boshqa ilova mikrofonni band qilgan bo'lishi mumkin.",
    4: "Ovoz tanish xizmati javob bermadi. Keyinroq urinib ko'ring.",
    9: "Mikrofon ruxsati yo'q. Telefon sozlamalaridan ruxsat bering.",
    12: "Ingliz tili bu telefonda qo'llab-quvvatlanmaydi.",
    13: "Ingliz tili uchun ovoz paketi yuklanmagan.",
}


class UnavailableRecognizer:
    """Mikrofon ishlamaydigan joyda (kompyuter, ovoz xizmati yo'q) ishlatiladi."""

    def __init__(self, on_error, message):
        self._on_error = on_error
        self._message = message
        self.active = False

    def start(self):
        self._on_error(self._message)

    def stop(self):
        pass

    def reset(self):
        pass

    def shutdown(self):
        pass


_ANDROID_OK = False
if platform == "android":
    # Kutubxona topilmasa ilova yiqilmasin: shunchaki mikrofon tugmasi xabar beradi
    try:
        from jnius import PythonJavaClass, autoclass, java_method
        from android.runnable import run_on_ui_thread

        SpeechRecognizer = autoclass("android.speech.SpeechRecognizer")
        RecognizerIntent = autoclass("android.speech.RecognizerIntent")
        Intent = autoclass("android.content.Intent")
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        _ANDROID_OK = True
        try:
            AudioManager = autoclass("android.media.AudioManager")
            Context = autoclass("android.content.Context")
        except Exception as e:
            AudioManager = Context = None
            print("AudioManager yuklanmadi (tiq ovozi o'chirilmaydi): %s" % e)
    except Exception as e:
        print("Android ovoz tanish kutubxonalari yuklanmadi: %s" % e)

if _ANDROID_OK:

    def _first_result(bundle):
        """Bundle ichidan birinchi tanilgan matnni oladi."""
        try:
            items = bundle.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
            if items is not None and items.size() > 0:
                return str(items.get(0))
        except Exception as e:
            print("Ovoz natijasini o'qishda xato: %s" % e)
        return ""

    class _Listener(PythonJavaClass):
        """Android RecognitionListener. Chaqiruvlar Android asosiy oqimida keladi."""
        __javainterfaces__ = ["android/speech/RecognitionListener"]
        __javacontext__ = "app"

        def __init__(self, owner):
            super().__init__()
            self.owner = owner

        @java_method("(Landroid/os/Bundle;)V")
        def onReadyForSpeech(self, params):
            pass

        @java_method("()V")
        def onBeginningOfSpeech(self):
            self.owner._idle = 0

        @java_method("(F)V")
        def onRmsChanged(self, rms):
            pass

        @java_method("([B)V")
        def onBufferReceived(self, buf):
            pass

        @java_method("()V")
        def onEndOfSpeech(self):
            pass

        @java_method("(I)V")
        def onError(self, code):
            try:
                self.owner._handle_error(code)
            except Exception as e:
                print("onError xatosi: %s" % e)

        @java_method("(Landroid/os/Bundle;)V")
        def onResults(self, results):
            try:
                self.owner._handle_result(_first_result(results))
            except Exception as e:
                print("onResults xatosi: %s" % e)

        @java_method("(Landroid/os/Bundle;)V")
        def onPartialResults(self, partial):
            try:
                text = _first_result(partial)
                if text:
                    self.owner._handle_partial(text)
            except Exception as e:
                print("onPartialResults xatosi: %s" % e)

        @java_method("(ILandroid/os/Bundle;)V")
        def onEvent(self, event_type, params):
            pass

    class _BeepMuter:
        """Tinglashdagi "tiq" ovozini o'chiradi.

        Ovoz telefonning ovoz tanish xizmatidan keladi. Shuning uchun tinglash davomida
        media ovozi vaqtincha o'chiriladi va keyin ALBATTA qaytariladi. Foydalanuvchi
        media ovozini o'zi o'chirib qo'ygan bo'lsa, unga tegmaydi. Telefon bu usulga
        bo'ysunmasa (tizim ovozi), "tiq" eshitiladi, boshqa zarar yo'q.
        """

        def __init__(self, activity):
            self._audio = None
            self._muted = False
            if AudioManager is None or Context is None:
                return
            try:
                self._audio = activity.getSystemService(Context.AUDIO_SERVICE)
            except Exception as e:
                print("AudioManager olinmadi: %s" % e)

        def mute(self):
            if not MUTE_BEEP or self._audio is None or self._muted:
                return
            try:
                stream = AudioManager.STREAM_MUSIC
                try:
                    already = bool(self._audio.isStreamMute(stream))   # Android 6+
                except Exception:
                    already = False
                if already:
                    return                       # foydalanuvchi o'zi o'chirgan: tegmaymiz
                try:
                    self._audio.adjustStreamVolume(stream, AudioManager.ADJUST_MUTE, 0)
                except Exception:
                    self._audio.setStreamMute(stream, True)           # eski Android
                self._muted = True
            except Exception as e:
                print("Ovozni o'chirib bo'lmadi: %s" % e)

        def restore(self):
            if not self._muted:
                return
            self._muted = False
            try:
                stream = AudioManager.STREAM_MUSIC
                try:
                    self._audio.adjustStreamVolume(stream, AudioManager.ADJUST_UNMUTE, 0)
                except Exception:
                    self._audio.setStreamMute(stream, False)
            except Exception as e:
                print("Ovozni qaytarib bo'lmadi: %s" % e)

    class AndroidRecognizer:
        def __init__(self, on_text, on_state, on_error):
            self._on_text = on_text
            self._on_state = on_state
            self._on_error = on_error
            self.active = False          # foydalanuvchi tinglashni xohlayaptimi
            self._committed = ""         # yakunlangan jumlalar
            self._idle = 0               # ketma-ket "hech narsa eshitilmadi" soni
            self._stopping = False       # to'xtatildi, yakuniy natija kutilyapti
            self._wait_ticks = 0
            self._rec = None
            self._intent = None
            self._listener = None
            self._release_event = None
            self._unmute_event = None
            self._activity = PythonActivity.mActivity
            self._muter = _BeepMuter(self._activity)

        # ---- Kivy oqimidan chaqiriladigan funksiyalar ----
        def reset(self):
            """Yangi hikoya: to'plangan matnni tozalaydi."""
            self._committed = ""

        def start(self):
            """Tugma bosildi. Oldin aytilgan matn saqlanadi, yangisi uning davomiga qo'shiladi."""
            if self.active:
                return
            self._cancel_release()
            self._cancel_unmute()
            self._muter.mute()                 # "tiq" ovozi chiqmasligi uchun
            self._idle = 0
            self.active = True
            if self._stopping:
                # Oldingi to'xtatishning yakuniy natijasi hali kelmadi: kutamiz
                self._wait_ticks = 0
                Clock.schedule_once(self._start_when_ready, 0.2)
                return
            self._with_permission(self._begin)

        def _start_when_ready(self, dt):
            if not self.active:
                return
            self._wait_ticks += 1
            if self._stopping and self._wait_ticks < 8:
                Clock.schedule_once(self._start_when_ready, 0.2)
                return
            self._stopping = False
            self._with_permission(self._begin)

        def stop(self):
            """Tugma qo'yib yuborildi."""
            if not self.active:
                return
            self.active = False
            self._stopping = True
            self._on_state(False)
            self._stop_ui()                    # yakuniy natija onResults ga keladi
            self._release_later(3.0)
            self._unmute_later(3.0)            # natija kelsa, ancha oldin qaytariladi

        def shutdown(self):
            self.active = False
            self._cancel_release()
            self._cancel_unmute()
            self._muter.restore()              # ilova to'xtasa ham ovoz qaytadi
            self._destroy_ui()

        # ---- ruxsat ----
        def _with_permission(self, then):
            try:
                from android.permissions import Permission, check_permission, request_permissions
            except Exception as e:
                print("android.permissions yo'q: %s" % e)
                then()
                return
            if check_permission(Permission.RECORD_AUDIO):
                then()
                return

            def result(permissions, grants):
                if grants and all(grants):
                    Clock.schedule_once(lambda dt: self._permission_granted(), 0)
                else:
                    Clock.schedule_once(lambda dt: self._fail(ERROR_TEXTS[9]), 0)

            request_permissions([Permission.RECORD_AUDIO], result)

        def _permission_granted(self):
            # Ruxsat oynasi ochilganda barmoq tugmadan ajraydi, shuning uchun o'zi boshlamaymiz
            self.active = False
            self._unmute_later(0.1)
            self._on_state(False)
            self._on_error("Ruxsat berildi. Endi mikrofon tugmasini bosib turib o'qing.")

        def _begin(self):
            if not self.active:
                return
            try:
                if not SpeechRecognizer.isRecognitionAvailable(self._activity):
                    self._fail("Telefonda ovoz tanish xizmati topilmadi. Google ilovasini yangilang.")
                    return
            except Exception as e:
                print("isRecognitionAvailable xatosi: %s" % e)
            self._on_state(True)
            self._start_ui()

        # ---- Android asosiy oqimida bajariladigan funksiyalar ----
        def _make_intent(self):
            intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, LANGUAGE)
            intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, True)
            intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
            intent.putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, self._activity.getPackageName())
            try:
                intent.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, SILENCE_MS)
            except Exception:
                pass
            return intent

        @run_on_ui_thread
        def _start_ui(self):
            try:
                if self._rec is None:
                    self._rec = SpeechRecognizer.createSpeechRecognizer(self._activity)
                    self._listener = _Listener(self)
                    self._rec.setRecognitionListener(self._listener)
                    self._intent = self._make_intent()
                self._rec.startListening(self._intent)
            except Exception as e:
                print("startListening xatosi: %s" % e)
                Clock.schedule_once(lambda dt: self._fail("Mikrofonni ishga tushirib bo'lmadi."), 0)

        @run_on_ui_thread
        def _stop_ui(self):
            try:
                if self._rec is not None:
                    self._rec.stopListening()
            except Exception as e:
                print("stopListening xatosi: %s" % e)

        @run_on_ui_thread
        def _cancel_ui(self):
            try:
                if self._rec is not None:
                    self._rec.cancel()
            except Exception as e:
                print("cancel xatosi: %s" % e)

        @run_on_ui_thread
        def _destroy_ui(self):
            if self.active:
                return
            try:
                if self._rec is not None:
                    self._rec.destroy()
            except Exception as e:
                print("destroy xatosi: %s" % e)
            self._rec = None
            self._listener = None
            self._intent = None

        # ---- tinglovchidan keladigan hodisalar (Android oqimi) ----
        def _deliver(self, text, final):
            Clock.schedule_once(lambda dt: self._on_text(text, final), 0)

        def _handle_partial(self, text):
            self._idle = 0
            self._deliver((self._committed + " " + text).strip(), False)

        def _handle_result(self, text):
            self._stopping = False
            if text:
                self._idle = 0
                self._committed = (self._committed + " " + text).strip()
                self._deliver(self._committed, True)
            if self.active:
                self._restart()
            else:
                self._release_later(0.5)
                self._unmute_later(0.6)        # yakuniy "tiq" ham eshitilmasin

        def _handle_error(self, code):
            self._stopping = False
            if not self.active:
                self._release_later(0.5)
                self._unmute_later(0.6)
                return
            if code in (6, 7):                 # nutq eshitilmadi / tanilmadi
                self._idle += 1
                if self._idle >= MAX_IDLE_RESTARTS:
                    Clock.schedule_once(
                        lambda dt: self._fail("Ovoz eshitilmadi. Mikrofon tugmasini qayta bosing."), 0)
                else:
                    self._restart()
            elif code in (5, 8):               # mijoz xatosi / band
                self._restart(0.8)
            else:
                text = ERROR_TEXTS.get(code, "Ovoz tanishda xato (kod %s)." % code)
                Clock.schedule_once(lambda dt: self._fail(text), 0)

        # ---- ichki yordamchilar ----
        def _restart(self, delay=0.3):
            Clock.schedule_once(self._restart_now, delay)

        def _restart_now(self, dt):
            if self.active:
                self._start_ui()

        def _release_later(self, delay):
            self._cancel_release()
            self._release_event = Clock.schedule_once(lambda dt: self._destroy_ui(), delay)

        def _cancel_release(self):
            if self._release_event is not None:
                self._release_event.cancel()
                self._release_event = None

        def _unmute_later(self, delay):
            self._cancel_unmute()
            self._unmute_event = Clock.schedule_once(lambda dt: self._muter.restore(), delay)

        def _cancel_unmute(self):
            if self._unmute_event is not None:
                self._unmute_event.cancel()
                self._unmute_event = None

        def _fail(self, message):
            self.active = False
            self._cancel_ui()
            self._release_later(1.0)
            self._unmute_later(0.6)
            self._on_state(False)
            self._on_error(message)


def create_recognizer(on_text, on_state, on_error):
    """Android'da haqiqiy tanuvchi, boshqa joyda tushuntirish beruvchi o'rnini bosuvchi."""
    if _ANDROID_OK:
        try:
            return AndroidRecognizer(on_text, on_state, on_error)
        except Exception as e:
            print("Ovoz tanishni tayyorlashda xato: %s" % e)
    if platform == "android":
        return UnavailableRecognizer(on_error, "Ovoz tanishni bu telefonda ishga tushirib bo'lmadi.")
    return UnavailableRecognizer(on_error, "Mikrofon faqat Android ilovada ishlaydi.")

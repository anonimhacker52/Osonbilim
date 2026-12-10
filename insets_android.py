"""Android'da tizim panellari (status bar, navigatsiya paneli) o'lchamini beradi.

Android 15+ da, API 35+ ga mo'ljallangan ilovalar ekranning to'liq chetigacha chiziladi
(status bar va pastki panel ilova ustiga chiqadi). Bu o'lchamlarni bilsak, ilovani
panellar orasiga joylashtira olamiz.
"""
from kivy.utils import platform


def get_insets():
    """(chap, tepa, o'ng, past) piksellarda. Aniqlab bo'lmasa None."""
    if platform != "android":
        return None
    try:
        from jnius import autoclass
        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        insets = activity.getWindow().getDecorView().getRootWindowInsets()
        if insets is None:
            return None
        sdk = autoclass("android.os.Build$VERSION").SDK_INT
        if sdk < 35:
            # Android 14 va eskirida ilova panellar orasida o'zi joylashadi, surish kerak emas
            return (0, 0, 0, 0)
        if sdk >= 30:
            wtype = autoclass("android.view.WindowInsets$Type")
            ins = insets.getInsets(wtype.systemBars() | wtype.displayCutout())
            return int(ins.left), int(ins.top), int(ins.right), int(ins.bottom)
        return (int(insets.getSystemWindowInsetLeft()), int(insets.getSystemWindowInsetTop()),
                int(insets.getSystemWindowInsetRight()), int(insets.getSystemWindowInsetBottom()))
    except Exception as e:
        print(f"Insets aniqlanmadi: {e}")
        return None

"""VAQTINCHALIK tashxis ekranlari (GPU qulashini topish uchun).

Har bir sinov bitta vidjet turini alohida ekranda ko'rsatadi. Ilova qulasa, xato
ekranida "Oxirgi ekran: diag_xxx" yoziladi va qaysi vidjet aybdor ekani ma'lum bo'ladi.
Qulash topilib tuzatilgach, bu fayl olib tashlanadi.
"""
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivymd.uix.button import MDFloatingActionButton, MDRaisedButton
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.progressbar import MDProgressBar
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.textfield import MDTextField
from kivymd.uix.toolbar import MDTopAppBar

from simple_widgets import MicButton, SimpleButton, SimpleProgress

TESTS = [
    ("oddiy", "1. Oddiy Kivy matn"),
    ("label", "2. MDLabel uslublari"),
    ("card", "3. MDCard (yumaloq burchak)"),
    ("appbar", "4. MDTopAppBar (chap tugma)"),
    ("field", "5. MDTextField"),
    ("scroll", "6. MDScrollView + uzun matn"),
    ("fab", "7. Mikrofon tugmasi (FAB)"),
    ("button", "8. MDRaisedButton"),
    ("progress", "9. MDProgressBar"),
    ("snew", "12. YANGI tugma"),
    ("mnew", "13. YANGI mikrofon tugma"),
    ("pnew", "14. YANGI progress"),
    ("lesson", "10. HAQIQIY dars ekrani"),
    ("story", "11. HAQIQIY hikoya ekrani"),
]

LONG_TEXT = ("It is late and it is dark, and I see two black cats outside. " * 8)


def _content(kind):
    if kind == "oddiy":
        return Label(text="Oddiy Kivy matn")
    if kind == "label":
        box = BoxLayout(orientation="vertical")
        for style in ("H4", "H5", "H6", "Body1", "Body2", "Caption"):
            box.add_widget(MDLabel(text=style + " uslubi", font_style=style,
                                   theme_text_color="Primary"))
        return box
    if kind == "card":
        card = MDCard(radius=[15], elevation=0, padding=dp(20), size_hint_y=None, height=dp(200))
        card.add_widget(MDLabel(text="Karta", theme_text_color="Primary"))
        return card
    if kind == "appbar":
        return MDTopAppBar(title="Sinov", elevation=0, size_hint_y=None,
                           left_action_items=[["arrow-left", lambda x: None]])
    if kind == "field":
        return MDTextField(hint_text="Yozing", mode="rectangle", size_hint_y=None, height=dp(60))
    if kind == "scroll":
        scroll = MDScrollView(do_scroll_x=False)
        label = MDLabel(text=LONG_TEXT, size_hint_y=None, theme_text_color="Primary")
        label.bind(width=lambda i, w: setattr(i, "text_size", (w, None)),
                   texture_size=lambda i, s: setattr(i, "height", s[1]))
        scroll.add_widget(label)
        return scroll
    if kind == "fab":
        return MDFloatingActionButton(icon="microphone", elevation=0)
    if kind == "button":
        return MDRaisedButton(text="Tugma", elevation=0)
    if kind == "progress":
        return MDProgressBar(value=50, size_hint_y=None, height=dp(4))
    if kind == "snew":
        return SimpleButton(text="Yangi tugma", size_hint_y=None, height=dp(50))
    if kind == "mnew":
        return MicButton()
    if kind == "pnew":
        return SimpleProgress(value=50, size_hint_y=None, height=dp(4))
    return Label(text="?")


def build_test_screen(kind, back):
    screen = MDScreen(name="diag_" + kind)
    box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
    box.add_widget(_content(kind))
    box.add_widget(Button(text="Orqaga", size_hint_y=None, height=dp(56), on_release=back))
    screen.add_widget(box)
    return screen


def build_menu_screen(open_test, back):
    screen = MDScreen(name="diag")
    box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(6))
    box.add_widget(Label(text="Tashxis: har birini bosing.\nQulasa, xato ekranini skrinshot qiling.",
                         size_hint_y=None, height=dp(64)))
    for kind, title in TESTS:
        box.add_widget(Button(text=title, on_release=lambda x, k=kind: open_test(k)))
    box.add_widget(Button(text="Menyuga qaytish", size_hint_y=None, height=dp(56), on_release=back))
    screen.add_widget(box)
    return screen

"""Oddiy vidjetlar: MDRaisedButton / MDFloatingActionButton / MDProgressBar o'rniga.

Ba'zi telefonlarda (masalan T-Mobile REVVL 7 Pro) KivyMD'ning shu uchta vidjeti GPU
da ilovani "Segmentation fault" bilan yopib qo'yadi. Bular esa faqat oddiy to'rtburchak
va yumaloq kartochkadan iborat (menyudagi kartochkalar bilan bir xil, ular ishlaydi).
Ko'rinishi kv faylidagi <SimpleButton>, <MicButton>, <SimpleProgress> qoidalarida.
"""
from kivy.properties import NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.widget import Widget
from kivymd.uix.card import MDCard


class SimpleButton(MDCard, ButtonBehavior):
    text = StringProperty("")


class MicButton(MDCard, ButtonBehavior):
    pass


class SimpleProgress(Widget):
    value = NumericProperty(0)
    max = NumericProperty(100)

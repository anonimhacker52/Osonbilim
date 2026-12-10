[app]
title = Oson Bilim - Ingliz Tili
package.name = osonbilim
package.domain = org.osonbilim
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
source.exclude_dirs = .git,.github,bin,.buildozer
version = 1.7
requirements = python3,kivy==2.3.1,kivymd==1.1.1,pillow,pyjnius,android
orientation = portrait
fullscreen = 0
icon.filename = icon.png

android.permissions = INTERNET,RECORD_AUDIO
android.api = 36
android.minapi = 24
android.ndk = 28c
android.ndk_api = 24
android.archs = arm64-v8a
android.accept_sdk_license = True

# Android 11+ da ovoz tanish xizmatini topish uchun kerak (extra_manifest.xml)
android.extra_manifest_xml = extra_manifest.xml
android.extra_manifest_application_arguments = extra_manifest_application_arguments.xml
android.release_artifact = aab

p4a.branch = v2026.05.09

[buildozer]
log_level = 2
warn_on_root = 1

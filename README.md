<div align="center">

# 🎙️ Gemini Dictation (Windows)

**ابزار سبک، سریع و مینیمال دیکتیشن صوتی برای ویندوز**
پشتیبانی از **فارسی، کوردی سۆرانی و ترجمه انگلیسی** با **Gemini · Groq Whisper · OpenAI · Custom API**

[![Release](https://img.shields.io/github/v/release/secret1989/gemini-dictation?style=flat-square&color=22c55e)](https://github.com/secret1989/gemini-dictation/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/secret1989/gemini-dictation/total?style=flat-square&color=38bdf8)](https://github.com/secret1989/gemini-dictation/releases)
[![License](https://img.shields.io/github/license/secret1989/gemini-dictation?style=flat-square&color=a855f7)](LICENSE)
![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6?style=flat-square)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square)

<br />

<a href="https://github.com/secret1989/gemini-dictation/raw/main/docs/intro.mp4">
  <img src="docs/intro.gif" alt="Gemini Dictation — Intro Preview" width="600" />
</a>

<sub>⬇️ [دانلود مستقیم ویدیوی کامل (1080p با صدا · 9.5 MB)](https://github.com/secret1989/gemini-dictation/raw/main/docs/intro.mp4)</sub>

<br /><br />

<img src="docs/screenshot.png" alt="Gemini Dictation — Liquid Glass Theme" width="340" />

</div>

---

<div dir="rtl">

## ⬇️ دانلود آخرین نسخه (`v1.1.1`)

| نسخه | نام فایل | حجم | توضیحات | دانلود |
| :--- | :--- | :---: | :--- | :---: |
| **نصب‌کننده (پیشنهادی)** | `GeminiDictation-Setup.exe` | `34.1 MB` | نصب استاندارد بدون نیاز به دسترسی Administrator (شورت‌کات دسکتاپ، منوی استارت و Uninstall تمیز) | [دانلود مستقیم](https://github.com/secret1989/gemini-dictation/releases/latest/download/GeminiDictation-Setup.exe) |
| **نسخه پرتابل** | `GeminiDictation.exe` | `32.5 MB` | اجرای مستقیم بدون نیاز به نصب (قابل حمل) | [دانلود مستقیم](https://github.com/secret1989/gemini-dictation/releases/latest/download/GeminiDictation.exe) |

> **نکته:** هیچ کلید API شخصی داخل فایل‌های اجرایی وجود ندارد. پس از نصب و اجرا، از تب **تنظیمات** کلید API خودتان را وارد کنید.
> مشاهده همه نسخه‌ها و تغییرات در [صفحه Releases](https://github.com/secret1989/gemini-dictation/releases).

## ✨ ویژگی‌ها

- **رابط مدرن RTL فارسی** با موتور بومی **Edge WebView2** و **۵ تم ظاهری** (هماهنگ خودکار با Dark/Light mode ویندوز، **لایکویید گلاس / Liquid Glass**، شب سرمه‌ای، روشن تمیز، نئون اقیانوسی) همراه با هماهنگی رنگ Title Bar ویندوز
- **پشتیبانی از فارسی و کوردی سۆرانی** همراه با نرمال‌سازی خودکار حروف عربی (`ك` ← `ک`، `ي`/`ى` ← `ی`، `ة` ← `ە`)
- **نوار شناور کوچک (Mini Floating Pill)** با موج صدای زنده، دکمه‌های **توقف / لغو** و **قابلیت جابه‌جایی با ماوس (Drag)** با ذخیره خودکار موقعیت
- **حالت Toggle و Push-to-Talk:** انتخاب بین دو بار زدن کلید میانبر یا نگه‌داشتن کلید هنگام صحبت
- **میانبر سریع زبان‌ها:** تعریف کلید میانبر جداگانه برای شروع مستقیم با **فارسی**، **کوردی سۆرانی** یا **ترجمه انگلیسی**
- **Multi-Provider + Fallback خودکار:** پشتیبانی از **Google Gemini**، **Groq (Whisper Turbo / v3)**، **OpenAI (Whisper)** و **Custom (OpenAI-Compatible)**
- **جای‌گذاری مطمئن (`Win32 SendInput`)** همراه با ذخیره فوکوس پنجره مقصد، تلاش مجدد کپی و بازگردانی غیرمسدودکننده کلیپ‌بورد
- **شمارنده مصرف و سقف روزانه** در نوار بالایی (همراه با خواندن هدر واقعی `x-ratelimit-*` برای Groq/OpenAI و امکان تنظیم سقف دلخواه)
- **تب تاریخچه کامل:** جستجو در ۳۰ مورد اخیر، کپی با یک کلیک، حذف تکی/یکجا و خروجی `.txt`
- **چندکاربره و امن:** تنظیمات کاربر در نسخه `.exe` داخل `%APPDATA%\GeminiDictation\` ذخیره می‌شود
- **به‌روزرسانی درون‌برنامه‌ای:** بررسی خودکار و دستی نسخه‌های جدید از GitHub Releases و نصب آپدیت بدون حذف تنظیمات و کلید API

## 🚀 شروع سریع

1. فایل **`GeminiDictation-Setup.exe`** را از جدول بالا دانلود و نصب کنید.
2. برنامه را باز کنید و در تب **تنظیمات** کلید API یکی از سرویس‌های زیر را وارد کنید:
   - [Google AI Studio (Gemini — رایگان)](https://aistudio.google.com/apikey)
   - [Groq Console (Whisper — رایگان و سریع)](https://console.groq.com/keys)
   - [OpenAI Platform](https://platform.openai.com/api-keys)
3. کلید **`Ctrl + Space`** را بزنید، صحبت کنید و دوباره بزنید تا متن همان‌جا تایپ شود.

## 🔒 حریم خصوصی

فایل‌های `config.json`، `history.json`، `usage.json` و `debug.log` در `.gitignore` قرار دارند و روی GitHub آپلود نمی‌شوند.

</div>

---

<div dir="ltr">

## 🛠️ Run from Source

```bash
pip install -r requirements.txt
python main.py
```

## 📦 Build `.exe` and Installer (`Setup.exe`)

```bash
pyinstaller --noconfirm GeminiDictation.spec
"C:\Users\<USER>\AppData\Local\Programs\Inno Setup 6\ISCC.exe" installer.iss
```

## 🌍 English Overview

**Gemini Dictation** is a lightweight, modern, RTL-ready Windows voice dictation app built with Python and Edge WebView2 (`pywebview`).

- **Languages:** Persian (`fa`), Sorani Kurdish (`ckb` with automatic Unicode normalization), and English translation.
- **Multi-Provider AI:** Google Gemini, Groq Whisper (`whisper-large-v3-turbo` / `v3`), OpenAI Whisper, or any OpenAI-compatible endpoint — with automatic fallback on errors or `429`.
- **UX:** 5 themes including **Liquid Glass** & automatic Windows Dark/Light sync, draggable **Mini Floating Pill**, **Toggle & Push-to-Talk** modes, per-language hotkeys, daily usage counter, searchable history with `.txt` export, and reliable **Win32 `SendInput`** pasting.
- **BYOK (Bring Your Own Key):** Zero hardcoded API keys. Frozen builds store user data in `%APPDATA%\GeminiDictation\`.

## 📄 License

Released under the [MIT License](LICENSE).

</div>

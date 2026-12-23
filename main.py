import base64
import ctypes
import ctypes.wintypes as wintypes
import io
import json
import logging
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import wave
import webbrowser
import winreg
from datetime import datetime
from pathlib import Path

import numpy as np
import pyperclip
import pystray
import requests
import sounddevice as sd
import webview
from PIL import Image, ImageDraw

try:
    import winsound
except ImportError:
    winsound = None

IS_FROZEN = bool(getattr(sys, "frozen", False))
BASE_DIR = Path(__file__).resolve().parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
DATA_DIR = (
    Path(os.environ.get("APPDATA", str(Path.home()))) / "GeminiDictation"
    if IS_FROZEN
    else BASE_DIR
)
DATA_DIR.mkdir(parents=True, exist_ok=True)

APP_SCRIPT = Path(sys.executable if IS_FROZEN else __file__).resolve()
UI_INDEX = RESOURCE_DIR / "ui" / "index.html"
PILL_INDEX = RESOURCE_DIR / "ui" / "pill.html"
ICON_PATH = RESOURCE_DIR / "app_icon.ico"
EXAMPLE_CONFIG_PATH = RESOURCE_DIR / "config.example.json"
CONFIG_PATH = DATA_DIR / "config.json"
HISTORY_PATH = DATA_DIR / "history.json"
USAGE_PATH = DATA_DIR / "usage.json"
LOG_PATH = DATA_DIR / "debug.log"

THEME_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
AUTOSTART_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_VERSION = "1.1.1"
GITHUB_REPO = "secret1989/gemini-dictation"
GITHUB_LATEST_RELEASE_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"

AUTOSTART_VALUE_NAME = "GeminiDictation"
VALID_THEMES = ("system", "liquid", "midnight", "light", "aurora")
MAX_HISTORY = 30
ERROR_ALREADY_EXISTS = 183

# Win32 constants
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
KEYEVENTF_KEYUP = 0x0002

VK_MAP = {
    "space": 0x20, "esc": 0x1B, "escape": 0x1B, "enter": 0x0D, "tab": 0x09,
    "backspace": 0x08, "delete": 0x2E, "insert": 0x2D,
    "f1": 0x70, "f2": 0x71, "f3": 0x72, "f4": 0x73, "f5": 0x74, "f6": 0x75,
    "f7": 0x76, "f8": 0x77, "f9": 0x78, "f10": 0x79, "f11": 0x7A, "f12": 0x7B,
}

DEFAULT_PROMPT = (
    "این فایل صوتی را با نهایت دقت به متن فارسی تبدیل کن. اگر گوینده کلمات یا اصطلاحات انگلیسی هم به کار برد، "
    "همان‌ها را درست بنویس. املای فارسی، نیم‌فاصله‌ها (مثل می‌شود، برنامه‌ها، نمی‌کنم) و علائم نگارشی را صحیح رعایت کن. "
    "فقط و فقط متن نهایی گفته‌شده را خروجی بده؛ هیچ توضیح اضافه، پیشوند، گیومه یا پاسخی به متن ننویس."
)

PROMPT_PROFILES = {
    "natural_fa": ("فارسی طبیعی", DEFAULT_PROMPT),
    "formal_fa": ("رسمی", "این فایل صوتی را به متن فارسی کاملاً رسمی و اداری تبدیل کن. املا، نیم‌فاصله‌ها و علائم نگارشی را دقیق رعایت کن و فقط متن نهایی را برگردان."),
    "casual_fa": ("محاوره‌ای", "این فایل صوتی را دقیقاً به فارسی محاوره‌ای تمیز و خوانا (بدون غلط املایی و با علائم نگارشی مناسب) تبدیل کن. فقط متن نهایی را برگردان."),
    "kurdish_sorani": (
        "کوردی سۆرانی",
        "ئەم فایلە دەنگییە بە ڕێنووسی ستانداردی کوردی سۆرانی (کوردیی ناوەندی) و بەبێ هیچ هەڵەیەکی ڕێنووسی بنووسەوە. "
        "تەنها پیتە ستانداردەکانی کوردی بەکاربهێنە: ئـ، ا، ب، پ، ت، ج، چ، ح، خ، د، ر، ڕ، ز، ژ، س، ش، ع، غ، ف، ڤ، ق، ک، گ، ل، ڵ، م، ن، و، ۆ، وو، هـ، ە، ی، ێ. "
        "بەهیچ شێوەیەک پیتی عەرەبی وەک (ك، ي، ى، ة) بەکارمەهێنە؛ لەجیاتیان (ک، ی، ە) بنووسە. "
        "ئاگاداری جیاوازیی نێوان (ڕ/ر)، (ڵ/ل)، (ێ/ی)، (ۆ/و)، (ە/هـ) و (وو) بە. "
        "ئەگەر قسەکەر وشەی ئینگلیزیی بەکارهێنا، بە ڕێنووسی دروستی ئینگلیزی بینووسە. "
        "ئەگەر هەڵەیەک لە قسەکردن یان دەنگەکەدا هەبوو، بەپێی واتای ڕستەکە ڕاستی بکەرەوە. "
        "پێش وەڵامدانەوە هەموو دەقەکە بۆ ڕێنووس و خاڵبەندی پێداچوونەوە بکە. "
        "ئەگەر قسەکەر بە تەواوی بە فارسی قسەی کرد، بە فارسییەکی دروست بینووسە و تێکەڵی مەکە. "
        "تەنها و تەنها دەقە کۆتایییەکە بنووسە؛ هیچ ڕوونکردنەوە، پێشەکی، یان گیومەیەک زیاد مەکە.",
    ),
    "translate_en": ("ترجمه انگلیسی", "Listen to this audio and translate it accurately into natural English. Output ONLY the final translation."),
}

logging.basicConfig(
    filename=str(LOG_PATH),
    level=logging.INFO,
    format="[%(asctime)s][%(levelname)s] %(message)s",
    encoding="utf-8",
)


def acquire_single_instance_mutex():
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.CreateMutexW(None, False, "GeminiDictation_SingleInstance_Main")
        if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
            return None
        return handle
    except Exception:
        return True


def is_autostart_enabled() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTOSTART_REG_PATH, 0, winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, AUTOSTART_VALUE_NAME)
            return True
    except OSError:
        return False


def set_autostart(enabled: bool) -> None:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTOSTART_REG_PATH, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                if IS_FROZEN:
                    cmd = f'"{APP_SCRIPT}"'
                else:
                    pythonw = Path(sys.executable).with_name("pythonw.exe")
                    exe = str(pythonw if pythonw.exists() else sys.executable)
                    cmd = f'"{exe}" "{APP_SCRIPT}"'
                winreg.SetValueEx(key, AUTOSTART_VALUE_NAME, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, AUTOSTART_VALUE_NAME)
                except FileNotFoundError:
                    pass
    except OSError:
        pass


DEFAULT_PROVIDERS = {
    "gemini": {
        "label": "Google Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "model": "gemini-3.5-flash-lite",
        "api_key": "",
        "key_url": "https://aistudio.google.com/apikey",
    },
    "groq": {
        "label": "Groq (Whisper)",
        "base_url": "https://api.groq.com/openai/v1",
        "model": "whisper-large-v3-turbo",
        "api_key": "",
        "key_url": "https://console.groq.com/keys",
    },
    "openai": {
        "label": "OpenAI (Whisper)",
        "base_url": "https://api.openai.com/v1",
        "model": "whisper-1",
        "api_key": "",
        "key_url": "https://platform.openai.com/api-keys",
    },
    "custom": {
        "label": "Custom (OpenAI-Compatible)",
        "base_url": "http://localhost:8000/v1",
        "model": "whisper-large-v3-turbo",
        "api_key": "",
        "key_url": "",
    },
}


def normalize_sorani_text(text: str) -> str:
    if not text:
        return text
    # Replace common non-standard Arabic glyphs with standard Kurdish/Sorani equivalents
    replacements = {
        "\u0643": "\u06a9",  # ك -> ک
        "\u064a": "\u06cc",  # ي -> ی
        "\u0649": "\u06cc",  # ى -> ی
        "\u0629": "\u06d5",  # ة -> ە
        "\u0640": "",        # tatweel ـ
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    # Remove stray Arabic diacritics/harakat (fatha, damma, kasra, shadda, sukun, tanwin)
    harakat = "\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670"
    text = text.translate({ord(c): None for c in harakat})
    return text.strip()


def normalize_providers(cfg: dict) -> dict:
    existing = cfg.get("providers") if isinstance(cfg.get("providers"), dict) else {}
    merged = {}
    for pid, defaults in DEFAULT_PROVIDERS.items():
        cur = existing.get(pid) if isinstance(existing.get(pid), dict) else {}
        merged[pid] = {
            "api_key": cur.get("api_key", ""),
            "model": cur.get("model") or defaults["model"],
            "base_url": (cur.get("base_url") or defaults["base_url"]).rstrip("/"),
        }
    # Backward compatibility: migrate top-level api_key / model into gemini
    if not merged["gemini"]["api_key"] and cfg.get("api_key"):
        merged["gemini"]["api_key"] = cfg["api_key"]
    if cfg.get("model") and not existing.get("gemini"):
        merged["gemini"]["model"] = cfg["model"]
    cfg["providers"] = merged
    if cfg.get("provider") not in merged:
        cfg["provider"] = "gemini"
    return cfg


def load_or_init_config() -> dict:
    if CONFIG_PATH.exists():
        with CONFIG_PATH.open("r", encoding="utf-8") as f:
            return normalize_providers(json.load(f))
    if EXAMPLE_CONFIG_PATH.exists():
        with EXAMPLE_CONFIG_PATH.open("r", encoding="utf-8") as f:
            cfg = normalize_providers(json.load(f))
    else:
        cfg = normalize_providers({
            "provider": "gemini",
            "api_key": "",
            "model": "gemini-3.5-flash-lite",
            "hotkey": "ctrl+space",
            "cancel_key": "esc",
            "input_device": "",
            "prompt_profile": "natural_fa",
            "sample_rate": 16000,
            "channels": 1,
            "beep_enabled": True,
            "restore_clipboard": True,
            "timeout_seconds": 30,
            "proxy": "",
            "prompt": DEFAULT_PROMPT,
        })
    save_config(cfg)
    return cfg


def save_config(cfg: dict) -> None:
    with CONFIG_PATH.open("w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def load_history() -> list[dict]:
    if not HISTORY_PATH.exists():
        return []
    try:
        with HISTORY_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def save_history(items: list[dict]) -> None:
    try:
        with HISTORY_PATH.open("w", encoding="utf-8") as f:
            json.dump(items[:MAX_HISTORY], f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _today_str() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def default_usage() -> dict:
    return {"date": _today_str(), "requests": 0, "audio_sec": 0.0, "rate_limits": 0}


def load_usage() -> dict:
    today = _today_str()
    if not USAGE_PATH.exists():
        return default_usage()
    try:
        with USAGE_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or data.get("date") != today:
            return default_usage()
        return {
            "date": today,
            "requests": int(data.get("requests", 0) or 0),
            "audio_sec": float(data.get("audio_sec", 0.0) or 0.0),
            "rate_limits": int(data.get("rate_limits", 0) or 0),
        }
    except Exception:
        return default_usage()


def save_usage(usage: dict) -> None:
    try:
        with USAGE_PATH.open("w", encoding="utf-8") as f:
            json.dump(usage, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


_CHIME_CACHE: dict[str, bytes] = {}


def _synth_tone(freq_start: float, freq_end: float, duration_ms: int, volume: float = 0.16, sr: int = 44100) -> np.ndarray:
    n = int(sr * duration_ms / 1000.0)
    t = np.linspace(0.0, duration_ms / 1000.0, n, endpoint=False)
    # Smooth frequency glide
    freqs = np.linspace(freq_start, freq_end, n)
    phase = 2.0 * np.pi * np.cumsum(freqs) / sr
    # Warm sine + subtle soft 2nd harmonic
    wave_sig = np.sin(phase) + 0.15 * np.sin(2.0 * phase)
    # Soft cosine attack (10ms) + smooth exponential decay
    attack = min(n // 2, int(sr * 0.012))
    env = np.exp(-t * (6.5 / max(duration_ms / 1000.0, 0.05)))
    if attack > 0:
        env[:attack] *= 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, attack)))
    return (wave_sig * env * volume).astype(np.float32)


def _get_chime_wav(kind: str) -> bytes:
    if kind in _CHIME_CACHE:
        return _CHIME_CACHE[kind]
    sr = 44100
    gap = np.zeros(int(sr * 0.018), dtype=np.float32)
    if kind == "start":
        sig = np.concatenate([_synth_tone(440, 440, 85, 0.14, sr), gap, _synth_tone(587.3, 610, 120, 0.15, sr)])
    elif kind == "stop":
        sig = np.concatenate([_synth_tone(523.3, 415.3, 130, 0.13, sr)])
    elif kind == "ok":
        sig = np.concatenate([_synth_tone(659.3, 784.0, 100, 0.10, sr)])
    elif kind == "cancel":
        sig = np.concatenate([_synth_tone(329.6, 261.6, 130, 0.12, sr)])
    else:  # error
        sig = np.concatenate([_synth_tone(260, 220, 110, 0.13, sr), gap, _synth_tone(220, 196, 130, 0.13, sr)])
    pcm = np.clip(sig * 32767.0, -32767, 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    wav = buf.getvalue()
    _CHIME_CACHE[kind] = wav
    return wav


def play_chime_async(enabled: bool, kind: str) -> None:
    if enabled and winsound is not None:
        def _run():
            try:
                wav = _get_chime_wav(kind)
                winsound.PlaySound(wav, winsound.SND_MEMORY | winsound.SND_NODEFAULT)
            except RuntimeError:
                pass
        threading.Thread(target=_run, daemon=True).start()


def audio_to_wav_bytes(audio_data: np.ndarray, sample_rate: int, channels: int) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio_data.tobytes())
    return buf.getvalue()


def parse_win32_hotkey(spec: str) -> tuple[int, int] | None:
    parts = [p.strip().lower() for p in (spec or "").split("+") if p.strip()]
    if not parts:
        return None
    mods = MOD_NOREPEAT
    vk = 0
    for p in parts:
        if p in ("ctrl", "control"):
            mods |= MOD_CONTROL
        elif p == "alt":
            mods |= MOD_ALT
        elif p == "shift":
            mods |= MOD_SHIFT
        elif p in ("win", "windows", "super"):
            mods |= MOD_WIN
        elif p in VK_MAP:
            vk = VK_MAP[p]
        elif len(p) == 1 and p.isalnum():
            vk = ord(p.upper())
        else:
            return None
    return (mods, vk) if vk else None


def _send_vk(vk: int, key_up: bool = False) -> bool:
    class _KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", wintypes.WORD),
            ("wScan", wintypes.WORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.c_size_t),
        ]

    class _MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", wintypes.LONG),
            ("dy", wintypes.LONG),
            ("mouseData", wintypes.DWORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.c_size_t),
        ]

    class _HARDWAREINPUT(ctypes.Structure):
        _fields_ = [
            ("uMsg", wintypes.DWORD),
            ("wParamL", wintypes.WORD),
            ("wParamH", wintypes.WORD),
        ]

    class _INPUT_UNION(ctypes.Union):
        _fields_ = [("ki", _KEYBDINPUT), ("mi", _MOUSEINPUT), ("hi", _HARDWAREINPUT)]

    class _INPUT(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("union", _INPUT_UNION)]

    INPUT_KEYBOARD = 1
    flags = KEYEVENTF_KEYUP if key_up else 0
    inp = _INPUT(type=INPUT_KEYBOARD, union=_INPUT_UNION(ki=_KEYBDINPUT(wVk=vk, wScan=0, dwFlags=flags, time=0, dwExtraInfo=0)))
    sent = ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(_INPUT))
    return sent == 1


def _get_hwnd(window) -> int:
    try:
        if window is not None and getattr(window, "native", None) is not None:
            return int(window.native.Handle.ToInt64())
    except Exception:
        pass
    return 0


def _looks_like_url(text: str) -> bool:
    s = (text or "").strip().lower()
    return s.startswith(("http://", "https://", "ftp://", "ftps://", "magnet:"))


def paste_text_win32(text: str, restore_clipboard: bool, target_hwnd: int = 0, own_hwnds: tuple[int, ...] = ()) -> None:
    user32 = ctypes.windll.user32
    previous = None
    if restore_clipboard:
        try:
            previous = pyperclip.paste()
        except Exception:
            previous = None

    # Copy with retry so locked clipboard moments don't silently drop the text
    copied = False
    for attempt in range(5):
        try:
            pyperclip.copy(text)
            time.sleep(0.03)
            if pyperclip.paste() == text:
                copied = True
                break
        except Exception:
            time.sleep(0.04)
    if not copied:
        logging.warning("Clipboard copy verification failed before paste; attempting paste anyway")

    # Restore focus only if our own pill/window unexpectedly holds focus
    fg = int(user32.GetForegroundWindow() or 0)
    if target_hwnd and fg in own_hwnds and target_hwnd not in own_hwnds:
        try:
            user32.SetForegroundWindow(target_hwnd)
            time.sleep(0.05)
            fg = int(user32.GetForegroundWindow() or 0)
        except Exception:
            pass

    # Release any modifier keys left held from hotkey combo
    for mod_vk in (0x10, 0x11, 0x12, 0x5B, 0x5C):  # Shift, Ctrl, Alt, LWin, RWin
        try:
            if user32.GetAsyncKeyState(mod_vk) & 0x8000:
                _send_vk(mod_vk, key_up=True)
        except Exception:
            pass
    time.sleep(0.025)

    VK_CONTROL = 0x11
    VK_V = 0x56
    ok1 = _send_vk(VK_CONTROL, False)
    ok2 = _send_vk(VK_V, False)
    time.sleep(0.04)
    ok3 = _send_vk(VK_V, True)
    ok4 = _send_vk(VK_CONTROL, True)

    if not (ok1 and ok2 and ok3 and ok4):
        logging.warning(f"SendInput partial failure ({ok1},{ok2},{ok3},{ok4}); falling back to keybd_event")
        user32.keybd_event(VK_CONTROL, 0, 0, 0)
        user32.keybd_event(VK_V, 0, 0, 0)
        time.sleep(0.04)
        user32.keybd_event(VK_V, 0, KEYEVENTF_KEYUP, 0)
        user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)

    logging.info(f"Paste dispatched (copied={copied}, fg={fg}, target={target_hwnd})")

    # Restore previous clipboard asynchronously after target app has had time to read it.
    # Skip URLs so download managers (IDM, Mister Download, FDM, etc.) aren't re-triggered.
    if restore_clipboard and isinstance(previous, str) and previous != text:
        if _looks_like_url(previous):
            logging.info("Skipped clipboard restore for URL to avoid triggering download managers")
        else:
            def _restore():
                time.sleep(0.45)
                try:
                    if pyperclip.paste() == text:
                        pyperclip.copy(previous)
                except Exception:
                    pass
            threading.Thread(target=_restore, daemon=True).start()


def list_input_devices() -> list[dict]:
    out, seen = [], set()
    try:
        for idx, dev in enumerate(sd.query_devices()):
            if dev.get("max_input_channels", 0) > 0:
                name = dev.get("name", "").strip()
                if name and name not in seen:
                    seen.add(name)
                    out.append({"index": idx, "name": name})
    except Exception:
        logging.exception("Failed to list input devices")
    return out


def resolve_input_device(device_name: str):
    if not device_name:
        return None
    try:
        for idx, dev in enumerate(sd.query_devices()):
            if dev.get("max_input_channels", 0) > 0 and dev.get("name", "").strip() == device_name:
                return idx
    except Exception:
        pass
    return None


def get_windows_theme() -> str:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, THEME_REG_PATH, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return "light" if int(val) == 1 else "dark"
    except OSError:
        return "dark"


def resolve_effective_theme(theme_cfg: str | None) -> str:
    t = (theme_cfg or "system").strip().lower()
    if t not in VALID_THEMES:
        t = "system"
    if t == "system":
        return "light" if get_windows_theme() == "light" else "midnight"
    return t


def apply_dark_titlebar_and_icon(window, title: str, theme: str = "midnight") -> None:
    try:
        user32 = ctypes.windll.user32
        dwmapi = ctypes.windll.dwmapi

        hwnd = 0
        try:
            if getattr(window, "native", None) is not None:
                hwnd = int(window.native.Handle.ToInt64())
        except Exception:
            hwnd = 0
        if not hwnd:
            hwnd = int(user32.FindWindowW(None, title))
        if not hwnd:
            return

        eff = resolve_effective_theme(theme)
        # DWM immersive dark/light mode + caption color matching active theme (BGR format)
        if eff == "light":
            dark = ctypes.c_int(0)
            caption_bgr = ctypes.c_int(0x00FBF7F4)  # #f4f7fb
            text_bgr = ctypes.c_int(0x002A170F)     # #0f172a
        elif eff == "liquid":
            dark = ctypes.c_int(1)
            caption_bgr = ctypes.c_int(0x0026140D)  # #0d1426
            text_bgr = ctypes.c_int(0x00FCFAF8)     # #f8fafc
        elif eff == "aurora":
            dark = ctypes.c_int(1)
            caption_bgr = ctypes.c_int(0x001A1607)  # #07161a
            text_bgr = ctypes.c_int(0x00FFFEEC)     # #ecfeff
        else:
            dark = ctypes.c_int(1)
            caption_bgr = ctypes.c_int(0x001A0E09)  # #090e1a
            text_bgr = ctypes.c_int(0x00FCFAF8)     # #f8fafc

        dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))
        dwmapi.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(dark), ctypes.sizeof(dark))
        dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(caption_bgr), ctypes.sizeof(caption_bgr))
        dwmapi.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(text_bgr), ctypes.sizeof(text_bgr))

        # Replace Python titlebar/taskbar icon with app_icon.ico
        if ICON_PATH.exists():
            IMAGE_ICON = 1
            LR_LOADFROMFILE = 0x0010
            WM_SETICON = 0x0080
            h_small = user32.LoadImageW(None, str(ICON_PATH), IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
            h_big = user32.LoadImageW(None, str(ICON_PATH), IMAGE_ICON, 32, 32, LR_LOADFROMFILE)
            if h_small:
                user32.SendMessageW(hwnd, WM_SETICON, 0, h_small)
            if h_big:
                user32.SendMessageW(hwnd, WM_SETICON, 1, h_big)
    except Exception:
        logging.exception("Failed to apply dark title bar / icon")


def make_pill_no_activate(window) -> None:
    try:
        user32 = ctypes.windll.user32
        hwnd = 0
        try:
            if getattr(window, "native", None) is not None:
                hwnd = int(window.native.Handle.ToInt64())
        except Exception:
            hwnd = 0
        if not hwnd:
            return
        GWL_EXSTYLE = -20
        WS_EX_NOACTIVATE = 0x08000000
        WS_EX_TOOLWINDOW = 0x00000080
        WS_EX_TOPMOST = 0x00000008
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TOPMOST)
    except Exception:
        pass


def make_tray_icon(dot_color: str) -> Image.Image:
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((4, 4, size - 4, size - 4), fill="#0f172a", outline="#334155", width=3)
    draw.ellipse((16, 16, size - 16, size - 16), fill=dot_color)
    draw.ellipse((22, 22, 32, 32), fill=(255, 255, 255, 90))
    return img


class DictationService:
    def __init__(self) -> None:
        self.cfg = load_or_init_config()
        self.history = load_history()
        self.usage = load_usage()
        self.server_quota: dict = {}
        self.update_info: dict = {"has_update": False, "latest_tag": f"v{APP_VERSION}", "ok": False}
        self.lock = threading.Lock()
        self.http = requests.Session()  # Keep-alive TLS connection pool for faster API calls

        self.state = "idle"
        self.error_msg = ""
        self.recording = False
        self.processing = False
        self.chunks: list[np.ndarray] = []
        self.stream: sd.InputStream | None = None
        self.rec_start_ts = 0.0
        self.level = 0.0
        self.last_text = self.history[0]["text"] if self.history else ""
        self.last_elapsed = None
        self.last_toggle_ts = 0.0

        self.window = None
        self.pill = None
        self.pill_visible = False
        self.pill_pos = (0, 0)
        self.pill_hide_timer: threading.Timer | None = None
        self.target_hwnd = 0
        self.tray = None
        self.quitting = False
        self._last_eff_theme = resolve_effective_theme(self.cfg.get("theme", "system"))
        self._hk_thread_id: int | None = None
        self._hk_thread: threading.Thread | None = None

    @property
    def provider(self) -> str:
        p = self.cfg.get("provider", "gemini")
        return p if p in DEFAULT_PROVIDERS else "gemini"

    def active_provider_cfg(self) -> dict:
        provs = self.cfg.get("providers") or {}
        return provs.get(self.provider) or {}

    @property
    def api_key(self) -> str:
        p_cfg = self.active_provider_cfg()
        if self.provider == "gemini":
            return (p_cfg.get("api_key") or self.cfg.get("api_key") or os.environ.get("GEMINI_API_KEY") or "").strip()
        if self.provider == "groq":
            return (p_cfg.get("api_key") or os.environ.get("GROQ_API_KEY") or "").strip()
        if self.provider == "openai":
            return (p_cfg.get("api_key") or os.environ.get("OPENAI_API_KEY") or "").strip()
        return (p_cfg.get("api_key") or "").strip()

    @property
    def active_model(self) -> str:
        p_cfg = self.active_provider_cfg()
        return (p_cfg.get("model") or DEFAULT_PROVIDERS[self.provider]["model"]).strip()

    def _proxies(self, proxy_override: str | None = None):
        p = (self.cfg.get("proxy") if proxy_override is None else proxy_override) or ""
        p = p.strip()
        return {"http": p, "https": p} if p else None

    def set_tray_state(self, color: str, title: str) -> None:
        if self.tray is None:
            return
        try:
            self.tray.icon = make_tray_icon(color)
            self.tray.title = title
        except Exception:
            pass

    def _update_pill(self, state: str, level: float = 0.0, elapsed: float = 0.0, text: str = "") -> None:
        if self.pill is None:
            return
        try:
            safe_txt = json.dumps(text, ensure_ascii=False)
            self.pill.evaluate_js(f"window.updatePill && window.updatePill({json.dumps(state)}, {level:.3f}, {elapsed:.2f}, {safe_txt})")
        except Exception:
            pass

    def _show_pill(self, state: str, text: str = "") -> None:
        if self.pill is None or self.quitting:
            return
        if self.pill_hide_timer is not None:
            self.pill_hide_timer.cancel()
            self.pill_hide_timer = None
        try:
            if not self.pill_visible:
                px, py = self.pill_pos
                self.pill.move(px, py)
                self.pill.show()
                self.pill_visible = True
            self._update_pill(state, self.level, 0.0, text)
        except Exception:
            pass

    def _hide_pill_later(self, delay_sec: float = 1.1) -> None:
        if self.pill_hide_timer is not None:
            self.pill_hide_timer.cancel()
        def _do_hide():
            if self.pill is not None and self.state == "idle":
                try:
                    self.pill.hide()
                except Exception:
                    pass
                self.pill_visible = False
        self.pill_hide_timer = threading.Timer(delay_sec, _do_hide)
        self.pill_hide_timer.daemon = True
        self.pill_hide_timer.start()

    def _push_theme_to_windows(self, theme_override: str | None = None) -> None:
        eff = resolve_effective_theme(self.cfg.get("theme", "system") if theme_override is None else theme_override)
        self._last_eff_theme = eff
        if self.window is not None:
            apply_dark_titlebar_and_icon(self.window, "Gemini Dictation", eff)
        if self.pill is not None:
            try:
                self.pill.evaluate_js(f"window.setPillTheme && window.setPillTheme({json.dumps(eff)})")
            except Exception:
                pass

    def _pill_pump_loop(self) -> None:
        tick = 0
        while not self.quitting:
            if self.recording and self.pill_visible and not self.quitting:
                elapsed = max(0.0, time.perf_counter() - self.rec_start_ts)
                self._update_pill("recording", self.level, elapsed, "")
            tick += 1
            if tick % 22 == 0 and not self.quitting:
                if (self.cfg.get("theme") or "system") == "system":
                    eff = resolve_effective_theme("system")
                    if eff != self._last_eff_theme:
                        self._push_theme_to_windows(eff)
            time.sleep(0.09)

    def check_for_update(self) -> dict:
        try:
            r = self.http.get(
                GITHUB_LATEST_RELEASE_API,
                headers={"Accept": "application/vnd.github+json", "User-Agent": f"GeminiDictation/{APP_VERSION}"},
                timeout=12,
                proxies=self._proxies(),
            )
            if r.status_code != 200:
                return {"ok": False, "has_update": False, "message": f"خطای سرور: HTTP {r.status_code}"}
            data = r.json()
            tag = (data.get("tag_name") or "").strip()
            html_url = data.get("html_url") or f"https://github.com/{GITHUB_REPO}/releases/latest"

            def _ver_tuple(v: str) -> tuple[int, ...]:
                nums = [int(x) for x in re.findall(r"\d+", v or "")]
                return tuple(nums) if nums else (0,)

            has_update = _ver_tuple(tag) > _ver_tuple(APP_VERSION)
            setup_url = ""
            for asset in data.get("assets") or []:
                name = (asset.get("name") or "").lower()
                if name.endswith("-setup.exe") or "setup" in name:
                    setup_url = asset.get("browser_download_url") or ""
                    break

            info = {
                "ok": True,
                "has_update": has_update,
                "current_version": APP_VERSION,
                "latest_tag": tag or f"v{APP_VERSION}",
                "setup_url": setup_url,
                "release_url": html_url,
                "message": f"نسخه جدید {tag} در دسترس است" if has_update else "شما آخرین نسخه را دارید ✓",
            }
            self.update_info = info
            return info
        except Exception as exc:
            return {"ok": False, "has_update": False, "message": f"خطا در ارتباط: {str(exc)[:60]}"}

    def download_and_install_update(self) -> dict:
        info = self.update_info or {}
        if not info.get("has_update"):
            info = self.check_for_update()
        if not info.get("has_update"):
            return {"ok": False, "message": "نسخه جدیدی یافت نشد"}

        setup_url = info.get("setup_url") or ""
        release_url = info.get("release_url") or f"https://github.com/{GITHUB_REPO}/releases/latest"
        if not setup_url:
            webbrowser.open(release_url)
            return {"ok": True, "message": "صفحه دانلود در مرورگر باز شد"}

        try:
            r = self.http.get(setup_url, stream=True, timeout=60, proxies=self._proxies())
            if r.status_code != 200:
                webbrowser.open(release_url)
                return {"ok": False, "message": f"خطای دانلود: HTTP {r.status_code}"}

            out_path = Path(tempfile.gettempdir()) / f"GeminiDictation-Setup-{info.get('latest_tag', 'latest')}.exe"
            with out_path.open("wb") as f:
                for chunk in r.iter_content(chunk_size=131072):
                    if chunk:
                        f.write(chunk)

            if out_path.stat().st_size < 1024 * 1024:
                return {"ok": False, "message": "فایل دانلودشده ناقص است"}

            subprocess.Popen([str(out_path)], close_fds=True)
            threading.Timer(0.6, self.quit_app).start()
            return {"ok": True, "message": "در حال اجرای نصب‌کننده نسخه جدید..."}
        except Exception as exc:
            logging.exception("Update download failed")
            webbrowser.open(release_url)
            return {"ok": False, "message": f"خطای دانلود: {str(exc)[:60]}"}

    def _capture_ratelimit_headers(self, pid: str, headers) -> None:
        try:
            rem = headers.get("x-ratelimit-remaining-requests")
            lim = headers.get("x-ratelimit-limit-requests")
            if rem is not None and lim is not None:
                self.server_quota = {
                    "provider": pid,
                    "remaining": int(rem),
                    "limit": int(lim),
                }
        except Exception:
            pass

    def _ensure_today_usage(self) -> dict:
        if self.usage.get("date") != _today_str():
            self.usage = default_usage()
            save_usage(self.usage)
        return self.usage

    def _usage_snapshot(self) -> dict:
        u = self._ensure_today_usage()
        limit = int(self.cfg.get("daily_limit", 250) or 0)
        sq = self.server_quota if self.server_quota.get("provider") == self.provider else None
        return {
            "date": u["date"],
            "requests": u["requests"],
            "audio_sec": round(u["audio_sec"], 1),
            "rate_limits": u["rate_limits"],
            "daily_limit": max(0, limit),
            "server_quota": sq,
        }

    def _transcribe_with_provider(self, pid: str, wav_bytes: bytes) -> str:
        provs = self.cfg.get("providers") or {}
        p_cfg = provs.get(pid) or {}
        model = (p_cfg.get("model") or DEFAULT_PROVIDERS[pid]["model"]).strip()
        key = (p_cfg.get("api_key") or "").strip()
        if not key:
            if pid == "gemini":
                key = (self.cfg.get("api_key") or os.environ.get("GEMINI_API_KEY") or "").strip()
            elif pid == "groq":
                key = os.environ.get("GROQ_API_KEY", "").strip()
            elif pid == "openai":
                key = os.environ.get("OPENAI_API_KEY", "").strip()
        if pid != "custom" and not key:
            raise RuntimeError(f"کلید API برای {pid} تنظیم نشده است")

        timeout = int(self.cfg.get("timeout_seconds", 30))
        base_url = (p_cfg.get("base_url") or DEFAULT_PROVIDERS[pid]["base_url"]).rstrip("/")

        if pid == "gemini":
            prompt = self.cfg.get("prompt", DEFAULT_PROMPT)
            url = f"{base_url}/models/{model}:generateContent"
            headers = {"Content-Type": "application/json", "x-goog-api-key": key}
            payload = {
                "contents": [{
                    "parts": [
                        {"text": prompt},
                        {"inline_data": {"mime_type": "audio/wav", "data": base64.b64encode(wav_bytes).decode("ascii")}},
                    ]
                }],
                "generationConfig": {"temperature": 0.0},
            }
            r = self.http.post(url, headers=headers, json=payload, timeout=timeout, proxies=self._proxies())
            self._capture_ratelimit_headers(pid, r.headers)
            if r.status_code != 200:
                if r.status_code == 429:
                    u = self._ensure_today_usage()
                    u["rate_limits"] += 1
                    save_usage(u)
                raise RuntimeError(f"API {r.status_code}: {r.text[:180]}")
            candidates = r.json().get("candidates") or []
            if not candidates:
                raise RuntimeError("پاسخی از Gemini دریافت نشد")
            parts = candidates[0].get("content", {}).get("parts") or []
            return "".join(p.get("text", "") for p in parts).strip()

        endpoint = f"{base_url}/audio/transcriptions"
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        files = {"file": ("audio.wav", wav_bytes, "audio/wav")}
        data = {"model": model}
        prof = self.cfg.get("prompt_profile", "natural_fa")
        if prof in ("natural_fa", "formal_fa", "casual_fa"):
            data["language"] = "fa"
        if self.cfg.get("prompt"):
            data["prompt"] = self.cfg["prompt"]
        r = self.http.post(endpoint, headers=headers, files=files, data=data, timeout=timeout, proxies=self._proxies())
        self._capture_ratelimit_headers(pid, r.headers)
        if r.status_code != 200:
            if r.status_code == 429:
                u = self._ensure_today_usage()
                u["rate_limits"] += 1
                save_usage(u)
            raise RuntimeError(f"API {r.status_code}: {r.text[:180]}")
        return (r.json().get("text") or "").strip()

    def transcribe(self, wav_bytes: bytes) -> tuple[str, str]:
        primary = self.provider
        is_sorani = self.cfg.get("prompt_profile") == "kurdish_sorani"
        try:
            text = self._transcribe_with_provider(primary, wav_bytes)
            if is_sorani:
                text = normalize_sorani_text(text)
            return text, primary
        except Exception as primary_err:
            # Auto-fallback to another configured provider (e.g. on 429 quota limit)
            provs = self.cfg.get("providers") or {}
            for alt in ("gemini", "groq", "openai"):
                if alt == primary:
                    continue
                if (provs.get(alt) or {}).get("api_key", "").strip():
                    logging.warning(f"Primary '{primary}' failed ({primary_err}); trying fallback '{alt}'")
                    try:
                        text = self._transcribe_with_provider(alt, wav_bytes)
                        if is_sorani:
                            text = normalize_sorani_text(text)
                        return text, alt
                    except Exception as alt_err:
                        logging.warning(f"Fallback '{alt}' also failed: {alt_err}")
            raise primary_err

    def _stop_hotkey_thread(self) -> None:
        if self._hk_thread_id is not None:
            try:
                ctypes.windll.user32.PostThreadMessageW(self._hk_thread_id, WM_QUIT, 0, 0)
            except Exception:
                pass
            if self._hk_thread is not None and self._hk_thread.is_alive():
                self._hk_thread.join(timeout=1.0)
            self._hk_thread_id = None
            self._hk_thread = None

    def register_hotkeys(self) -> None:
        self._stop_hotkey_thread()
        if not self.api_key:
            return
        hotkey = (self.cfg.get("hotkey") or "ctrl+space").strip().lower()
        parsed_main = parse_win32_hotkey(hotkey)
        if not parsed_main:
            logging.error(f"Invalid hotkey: {hotkey}")
            return

        # Optional per-profile quick hotkeys (IDs 10, 11, 12)
        prof_specs = self.cfg.get("profile_hotkeys") if isinstance(self.cfg.get("profile_hotkeys"), dict) else {}
        profile_regs: list[tuple[int, str, str, tuple[int, int]]] = []
        id_map = [
            (10, "natural_fa"),
            (11, "kurdish_sorani"),
            (12, "translate_en"),
        ]
        for hk_id, prof_id in id_map:
            spec = (prof_specs.get(prof_id) or "").strip().lower()
            if spec and spec != hotkey:
                p = parse_win32_hotkey(spec)
                if p:
                    profile_regs.append((hk_id, prof_id, spec, p))

        ready_evt = threading.Event()

        def hk_loop() -> None:
            user32 = ctypes.windll.user32
            self._hk_thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
            msg = wintypes.MSG()
            user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
            registered: dict[int, tuple[str | None, int]] = {}

            mods, vk = parsed_main
            if user32.RegisterHotKey(None, 1, mods, vk):
                registered[1] = (None, vk)
                logging.info(f"Win32 RegisterHotKey OK: {hotkey}")
            else:
                logging.error(f"Win32 RegisterHotKey FAILED: {hotkey}")

            for hk_id, prof_id, spec, (pm, pvk) in profile_regs:
                if user32.RegisterHotKey(None, hk_id, pm, pvk):
                    registered[hk_id] = (prof_id, pvk)
                    logging.info(f"Win32 Profile HotKey OK ({prof_id}): {spec}")
                else:
                    logging.warning(f"Win32 Profile HotKey FAILED ({prof_id}): {spec}")

            ready_evt.set()
            try:
                while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
                    if msg.message == WM_HOTKEY and msg.wParam in registered:
                        prof_id, trig_vk = registered[msg.wParam]
                        self._dispatch_hotkey(prof_id, trig_vk)
            finally:
                for hk_id in registered:
                    user32.UnregisterHotKey(None, hk_id)

        self._hk_thread = threading.Thread(target=hk_loop, daemon=True)
        self._hk_thread.start()
        ready_evt.wait(timeout=1.5)

    def _watch_ptt_release(self, vk: int) -> None:
        user32 = ctypes.windll.user32
        time.sleep(0.08)
        while self.recording and not self.quitting:
            try:
                if not (user32.GetAsyncKeyState(vk) & 0x8000):
                    break
            except Exception:
                break
            time.sleep(0.025)
        with self.lock:
            if self.recording:
                self._stop_locked()

    def _dispatch_hotkey(self, profile_id: str | None = None, trigger_vk: int = 0) -> None:
        now = time.perf_counter()
        if now - self.last_toggle_ts < 0.22:
            return
        self.last_toggle_ts = now

        def _run() -> None:
            if profile_id and profile_id in PROMPT_PROFILES and not self.recording and not self.processing:
                self.cfg["prompt_profile"] = profile_id
                self.cfg["prompt"] = PROMPT_PROFILES[profile_id][1]
                save_config(self.cfg)
                logging.info(f"Switched profile via hotkey to: {profile_id}")

            mode = (self.cfg.get("record_mode") or "toggle").strip().lower()
            with self.lock:
                if self.processing:
                    return
                if not self.recording:
                    self._start_locked()
                    if mode == "ptt" and trigger_vk:
                        threading.Thread(target=self._watch_ptt_release, args=(trigger_vk,), daemon=True).start()
                elif mode != "ptt":
                    self._stop_locked()

        threading.Thread(target=_run, daemon=True).start()

    def _dispatch_toggle(self) -> None:
        self._dispatch_hotkey(None, 0)

    def _audio_callback(self, indata, frames, time_info, status) -> None:
        if not self.recording:
            return
        self.chunks.append(indata.copy())
        arr = indata.astype(np.float32) / 32768.0
        rms = float(np.sqrt(np.mean(arr * arr)))
        lvl = min(1.0, rms * 6.5)
        self.level = max(lvl, self.level * 0.65)

    def toggle_recording(self) -> None:
        with self.lock:
            if self.processing:
                return
            if not self.recording:
                self._start_locked()
            else:
                self._stop_locked()

    def stop_recording(self) -> None:
        with self.lock:
            if self.recording:
                self._stop_locked()

    def cancel_recording(self) -> None:
        with self.lock:
            if not self.recording:
                return
            self.recording = False
            self._close_stream_locked()
            self.chunks.clear()
            self.level = 0.0
            self.state = "idle"
        self.set_tray_state("#22c55e", f"Gemini Dictation ({self.cfg.get('hotkey', 'ctrl+space').upper()})")
        self._show_pill("ok", "لغو شد")
        self._hide_pill_later(0.8)
        beep_enabled = bool(self.cfg.get("beep_enabled", True))
        play_chime_async(beep_enabled, "cancel")

    def _start_locked(self) -> None:
        if not self.api_key:
            self.state = "error"
            self.error_msg = "کلید API تنظیم نشده است"
            play_chime_async(bool(self.cfg.get("beep_enabled", True)), "error")
            return
        self.chunks.clear()
        self.level = 0.0
        self.error_msg = ""
        dev = resolve_input_device(self.cfg.get("input_device", ""))
        sr = int(self.cfg.get("sample_rate", 16000))
        ch = int(self.cfg.get("channels", 1))
        try:
            self.stream = sd.InputStream(
                samplerate=sr, channels=ch, dtype="int16", device=dev, callback=self._audio_callback
            )
            self.stream.start()
        except Exception as exc:
            logging.exception("Mic open failed")
            self.state = "error"
            self.error_msg = f"خطای میکروفون: {str(exc)[:36]}"
            play_chime_async(bool(self.cfg.get("beep_enabled", True)), "error")
            return

        self.recording = True
        self.state = "recording"
        self.rec_start_ts = time.perf_counter()
        try:
            self.target_hwnd = int(ctypes.windll.user32.GetForegroundWindow() or 0)
        except Exception:
            self.target_hwnd = 0
        self.set_tray_state("#ef4444", "Recording... (Gemini Dictation)")
        self._show_pill("recording")
        play_chime_async(bool(self.cfg.get("beep_enabled", True)), "start")
        logging.info("Recording started")

    def _close_stream_locked(self) -> None:
        if self.stream is not None:
            try:
                self.stream.stop()
                self.stream.close()
            except Exception:
                pass
            self.stream = None

    def _stop_locked(self) -> None:
        self.recording = False
        self._close_stream_locked()
        play_chime_async(bool(self.cfg.get("beep_enabled", True)), "stop")

        if not self.chunks:
            self.state = "idle"
            self.set_tray_state("#22c55e", "Gemini Dictation")
            return

        audio_data = np.concatenate(self.chunks, axis=0)
        self.chunks.clear()
        self.level = 0.0
        sr = int(self.cfg.get("sample_rate", 16000))
        peak = int(np.max(np.abs(audio_data)))
        dur = len(audio_data) / sr
        logging.info(f"Recording stopped: {dur:.2f}s peak={peak}")

        if dur < 0.25 or peak < 80:
            self.state = "error"
            self.error_msg = "صدایی دریافت نشد"
            self.set_tray_state("#f43f5e", "No audio")
            self._show_pill("error", "صدایی دریافت نشد")
            self._hide_pill_later(1.6)
            play_chime_async(bool(self.cfg.get("beep_enabled", True)), "error")
            threading.Timer(2.0, self._reset_idle).start()
            return

        self.processing = True
        self.state = "processing"
        self.set_tray_state("#f59e0b", "Transcribing...")
        self._show_pill("processing", "در حال تبدیل...")
        threading.Thread(target=self._process_worker, args=(audio_data,), daemon=True).start()

    def _reset_idle(self) -> None:
        with self.lock:
            if self.state == "error":
                self.state = "idle"
                self.error_msg = ""
        self.set_tray_state("#22c55e", f"Gemini Dictation ({self.cfg.get('hotkey', 'ctrl+space').upper()})")

    def _process_worker(self, audio_data: np.ndarray) -> None:
        t0 = time.perf_counter()
        try:
            sr = int(self.cfg.get("sample_rate", 16000))
            audio_dur = len(audio_data) / max(sr, 1)
            wav = audio_to_wav_bytes(audio_data, sr, int(self.cfg.get("channels", 1)))
            text, used_provider = self.transcribe(wav)
            elapsed = round(time.perf_counter() - t0, 2)
            if not text:
                raise RuntimeError("پاسخ خالی از سرور")

            u = self._ensure_today_usage()
            u["requests"] += 1
            u["audio_sec"] = round(u["audio_sec"] + audio_dur, 1)
            save_usage(u)

            self.last_text = text
            self.last_elapsed = elapsed
            self.history.insert(0, {"time": datetime.now().strftime("%H:%M:%S"), "text": text})
            self.history = self.history[:MAX_HISTORY]
            save_history(self.history)

            own_hwnds = tuple(h for h in (_get_hwnd(self.window), _get_hwnd(self.pill)) if h)
            paste_text_win32(
                text,
                bool(self.cfg.get("restore_clipboard", True)),
                target_hwnd=self.target_hwnd,
                own_hwnds=own_hwnds,
            )
            logging.info(f"OK via '{used_provider}' in {elapsed:.2f}s ({len(text)} chars)")
            play_chime_async(bool(self.cfg.get("beep_enabled", True)), "ok")
            with self.lock:
                self.state = "idle"
                self.error_msg = ""
            badge = "جای‌گذاری شد ✓" if used_provider == self.provider else f"✓ ({used_provider})"
            self._update_pill("ok", 0, 0, badge)
            self._hide_pill_later(1.1)
            self.set_tray_state("#22c55e", f"Gemini Dictation ({self.cfg.get('hotkey', 'ctrl+space').upper()})")
        except Exception as exc:
            logging.exception("Transcription error")
            with self.lock:
                self.state = "error"
                self.error_msg = str(exc)[:64]
            self.set_tray_state("#f43f5e", "Error")
            self._update_pill("error", 0, 0, "خطا در تبدیل")
            self._hide_pill_later(2.0)
            play_chime_async(bool(self.cfg.get("beep_enabled", True)), "error")
            threading.Timer(2.8, self._reset_idle).start()
        finally:
            with self.lock:
                self.processing = False

    def quit_app(self) -> None:
        self.quitting = True
        self._stop_hotkey_thread()
        if self.pill_hide_timer is not None:
            try:
                self.pill_hide_timer.cancel()
            except Exception:
                pass
            self.pill_hide_timer = None
        pill = self.pill
        window = self.window
        self.pill = None
        self.window = None
        # Allow _pill_pump_loop to exit before destroying WebView2 handles
        time.sleep(0.12)
        with self.lock:
            self.recording = False
            self._close_stream_locked()
        try:
            self.http.close()
        except Exception:
            pass
        try:
            if self.tray is not None:
                self.tray.stop()
        except Exception:
            pass
        try:
            if pill is not None:
                pill.destroy()
        except Exception:
            pass
        try:
            if window is not None:
                window.destroy()
        except Exception:
            pass
        logging.info("Exited cleanly")
        os._exit(0)


class ApiBridge:
    def __init__(self, svc: DictationService) -> None:
        self._svc = svc

    def get_bootstrap(self) -> dict:
        return {
            "config": self._svc.cfg,
            "has_key": bool(self._svc.api_key),
            "microphones": list_input_devices(),
            "history": self._svc.history[:5],
            "autostart": is_autostart_enabled(),
            "usage": self._svc._usage_snapshot(),
            "windows_theme": get_windows_theme(),
            "effective_theme": resolve_effective_theme(self._svc.cfg.get("theme", "system")),
            "app_version": APP_VERSION,
            "update_info": self._svc.update_info,
        }

    def get_state(self) -> dict:
        self._svc.level *= 0.84
        elapsed = time.perf_counter() - self._svc.rec_start_ts if self._svc.recording else 0.0
        return {
            "state": self._svc.state,
            "error": self._svc.error_msg,
            "elapsed": elapsed,
            "level": self._svc.level,
            "has_key": bool(self._svc.api_key),
            "last_text": self._svc.last_text,
            "last_elapsed": self._svc.last_elapsed,
            "history": self._svc.history[:5],
            "usage": self._svc._usage_snapshot(),
            "effective_theme": resolve_effective_theme(self._svc.cfg.get("theme", "system")),
            "update_info": self._svc.update_info,
        }

    def check_for_update(self) -> dict:
        return self._svc.check_for_update()

    def download_and_install_update(self) -> dict:
        return self._svc.download_and_install_update()

    def preview_theme(self, theme: str) -> dict:
        t = (theme or "system").strip().lower()
        if t not in VALID_THEMES:
            t = "system"
        self._svc.cfg["theme"] = t
        save_config(self._svc.cfg)
        eff = resolve_effective_theme(t)
        self._svc._push_theme_to_windows(eff)
        return {"effective_theme": eff, "theme": t}

    def reset_usage(self) -> dict:
        self._svc.usage = default_usage()
        save_usage(self._svc.usage)
        return self._svc._usage_snapshot()

    def get_history(self) -> list[dict]:
        return list(self._svc.history)

    def delete_history_item(self, index: int) -> list[dict]:
        try:
            idx = int(index)
            if 0 <= idx < len(self._svc.history):
                self._svc.history.pop(idx)
                save_history(self._svc.history)
        except Exception:
            pass
        return list(self._svc.history)

    def clear_history(self) -> list[dict]:
        self._svc.history.clear()
        save_history(self._svc.history)
        self._svc.last_text = ""
        return []

    def export_history_txt(self) -> dict:
        try:
            desk = Path.home() / "Desktop"
            out_dir = desk if desk.exists() else DATA_DIR
            out_path = out_dir / "GeminiDictation-History.txt"
            lines = [f"[{it.get('time', '')}] {it.get('text', '')}" for it in self._svc.history]
            out_path.write_text("\n\n".join(lines), encoding="utf-8")
            return {"ok": True, "path": str(out_path), "count": len(lines)}
        except Exception as exc:
            return {"ok": False, "message": str(exc)[:100]}

    def toggle_recording(self) -> None:
        threading.Thread(target=self._svc.toggle_recording, daemon=True).start()

    def cancel_recording(self) -> None:
        threading.Thread(target=self._svc.cancel_recording, daemon=True).start()

    def copy_text(self, text: str) -> None:
        pyperclip.copy(text or "")

    def open_url(self, url: str) -> None:
        webbrowser.open(url)

    def test_connection(self, provider: str, api_key: str, model: str, base_url: str, proxy: str) -> dict:
        pid = provider if provider in DEFAULT_PROVIDERS else "gemini"
        key = (api_key or "").strip()
        burl = (base_url or DEFAULT_PROVIDERS[pid]["base_url"]).rstrip("/")
        mdl = (model or DEFAULT_PROVIDERS[pid]["model"]).strip()
        if pid != "custom" and not key:
            return {"ok": False, "message": "کلید API خالی است."}
        try:
            if pid == "gemini":
                url = f"{burl}/models/{mdl}:generateContent"
                r = self._svc.http.post(
                    url,
                    headers={"Content-Type": "application/json", "x-goog-api-key": key},
                    json={"contents": [{"parts": [{"text": "OK"}]}]},
                    timeout=15,
                    proxies=self._svc._proxies(proxy),
                )
            else:
                headers = {"Authorization": f"Bearer {key}"} if key else {}
                r = self._svc.http.get(
                    f"{burl}/models",
                    headers=headers,
                    timeout=15,
                    proxies=self._svc._proxies(proxy),
                )
            if r.status_code == 200:
                return {"ok": True, "message": f"متصل شد ({mdl})"}
            return {"ok": False, "message": f"HTTP {r.status_code}"}
        except Exception as exc:
            return {"ok": False, "message": str(exc)[:100]}

    def fetch_models(self, provider: str, api_key: str, base_url: str, proxy: str) -> dict:
        pid = provider if provider in DEFAULT_PROVIDERS else "gemini"
        key = (api_key or "").strip()
        burl = (base_url or DEFAULT_PROVIDERS[pid]["base_url"]).rstrip("/")
        if pid != "custom" and not key:
            return {"ok": False, "message": "ابتدا کلید API را وارد کنید."}
        try:
            if pid == "gemini":
                r = self._svc.http.get(
                    f"{burl}/models",
                    headers={"x-goog-api-key": key},
                    timeout=15,
                    proxies=self._svc._proxies(proxy),
                )
                if r.status_code != 200:
                    return {"ok": False, "message": f"HTTP {r.status_code}"}
                models = [
                    m.get("name", "").replace("models/", "")
                    for m in r.json().get("models", [])
                    if "generateContent" in m.get("supportedGenerationMethods", [])
                ]
                sorted_models = sorted(
                    set(models),
                    key=lambda n: (0 if "flash" in n else (1 if "gemini" in n else 2), n),
                )
                return {"ok": True, "models": sorted_models}

            headers = {"Authorization": f"Bearer {key}"} if key else {}
            r = self._svc.http.get(
                f"{burl}/models",
                headers=headers,
                timeout=15,
                proxies=self._svc._proxies(proxy),
            )
            if r.status_code != 200:
                return {"ok": False, "message": f"HTTP {r.status_code}"}
            raw = r.json().get("data", [])
            models = [m.get("id", "") for m in raw if m.get("id")]
            sorted_models = sorted(
                set(models),
                key=lambda n: (0 if ("whisper" in n or "transcribe" in n) else 1, n),
            )
            return {"ok": True, "models": sorted_models}
        except Exception as exc:
            return {"ok": False, "message": str(exc)[:100]}

    def save_settings(self, payload: dict) -> dict:
        try:
            new_cfg = normalize_providers(dict(self._svc.cfg))
            pid = payload.get("provider", new_cfg.get("provider", "gemini"))
            if pid not in DEFAULT_PROVIDERS:
                pid = "gemini"
            new_cfg["provider"] = pid

            # Save provider-specific fields without wiping other providers
            if isinstance(payload.get("providers"), dict):
                for k, v in payload["providers"].items():
                    if k in new_cfg["providers"] and isinstance(v, dict):
                        new_cfg["providers"][k] = {
                            "api_key": (v.get("api_key") or "").strip(),
                            "model": (v.get("model") or DEFAULT_PROVIDERS[k]["model"]).strip(),
                            "base_url": (v.get("base_url") or DEFAULT_PROVIDERS[k]["base_url"]).rstrip("/"),
                        }
            # Keep top-level mirrored for compatibility
            new_cfg["api_key"] = new_cfg["providers"]["gemini"]["api_key"]
            new_cfg["model"] = new_cfg["providers"][pid]["model"]

            for k in (
                "proxy", "input_device", "hotkey",
                "prompt_profile", "prompt", "beep_enabled", "restore_clipboard",
            ):
                if k in payload:
                    new_cfg[k] = payload[k]
            if "daily_limit" in payload:
                try:
                    new_cfg["daily_limit"] = max(0, int(payload["daily_limit"] or 0))
                except (TypeError, ValueError):
                    pass
            if "theme" in payload:
                t = (payload.get("theme") or "system").strip().lower()
                new_cfg["theme"] = t if t in VALID_THEMES else "system"
            if "record_mode" in payload:
                rm = (payload.get("record_mode") or "toggle").strip().lower()
                new_cfg["record_mode"] = rm if rm in ("toggle", "ptt") else "toggle"
            if isinstance(payload.get("profile_hotkeys"), dict):
                ph = {}
                for pk in ("natural_fa", "kurdish_sorani", "translate_en"):
                    ph[pk] = (payload["profile_hotkeys"].get(pk) or "").strip().lower()
                new_cfg["profile_hotkeys"] = ph
            save_config(new_cfg)
            set_autostart(bool(payload.get("autostart", False)))
            self._svc.cfg = new_cfg
            self._svc._push_theme_to_windows(new_cfg.get("theme", "system"))
            self._svc.register_hotkeys()
            self._svc.set_tray_state(
                "#22c55e" if self._svc.api_key else "#f59e0b",
                f"Gemini Dictation ({new_cfg.get('hotkey', 'ctrl+space').upper()})",
            )
            return {"ok": True, "config": new_cfg}
        except Exception as exc:
            logging.exception("Save settings failed")
            return {"ok": False, "message": str(exc)}


def _clamp_pill_pos(x: int, y: int, pill_w: int = 276, pill_h: int = 54) -> tuple[int, int]:
    try:
        user32 = ctypes.windll.user32
        vx = int(user32.GetSystemMetrics(76))  # SM_XVIRTUALSCREEN
        vy = int(user32.GetSystemMetrics(77))  # SM_YVIRTUALSCREEN
        vw = int(user32.GetSystemMetrics(78)) or int(user32.GetSystemMetrics(0))
        vh = int(user32.GetSystemMetrics(79)) or int(user32.GetSystemMetrics(1))
        nx = max(vx, min(vx + vw - pill_w, int(x)))
        ny = max(vy, min(vy + vh - pill_h, int(y)))
        return nx, ny
    except Exception:
        return int(x), int(y)


class PillBridge:
    def __init__(self, svc: DictationService) -> None:
        self._svc = svc

    def stop_recording(self) -> None:
        threading.Thread(target=self._svc.stop_recording, daemon=True).start()

    def cancel_recording(self) -> None:
        threading.Thread(target=self._svc.cancel_recording, daemon=True).start()

    def move_pill(self, dx: int, dy: int) -> None:
        try:
            px, py = self._svc.pill_pos
            nx, ny = _clamp_pill_pos(int(px) + int(dx), int(py) + int(dy))
            self._svc.pill_pos = (nx, ny)
            if self._svc.pill is not None:
                self._svc.pill.move(nx, ny)
            self._svc.cfg["pill_pos"] = [nx, ny]
            save_config(self._svc.cfg)
        except Exception:
            pass


def main() -> None:
    if acquire_single_instance_mutex() is None:
        ctypes.windll.user32.MessageBoxW(
            0, "Gemini Dictation is already running in the system tray.", "Gemini Dictation", 0x40
        )
        return

    svc = DictationService()
    bridge = ApiBridge(svc)

    window = webview.create_window(
        "Gemini Dictation",
        str(UI_INDEX),
        js_api=bridge,
        width=444,
        height=600,
        min_size=(400, 520),
        background_color="#090e1a",
    )
    svc.window = window

    def on_closing():
        if not svc.quitting:
            window.hide()
            return False
        return True

    def on_shown():
        apply_dark_titlebar_and_icon(window, "Gemini Dictation", svc.cfg.get("theme", "system"))

    window.events.closing += on_closing
    window.events.shown += on_shown

    # Mini Floating Pill Overlay (strictly hidden off-screen until Ctrl+Space is pressed)
    sw = ctypes.windll.user32.GetSystemMetrics(0)
    sh = ctypes.windll.user32.GetSystemMetrics(1)
    pill_w, pill_h = 276, 54
    saved_pos = svc.cfg.get("pill_pos")
    if isinstance(saved_pos, list) and len(saved_pos) == 2:
        try:
            svc.pill_pos = _clamp_pill_pos(int(saved_pos[0]), int(saved_pos[1]), pill_w, pill_h)
        except Exception:
            svc.pill_pos = ((sw - pill_w) // 2, sh - pill_h - 62)
    else:
        svc.pill_pos = ((sw - pill_w) // 2, sh - pill_h - 62)
    pill_bridge = PillBridge(svc)
    pill = webview.create_window(
        "GeminiDictationPill",
        str(PILL_INDEX),
        js_api=pill_bridge,
        width=pill_w,
        height=pill_h,
        x=-10000,
        y=-10000,
        frameless=True,
        on_top=True,
        transparent=True,
        hidden=True,
        focus=False,
        background_color="#090e1a",
    )

    def on_pill_shown():
        make_pill_no_activate(pill)
        try:
            eff = resolve_effective_theme(svc.cfg.get("theme", "system"))
            pill.evaluate_js(f"window.setPillTheme && window.setPillTheme({json.dumps(eff)})")
        except Exception:
            pass
        if not svc.pill_visible:
            try:
                pill.hide()
            except Exception:
                pass

    pill.events.shown += on_pill_shown
    svc.pill = pill

    def switch_provider(pid: str):
        svc.cfg["provider"] = pid
        save_config(svc.cfg)
        svc.register_hotkeys()
        svc.set_tray_state(
            "#22c55e" if svc.api_key else "#f59e0b",
            f"Gemini Dictation ({pid} · {svc.cfg.get('hotkey', 'ctrl+space').upper()})",
        )
        logging.info(f"Switched provider from tray to: {pid}")

    def switch_profile(prof_id: str):
        svc.cfg["prompt_profile"] = prof_id
        if prof_id in PROMPT_PROFILES:
            svc.cfg["prompt"] = PROMPT_PROFILES[prof_id][1]
        save_config(svc.cfg)
        logging.info(f"Switched prompt profile from tray to: {prof_id}")

    def _make_provider_action(pid: str):
        def _act(_i, _it):
            switch_provider(pid)
        return _act

    def _make_provider_checked(pid: str):
        def _chk(_it):
            return svc.provider == pid
        return _chk

    def _make_profile_action(pf: str):
        def _act(_i, _it):
            switch_profile(pf)
        return _act

    def _make_profile_checked(pf: str):
        def _chk(_it):
            return svc.cfg.get("prompt_profile", "natural_fa") == pf
        return _chk

    provider_menu = pystray.Menu(
        *[
            pystray.MenuItem(
                d["label"],
                _make_provider_action(k),
                checked=_make_provider_checked(k),
                radio=True,
            )
            for k, d in DEFAULT_PROVIDERS.items()
        ]
    )
    profile_menu = pystray.Menu(
        *[
            pystray.MenuItem(
                label,
                _make_profile_action(k),
                checked=_make_profile_checked(k),
                radio=True,
            )
            for k, (label, _prompt) in PROMPT_PROFILES.items()
        ]
    )

    tray_menu = pystray.Menu(
        pystray.MenuItem("باز کردن پنجره", lambda _i, _it: (window.show(), window.restore()), default=True),
        pystray.MenuItem("کپی آخرین متن", lambda _i, _it: pyperclip.copy(svc.last_text) if svc.last_text else None),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("سرویس (Provider)", provider_menu),
        pystray.MenuItem("سبک نگارش", profile_menu),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("خروج کامل", lambda _i, _it: threading.Thread(target=svc.quit_app, daemon=True).start()),
    )
    svc.tray = pystray.Icon(
        "gemini_dictation",
        make_tray_icon("#22c55e" if svc.api_key else "#f59e0b"),
        f"Gemini Dictation ({svc.cfg.get('hotkey', 'ctrl+space').upper()})",
        menu=tray_menu,
    )

    logging.info(f"Starting Gemini Dictation (minimal, provider={svc.provider}, has_key={bool(svc.api_key)})")
    svc.register_hotkeys()
    threading.Thread(target=svc._pill_pump_loop, daemon=True).start()
    threading.Thread(target=svc.check_for_update, daemon=True).start()
    threading.Thread(target=svc.tray.run, daemon=True).start()
    webview.start(debug=False)


if __name__ == "__main__":
    main()

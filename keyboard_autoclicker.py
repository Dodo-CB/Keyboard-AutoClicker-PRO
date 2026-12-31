"""Auto-Clicker Pro: Fenster, Einstellungen, Hotkey und Discord-Status.

Die Oberfläche liegt in ui/ (HTML/CSS/JS), die Klick-Logik in engine.py.
"""
import json
import math
import os
import queue
import sys
import threading
import time
from pathlib import Path

import webview

import titlebar
from engine import Engine, GlobalOutput, KeyTask, RunConfig, list_windows, user32

try:
    from pypresence import Presence
except ImportError:
    Presence = None

DISCORD_CLIENT_ID = "1479640037153968128"
TITLE = "Auto-Clicker Pro"
BACKGROUND = "#0c0b12"    # wie --bg in ui/style.css
BORDER_COLOR = 0x4A2A33   # Fensterrahmen, 0xBBGGRR

MODES = {"keyboard": "Keyboard Modus", "mouse": "Maus Modus",
         "permanent": "Permanent Modus", "combo": "Anti AFK Modus"}
HOTKEYS = {f"F{n}": 0x6F + n for n in range(6, 13)}   # F6 = 0x75
BUTTONS = {"Linke Maustaste": "left", "Mittlere Maustaste": "middle", "Rechte Maustaste": "right"}

DEFAULTS = {
    "mode": "keyboard", "frequency": 1.0, "hotkey": "F6", "key": 0x20,
    "mouse_button": "Linke Maustaste", "perm_type": "Tastatur",
    "combo_key1": 0x41, "combo_key2": 0x44, "combo_key3": 0x53,
    "combo_dur1": 0.5, "combo_dur2": 0.5, "combo_dur3": 0.5,
    "combo_mouse_enabled": False, "combo_mouse_button": "Linke Maustaste", "combo_mouse_freq": 5.0,
    "combo_radius_enabled": False, "combo_radius_pixels": 100,
    "combo_target_enabled": False, "combo_target_title": "", "combo_close_pause": False,
    "combo_timer_enabled": False, "combo_timer_seconds": 30.0,
    "combo_timer_repeat": False, "combo_timer_pause": 10.0,
}
CHOICES = {"mode": MODES, "hotkey": HOTKEYS, "mouse_button": BUTTONS,
           "combo_mouse_button": BUTTONS, "perm_type": ("Tastatur", "Maus")}
LIMITS = {
    "frequency": (0.1, 100.0), "combo_mouse_freq": (0.1, 50.0),
    "combo_dur1": (0.05, 30.0), "combo_dur2": (0.05, 30.0), "combo_dur3": (0.05, 30.0),
    "combo_radius_pixels": (1, 2000),
    "combo_timer_seconds": (1.0, 3600.0), "combo_timer_pause": (1.0, 3600.0),
    "key": (1, 254), "combo_key1": (1, 254), "combo_key2": (1, 254), "combo_key3": (1, 254),
}
KEY_FIELDS = ("key", "combo_key1", "combo_key2", "combo_key3")
# Eine Taste auf der Bildschirmtastatur. settings["keys"] ist eine Liste davon.
TASK_DEFAULTS = {"vk": 0x20, "action": "tap", "rate": 5.0, "press_ms": 10}
TASK_LIMITS = {"vk": (1, 254), "rate": (0.1, 100.0), "press_ms": (1, 1000)}

KEY_NAMES = {
    0x08: "Rücktaste", 0x09: "Tab", 0x0D: "Enter", 0x10: "Shift", 0x11: "Strg", 0x12: "Alt",
    0x13: "Pause", 0x14: "Feststell", 0x1B: "Escape", 0x20: "Leertaste", 0x21: "Bild auf",
    0x22: "Bild ab", 0x23: "Ende", 0x24: "Pos1", 0x25: "←", 0x26: "↑", 0x27: "→", 0x28: "↓",
    0x2C: "Druck", 0x2D: "Einfg", 0x2E: "Entf", 0x5B: "Win", 0x5C: "Win", 0x5D: "Menü",
    0x6A: "Num *", 0x6B: "Num +", 0x6D: "Num -", 0x6E: "Num ,", 0x6F: "Num /",
    0x90: "Num Lock", 0x91: "Rollen", 0xA0: "Shift links", 0xA1: "Shift rechts",
    0xA2: "Strg links", 0xA3: "Strg rechts", 0xA4: "Alt links", 0xA5: "AltGr",
    **{0x60 + n: f"Num {n}" for n in range(10)},
    **{0x6F + n: f"F{n}" for n in range(1, 25)},
}
# Tastennamen aus settings.json älterer Versionen
LEGACY_KEYS = {"Leertaste": 0x20, "Enter": 0x0D, "Einfügen (Insert)": 0x2D,
               **{c: ord(c) for c in "ABCDEFWS1234"}}


def key_name(vk):
    if vk in KEY_NAMES:
        return KEY_NAMES[vk]
    code = user32.MapVirtualKeyW(vk, 2) & 0xFFFF
    if code <= 0x20:
        return f"Taste {vk}"
    char = chr(code)
    return char if char == "ß" else char.upper()


# ─── Einstellungen ───────────────────────────────────────────────────────────

def settings_path():
    here = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
    return os.path.join(os.path.dirname(here), "settings.json")


def resource_path(*parts):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


def clean_number(value, limits, default):
    """Begrenzt `value` auf `limits`. Alles, was keine Zahl ist, wird zu `default`."""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(value):
        return default
    return type(default)(min(max(value, limits[0]), limits[1]))


def clean_keys(raw):
    """Prüft die Tasten der Bildschirmtastatur. Jede Taste kommt höchstens einmal vor."""
    result = {}
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict) or not clean_number(item.get("vk"), (0, 254), 0):
            continue
        task = {name: clean_number(item.get(name), limits, TASK_DEFAULTS[name])
                for name, limits in TASK_LIMITS.items()}
        task["action"] = "hold" if item.get("action") == "hold" else "tap"
        result[task["vk"]] = task
    return list(result.values())


def clean_settings(raw):
    """Prüft jeden Wert einzeln. Ungültige oder fehlende Werte werden zum Standardwert."""
    result = dict(DEFAULTS)
    if not isinstance(raw, dict):
        raw = {}
    for name, default in DEFAULTS.items():
        value = raw.get(name, default)
        if name in KEY_FIELDS and isinstance(value, str):
            value = LEGACY_KEYS.get(value, default)
        if name in LIMITS:
            result[name] = clean_number(value, LIMITS[name], default)
        elif type(value) is type(default) and (name not in CHOICES or value in CHOICES[name]):
            result[name] = value
    if "keys" in raw:
        result["keys"] = clean_keys(raw["keys"])
    else:   # ältere Versionen kannten nur eine Taste
        result["keys"] = clean_keys([{**TASK_DEFAULTS, "vk": result["key"], "rate": result["frequency"]}])
    return result


def load_settings():
    try:
        with open(settings_path(), encoding="utf-8") as f:
            return clean_settings(json.load(f))
    except (OSError, ValueError):
        return clean_settings({})


def save_settings(settings):
    try:
        with open(settings_path(), "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
    except OSError as e:
        print(f"Einstellungen nicht gespeichert: {e}")


def build_config(s, windows):
    """Macht aus den Einstellungen eine RunConfig. ValueError enthält den Text für die GUI."""
    mode = s["mode"]
    if mode == "combo":
        vks = [s["combo_key1"], s["combo_key2"], s["combo_key3"]]
    elif mode == "keyboard":
        vks = [task["vk"] for task in s["keys"]]
        if not vks:
            raise ValueError("Wähle zuerst eine Taste auf der Tastatur aus.")
    elif mode == "permanent" and s["perm_type"] == "Tastatur":
        vks = [s["key"]]
    else:
        vks = []
    if HOTKEYS[s["hotkey"]] in vks:
        raise ValueError(f"{s['hotkey']} ist schon der Start/Stopp-Hotkey. Wähle eine andere Taste.")

    if mode == "keyboard":
        return RunConfig(mode, keys=tuple(
            KeyTask(task["vk"], task["rate"], task["press_ms"] / 1000, task["action"] == "hold")
            for task in s["keys"]))
    if mode == "mouse":
        return RunConfig(mode, rate=s["frequency"], button=BUTTONS[s["mouse_button"]])
    if mode == "permanent":
        button = BUTTONS[s["mouse_button"]] if s["perm_type"] == "Maus" else ""
        return RunConfig(mode, vk=s["key"], button=button)

    target = 0
    if s["combo_target_enabled"]:
        if not s["combo_target_title"]:
            raise ValueError("Wähle zuerst ein Ziel-Fenster aus.")
        target = windows.get(s["combo_target_title"], 0)
        if not target:
            raise ValueError("Das Ziel-Fenster ist nicht mehr offen. Aktualisiere die Liste.")
    timer = s["combo_timer_enabled"]
    return RunConfig(
        mode,
        steps=tuple(zip(vks, (s["combo_dur1"], s["combo_dur2"], s["combo_dur3"]))),
        combo_button=BUTTONS[s["combo_mouse_button"]] if s["combo_mouse_enabled"] else "",
        combo_rate=s["combo_mouse_freq"],
        move_px=s["combo_radius_pixels"] if s["combo_radius_enabled"] else 0,
        run_seconds=s["combo_timer_seconds"] if timer else 0,
        pause_seconds=s["combo_timer_pause"] if timer and s["combo_timer_repeat"] else 0,
        target_hwnd=target,
        send_escape=s["combo_close_pause"],
    )


# ─── Discord ─────────────────────────────────────────────────────────────────

class DiscordStatus:
    """Zeigt den Modus in Discord an. Alle Aufrufe laufen in einem eigenen Thread."""

    def __init__(self):
        self._queue = queue.Queue()
        self._thread = threading.Thread(target=self._run, daemon=True)
        if Presence is not None:
            self._thread.start()

    def show(self, mode, running):
        status = {"details": MODES[mode], "state": "By Dodo",
                  "large_image": "logo", "large_text": "By Dodo"}
        if running:
            status.update(state="Läuft...", start=int(time.time()),
                          small_image="play", small_text="Aktiv")
        self._queue.put(status)

    def close(self):
        self._queue.put(None)
        if self._thread.is_alive():
            self._thread.join(timeout=1)

    def _run(self):
        try:
            rpc = Presence(DISCORD_CLIENT_ID)
            rpc.connect()
            while (status := self._queue.get()) is not None:
                rpc.update(**status)
            rpc.clear()
            rpc.close()
        except Exception as e:   # Discord ist nicht offen oder wurde beendet
            print(f"Discord-Status aus: {e}")


# ─── Schnittstelle zur Oberfläche ────────────────────────────────────────────

class Api:
    """Öffentliche Methoden sind aus ui/app.js über pywebview.api aufrufbar."""

    def __init__(self, engine, discord):
        self._engine = engine
        self._discord = discord
        self._settings = load_settings()
        self._lock = threading.Lock()
        self._capturing = False
        self._message = ""
        self._message_id = 0
        self._started = 0.0
        self._seconds = 0

    def init(self):
        limits = {**LIMITS, **{f"task.{name}": value for name, value in TASK_LIMITS.items()}}
        return {"settings": self._settings, "limits": limits, "newTask": TASK_DEFAULTS,
                "hotkeys": HOTKEYS, "names": {str(vk): key_name(vk) for vk in range(1, 255)},
                "windows": self.windows()}

    def update(self, settings):
        if not self._engine.running:
            self._settings = clean_settings(settings)

    def windows(self):
        return list(list_windows(exclude=self._engine.output.own_hwnd))

    def capturing(self, active):
        """Während der Tastenauswahl darf der Hotkey nicht starten."""
        self._capturing = bool(active)

    def toggle(self):
        with self._lock:
            if self._engine.running:
                self._engine.stop()
                return
            try:
                config = build_config(self._settings, list_windows())
            except ValueError as e:
                self._show(str(e))
                return
            self._started = time.monotonic()
            self._engine.start(config)

    def state(self):
        engine = self._engine
        if engine.error:
            self._show(engine.error)
            engine.error = ""
        running = engine.running
        now = time.monotonic()
        if running:
            self._seconds = int(now - self._started)
        return {"running": running, "count": engine.count,
                "seconds": self._seconds,
                "pause": math.ceil(max(engine.pause_until - now, 0)) if engine.phase == "pause" else 0,
                "message": self._message, "messageId": self._message_id,
                "maximized": titlebar.is_maximized(engine.output.own_hwnd)}

    def window(self, name):
        """Knöpfe und Ziehen der eigenen Titelleiste."""
        titlebar.command(self._engine.output.own_hwnd, name)

    def _show(self, text):
        self._message = text
        self._message_id += 1

    def _watch(self):
        """Fragt den Hotkey ab und meldet Statuswechsel an Discord.

        Bewusst kein Tastatur-Hook: Windows lässt Hooks unter Last aus oder
        schaltet sie ab, und dann ließe sich der Clicker nicht mehr stoppen.
        """
        watched, was_down, shown = 0, False, None
        while True:
            time.sleep(0.015)
            vk = HOTKEYS[self._settings["hotkey"]]
            state = user32.GetAsyncKeyState(vk)
            is_down = bool(state & 0x8000)
            # Bit 0: seit der letzten Abfrage gedrückt, auch wenn die Taste schon wieder oben ist.
            # Direkt nach einem Hotkey-Wechsel ist es veraltet.
            pressed = vk == watched and not was_down and (is_down or bool(state & 1))
            watched, was_down = vk, is_down
            if pressed and not self._capturing:
                self.toggle()
            current = (self._settings["mode"], self._engine.running)
            if current != shown:
                shown = current
                self._discord.show(*current)


def main():
    output = GlobalOutput()
    engine = Engine(output)
    discord = DiscordStatus()
    api = Api(engine, discord)
    window = webview.create_window(TITLE, Path(resource_path("ui", "index.html")).as_uri(), js_api=api,
                                   width=1120, height=860, min_size=(940, 640),
                                   background_color=BACKGROUND)

    def on_before_show():
        output.own_hwnd = window.native.Handle.ToInt64()
        titlebar.install(output.own_hwnd, BORDER_COLOR)

    window.events.before_show += on_before_show
    threading.Thread(target=api._watch, daemon=True).start()
    try:
        webview.start(gui="edgechromium", icon=resource_path("icon.ico"))
    finally:
        engine.stop()   # lässt gehaltene Tasten los
        save_settings(api._settings)
        discord.close()


if __name__ == "__main__":
    main()

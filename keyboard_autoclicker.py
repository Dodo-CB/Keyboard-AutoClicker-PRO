import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from pynput import keyboard
from pynput.keyboard import Key
import ctypes
import json
import os
import sys
import atexit
try:
    from pypresence import Presence as _DiscordRPC
    _DISCORD_AVAILABLE = True
except ImportError:
    _DISCORD_AVAILABLE = False

DISCORD_CLIENT_ID = "1479640037153968128"

# Windows API
VK_CODE = {
    'escape': 0x1B, 'space': 0x20, 'enter': 0x0D, 'insert': 0x2D,
    'a': 0x41, 'b': 0x42, 'c': 0x43, 'd': 0x44,
    'e': 0x45, 'f': 0x46, 'w': 0x57, 's': 0x53,
    '1': 0x31, '2': 0x32, '3': 0x33, '4': 0x34
}
MOUSEEVENTF_LEFTDOWN  = 0x0002
MOUSEEVENTF_LEFTUP    = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP   = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP  = 0x0040
KEYEVENTF_KEYUP       = 0x0002
MOUSEEVENTF_MOVE      = 0x0001
WM_KEYDOWN            = 0x0100
WM_KEYUP              = 0x0101
WM_LBUTTONDOWN        = 0x0201
WM_LBUTTONUP          = 0x0202
WM_RBUTTONDOWN        = 0x0204
WM_RBUTTONUP          = 0x0205
WM_MBUTTONDOWN        = 0x0207
WM_MBUTTONUP          = 0x0208
WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

# Farbschema
BG           = '#0a0a12'
SIDEBAR      = '#111120'
CARD         = '#16162a'
CARD2        = '#1e1e38'
ACCENT       = '#7c3aed'
ACCENT_LIGHT = '#a78bfa'
ACCENT_DARK  = '#5b21b6'
GREEN        = '#22c55e'
RED          = '#ef4444'
BORDER       = '#2a2a45'
TEXT         = '#e2e8f0'
SUBTEXT      = '#64748b'
WHITE        = '#ffffff'


class AutoClicker:
    def __init__(self, root):
        self.root = root
        self.root.title("Auto-Clicker Pro")
        self.root.geometry("980x660")
        self.root.resizable(False, False)
        self.root.configure(bg=BG)

        # Dropdown-Listbox Farben global setzen (sonst unsichtbar)
        self.root.option_add('*TCombobox*Listbox.background', CARD2)
        self.root.option_add('*TCombobox*Listbox.foreground', TEXT)
        self.root.option_add('*TCombobox*Listbox.selectBackground', ACCENT)
        self.root.option_add('*TCombobox*Listbox.selectForeground', WHITE)
        self.root.option_add('*TCombobox*Listbox.font', 'Segoe\ UI 11')

        try:
            self.root.iconbitmap('icon.ico')
        except:
            pass

        self.is_running = False
        self.thread = None
        self.current_hotkey = Key.f6
        self.window_has_focus = False
        self.click_count = 0
        self.current_mode = "keyboard"

        self.root.bind("<FocusIn>",  lambda _: setattr(self, 'window_has_focus', True))
        self.root.bind("<FocusOut>", lambda _: setattr(self, 'window_has_focus', False))

        self._rpc = None
        self._rpc_start_time = None
        threading.Thread(target=self._connect_rpc, daemon=True).start()

        self.frequency_var    = tk.DoubleVar(value=1.0)
        self.hotkey_var       = tk.StringVar(value="F6")
        self.key_var          = tk.StringVar(value="Leertaste")
        self.mouse_button_var = tk.StringVar(value="Linke Maustaste")
        self.perm_type_var    = tk.StringVar(value="Tastatur")
        self.combo_key1_var        = tk.StringVar(value="A")
        self.combo_key2_var        = tk.StringVar(value="D")
        self.combo_key3_var        = tk.StringVar(value="S")
        self.combo_dur1_var        = tk.DoubleVar(value=0.5)
        self.combo_dur2_var        = tk.DoubleVar(value=0.5)
        self.combo_dur3_var        = tk.DoubleVar(value=0.5)
        self.combo_mouse_enabled   = tk.BooleanVar(value=False)
        self.combo_mouse_button    = tk.StringVar(value="Linke Maustaste")
        self.combo_mouse_freq      = tk.DoubleVar(value=5.0)
        self.combo_radius_enabled  = tk.BooleanVar(value=False)
        self.combo_radius_pixels   = tk.IntVar(value=100)
        self.combo_timer_enabled   = tk.BooleanVar(value=False)
        self.combo_timer_seconds   = tk.DoubleVar(value=30.0)
        self.combo_timer_repeat    = tk.BooleanVar(value=False)
        self.combo_timer_pause     = tk.DoubleVar(value=10.0)
        self.combo_target_enabled  = tk.BooleanVar(value=False)
        self.combo_target_title    = tk.StringVar(value="")
        self.combo_close_pause     = tk.BooleanVar(value=False)
        self._combo_target_hwnd    = 0
        self._combo_window_map     = {}

        self.hotkey_mapping = {
            "F6": Key.f6, "F7": Key.f7, "F8": Key.f8,
            "F9": Key.f9, "F10": Key.f10, "F11": Key.f11, "F12": Key.f12
        }
        self.key_mapping = {}
        self.mode_buttons = {}

        self._build_ui()
        self.load_settings()
        self.root.update()
        self._dark_titlebar()

    def _connect_rpc(self):
        if not _DISCORD_AVAILABLE:
            return
        try:
            self._rpc = _DiscordRPC(DISCORD_CLIENT_ID)
            self._rpc.connect()
            atexit.register(self._disconnect_rpc)
            self._update_rpc()
        except:
            self._rpc = None

    def _disconnect_rpc(self):
        try:
            if self._rpc:
                self._rpc.clear()
                self._rpc.close()
                self._rpc = None
        except:
            pass

    def _update_rpc(self, running=False):
        if not self._rpc:
            return
        mode_names = {
            'keyboard':  'Keyboard Modus',
            'mouse':     'Maus Modus',
            'permanent': 'Permanent Modus',
            'combo':     'Anti AFK Modus',
        }
        try:
            if running:
                self._rpc.update(
                    details=mode_names.get(self.current_mode, 'Unbekannt'),
                    state='Läuft...',
                    start=self._rpc_start_time,
                    large_image='logo',
                    large_text='By Dodo',
                    small_image='play',
                    small_text='Aktiv',
                )
            else:
                self._rpc.update(
                    details=mode_names.get(self.current_mode, 'Unbekannt'),
                    state='By Dodo',
                    large_image='logo',
                    large_text='By Dodo',
                )
        except:
            pass

    def _dark_titlebar(self):
        try:
            hwnd = self.root.winfo_id()
            DWMWA_USE_IMMERSIVE_DARK_MODE = 20
            value = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE,
                ctypes.byref(value), ctypes.sizeof(value))
        except:
            pass

    # ─── UI BUILD ────────────────────────────────────────────────────────────

    def _build_ui(self):
        self._build_sidebar()
        self._build_main()
        self._update_sidebar(self.current_mode)
        self.load_keyboard_mode()
        self.listener = keyboard.Listener(on_press=self.on_key_press)
        self.listener.start()

    def _build_sidebar(self):
        sb = tk.Frame(self.root, bg=SIDEBAR, width=210)
        sb.pack(side=tk.LEFT, fill=tk.Y)
        sb.pack_propagate(False)

        # Logo
        logo = tk.Frame(sb, bg=SIDEBAR)
        logo.pack(fill=tk.X, padx=22, pady=(28, 6))
        tk.Label(logo, text="AUTO", font=("Segoe UI", 22, "bold"),
                 bg=SIDEBAR, fg=ACCENT_LIGHT).pack(anchor=tk.W)
        tk.Label(logo, text="CLICKER PRO", font=("Segoe UI", 8, "bold"),
                 bg=SIDEBAR, fg=SUBTEXT).pack(anchor=tk.W)

        tk.Frame(sb, bg=BORDER, height=1).pack(fill=tk.X, padx=16, pady=14)

        tk.Label(sb, text="MODI", font=("Segoe UI", 8, "bold"),
                 bg=SIDEBAR, fg=SUBTEXT).pack(anchor=tk.W, padx=22, pady=(0, 8))

        modes = [
            ('keyboard',    '⌨',  'Keyboard'),
            ('mouse',       '🖱', 'Maus'),
            ('permanent',   '♾',  'Permanent'),
            ('combo',       '🔗', 'Anti AFK'),
        ]
        for mid, icon, label in modes:
            self.mode_buttons[mid] = self._sidebar_button(sb, mid, icon, label)

        tk.Frame(sb, bg=BORDER, height=1).pack(fill=tk.X, padx=16, pady=16)

        # Hint at bottom
        hint = tk.Frame(sb, bg=SIDEBAR)
        hint.pack(side=tk.BOTTOM, fill=tk.X, padx=22, pady=20)
        tk.Label(hint, text="1 / 2 / 3 / 4  Modus wechseln",
                 font=("Segoe UI", 8), bg=SIDEBAR, fg=SUBTEXT).pack(anchor=tk.W)
        tk.Label(hint, text="(nur wenn Fenster fokussiert)",
                 font=("Segoe UI", 8), bg=SIDEBAR, fg=SUBTEXT).pack(anchor=tk.W)

    def _sidebar_button(self, parent, mode_id, icon, label):
        frame = tk.Frame(parent, bg=SIDEBAR, cursor='hand2')
        frame.pack(fill=tk.X, padx=10, pady=2)

        bar = tk.Frame(frame, bg=SIDEBAR, width=4)
        bar.pack(side=tk.LEFT, fill=tk.Y)

        inner = tk.Frame(frame, bg=SIDEBAR, padx=12, pady=11)
        inner.pack(fill=tk.X, expand=True)

        ico = tk.Label(inner, text=icon, font=("Segoe UI", 13),
                       bg=SIDEBAR, fg=SUBTEXT)
        ico.pack(side=tk.LEFT, padx=(0, 10))

        lbl = tk.Label(inner, text=label, font=("Segoe UI", 11, "bold"),
                       bg=SIDEBAR, fg=SUBTEXT)
        lbl.pack(side=tk.LEFT)

        widgets_all = [frame, inner, ico, lbl, bar]

        def on_enter(_):
            if self.current_mode == mode_id:
                return
            for w in [frame, inner]: w.configure(bg=CARD2)
            ico.configure(bg=CARD2, fg=TEXT)
            lbl.configure(bg=CARD2, fg=TEXT)

        def on_leave(_):
            if self.current_mode == mode_id:
                return
            for w in [frame, inner]: w.configure(bg=SIDEBAR)
            ico.configure(bg=SIDEBAR, fg=SUBTEXT)
            lbl.configure(bg=SIDEBAR, fg=SUBTEXT)

        for w in widgets_all:
            w.bind('<Button-1>', lambda e, m=mode_id: self.switch_mode(m))
            w.bind('<Enter>', on_enter)
            w.bind('<Leave>', on_leave)

        return {'frame': frame, 'bar': bar, 'inner': inner, 'ico': ico, 'lbl': lbl}

    def _update_sidebar(self, active):
        for mid, w in self.mode_buttons.items():
            if mid == active:
                for f in [w['frame'], w['inner']]: f.configure(bg=CARD2)
                w['bar'].configure(bg=ACCENT)
                w['ico'].configure(bg=CARD2, fg=ACCENT_LIGHT)
                w['lbl'].configure(bg=CARD2, fg=WHITE)
            else:
                for f in [w['frame'], w['inner']]: f.configure(bg=SIDEBAR)
                w['bar'].configure(bg=SIDEBAR)
                w['ico'].configure(bg=SIDEBAR, fg=SUBTEXT)
                w['lbl'].configure(bg=SIDEBAR, fg=SUBTEXT)

    def _build_main(self):
        self.main = tk.Frame(self.root, bg=BG)
        self.main.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Top bar
        topbar = tk.Frame(self.main, bg=SIDEBAR, height=58)
        topbar.pack(fill=tk.X)
        topbar.pack_propagate(False)

        self.topbar_title = tk.Label(topbar, text="⌨  KEYBOARD MODUS",
                                     font=("Segoe UI", 13, "bold"), bg=SIDEBAR, fg=TEXT)
        self.topbar_title.pack(side=tk.LEFT, padx=24, pady=16)

        self.status_dot = tk.Label(topbar, text="●  GESTOPPT",
                                   font=("Segoe UI", 11, "bold"), bg=SIDEBAR, fg=RED)
        self.status_dot.pack(side=tk.RIGHT, padx=24)

        # Scrollbarer Content-Bereich
        self._scroll_canvas = tk.Canvas(self.main, bg=BG, highlightthickness=0)
        self._scroll_canvas.pack(fill=tk.BOTH, expand=True)

        self.content = tk.Frame(self._scroll_canvas, bg=BG)
        self._content_id = self._scroll_canvas.create_window(
            (28, 20), window=self.content, anchor='nw')

        self.content.bind('<Configure>', lambda e: self._scroll_canvas.configure(
            scrollregion=self._scroll_canvas.bbox('all')))
        self._scroll_canvas.bind('<Configure>', lambda e: self._scroll_canvas.itemconfig(
            self._content_id, width=e.width - 56))
        self.root.bind_all('<MouseWheel>', lambda e: self._scroll_canvas.yview_scroll(
            int(-1 * (e.delta / 120)), "units"))

    # ─── CARD HELPER ─────────────────────────────────────────────────────────

    def _card(self, parent, title=None, pady_bottom=14):
        wrap = tk.Frame(parent, bg=BORDER, padx=1, pady=1)
        wrap.pack(fill=tk.X, pady=(0, pady_bottom))
        inner = tk.Frame(wrap, bg=CARD, padx=20, pady=16)
        inner.pack(fill=tk.X)
        if title:
            tk.Label(inner, text=title.upper(), font=("Segoe UI", 8, "bold"),
                     bg=CARD, fg=SUBTEXT).pack(anchor=tk.W, pady=(0, 10))
        return inner

    def _combobox(self, parent, var, values, width=34):
        s = ttk.Style()
        s.theme_use('clam')
        s.configure('AC.TCombobox',
                    fieldbackground=CARD2, background=ACCENT,
                    foreground=TEXT, selectbackground=ACCENT,
                    selectforeground=TEXT, borderwidth=0,
                    arrowcolor=ACCENT_LIGHT, padding=8)
        s.map('AC.TCombobox', fieldbackground=[('readonly', CARD2)],
              foreground=[('readonly', TEXT)])
        cb = ttk.Combobox(parent, textvariable=var, values=values,
                          state="readonly", width=width,
                          font=("Segoe UI", 11), style='AC.TCombobox')
        return cb

    # ─── MODES ───────────────────────────────────────────────────────────────

    def load_keyboard_mode(self):
        keys = [
            ("Leertaste","space"),("Enter","enter"),("Einfügen (Insert)","insert"),
            ("A","a"),("B","b"),("C","c"),("D","d"),
            ("E","e"),("F","f"),("W","w"),("S","s"),
            ("1","1"),("2","2"),("3","3"),("4","4"),
        ]
        self.key_mapping = {k[0]: k[1] for k in keys}
        card = self._card(self.content, "Taste zum Drücken")
        self.key_combo = self._combobox(card, self.key_var, [k[0] for k in keys])
        self.key_combo.pack(fill=tk.X)
        self.key_combo.current(0)
        self._common_controls()

    def load_mouse_mode(self):
        card = self._card(self.content, "Maustaste")
        self.mouse_combo = self._combobox(card, self.mouse_button_var,
                                          ["Linke Maustaste","Rechte Maustaste","Mittlere Maustaste"])
        self.mouse_combo.pack(fill=tk.X)
        self.mouse_combo.current(0)
        self._common_controls()

    def load_permanent_mode(self):
        info = self._card(self.content)
        tk.Label(info, text="Hält eine Taste oder Maustaste dauerhaft gedrückt,\nbis du den Hotkey erneut drückst.",
                 font=("Segoe UI", 10), bg=CARD, fg=SUBTEXT, justify=tk.LEFT).pack(anchor=tk.W)

        type_card = self._card(self.content, "Typ")
        self.perm_type_combo = self._combobox(type_card, self.perm_type_var, ["Tastatur","Maus"])
        self.perm_type_combo.pack(fill=tk.X)
        self.perm_type_combo.current(0)
        self.perm_type_combo.bind('<<ComboboxSelected>>', self.update_perm_selection)

        self.perm_selection_frame = tk.Frame(self.content, bg=BG)
        self.perm_selection_frame.pack(fill=tk.X)
        self.create_perm_keyboard_selection()

        self._common_controls(show_frequency=False)

    def create_perm_keyboard_selection(self):
        for w in self.perm_selection_frame.winfo_children():
            w.destroy()
        keys = [
            ("Leertaste","space"),("Enter","enter"),("Einfügen (Insert)","insert"),
            ("A","a"),("B","b"),("C","c"),("D","d"),
            ("E","e"),("F","f"),("W","w"),("S","s"),
            ("1","1"),("2","2"),("3","3"),("4","4"),
        ]
        self.key_mapping = {k[0]: k[1] for k in keys}
        card = self._card(self.perm_selection_frame, "Taste zum Gedrückt-Halten")
        self.perm_key_combo = self._combobox(card, self.key_var, [k[0] for k in keys])
        self.perm_key_combo.pack(fill=tk.X)
        self.perm_key_combo.current(0)

    def create_perm_mouse_selection(self):
        for w in self.perm_selection_frame.winfo_children():
            w.destroy()
        card = self._card(self.perm_selection_frame, "Maustaste zum Gedrückt-Halten")
        self.perm_mouse_combo = self._combobox(card, self.mouse_button_var,
                                               ["Linke Maustaste","Rechte Maustaste","Mittlere Maustaste"])
        self.perm_mouse_combo.pack(fill=tk.X)
        self.perm_mouse_combo.current(0)

    def load_combo_mode(self):
        keys = [
            ("Leertaste","space"),("Enter","enter"),("Einfügen (Insert)","insert"),
            ("A","a"),("B","b"),("C","c"),("D","d"),
            ("E","e"),("F","f"),("W","w"),("S","s"),
            ("1","1"),("2","2"),("3","3"),("4","4"),
        ]
        self.key_mapping = {k[0]: k[1] for k in keys}
        key_names = [k[0] for k in keys]

        s = ttk.Style()
        s.configure('AC.TSpinbox', fieldbackground=CARD2, background=ACCENT,
                    foreground=TEXT, borderwidth=0, arrowcolor=ACCENT_LIGHT, padding=8)

        # Taste 1
        card1 = self._card(self.content, "Taste 1")
        row1 = tk.Frame(card1, bg=CARD)
        row1.pack(fill=tk.X)
        self.combo_key1_combo = self._combobox(row1, self.combo_key1_var, key_names, width=18)
        self.combo_key1_combo.pack(side=tk.LEFT)
        if self.combo_key1_var.get() in key_names:
            self.combo_key1_combo.set(self.combo_key1_var.get())
        else:
            self.combo_key1_combo.current(3)  # A

        tk.Label(row1, text="Dauer (Sek):", font=("Segoe UI", 9),
                 bg=CARD, fg=SUBTEXT).pack(side=tk.LEFT, padx=(20, 6))
        self.combo_dur1_spin = ttk.Spinbox(row1, from_=0.05, to=30.0, increment=0.05,
                                           textvariable=self.combo_dur1_var,
                                           width=7, font=("Segoe UI", 11), style='AC.TSpinbox')
        self.combo_dur1_spin.pack(side=tk.LEFT)

        presets1 = tk.Frame(card1, bg=CARD)
        presets1.pack(anchor=tk.W, pady=(10, 0))
        for txt, val, col in [("Langsam", 0.2, '#3b82f6'), ("Normal", 0.5, ACCENT), ("Schnell", 1.0, RED)]:
            tk.Button(presets1, text=txt, command=lambda v=val: self.combo_dur1_var.set(v),
                      font=("Segoe UI", 9, "bold"), bg=col, fg=WHITE,
                      activebackground=col, bd=0, padx=14, pady=6,
                      cursor='hand2', relief=tk.FLAT).pack(side=tk.LEFT, padx=(0, 8))

        # Taste 2
        card2 = self._card(self.content, "Taste 2")
        row2 = tk.Frame(card2, bg=CARD)
        row2.pack(fill=tk.X)
        self.combo_key2_combo = self._combobox(row2, self.combo_key2_var, key_names, width=18)
        self.combo_key2_combo.pack(side=tk.LEFT)
        if self.combo_key2_var.get() in key_names:
            self.combo_key2_combo.set(self.combo_key2_var.get())
        else:
            self.combo_key2_combo.current(6)  # D

        tk.Label(row2, text="Dauer (Sek):", font=("Segoe UI", 9),
                 bg=CARD, fg=SUBTEXT).pack(side=tk.LEFT, padx=(20, 6))
        self.combo_dur2_spin = ttk.Spinbox(row2, from_=0.05, to=30.0, increment=0.05,
                                           textvariable=self.combo_dur2_var,
                                           width=7, font=("Segoe UI", 11), style='AC.TSpinbox')
        self.combo_dur2_spin.pack(side=tk.LEFT)

        presets2 = tk.Frame(card2, bg=CARD)
        presets2.pack(anchor=tk.W, pady=(10, 0))
        for txt, val, col in [("Langsam", 0.2, '#3b82f6'), ("Normal", 0.5, ACCENT), ("Schnell", 1.0, RED)]:
            tk.Button(presets2, text=txt, command=lambda v=val: self.combo_dur2_var.set(v),
                      font=("Segoe UI", 9, "bold"), bg=col, fg=WHITE,
                      activebackground=col, bd=0, padx=14, pady=6,
                      cursor='hand2', relief=tk.FLAT).pack(side=tk.LEFT, padx=(0, 8))

        # Taste 3
        card3 = self._card(self.content, "Taste 3")
        row3 = tk.Frame(card3, bg=CARD)
        row3.pack(fill=tk.X)
        self.combo_key3_combo = self._combobox(row3, self.combo_key3_var, key_names, width=18)
        self.combo_key3_combo.pack(side=tk.LEFT)
        if self.combo_key3_var.get() in key_names:
            self.combo_key3_combo.set(self.combo_key3_var.get())
        else:
            self.combo_key3_combo.current(10)  # S

        tk.Label(row3, text="Dauer (Sek):", font=("Segoe UI", 9),
                 bg=CARD, fg=SUBTEXT).pack(side=tk.LEFT, padx=(20, 6))
        self.combo_dur3_spin = ttk.Spinbox(row3, from_=0.05, to=30.0, increment=0.05,
                                           textvariable=self.combo_dur3_var,
                                           width=7, font=("Segoe UI", 11), style='AC.TSpinbox')
        self.combo_dur3_spin.pack(side=tk.LEFT)

        presets3 = tk.Frame(card3, bg=CARD)
        presets3.pack(anchor=tk.W, pady=(10, 0))
        for txt, val, col in [("Langsam", 0.2, '#3b82f6'), ("Normal", 0.5, ACCENT), ("Schnell", 1.0, RED)]:
            tk.Button(presets3, text=txt, command=lambda v=val: self.combo_dur3_var.set(v),
                      font=("Segoe UI", 9, "bold"), bg=col, fg=WHITE,
                      activebackground=col, bd=0, padx=14, pady=6,
                      cursor='hand2', relief=tk.FLAT).pack(side=tk.LEFT, padx=(0, 8))

        # Mausklicker
        mouse_card = self._card(self.content, "Mausklicker (Optional)")

        # Checkbox Aktivieren
        chk_frame = tk.Frame(mouse_card, bg=CARD)
        chk_frame.pack(anchor=tk.W, pady=(0, 10))
        chk = tk.Checkbutton(chk_frame, text="Aktivieren", variable=self.combo_mouse_enabled,
                             font=("Segoe UI", 10, "bold"), bg=CARD, fg=TEXT,
                             selectcolor=CARD2, activebackground=CARD, activeforeground=TEXT,
                             command=self._toggle_combo_mouse, cursor='hand2')
        chk.pack(side=tk.LEFT)

        # Maustaste + Frequenz
        ctrl_frame = tk.Frame(mouse_card, bg=CARD)
        ctrl_frame.pack(anchor=tk.W)
        self.combo_mouse_combo = self._combobox(ctrl_frame, self.combo_mouse_button,
                                                ["Linke Maustaste","Rechte Maustaste","Mittlere Maustaste"], width=20)
        self.combo_mouse_combo.pack(side=tk.LEFT)

        tk.Label(ctrl_frame, text="Klicks/Sek:", font=("Segoe UI", 9),
                 bg=CARD, fg=SUBTEXT).pack(side=tk.LEFT, padx=(16, 6))
        self.combo_mouse_freq_spin = ttk.Spinbox(ctrl_frame, from_=0.1, to=50.0, increment=0.5,
                                                 textvariable=self.combo_mouse_freq,
                                                 width=6, font=("Segoe UI", 11), style='AC.TSpinbox')
        self.combo_mouse_freq_spin.pack(side=tk.LEFT)

        # Preset-Buttons
        preset_frame = tk.Frame(mouse_card, bg=CARD)
        preset_frame.pack(anchor=tk.W, pady=(10, 0))
        for txt, val, col in [("Langsam", 1.0, '#3b82f6'), ("Normal", 5.0, ACCENT), ("Schnell", 15.0, RED)]:
            tk.Button(preset_frame, text=txt, command=lambda v=val: self.combo_mouse_freq.set(v),
                      font=("Segoe UI", 9, "bold"), bg=col, fg=WHITE,
                      activebackground=col, bd=0, padx=14, pady=6,
                      cursor='hand2', relief=tk.FLAT).pack(side=tk.LEFT, padx=(0, 8))

        # Initial-State Mausklicker
        self._toggle_combo_mouse()

        # Radius / Mausbewegung
        radius_card = self._card(self.content, "Mausbewegung / Radius")

        chk2_frame = tk.Frame(radius_card, bg=CARD)
        chk2_frame.pack(anchor=tk.W, pady=(0, 10))
        tk.Checkbutton(chk2_frame, text="Aktivieren", variable=self.combo_radius_enabled,
                       font=("Segoe UI", 10, "bold"), bg=CARD, fg=TEXT,
                       selectcolor=CARD2, activebackground=CARD, activeforeground=TEXT,
                       command=self._toggle_combo_radius, cursor='hand2').pack(side=tk.LEFT)

        radius_ctrl = tk.Frame(radius_card, bg=CARD)
        radius_ctrl.pack(anchor=tk.W)
        tk.Label(radius_ctrl, text="Pixel pro Wechsel:", font=("Segoe UI", 9),
                 bg=CARD, fg=SUBTEXT).pack(side=tk.LEFT, padx=(0, 8))
        self.combo_radius_spin = ttk.Spinbox(radius_ctrl, from_=1, to=2000, increment=10,
                                             textvariable=self.combo_radius_pixels,
                                             width=7, font=("Segoe UI", 11), style='AC.TSpinbox')
        self.combo_radius_spin.pack(side=tk.LEFT)

        radius_info = tk.Label(radius_card,
                               text="Beim Tastenwechsel: Taste 1 → Maus links  |  Taste 2 → Maus rechts",
                               font=("Segoe UI", 8), bg=CARD, fg=SUBTEXT)
        radius_info.pack(anchor=tk.W, pady=(8, 0))

        radius_preset = tk.Frame(radius_card, bg=CARD)
        radius_preset.pack(anchor=tk.W, pady=(10, 0))
        for txt, val, col in [("Klein (50)", 50, '#3b82f6'), ("Mittel (150)", 150, ACCENT), ("Groß (300)", 300, RED)]:
            tk.Button(radius_preset, text=txt, command=lambda v=val: self.combo_radius_pixels.set(v),
                      font=("Segoe UI", 9, "bold"), bg=col, fg=WHITE,
                      activebackground=col, bd=0, padx=12, pady=6,
                      cursor='hand2', relief=tk.FLAT).pack(side=tk.LEFT, padx=(0, 8))

        self._toggle_combo_radius()

        # Ziel-Fenster
        target_card = self._card(self.content, "Ziel-Fenster (Optional)")

        chk_target = tk.Frame(target_card, bg=CARD)
        chk_target.pack(anchor=tk.W, pady=(0, 10))
        tk.Checkbutton(chk_target, text="Aktivieren  (sendet Tasten direkt ans Fenster, auch minimiert)",
                       variable=self.combo_target_enabled,
                       font=("Segoe UI", 10, "bold"), bg=CARD, fg=TEXT,
                       selectcolor=CARD2, activebackground=CARD, activeforeground=TEXT,
                       command=self._toggle_combo_target, cursor='hand2').pack(side=tk.LEFT)

        target_row = tk.Frame(target_card, bg=CARD)
        target_row.pack(anchor=tk.W, fill=tk.X)
        self.combo_target_combo = self._combobox(target_row, self.combo_target_title, [], width=36)
        self.combo_target_combo.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.combo_target_combo.bind('<<ComboboxSelected>>', self._on_target_selected)

        tk.Button(target_row, text="↻ Aktualisieren",
                  command=self._refresh_window_list,
                  font=("Segoe UI", 9, "bold"), bg=CARD2, fg=ACCENT_LIGHT,
                  activebackground=BORDER, bd=0, padx=12, pady=7,
                  cursor='hand2', relief=tk.FLAT).pack(side=tk.LEFT, padx=(10, 0))

        self.target_info_label = tk.Label(target_card,
                                          text="Kein Fenster ausgewählt",
                                          font=("Segoe UI", 8), bg=CARD, fg=SUBTEXT)
        self.target_info_label.pack(anchor=tk.W, pady=(8, 0))

        tk.Checkbutton(target_card,
                       text="Escape beim Start senden (Pausemenü schließen)",
                       variable=self.combo_close_pause,
                       font=("Segoe UI", 9), bg=CARD, fg=SUBTEXT,
                       selectcolor=CARD2, activebackground=CARD, activeforeground=TEXT,
                       cursor='hand2').pack(anchor=tk.W, pady=(8, 0))
        tk.Label(target_card,
                 text="Multiplayer: funktioniert direkt.  Singleplayer: F3+P in Minecraft drücken\num 'Pause bei Fokusverlust' zu deaktivieren, sonst pausiert das Spiel.",
                 font=("Segoe UI", 8), bg=CARD, fg=SUBTEXT, justify=tk.LEFT
                 ).pack(anchor=tk.W, pady=(2, 0))

        self._refresh_window_list()
        self._toggle_combo_target()

        # Timer / Laufzeit
        timer_card = self._card(self.content, "Timer (Automatisch Stoppen)")

        chk3_frame = tk.Frame(timer_card, bg=CARD)
        chk3_frame.pack(anchor=tk.W, pady=(0, 10))
        tk.Checkbutton(chk3_frame, text="Aktivieren", variable=self.combo_timer_enabled,
                       font=("Segoe UI", 10, "bold"), bg=CARD, fg=TEXT,
                       selectcolor=CARD2, activebackground=CARD, activeforeground=TEXT,
                       command=self._toggle_combo_timer, cursor='hand2').pack(side=tk.LEFT)

        timer_ctrl = tk.Frame(timer_card, bg=CARD)
        timer_ctrl.pack(anchor=tk.W)
        tk.Label(timer_ctrl, text="Laufzeit (Sek):", font=("Segoe UI", 9),
                 bg=CARD, fg=SUBTEXT).pack(side=tk.LEFT, padx=(0, 8))
        self.combo_timer_spin = ttk.Spinbox(timer_ctrl, from_=1, to=3600, increment=5,
                                            textvariable=self.combo_timer_seconds,
                                            width=7, font=("Segoe UI", 11), style='AC.TSpinbox')
        self.combo_timer_spin.pack(side=tk.LEFT)

        timer_preset = tk.Frame(timer_card, bg=CARD)
        timer_preset.pack(anchor=tk.W, pady=(8, 0))
        for txt, val, col in [("30 Sek", 30, '#3b82f6'), ("1 Min", 60, ACCENT),
                               ("5 Min", 300, GREEN), ("30 Min", 1800, RED)]:
            tk.Button(timer_preset, text=txt, command=lambda v=val: self.combo_timer_seconds.set(v),
                      font=("Segoe UI", 9, "bold"), bg=col, fg=WHITE,
                      activebackground=col, bd=0, padx=12, pady=6,
                      cursor='hand2', relief=tk.FLAT).pack(side=tk.LEFT, padx=(0, 8))

        tk.Frame(timer_card, bg=BORDER, height=1).pack(fill=tk.X, pady=(14, 10))

        # Automatisch wiederholen
        chk4_frame = tk.Frame(timer_card, bg=CARD)
        chk4_frame.pack(anchor=tk.W, pady=(0, 10))
        tk.Checkbutton(chk4_frame, text="Automatisch wiederholen", variable=self.combo_timer_repeat,
                       font=("Segoe UI", 10, "bold"), bg=CARD, fg=TEXT,
                       selectcolor=CARD2, activebackground=CARD, activeforeground=TEXT,
                       command=self._toggle_combo_timer, cursor='hand2').pack(side=tk.LEFT)

        pause_ctrl = tk.Frame(timer_card, bg=CARD)
        pause_ctrl.pack(anchor=tk.W)
        tk.Label(pause_ctrl, text="Pause vor Neustart (Sek):", font=("Segoe UI", 9),
                 bg=CARD, fg=SUBTEXT).pack(side=tk.LEFT, padx=(0, 8))
        self.combo_timer_pause_spin = ttk.Spinbox(pause_ctrl, from_=1, to=3600, increment=5,
                                                  textvariable=self.combo_timer_pause,
                                                  width=7, font=("Segoe UI", 11), style='AC.TSpinbox')
        self.combo_timer_pause_spin.pack(side=tk.LEFT)

        pause_preset = tk.Frame(timer_card, bg=CARD)
        pause_preset.pack(anchor=tk.W, pady=(8, 0))
        for txt, val, col in [("5 Sek", 5, '#3b82f6'), ("30 Sek", 30, ACCENT),
                               ("1 Min", 60, GREEN), ("5 Min", 300, RED)]:
            tk.Button(pause_preset, text=txt, command=lambda v=val: self.combo_timer_pause.set(v),
                      font=("Segoe UI", 9, "bold"), bg=col, fg=WHITE,
                      activebackground=col, bd=0, padx=12, pady=6,
                      cursor='hand2', relief=tk.FLAT).pack(side=tk.LEFT, padx=(0, 8))

        self._toggle_combo_timer()

        self._common_controls(show_frequency=False)

    def _auto_stop_ui(self):
        """Wird aufgerufen wenn der Timer automatisch stoppt — setzt nur die UI zurück."""
        if hasattr(self, 'start_button'):
            self.start_button.config(text="▶   START", bg=ACCENT, activebackground=ACCENT_DARK)
        if hasattr(self, 'status_label'):
            self.status_label.config(text="● GESTOPPT", fg=RED)
        self.status_dot.config(text="●  GESTOPPT", fg=RED)
        self._set_inputs("readonly")

    def _toggle_combo_radius(self):
        state = "normal" if self.combo_radius_enabled.get() else "disabled"
        if hasattr(self, 'combo_radius_spin'):
            self.combo_radius_spin.config(state=state)

    def _toggle_combo_timer(self):
        active = self.combo_timer_enabled.get()
        state = "normal" if active else "disabled"
        if hasattr(self, 'combo_timer_spin'):
            self.combo_timer_spin.config(state=state)
        pause_state = "normal" if (active and self.combo_timer_repeat.get()) else "disabled"
        if hasattr(self, 'combo_timer_pause_spin'):
            self.combo_timer_pause_spin.config(state=pause_state)

    def _get_open_windows(self):
        windows = []
        def callback(hwnd, _):
            if ctypes.windll.user32.IsWindowVisible(hwnd):
                length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buf = ctypes.create_unicode_buffer(length + 1)
                    ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
                    title = buf.value.strip()
                    if title:
                        windows.append((hwnd, title))
            return True
        ctypes.windll.user32.EnumWindows(WNDENUMPROC(callback), 0)
        return windows

    def _refresh_window_list(self):
        wins = self._get_open_windows()
        self._combo_window_map = {title: hwnd for hwnd, title in wins}
        titles = [title for _, title in wins]
        if hasattr(self, 'combo_target_combo'):
            self.combo_target_combo['values'] = titles
            cur = self.combo_target_title.get()
            if cur in self._combo_window_map:
                self._combo_target_hwnd = self._combo_window_map[cur]
                self._update_target_label(cur)
            else:
                self._combo_target_hwnd = 0
                if hasattr(self, 'target_info_label'):
                    self.target_info_label.config(text="Kein Fenster ausgewählt", fg=SUBTEXT)

    def _on_target_selected(self, _=None):
        title = self.combo_target_title.get()
        self._combo_target_hwnd = self._combo_window_map.get(title, 0)
        self._update_target_label(title)

    def _update_target_label(self, title):
        if not hasattr(self, 'target_info_label'): return
        hwnd = self._combo_target_hwnd
        if hwnd:
            self.target_info_label.config(
                text=f"✓ Gefunden: HWND {hwnd}  —  \"{title[:60]}\"", fg=GREEN)
        else:
            self.target_info_label.config(text="⚠ Fenster nicht gefunden", fg=RED)

    def _toggle_combo_target(self):
        active = self.combo_target_enabled.get()
        state = "readonly" if active else "disabled"
        if hasattr(self, 'combo_target_combo'):
            self.combo_target_combo.config(state=state)

    def _close_pause_menu(self):
        """Sendet Escape direkt ans Fenster via PostMessage (kein Fokuswechsel)."""
        hwnd = self._combo_target_hwnd
        try:
            self._post_key(hwnd, VK_CODE['escape'], True)
            time.sleep(0.05)
            self._post_key(hwnd, VK_CODE['escape'], False)
        except:
            pass

    def _post_key(self, hwnd, vk, down):
        scan = ctypes.windll.user32.MapVirtualKeyW(vk, 0)
        if down:
            lParam = ctypes.c_long((scan << 16) | 1)
            ctypes.windll.user32.PostMessageW(hwnd, WM_KEYDOWN, vk, lParam)
        else:
            lParam = ctypes.c_long((scan << 16) | 0xC0000001)
            ctypes.windll.user32.PostMessageW(hwnd, WM_KEYUP, vk, lParam)

    def _post_mouse(self, hwnd, button):
        m = {
            'left':   (WM_LBUTTONDOWN, WM_LBUTTONUP,  0x0001),
            'right':  (WM_RBUTTONDOWN, WM_RBUTTONUP,  0x0002),
            'middle': (WM_MBUTTONDOWN, WM_MBUTTONUP,  0x0010),
        }
        down_msg, up_msg, wparam = m[button]
        ctypes.windll.user32.PostMessageW(hwnd, down_msg, wparam, 0)
        time.sleep(0.01)
        ctypes.windll.user32.PostMessageW(hwnd, up_msg, 0, 0)

    def _toggle_combo_mouse(self):
        """Aktiviert/Deaktiviert Maus-Controls je nach Checkbox"""
        state = "readonly" if self.combo_mouse_enabled.get() else "disabled"
        if hasattr(self, 'combo_mouse_combo'):
            self.combo_mouse_combo.config(state=state)
        spin_state = "normal" if self.combo_mouse_enabled.get() else "disabled"
        if hasattr(self, 'combo_mouse_freq_spin'):
            self.combo_mouse_freq_spin.config(state=spin_state)

    def update_perm_selection(self, event=None):
        if self.perm_type_var.get() == "Tastatur":
            self.create_perm_keyboard_selection()
        else:
            self.create_perm_mouse_selection()

    # ─── COMMON CONTROLS ─────────────────────────────────────────────────────

    def _common_controls(self, show_frequency=True):
        if show_frequency:
            freq_card = self._card(self.content, "Klicks pro Sekunde")

            left = tk.Frame(freq_card, bg=CARD)
            left.pack(side=tk.LEFT)

            s = ttk.Style()
            s.configure('AC.TSpinbox', fieldbackground=CARD2, background=ACCENT,
                        foreground=TEXT, borderwidth=0, arrowcolor=ACCENT_LIGHT, padding=8)
            self.frequency_spinbox = ttk.Spinbox(
                left, from_=0.1, to=100.0, increment=0.1,
                textvariable=self.frequency_var,
                width=8, font=("Segoe UI", 12), style='AC.TSpinbox')
            self.frequency_spinbox.pack(side=tk.LEFT)

            self.interval_label = tk.Label(left, text="= 1.000 s/Klick",
                                           font=("Segoe UI", 9), bg=CARD, fg=SUBTEXT)
            self.interval_label.pack(side=tk.LEFT, padx=10)

            right = tk.Frame(freq_card, bg=CARD)
            right.pack(side=tk.RIGHT)
            for txt, val, col in [("Langsam", 1.0, '#3b82f6'),
                                   ("Normal",  5.0, ACCENT),
                                   ("Turbo",  50.0, RED)]:
                tk.Button(right, text=txt, command=lambda v=val: self.frequency_var.set(v),
                          font=("Segoe UI", 9, "bold"), bg=col, fg=WHITE,
                          activebackground=col, bd=0, padx=14, pady=7,
                          cursor='hand2', relief=tk.FLAT).pack(side=tk.LEFT, padx=(8, 0))

            if not hasattr(self, '_freq_trace_set'):
                self.frequency_var.trace('w', self._update_interval)
                self._freq_trace_set = True
            else:
                self._update_interval()

        # Hotkey
        hk_card = self._card(self.content, "Start / Stop Hotkey", pady_bottom=10)
        hk_left = tk.Frame(hk_card, bg=CARD)
        hk_left.pack(side=tk.LEFT)
        self.hotkey_combo = self._combobox(hk_left, self.hotkey_var,
                                           ["F6","F7","F8","F9","F10","F11","F12"], width=8)
        self.hotkey_combo.pack()
        tk.Label(hk_card, text="Drücke diesen Key um zu starten / stoppen",
                 font=("Segoe UI", 9), bg=CARD, fg=SUBTEXT).pack(side=tk.LEFT, padx=14)

        if not hasattr(self, '_hotkey_trace_set'):
            self.hotkey_var.trace('w', self.update_hotkey)
            self._hotkey_trace_set = True

        # START button
        self.start_button = tk.Button(
            self.content, text="▶   START",
            command=self.toggle_clicker,
            font=("Segoe UI", 14, "bold"),
            bg=ACCENT, fg=WHITE, activebackground=ACCENT_DARK,
            bd=0, pady=17, cursor='hand2', relief=tk.FLAT)
        self.start_button.pack(fill=tk.X, pady=(14, 10))

        # Status / counter bar
        bar = tk.Frame(self.content, bg=CARD2, padx=20, pady=13)
        bar.pack(fill=tk.X)

        self.status_label = tk.Label(bar, text="● GESTOPPT",
                                     font=("Segoe UI", 11, "bold"), bg=CARD2, fg=RED)
        self.status_label.pack(side=tk.LEFT)

        self.click_count_label = tk.Label(bar, text="Klicks: 0",
                                          font=("Segoe UI", 10, "bold"), bg=CARD2, fg=ACCENT_LIGHT)
        self.click_count_label.pack(side=tk.RIGHT)

    def _update_interval(self, *_):
        try:
            freq = self.frequency_var.get()
            if freq > 0 and hasattr(self, 'interval_label'):
                self.interval_label.config(text=f"= {1/freq:.3f} s/Klick")
        except:
            pass

    def update_hotkey(self, *_):
        try:
            self.current_hotkey = self.hotkey_mapping[self.hotkey_var.get()]
        except:
            pass

    # ─── MODE SWITCH ─────────────────────────────────────────────────────────

    def switch_mode(self, mode):
        if self.is_running:
            messagebox.showwarning("Warnung", "Bitte stoppe zuerst den Auto-Clicker!")
            return

        self.current_mode = mode
        titles = {
            'keyboard':  '⌨   KEYBOARD MODUS',
            'mouse':     '🖱  MAUS MODUS',
            'permanent': '♾   PERMANENT MODUS',
            'combo':     '🔗  ANTI AFK MODUS',
        }
        self.topbar_title.config(text=titles[mode])
        self._update_sidebar(mode)

        for w in self.content.winfo_children():
            w.destroy()

        for attr in ['key_combo','mouse_combo','perm_key_combo','perm_mouse_combo',
                     'perm_type_combo','hotkey_combo','frequency_spinbox','start_button',
                     'status_label','click_count_label','interval_label','perm_selection_frame',
                     'combo_key1_combo','combo_key2_combo','combo_key3_combo',
                     'combo_dur1_spin','combo_dur2_spin','combo_dur3_spin',
                     'combo_mouse_combo','combo_mouse_freq_spin','combo_radius_spin',
                     'combo_timer_spin','combo_timer_pause_spin','combo_target_combo','target_info_label']:
            if hasattr(self, attr):
                try: delattr(self, attr)
                except: pass

        if mode == 'keyboard':    self.load_keyboard_mode()
        elif mode == 'mouse':     self.load_mouse_mode()
        elif mode == 'permanent': self.load_permanent_mode()
        elif mode == 'combo':     self.load_combo_mode()
        threading.Thread(target=self._update_rpc, args=(False,), daemon=True).start()

    # ─── KEYBOARD LISTENER ───────────────────────────────────────────────────

    def is_window_focused(self):
        return self.window_has_focus

    def on_key_press(self, key):
        try:
            if hasattr(key, 'char') and self.is_window_focused():
                if key.char == '1': self.switch_mode('keyboard');  return
                if key.char == '2': self.switch_mode('mouse');     return
                if key.char == '3': self.switch_mode('permanent'); return
                if key.char == '4': self.switch_mode('combo');     return
        except:
            pass
        if key == self.current_hotkey:
            self.toggle_clicker()

    # ─── CLICKER LOGIC ───────────────────────────────────────────────────────

    def toggle_clicker(self):
        if self.is_running: self.stop_clicker()
        else:               self.start_clicker()

    def press_key(self, vk):
        ctypes.windll.user32.keybd_event(vk, 0, 0, 0)

    def release_key(self, vk):
        ctypes.windll.user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)

    def click_mouse(self, button='left'):
        m = {'left':  (MOUSEEVENTF_LEFTDOWN,   MOUSEEVENTF_LEFTUP),
             'right': (MOUSEEVENTF_RIGHTDOWN,  MOUSEEVENTF_RIGHTUP),
             'middle':(MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP)}
        ctypes.windll.user32.mouse_event(m[button][0], 0, 0, 0, 0)
        ctypes.windll.user32.mouse_event(m[button][1], 0, 0, 0, 0)

    def _set_inputs(self, state):
        for attr in ['key_combo','mouse_combo','perm_key_combo','perm_mouse_combo',
                     'perm_type_combo','hotkey_combo','combo_key1_combo','combo_key2_combo','combo_key3_combo']:
            if hasattr(self, attr):
                getattr(self, attr).config(state=state)
        # Maus-Combo nur wenn auch aktiviert
        if hasattr(self, 'combo_mouse_combo') and self.combo_mouse_enabled.get():
            self.combo_mouse_combo.config(state=state)
        spin_state = "normal" if state == "readonly" else "disabled"
        for attr in ['frequency_spinbox','combo_dur1_spin','combo_dur2_spin','combo_dur3_spin']:
            if hasattr(self, attr):
                getattr(self, attr).config(state=spin_state)
        if hasattr(self, 'combo_mouse_freq_spin') and self.combo_mouse_enabled.get():
            self.combo_mouse_freq_spin.config(state=spin_state)

    def start_clicker(self):
        try:
            if not hasattr(self, 'start_button'): return

            if self.current_mode not in ('permanent', 'combo'):
                if self.frequency_var.get() <= 0:
                    messagebox.showerror("Fehler", "Frequenz muss größer als 0 sein!")
                    return

            self.is_running = True
            self.click_count = 0
            if hasattr(self, 'click_count_label'):
                self.click_count_label.config(text="Klicks: 0")

            self.start_button.config(text="■   STOP", bg=RED, activebackground='#dc2626')
            self._rpc_start_time = int(time.time())
            threading.Thread(target=self._update_rpc, args=(True,), daemon=True).start()

            label = "● TASTE GEDRÜCKT" if self.current_mode == 'permanent' else "● LÄUFT..."
            if self.current_mode == 'combo': label = "● KOMBINATION LÄUFT..."
            if hasattr(self, 'status_label'): self.status_label.config(text=label, fg=GREEN)
            self.status_dot.config(text=f"●  {label[2:]}", fg=GREEN)

            self._set_inputs("disabled")

            if self.current_mode == 'permanent':
                if self.perm_type_var.get() == "Tastatur":
                    self.press_key(VK_CODE[self.key_mapping[self.key_var.get()]])
                else:
                    downs = {"Linke Maustaste": MOUSEEVENTF_LEFTDOWN,
                             "Rechte Maustaste": MOUSEEVENTF_RIGHTDOWN,
                             "Mittlere Maustaste": MOUSEEVENTF_MIDDLEDOWN}
                    ctypes.windll.user32.mouse_event(downs[self.mouse_button_var.get()], 0, 0, 0, 0)
            elif self.current_mode == 'combo':
                if (self.combo_target_enabled.get() and self._combo_target_hwnd
                        and self.combo_close_pause.get()):
                    self._close_pause_menu()
                    time.sleep(0.2)
                self.thread = threading.Thread(target=self.combo_loop, daemon=True)
                self.thread.start()
                if self.combo_mouse_enabled.get():
                    self.mouse_thread = threading.Thread(target=self.mouse_click_loop, daemon=True)
                    self.mouse_thread.start()
            else:
                self.thread = threading.Thread(target=self.click_loop, daemon=True)
                self.thread.start()

        except Exception as e:
            messagebox.showerror("Fehler", str(e))
            self.is_running = False

    def stop_clicker(self):
        if not hasattr(self, 'start_button'):
            self.is_running = False
            return

        if self.current_mode == 'permanent' and self.is_running:
            try:
                if self.perm_type_var.get() == "Tastatur":
                    self.release_key(VK_CODE[self.key_mapping[self.key_var.get()]])
                else:
                    ups = {"Linke Maustaste": MOUSEEVENTF_LEFTUP,
                           "Rechte Maustaste": MOUSEEVENTF_RIGHTUP,
                           "Mittlere Maustaste": MOUSEEVENTF_MIDDLEUP}
                    ctypes.windll.user32.mouse_event(ups[self.mouse_button_var.get()], 0, 0, 0, 0)
            except: pass

        self.is_running = False
        self.start_button.config(text="▶   START", bg=ACCENT, activebackground=ACCENT_DARK)
        if hasattr(self, 'status_label'): self.status_label.config(text="● GESTOPPT", fg=RED)
        self.status_dot.config(text="●  GESTOPPT", fg=RED)
        self._set_inputs("readonly")
        threading.Thread(target=self._update_rpc, args=(False,), daemon=True).start()

    def click_loop(self):
        interval = 1.0 / self.frequency_var.get()
        btn_map = {"Linke Maustaste": 'left', "Rechte Maustaste": 'right', "Mittlere Maustaste": 'middle'}

        while self.is_running:
            try:
                if self.current_mode == 'keyboard':
                    vk = VK_CODE[self.key_mapping[self.key_var.get()]]
                    self.press_key(vk)
                    time.sleep(0.01)
                    self.release_key(vk)
                elif self.current_mode == 'mouse':
                    self.click_mouse(btn_map[self.mouse_button_var.get()])

                self.click_count += 1
                if hasattr(self, 'click_count_label'):
                    c = self.click_count
                    self.root.after(0, lambda n=c: self.click_count_label.config(
                        text=f"Klicks: {n:,}".replace(',', '.')))

                time.sleep(interval)
            except Exception as e:
                print(f"Fehler: {e}")
                break

    def _move_mouse(self, dx):
        """Bewegt die Maus relativ um dx Pixel"""
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_MOVE, ctypes.c_long(dx).value, 0, 0, 0)

    def combo_loop(self):
        directions = [-1, 1, 0]  # Taste 1 → links, Taste 2 → rechts, Taste 3 → keine Bewegung
        timer_start = time.time()
        while self.is_running:
            try:
                for i, (key_var, dur_var) in enumerate([(self.combo_key1_var, self.combo_dur1_var),
                                                         (self.combo_key2_var, self.combo_dur2_var),
                                                         (self.combo_key3_var, self.combo_dur3_var)]):
                    if not self.is_running:
                        break
                    vk = VK_CODE[self.key_mapping[key_var.get()]]
                    target_hwnd = self._combo_target_hwnd if self.combo_target_enabled.get() else 0

                    if target_hwnd:
                        self._post_key(target_hwnd, vk, True)
                    else:
                        self.press_key(vk)
                    duration = dur_var.get()
                    total_px = self.combo_radius_pixels.get() * directions[i] if self.combo_radius_enabled.get() else 0
                    step = 0.02
                    elapsed = 0.0
                    px_moved = 0

                    while elapsed < duration and self.is_running:
                        time.sleep(step)
                        elapsed += step
                        if total_px != 0:
                            # Interpolation: wie viele Pixel sollen bis jetzt insgesamt bewegt sein
                            target = int((min(elapsed, duration) / duration) * total_px)
                            delta = target - px_moved
                            if delta != 0:
                                self._move_mouse(delta)
                                px_moved += delta

                    if target_hwnd:
                        self._post_key(target_hwnd, vk, False)
                    else:
                        self.release_key(vk)

                    self.click_count += 1
                    if hasattr(self, 'click_count_label'):
                        c = self.click_count
                        self.root.after(0, lambda n=c: self.click_count_label.config(
                            text=f"Klicks: {n:,}".replace(',', '.')))
                # Timer-Check nach jedem Durchlauf
                if self.combo_timer_enabled.get():
                    if time.time() - timer_start >= self.combo_timer_seconds.get():
                        if self.combo_timer_repeat.get():
                            # Mausklicker stoppen während der Pause
                            self.is_running = False
                            time.sleep(0.05)  # kurz warten damit mouse_click_loop abbricht
                            self.is_running = True
                            # Pause-Label anzeigen
                            pause_dur = self.combo_timer_pause.get()
                            elapsed_pause = 0.0
                            while elapsed_pause < pause_dur and self.is_running:
                                remaining = int(pause_dur - elapsed_pause) + 1
                                self.root.after(0, lambda r=remaining: self.status_label.config(
                                    text=f"● PAUSE — Neustart in {r}s", fg=ACCENT_LIGHT) if hasattr(self, 'status_label') else None)
                                time.sleep(0.5)
                                elapsed_pause += 0.5
                            if not self.is_running:
                                return
                            # Pausemenü schließen falls aktiviert
                            if (self.combo_target_enabled.get() and self._combo_target_hwnd
                                    and self.combo_close_pause.get()):
                                self._close_pause_menu()
                                time.sleep(0.2)
                            # Mausklicker neu starten falls aktiviert
                            if self.combo_mouse_enabled.get():
                                self.mouse_thread = threading.Thread(target=self.mouse_click_loop, daemon=True)
                                self.mouse_thread.start()
                            timer_start = time.time()
                            if hasattr(self, 'status_label'):
                                self.root.after(0, lambda: self.status_label.config(
                                    text="● KOMBINATION LÄUFT...", fg=GREEN))
                        else:
                            self.is_running = False
                            self.root.after(0, self._auto_stop_ui)
                            return
            except Exception as e:
                print(f"Fehler: {e}")
                break

    def mouse_click_loop(self):
        btn_map = {"Linke Maustaste": 'left', "Rechte Maustaste": 'right', "Mittlere Maustaste": 'middle'}
        while self.is_running:
            try:
                btn = btn_map[self.combo_mouse_button.get()]
                target_hwnd = self._combo_target_hwnd if self.combo_target_enabled.get() else 0
                if target_hwnd:
                    self._post_mouse(target_hwnd, btn)
                else:
                    self.click_mouse(btn)
                time.sleep(1.0 / self.combo_mouse_freq.get())
            except Exception as e:
                print(f"Maus Fehler: {e}")
                break

    # ─── SETTINGS ────────────────────────────────────────────────────────────

    def get_settings_path(self):
        base = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) \
               else os.path.dirname(os.path.abspath(__file__))
        return os.path.join(base, 'settings.json')

    def save_settings(self):
        try:
            with open(self.get_settings_path(), 'w') as f:
                json.dump({
                    'mode':         self.current_mode,
                    'frequency':    self.frequency_var.get(),
                    'hotkey':       self.hotkey_var.get(),
                    'key':          self.key_var.get(),
                    'mouse_button': self.mouse_button_var.get(),
                    'perm_type':    self.perm_type_var.get(),
                    'combo_key1':   self.combo_key1_var.get(),
                    'combo_key2':   self.combo_key2_var.get(),
                    'combo_key3':   self.combo_key3_var.get(),
                    'combo_dur1':          self.combo_dur1_var.get(),
                    'combo_dur2':          self.combo_dur2_var.get(),
                    'combo_dur3':          self.combo_dur3_var.get(),
                    'combo_mouse_enabled':  self.combo_mouse_enabled.get(),
                    'combo_mouse_button':   self.combo_mouse_button.get(),
                    'combo_mouse_freq':     self.combo_mouse_freq.get(),
                    'combo_radius_enabled': self.combo_radius_enabled.get(),
                    'combo_radius_pixels':  self.combo_radius_pixels.get(),
                    'combo_timer_enabled':  self.combo_timer_enabled.get(),
                    'combo_timer_seconds':  self.combo_timer_seconds.get(),
                    'combo_timer_repeat':   self.combo_timer_repeat.get(),
                    'combo_timer_pause':    self.combo_timer_pause.get(),
                }, f)
        except: pass

    def load_settings(self):
        try:
            path = self.get_settings_path()
            if not os.path.exists(path): return
            with open(path, 'r') as f:
                s = json.load(f)
        except: return

        try:
            saved = s.get('mode', 'keyboard')
            if saved != self.current_mode:
                self.switch_mode(saved)

            self.frequency_var.set(s.get('frequency', 1.0))
            self.hotkey_var.set(s.get('hotkey', 'F6'))
            self.perm_type_var.set(s.get('perm_type', 'Tastatur'))
            self.key_var.set(s.get('key', 'Leertaste'))
            self.mouse_button_var.set(s.get('mouse_button', 'Linke Maustaste'))
            self.combo_key1_var.set(s.get('combo_key1', 'A'))
            self.combo_key2_var.set(s.get('combo_key2', 'D'))
            self.combo_key3_var.set(s.get('combo_key3', 'S'))
            self.combo_dur1_var.set(s.get('combo_dur1', 0.5))
            self.combo_dur2_var.set(s.get('combo_dur2', 0.5))
            self.combo_dur3_var.set(s.get('combo_dur3', 0.5))
            self.combo_mouse_enabled.set(s.get('combo_mouse_enabled', False))
            self.combo_mouse_button.set(s.get('combo_mouse_button', 'Linke Maustaste'))
            self.combo_mouse_freq.set(s.get('combo_mouse_freq', 5.0))
            self.combo_radius_enabled.set(s.get('combo_radius_enabled', False))
            self.combo_radius_pixels.set(s.get('combo_radius_pixels', 100))
            self.combo_timer_enabled.set(s.get('combo_timer_enabled', False))
            self.combo_timer_seconds.set(s.get('combo_timer_seconds', 30.0))
            self.combo_timer_repeat.set(s.get('combo_timer_repeat', False))
            self.combo_timer_pause.set(s.get('combo_timer_pause', 10.0))

            for attr, val in [('hotkey_combo', s.get('hotkey','F6')),
                               ('key_combo',    s.get('key','Leertaste')),
                               ('mouse_combo',  s.get('mouse_button','Linke Maustaste')),
                               ('perm_key_combo', s.get('key','Leertaste')),
                               ('perm_mouse_combo', s.get('mouse_button','Linke Maustaste')),
                               ('combo_key1_combo', s.get('combo_key1','A')),
                               ('combo_key2_combo', s.get('combo_key2','D')),
                               ('combo_key3_combo', s.get('combo_key3','S'))]:
                if hasattr(self, attr): getattr(self, attr).set(val)

            if hasattr(self, 'perm_type_combo'):
                self.perm_type_combo.set(s.get('perm_type', 'Tastatur'))
                self.update_perm_selection()
        except: pass

    def on_closing(self):
        self.save_settings()
        self.is_running = False
        if self.listener: self.listener.stop()
        self._disconnect_rpc()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = AutoClicker(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()

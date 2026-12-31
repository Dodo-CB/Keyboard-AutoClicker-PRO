"""Klick-Logik und Windows-Eingaben. Kennt keine GUI.

Die GUI übergibt beim Start eine unveränderliche RunConfig und liest danach nur
noch `running`, `count`, `phase`, `pause_until` und `error`.
"""
import ctypes
import math
import threading
import time
from ctypes import wintypes
from dataclasses import dataclass

VK_ESCAPE = 0x1B
# Pfeile, Einfg/Entf, Pos1/Ende, Bild auf/ab, Num-Geteilt, NumLock, rechte Strg/Alt, Win
EXTENDED_VKS = {0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E,
                0x5B, 0x5C, 0x5D, 0x6F, 0x90, 0xA3, 0xA5}

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
MOUSEEVENTF_MOVE = 0x0001
# Taste: (mouse_event down, up, WM_*DOWN, WM_*UP, MK_*)
BUTTONS = {
    "left":   (0x0002, 0x0004, 0x0201, 0x0202, 0x0001),
    "right":  (0x0008, 0x0010, 0x0204, 0x0205, 0x0002),
    "middle": (0x0020, 0x0040, 0x0207, 0x0208, 0x0010),
}
WM_KEYDOWN, WM_KEYUP = 0x0100, 0x0101
GA_ROOT = 2
ERROR_ACCESS_DENIED = 5

# Eigene DLL-Instanz: argtypes hier beeinflussen pywebview nicht.
user32 = ctypes.WinDLL("user32", use_last_error=True)
WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_size_t]
user32.mouse_event.argtypes = [wintypes.DWORD, wintypes.LONG, wintypes.LONG,
                               wintypes.DWORD, ctypes.c_size_t]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
user32.WindowFromPoint.argtypes = [wintypes.POINT]
user32.WindowFromPoint.restype = wintypes.HWND
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetAncestor.restype = wintypes.HWND
user32.GetAsyncKeyState.restype = ctypes.c_short
for _name in ("IsWindow", "IsWindowVisible", "GetWindowTextLengthW"):
    getattr(user32, _name).argtypes = [wintypes.HWND]
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]


def is_window(hwnd):
    return bool(user32.IsWindow(hwnd))


def root_window(hwnd):
    return user32.GetAncestor(hwnd, GA_ROOT)


def list_windows(exclude=0):
    """Sichtbare Fenster mit Titel als {Titel: hwnd}."""
    found = {}

    def visit(hwnd, _):
        if hwnd == exclude or not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length:
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value.strip()
            if title:
                found.setdefault(title, hwnd)
        return True

    user32.EnumWindows(WNDENUMPROC(visit), 0)
    return found


class GlobalOutput:
    """Sendet Eingaben systemweit an das aktive Fenster."""

    def __init__(self, own_hwnd=0):
        self.own_hwnd = own_hwnd

    def key(self, vk, down):
        flags = 0 if down else KEYEVENTF_KEYUP
        if vk in EXTENDED_VKS:
            flags |= KEYEVENTF_EXTENDEDKEY
        user32.keybd_event(vk, user32.MapVirtualKeyW(vk, 0) & 0xFF, flags, 0)

    def button(self, name, down):
        user32.mouse_event(BUTTONS[name][0 if down else 1], 0, 0, 0, 0)

    def move(self, dx):
        user32.mouse_event(MOUSEEVENTF_MOVE, dx, 0, 0, 0)

    def mouse_blocked(self):
        """True über dem eigenen Fenster, sonst klickt der Clicker auf seinen Stopp-Button."""
        if not self.own_hwnd:
            return False
        point = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(point))
        return root_window(user32.WindowFromPoint(point)) == self.own_hwnd


class WindowOutput(GlobalOutput):
    """Sendet Tasten und Klicks per PostMessage an ein Fenster, auch wenn es minimiert ist."""

    def __init__(self, hwnd):
        super().__init__()
        self.hwnd = hwnd

    def _post(self, message, wparam, lparam, required):
        if user32.PostMessageW(self.hwnd, message, wparam, lparam) or not required:
            return
        if ctypes.get_last_error() == ERROR_ACCESS_DENIED:
            raise RuntimeError("Ziel-Fenster läuft als Administrator. Starte den Clicker auch so.")
        raise RuntimeError("Ziel-Fenster wurde geschlossen.")

    def key(self, vk, down):
        lparam = 1 | (user32.MapVirtualKeyW(vk, 0) & 0xFF) << 16
        if vk in EXTENDED_VKS:
            lparam |= 1 << 24
        if down:
            self._post(WM_KEYDOWN, vk, lparam, required=True)
        else:
            self._post(WM_KEYUP, vk, lparam | 0xC0000000, required=False)

    def button(self, name, down):
        _, _, down_msg, up_msg, held = BUTTONS[name]
        self._post(down_msg if down else up_msg, held if down else 0, 0, required=down)


@dataclass(frozen=True)
class KeyTask:
    vk: int
    rate: float = 1.0       # Drücke pro Sekunde
    press: float = 0.01     # Sekunden, die die Taste pro Druck unten bleibt
    held: bool = False      # dauerhaft halten statt drücken


@dataclass(frozen=True)
class RunConfig:
    mode: str                  # keyboard | mouse | permanent | combo
    keys: tuple = ()           # keyboard: (KeyTask, ...), alle laufen gleichzeitig
    rate: float = 1.0          # mouse: Klicks pro Sekunde
    vk: int = 0                # permanent: Taste
    button: str = ""           # Maustaste (mouse, permanent); leer = Tastatur
    steps: tuple = ()          # combo: ((vk, Sekunden), ...)
    combo_button: str = ""     # combo: Mausklicker, leer = aus
    combo_rate: float = 1.0
    move_px: int = 0           # combo: Mausweg je Schritt, 0 = aus
    run_seconds: float = 0     # combo: Laufzeit, 0 = unbegrenzt
    pause_seconds: float = 0   # combo: Pause vor Neustart, 0 = kein Neustart
    target_hwnd: int = 0       # combo: Ziel-Fenster, 0 = systemweit
    send_escape: bool = False  # combo: Escape vor jedem Lauf ans Ziel-Fenster


def sleep_unless(seconds, stop):
    """Wartet `seconds`. Bricht ab und gibt False zurück, sobald `stop` gesetzt ist."""
    end = time.perf_counter() + seconds
    while not stop.is_set():
        left = end - time.perf_counter()
        if left <= 0:
            return True
        time.sleep(min(left, 0.02))
    return False


class Engine:
    def __init__(self, output):
        self.output = output
        self.count = 0
        self.phase = "idle"    # idle | run | pause
        self.pause_until = 0.0
        self.error = ""
        self._stop = threading.Event()
        self._thread = None
        self._count_lock = threading.Lock()

    @property
    def running(self):
        return self._thread is not None and self._thread.is_alive()

    def start(self, config):
        if self.running:
            return
        self.count = 0
        self.error = ""
        self.phase = "run"
        # Jeder Lauf hat sein eigenes Event. Ein alter Thread kann so nie wieder anlaufen.
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, args=(config, self._stop), daemon=True)
        self._thread.start()

    def stop(self):
        """Beendet den Lauf und wartet, bis alle Tasten losgelassen sind."""
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)

    def _run(self, config, stop):
        try:
            if config.mode == "permanent":
                self._hold_forever(config, stop)
            elif config.mode == "combo":
                self._combo(config, stop)
            elif config.mode == "mouse":
                self._click_loop(self.output, config.button, config.rate, stop, counted=True)
            else:
                self._keyboard(config, stop)
        except Exception as e:
            self.error = str(e)
        finally:
            self.phase = "idle"

    def _spawn(self, work, stop):
        """Startet einen Nebenthread. Ein Fehler darin beendet den ganzen Lauf."""
        def guarded():
            try:
                work()
            except Exception as e:
                self.error = str(e)
                stop.set()

        thread = threading.Thread(target=guarded, daemon=True)
        thread.start()
        return thread

    def _keyboard(self, config, stop):
        threads = [self._spawn(lambda task=task: self._run_key(task, stop), stop)
                   for task in config.keys]
        for thread in threads:
            thread.join()

    def _run_key(self, task, stop):
        press = lambda down: self.output.key(task.vk, down)
        if task.held:
            self._hold_until_stop(press, stop)
        else:
            self._repeat(task.rate, press, lambda: False, stop, counted=True, hold=task.press)

    def _repeat(self, rate, press, blocked, stop, counted, hold=0.01):
        """Drückt mit fester Rate. Die Haltezeit zählt zum Intervall, nicht dazu."""
        interval = 1.0 / rate
        # Zwischen zwei Drücken muss die Taste kurz oben sein, sonst zählt nur einer.
        hold = min(hold, interval - min(0.01, interval / 2))
        due = time.perf_counter()
        while not stop.is_set():
            if not blocked():
                press(True)
                try:
                    sleep_unless(hold, stop)
                finally:
                    press(False)
                if counted:
                    with self._count_lock:
                        self.count += 1
            due = max(due + interval, time.perf_counter())
            sleep_unless(due - time.perf_counter(), stop)

    def _click_loop(self, output, button, rate, stop, counted):
        self._repeat(rate, lambda down: output.button(button, down),
                     output.mouse_blocked, stop, counted)

    def _hold_forever(self, config, stop):
        if config.button:
            while self.output.mouse_blocked():
                if not sleep_unless(0.02, stop):
                    return
            press = lambda down: self.output.button(config.button, down)
        else:
            press = lambda down: self.output.key(config.vk, down)
        self._hold_until_stop(press, stop)

    @staticmethod
    def _hold_until_stop(press, stop):
        press(True)
        try:
            stop.wait()
        finally:
            press(False)

    def _combo(self, config, stop):
        output = WindowOutput(config.target_hwnd) if config.target_hwnd else self.output
        while not stop.is_set():
            if config.target_hwnd and config.send_escape:
                output.key(VK_ESCAPE, True)
                sleep_unless(0.05, stop)
                output.key(VK_ESCAPE, False)
                sleep_unless(0.2, stop)

            round_over = threading.Event()
            clicker = None
            if config.combo_button:
                clicker = self._spawn(
                    lambda over=round_over: self._click_loop(output, config.combo_button,
                                                             config.combo_rate, over, counted=False),
                    stop)
            try:
                self._combo_round(config, output, stop)
            finally:
                round_over.set()
                if clicker:
                    clicker.join()

            if not config.pause_seconds:
                return
            self.pause_until = time.monotonic() + config.pause_seconds
            self.phase = "pause"
            if not sleep_unless(config.pause_seconds, stop):
                return
            self.phase = "run"

    def _combo_round(self, config, output, stop):
        """Wiederholt die Tastenfolge bis zum Stopp oder bis die Laufzeit um ist."""
        deadline = time.perf_counter() + (config.run_seconds or math.inf)
        directions = (-1, 1, 0)  # Taste 1: Maus links, Taste 2: rechts, Taste 3: keine Bewegung
        while True:
            for (vk, seconds), direction in zip(config.steps, directions):
                if stop.is_set() or time.perf_counter() >= deadline:
                    return
                output.key(vk, True)
                try:
                    self._hold_step(seconds, config.move_px * direction, deadline, stop)
                finally:
                    output.key(vk, False)
                self.count += 1

    def _hold_step(self, seconds, dx, deadline, stop):
        begin = time.perf_counter()
        end = min(begin + seconds, deadline)
        moved = 0
        while True:
            now = time.perf_counter()
            target = int(min((now - begin) / seconds, 1.0) * dx)
            if target != moved:
                self.output.move(target - moved)
                moved = target
            if now >= end or not sleep_unless(min(0.02, end - now), stop):
                return

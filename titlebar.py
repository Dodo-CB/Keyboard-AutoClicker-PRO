"""Entfernt die Windows-Titelleiste. Die eigene Leiste steckt in ui/index.html.

Das Fenster bleibt ein normales Windows-Fenster. Schatten, runde Ecken, Andocken
und Animationen funktionieren weiter, nur die Fläche der Titelleiste fällt weg.
"""
import ctypes
from ctypes import wintypes

WM_CLOSE = 0x0010
WM_WINDOWPOSCHANGED = 0x0047
WM_NCDESTROY = 0x0082
WM_NCCALCSIZE = 0x0083
WM_SYSCOMMAND = 0x0112
SC_MINIMIZE, SC_MAXIMIZE, SC_RESTORE = 0xF020, 0xF030, 0xF120
# SC_MOVE + HTCAPTION und SC_SIZE + WMSZ_*: ziehen, solange die Maustaste unten ist
DRAG_COMMANDS = {"move": 0xF012, "top": 0xF003, "top-left": 0xF004, "top-right": 0xF005}
GWLP_WNDPROC = -4
SM_SWAPBUTTON, SM_CYSIZEFRAME, SM_CXPADDEDBORDER = 23, 33, 92
SWP_FRAME_ONLY = 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020   # nur den Rahmen neu berechnen
SWP_BOUNDS_ONLY = 0x0004 | 0x0010                             # nur Lage und Größe setzen
DWMWA_BORDER_COLOR = 34
ABM_GETSTATE, ABS_AUTOHIDE = 4, 1

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
user32 = ctypes.WinDLL("user32")
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
user32.SetWindowLongPtrW.restype = ctypes.c_void_p
user32.CallWindowProcW.argtypes = [ctypes.c_void_p, wintypes.HWND, wintypes.UINT,
                                   wintypes.WPARAM, wintypes.LPARAM]
user32.CallWindowProcW.restype = LRESULT
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
user32.IsZoomed.argtypes = [wintypes.HWND]
user32.GetWindowRect.argtypes = [wintypes.HWND, wintypes.LPRECT]
user32.GetDpiForWindow.argtypes = [wintypes.HWND]
user32.GetAsyncKeyState.restype = ctypes.c_short

_procs = {}   # hält die Callbacks am Leben, solange ihr Fenster existiert


class AppBarData(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND),
                ("uCallbackMessage", wintypes.UINT), ("uEdge", wintypes.UINT),
                ("rc", wintypes.RECT), ("lParam", wintypes.LPARAM)]


def taskbar_hides():
    data = AppBarData(cbSize=ctypes.sizeof(AppBarData))
    return bool(ctypes.windll.shell32.SHAppBarMessage(ABM_GETSTATE, ctypes.byref(data)) & ABS_AUTOHIDE)


def window_bounds(hwnd):
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top


def install(hwnd, border_color):
    """Muss im GUI-Thread laufen, bevor das Fenster sichtbar wird."""
    original = None

    def proc(hwnd, message, wparam, lparam):
        if message == WM_NCCALCSIZE:
            rect = wintypes.RECT.from_address(lparam)
            top = rect.top
            result = user32.CallWindowProcW(original, hwnd, message, wparam, lparam)
            rect.top = top
            if user32.IsZoomed(hwnd):   # maximiert ragt der Rahmen über den Bildschirmrand
                dpi = user32.GetDpiForWindow(hwnd)
                rect.top += (user32.GetSystemMetricsForDpi(SM_CYSIZEFRAME, dpi)
                             + user32.GetSystemMetricsForDpi(SM_CXPADDEDBORDER, dpi))
                if taskbar_hides():
                    rect.bottom -= 2   # Platz, damit die ausgeblendete Taskleiste reagiert
            return result
        if message == WM_WINDOWPOSCHANGED:
            # Beim Wiederherstellen addiert WinForms die Höhe der alten Titelleiste.
            wanted = window_bounds(hwnd)
            result = user32.CallWindowProcW(original, hwnd, message, wparam, lparam)
            if window_bounds(hwnd) != wanted:
                user32.SetWindowPos(hwnd, None, *wanted, SWP_BOUNDS_ONLY)
            return result
        if message == WM_SYSCOMMAND and wparam in DRAG_COMMANDS.values():
            user32.ReleaseCapture()   # sonst behält die Webansicht die Maus
        if message == WM_NCDESTROY:
            user32.SetWindowLongPtrW(hwnd, GWLP_WNDPROC, original)
        return user32.CallWindowProcW(original, hwnd, message, wparam, lparam)

    _procs[hwnd] = WNDPROC(proc)
    original = user32.SetWindowLongPtrW(hwnd, GWLP_WNDPROC,
                                        ctypes.cast(_procs[hwnd], ctypes.c_void_p))
    user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, SWP_FRAME_ONLY)
    color = ctypes.c_int(border_color)
    ctypes.windll.dwmapi.DwmSetWindowAttribute(
        ctypes.c_void_p(hwnd), DWMWA_BORDER_COLOR, ctypes.byref(color), ctypes.sizeof(color))


def is_maximized(hwnd):
    return bool(user32.IsZoomed(hwnd))


def command(hwnd, name):
    """Führt "minimize", "maximize", "close" oder eine Aktion aus DRAG_COMMANDS aus."""
    if name == "close":
        user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
        return
    if name in DRAG_COMMANDS:
        # Ist die Maustaste schon wieder oben, würde das Fenster am Zeiger kleben.
        button = 0x02 if user32.GetSystemMetrics(SM_SWAPBUTTON) else 0x01
        if user32.GetAsyncKeyState(button) >= 0:
            return
        code = DRAG_COMMANDS[name]
    elif name == "minimize":
        code = SC_MINIMIZE
    elif name == "maximize":
        code = SC_RESTORE if is_maximized(hwnd) else SC_MAXIMIZE
    else:
        return
    user32.PostMessageW(hwnd, WM_SYSCOMMAND, code, 0)

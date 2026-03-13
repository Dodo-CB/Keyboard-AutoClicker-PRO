# ⌨️ Keyboard Auto-Clicker

Ein moderner Keyboard Auto-Clicker mit animierter GUI und vielen Features.

## Features

- 🎨 **Animierter Lila-Pink Gradient Hintergrund**
- ⌨️ **Auswahl verschiedener Tasten** (Leertaste, Enter, A-F, W, S, 1-4)
- ⚡ **Einstellbare Frequenz** (0.1 - 100 Klicks pro Sekunde)
- 🎯 **Preset-Modi**: Langsam (2/s), Normal (5/s), Turbo (50/s)
- 🔥 **Anpassbare Hotkeys** (F6-F12 zum Starten/Stoppen)
- 🎮 **Moderne, benutzerfreundliche GUI**
- 💫 **Echtzeit-Status-Anzeige**

## Installation

1. Installiere Python 3.7 oder höher von [python.org](https://www.python.org/downloads/)

2. Installiere die benötigten Bibliotheken:
```bash
pip install -r requirements.txt
```

## Verwendung

### Python-Skript ausführen

```bash
python keyboard_autoclicker.py
```

### EXE-Datei erstellen (EINFACH!)

**Automatischer Build** (Empfohlen):

Doppelklicke einfach auf `build_exe.bat` - das war's!

Das Script:
1. Installiert alle benötigten Pakete
2. Erstellt ein cooles Keyboard-Icon
3. Baut die EXE-Datei
4. Räumt automatisch auf

Die fertige EXE findest du dann in: `dist\Keyboard-AutoClicker.exe`

---

**Manueller Build** (Falls du es selbst machen willst):

```bash
# 1. Installiere Pakete
py -m pip install pyinstaller pillow

# 2. Erstelle Icon
py create_icon.py

# 3. Baue EXE
py -m PyInstaller --onefile --windowed --icon=icon.ico --name "Keyboard-AutoClicker" keyboard_autoclicker.py
```

## Bedienung

1. **Taste auswählen**: Wähle die Taste, die automatisch gedrückt werden soll
2. **Geschwindigkeit wählen**:
   - Nutze die Preset-Buttons (🐢 Langsam, ⚡ Normal, 🚀 Turbo)
   - Oder stelle die Frequenz manuell ein (0.1 - 100 Klicks/Sekunde)
3. **Hotkey auswählen**: Wähle deine bevorzugte Start/Stop-Taste (F6-F12)
4. **Starten**:
   - Klicke auf den START-Button
   - Oder drücke deinen gewählten Hotkey (Standard: F6)
5. **Stoppen**:
   - Klicke auf STOP
   - Oder drücke deinen Hotkey erneut

## Tipps & Hinweise

- 💡 Der gewählte Hotkey funktioniert auch wenn das Fenster minimiert ist
- 🎯 Nutze die Preset-Buttons für schnellen Zugriff
- ⚡ Turbo-Modus (50 Klicks/Sekunde) ist extrem schnell!
- 🛡️ Während der Auto-Clicker läuft, sind die Einstellungen gesperrt

## Technische Details

- **Sprache**: Python 3
- **GUI-Framework**: tkinter
- **Keyboard-Steuerung**: pynput

## Lizenz

Dieses Projekt ist für den persönlichen Gebrauch bestimmt.

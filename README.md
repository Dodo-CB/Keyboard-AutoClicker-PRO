# Auto-Clicker Pro

Auto-Clicker für Tastatur und Maus mit animierter Oberfläche. Läuft unter Windows 10 und 11.

## Modi

| Modus | Funktion |
|---|---|
| Keyboard | Drückt oder hält mehrere Tasten gleichzeitig, jede mit eigenem Tempo (0,1 bis 100 Mal pro Sekunde) und eigener Haltezeit |
| Maus | Klickt links, rechts oder mit der mittleren Taste |
| Permanent | Hält eine Taste oder Maustaste dauerhaft gedrückt |
| Anti AFK | Spielt eine Folge aus drei Tasten ab, auf Wunsch mit Mausklicks, Mausbewegung, Ziel-Fenster und Timer |

## Bedienung

1. Wähle links den Modus oder drücke `1` bis `4`.
2. Keyboard-Modus: Klicke auf der Bildschirmtastatur die Tasten an und stelle sie darunter einzeln ein.
   Ein zweiter Klick schaltet eine Taste aus. In den anderen Modi klickst du auf das Tastenfeld und
   drückst die gewünschte Taste. `Escape` bricht ab.
3. Starte und stoppe mit dem Hotkey (`F6` bis `F12`, unten links einstellbar) oder mit dem Knopf.

Der Hotkey funktioniert auch, wenn das Fenster minimiert ist. Während der Clicker läuft, sind die
Einstellungen gesperrt. Über dem eigenen Fenster wird nicht geklickt. Läuft das Spiel als
Administrator, muss auch der Clicker als Administrator laufen.

Die Einstellungen stehen in `settings.json` neben der EXE.

## Aus dem Quellcode starten

Benötigt Python 3.11 oder neuer und die WebView2-Runtime (bei Windows 11 vorinstalliert).

```bash
py -m pip install -r requirements.txt
py keyboard_autoclicker.py
```

## EXE bauen

Doppelklick auf `build_exe.bat`. Die fertige Datei liegt danach in `dist\Keyboard-AutoClicker.exe`.

## Aufbau

| Datei | Inhalt |
|---|---|
| `keyboard_autoclicker.py` | Fenster, Einstellungen, Hotkey, Discord-Status |
| `engine.py` | Klick-Logik und Windows-Eingaben |
| `titlebar.py` | Ersetzt die Windows-Titelleiste |
| `ui/` | Oberfläche, alle Farben stehen oben in `style.css` |

## Lizenz

Dieses Projekt ist für den persönlichen Gebrauch bestimmt.

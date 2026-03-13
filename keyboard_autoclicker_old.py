import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from pynput import keyboard
from pynput.keyboard import Controller, Key
import math

class KeyboardAutoClicker:
    def __init__(self, root):
        self.root = root
        self.root.title("Keyboard Auto-Clicker")
        self.root.geometry("600x650")
        self.root.resizable(False, False)

        # Setze Taskleisten-Icon
        try:
            self.root.iconbitmap('icon.ico')
        except:
            pass  # Falls icon.ico nicht gefunden wird, nutze Standard-Icon

        self.keyboard_controller = Controller()
        self.is_running = False
        self.thread = None
        self.current_hotkey = Key.f6  # Standard-Hotkey

        # Gradient Animation
        self.gradient_offset = 0
        self.canvas = None

        # Erstelle GUI
        self.create_widgets()
        self.animate_gradient()

    def create_widgets(self):
        # Canvas für animierten Hintergrund
        self.canvas = tk.Canvas(self.root, width=600, height=650, highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Hauptframe auf Canvas
        main_frame = tk.Frame(self.canvas, bg="#00000027", padx=40, pady=40)
        self.canvas.create_window(300, 325, window=main_frame)

        # Titel
        title_label = tk.Label(main_frame, text="⌨️KEYBOARD AUTO-CLICKER",
                               font=("Arial", 24, "bold"),
                               bg='#1a1a2e', fg="#ff019e")
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 30))

        # Tastenauswahl
        key_label = tk.Label(main_frame, text="Taste zum Drücken:",
                            font=("Arial", 12, "bold"),
                            bg='#1a1a2e', fg='#ff019e')
        key_label.grid(row=1, column=0, sticky=tk.W, pady=(10, 5))

        self.key_var = tk.StringVar(value="space")
        key_frame = tk.Frame(main_frame, bg='#1a1a2e')
        key_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        # Vordefinierte Tasten
        keys = [
            ("Leertaste", "space"),
            ("Enter", "enter"),
            ("A", "a"),
            ("B", "b"),
            ("C", "c"),
            ("D", "d"),
            ("E", "e"),
            ("F", "f"),
            ("W", "w"),
            ("S", "s"),
            ("1", "1"),
            ("2", "2"),
            ("3", "3"),
            ("4", "4"),
        ]

        # Style für Combobox
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Custom.TCombobox',
                       fieldbackground='#2d2d44',
                       background='#8b5cf6',
                       foreground='white',
                       borderwidth=0,
                       arrowcolor='#ff6ec7')

        self.key_combo = ttk.Combobox(key_frame, textvariable=self.key_var,
                                      values=[k[0] for k in keys],
                                      state="readonly", width=45,
                                      font=("Arial", 12),
                                      style='Custom.TCombobox')
        self.key_combo.grid(row=0, column=0, sticky=(tk.W, tk.E))
        self.key_combo.current(0)

        # Speichere die Zuordnung
        self.key_mapping = {k[0]: k[1] for k in keys}

        # Frequenz-Einstellung
        freq_label = tk.Label(main_frame, text="Klicks pro Sekunde:",
                             font=("Arial", 12, "bold"),
                             bg='#1a1a2e', fg='#e0e0e0')
        freq_label.grid(row=3, column=0, sticky=tk.W, pady=(25, 5))

        freq_frame = tk.Frame(main_frame, bg='#1a1a2e')
        freq_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        self.frequency_var = tk.DoubleVar(value=1.0)

        style.configure('Custom.TSpinbox',
                       fieldbackground='#2d2d44',
                       background='#8b5cf6',
                       foreground='white',
                       borderwidth=0,
                       arrowcolor='#ff6ec7')

        self.frequency_spinbox = ttk.Spinbox(freq_frame, from_=0.1, to=100.0,
                                             increment=0.1, textvariable=self.frequency_var,
                                             width=43,
                                             font=("Arial", 12),
                                             style='Custom.TSpinbox')
        self.frequency_spinbox.grid(row=0, column=0, sticky=(tk.W, tk.E))

        # Preset Buttons
        preset_frame = tk.Frame(main_frame, bg='#1a1a2e')
        preset_frame.grid(row=5, column=0, columnspan=2, pady=(10, 5))

        # Langsam Button
        slow_btn = tk.Button(preset_frame, text="🐢 Langsam",
                            command=lambda: self.set_frequency(1.0),
                            font=("Arial", 10, "bold"),
                            bg='#3b82f6',
                            fg='white',
                            activebackground='#2563eb',
                            bd=0,
                            padx=15,
                            pady=8,
                            cursor='hand2',
                            relief=tk.FLAT)
        slow_btn.grid(row=0, column=0, padx=5)

        # Normal Button
        normal_btn = tk.Button(preset_frame, text="⚡ Normal",
                              command=lambda: self.set_frequency(5.0),
                              font=("Arial", 10, "bold"),
                              bg='#8b5cf6',
                              fg='white',
                              activebackground='#7c3aed',
                              bd=0,
                              padx=15,
                              pady=8,
                              cursor='hand2',
                              relief=tk.FLAT)
        normal_btn.grid(row=0, column=1, padx=5)

        # Turbo Button
        turbo_btn = tk.Button(preset_frame, text="🚀 Turbo",
                             command=lambda: self.set_frequency(50.0),
                             font=("Arial", 10, "bold"),
                             bg='#ef4444',
                             fg='white',
                             activebackground='#dc2626',
                             bd=0,
                             padx=15,
                             pady=8,
                             cursor='hand2',
                             relief=tk.FLAT)
        turbo_btn.grid(row=0, column=2, padx=5)

        # Intervall-Anzeige
        self.interval_label = tk.Label(main_frame, text="Intervall: 1.00 Sekunden",
                                      font=("Arial", 10),
                                      bg='#1a1a2e', fg='#a0a0a0')
        self.interval_label.grid(row=6, column=0, columnspan=2, pady=5)

        # Update Intervall-Anzeige bei Änderung
        self.frequency_var.trace('w', self.update_interval_label)

        # Hotkey-Auswahl
        hotkey_label = tk.Label(main_frame, text="Start/Stop Hotkey:",
                               font=("Arial", 12, "bold"),
                               bg='#1a1a2e', fg='#e0e0e0')
        hotkey_label.grid(row=7, column=0, sticky=tk.W, pady=(25, 5))

        hotkey_frame = tk.Frame(main_frame, bg='#1a1a2e')
        hotkey_frame.grid(row=8, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        # Vordefinierte Hotkeys
        hotkeys = [
            ("F6", Key.f6),
            ("F7", Key.f7),
            ("F8", Key.f8),
            ("F9", Key.f9),
            ("F10", Key.f10),
            ("F11", Key.f11),
            ("F12", Key.f12),
        ]

        self.hotkey_var = tk.StringVar(value="F6")
        self.hotkey_combo = ttk.Combobox(hotkey_frame, textvariable=self.hotkey_var,
                                         values=[h[0] for h in hotkeys],
                                         state="readonly", width=45,
                                         font=("Arial", 12),
                                         style='Custom.TCombobox')
        self.hotkey_combo.grid(row=0, column=0, sticky=(tk.W, tk.E))
        self.hotkey_combo.current(0)

        # Speichere die Hotkey-Zuordnung
        self.hotkey_mapping = {h[0]: h[1] for h in hotkeys}

        # Update Hotkey bei Änderung
        self.hotkey_var.trace('w', self.update_hotkey)

        # Start/Stop Button
        self.start_button = tk.Button(main_frame, text="▶ START",
                                      command=self.toggle_clicker,
                                      font=("Arial", 16, "bold"),
                                      bg='#8b5cf6',
                                      fg='white',
                                      activebackground='#7c3aed',
                                      activeforeground='white',
                                      bd=0,
                                      padx=40,
                                      pady=15,
                                      cursor='hand2',
                                      relief=tk.FLAT)
        self.start_button.grid(row=9, column=0, columnspan=2, pady=(30, 20),
                              sticky=(tk.W, tk.E))

        # Status Label
        self.status_label = tk.Label(main_frame, text="● GESTOPPT",
                                    font=("Arial", 14, "bold"),
                                    bg='#1a1a2e',
                                    fg='#ef4444')
        self.status_label.grid(row=10, column=0, columnspan=2, pady=15)

        # Info Label
        self.info_label = tk.Label(main_frame, text="💡 Drücke F6 zum Starten/Stoppen",
                                  font=("Arial", 10),
                                  bg='#1a1a2e',
                                  fg='#9ca3af')
        self.info_label.grid(row=11, column=0, columnspan=2, pady=(10, 0))

        # Konfiguriere Grid-Gewichte
        main_frame.columnconfigure(0, weight=1)

        # Keyboard Listener für ESC
        self.listener = keyboard.Listener(on_press=self.on_key_press)
        self.listener.start()

    def update_interval_label(self, *args):
        try:
            freq = self.frequency_var.get()
            if freq > 0:
                interval = 1.0 / freq
                self.interval_label.config(text=f"Intervall: {interval:.3f} Sekunden")
        except:
            pass

    def update_hotkey(self, *args):
        try:
            hotkey_name = self.hotkey_var.get()
            self.current_hotkey = self.hotkey_mapping[hotkey_name]
            self.info_label.config(text=f"💡 Drücke {hotkey_name} zum Starten/Stoppen")
        except:
            pass

    def set_frequency(self, freq):
        """Setzt die Frequenz auf einen Preset-Wert"""
        self.frequency_var.set(freq)

    def animate_gradient(self):
        """Animiert den Hintergrund mit Lila-Pink Gradient"""
        if self.canvas:
            # Lösche vorherigen Gradient
            self.canvas.delete("gradient")

            # Berechne Farben für Animation
            self.gradient_offset = (self.gradient_offset + 1) % 360

            # Erstelle animierten Gradient von Lila zu Pink
            for i in range(650):
                # Berechne Farbwerte
                ratio = (i + self.gradient_offset) / 650

                # Lila (#8b5cf6) zu Pink (#ff6ec7) zu Lila
                angle = (ratio * 2 * math.pi)
                r = int(139 + (255 - 139) * (0.5 + 0.5 * math.sin(angle)))
                g = int(92 + (110 - 92) * (0.5 + 0.5 * math.sin(angle + 1)))
                b = int(246 + (199 - 246) * (0.5 + 0.5 * math.sin(angle + 2)))

                color = f'#{r:02x}{g:02x}{b:02x}'
                self.canvas.create_line(0, i, 600, i, fill=color, tags="gradient")

            # Canvas-Elemente nach vorne bringen
            self.canvas.tag_lower("gradient")

        # Wiederhole Animation
        self.root.after(50, self.animate_gradient)

    def on_key_press(self, key):
        # Hotkey zum Starten/Stoppen
        if key == self.current_hotkey:
            self.toggle_clicker()

    def toggle_clicker(self):
        if self.is_running:
            self.stop_clicker()
        else:
            self.start_clicker()

    def start_clicker(self):
        try:
            frequency = self.frequency_var.get()
            if frequency <= 0:
                messagebox.showerror("Fehler", "Frequenz muss größer als 0 sein!")
                return

            self.is_running = True
            self.start_button.config(text="■ STOP", bg='#ef4444', activebackground='#dc2626')
            self.status_label.config(text="● LÄUFT...", fg='#22c55e')

            # Deaktiviere Eingabefelder
            self.key_combo.config(state="disabled")
            self.frequency_spinbox.config(state="disabled")
            self.hotkey_combo.config(state="disabled")

            # Starte Thread
            self.thread = threading.Thread(target=self.click_loop, daemon=True)
            self.thread.start()

        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Starten: {str(e)}")
            self.is_running = False

    def stop_clicker(self):
        self.is_running = False
        self.start_button.config(text="▶ START", bg='#8b5cf6', activebackground='#7c3aed')
        self.status_label.config(text="● GESTOPPT", fg='#ef4444')

        # Aktiviere Eingabefelder wieder
        self.key_combo.config(state="readonly")
        self.frequency_spinbox.config(state="normal")
        self.hotkey_combo.config(state="readonly")

    def click_loop(self):
        selected_key_name = self.key_var.get()
        key_to_press = self.key_mapping[selected_key_name]
        interval = 1.0 / self.frequency_var.get()

        while self.is_running:
            try:
                # Drücke die Taste
                if key_to_press == "space":
                    self.keyboard_controller.press(Key.space)
                    self.keyboard_controller.release(Key.space)
                elif key_to_press == "enter":
                    self.keyboard_controller.press(Key.enter)
                    self.keyboard_controller.release(Key.enter)
                else:
                    self.keyboard_controller.press(key_to_press)
                    self.keyboard_controller.release(key_to_press)

                time.sleep(interval)
            except Exception as e:
                print(f"Fehler beim Drücken der Taste: {e}")
                break

    def on_closing(self):
        self.is_running = False
        if self.listener:
            self.listener.stop()
        self.root.destroy()

def main():
    root = tk.Tk()
    app = KeyboardAutoClicker(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()

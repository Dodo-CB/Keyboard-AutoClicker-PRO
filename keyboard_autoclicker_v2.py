import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from pynput import keyboard, mouse
from pynput.keyboard import Controller, Key
from pynput.mouse import Button, Controller as MouseController
import math

class AutoClicker:
    def __init__(self, root):
        self.root = root
        self.root.title("Auto-Clicker Pro")
        self.root.geometry("750x650")
        self.root.resizable(False, False)

        # Setze Taskleisten-Icon
        try:
            self.root.iconbitmap('icon.ico')
        except:
            pass

        # Controller
        self.keyboard_controller = Controller()
        self.mouse_controller = MouseController()
        self.is_running = False
        self.thread = None
        self.current_hotkey = Key.f6

        # Aktueller Modus
        self.current_mode = "keyboard"  # keyboard, mouse, permanent

        # Gradient Animation
        self.gradient_offset = 0
        self.canvas = None

        # Sidebar
        self.sidebar_expanded = False
        self.sidebar_width = 60  # Kollabiert
        self.sidebar_expanded_width = 200  # Erweitert

        # Erstelle GUI
        self.create_widgets()
        self.animate_gradient()

    def create_widgets(self):
        # Canvas für animierten Hintergrund
        self.canvas = tk.Canvas(self.root, width=750, height=650, highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Sidebar
        self.create_sidebar()

        # Content Area
        self.content_frame = tk.Frame(self.canvas, bg='#1a1a2e')
        self.canvas_content = self.canvas.create_window(450, 325, window=self.content_frame)

        # Lade Keyboard Modus
        self.load_keyboard_mode()

        # Keyboard Listener
        self.listener = keyboard.Listener(on_press=self.on_key_press)
        self.listener.start()

    def create_sidebar(self):
        """Erstellt die Sidebar"""
        self.sidebar = tk.Frame(self.canvas, bg='#16162a', width=self.sidebar_width)
        self.canvas_sidebar = self.canvas.create_window(30, 325, window=self.sidebar)

        # Bind Hover Events
        self.sidebar.bind('<Enter>', self.expand_sidebar)
        self.sidebar.bind('<Leave>', self.collapse_sidebar)

        # Icons Container
        icons_frame = tk.Frame(self.sidebar, bg='#16162a')
        icons_frame.pack(pady=20, fill=tk.BOTH, expand=True)

        # Keyboard Button
        self.kb_btn_frame = tk.Frame(icons_frame, bg='#16162a')
        self.kb_btn_frame.pack(pady=10, fill=tk.X)

        self.kb_icon = tk.Label(self.kb_btn_frame, text="⌨️", font=("Arial", 24),
                               bg='#8b5cf6', fg='white', width=2, cursor='hand2')
        self.kb_icon.pack(side=tk.LEFT, padx=5)
        self.kb_icon.bind('<Button-1>', lambda e: self.switch_mode('keyboard'))

        self.kb_text = tk.Label(self.kb_btn_frame, text="Keyboard", font=("Arial", 12, "bold"),
                               bg='#16162a', fg='white')

        # Mouse Button
        self.mouse_btn_frame = tk.Frame(icons_frame, bg='#16162a')
        self.mouse_btn_frame.pack(pady=10, fill=tk.X)

        self.mouse_icon = tk.Label(self.mouse_btn_frame, text="🖱️", font=("Arial", 24),
                                  bg='#2d2d44', fg='white', width=2, cursor='hand2')
        self.mouse_icon.pack(side=tk.LEFT, padx=5)
        self.mouse_icon.bind('<Button-1>', lambda e: self.switch_mode('mouse'))

        self.mouse_text = tk.Label(self.mouse_btn_frame, text="Maus", font=("Arial", 12, "bold"),
                                  bg='#16162a', fg='white')

        # Permanent Button
        self.perm_btn_frame = tk.Frame(icons_frame, bg='#16162a')
        self.perm_btn_frame.pack(pady=10, fill=tk.X)

        self.perm_icon = tk.Label(self.perm_btn_frame, text="♾️", font=("Arial", 24),
                                 bg='#2d2d44', fg='white', width=2, cursor='hand2')
        self.perm_icon.pack(side=tk.LEFT, padx=5)
        self.perm_icon.bind('<Button-1>', lambda e: self.switch_mode('permanent'))

        self.perm_text = tk.Label(self.perm_btn_frame, text="Permanent", font=("Arial", 12, "bold"),
                                 bg='#16162a', fg='white')

    def expand_sidebar(self, event=None):
        """Erweitert die Sidebar"""
        if not self.sidebar_expanded:
            self.sidebar_expanded = True
            self.sidebar.config(width=self.sidebar_expanded_width)
            self.canvas.coords(self.canvas_sidebar, 100, 325)
            self.canvas.coords(self.canvas_content, 475, 325)

            # Zeige Text
            self.kb_text.pack(side=tk.LEFT, padx=10)
            self.mouse_text.pack(side=tk.LEFT, padx=10)
            self.perm_text.pack(side=tk.LEFT, padx=10)

    def collapse_sidebar(self, event=None):
        """Kollabiert die Sidebar"""
        if self.sidebar_expanded:
            self.sidebar_expanded = False
            self.sidebar.config(width=self.sidebar_width)
            self.canvas.coords(self.canvas_sidebar, 30, 325)
            self.canvas.coords(self.canvas_content, 450, 325)

            # Verstecke Text
            self.kb_text.pack_forget()
            self.mouse_text.pack_forget()
            self.perm_text.pack_forget()

    def switch_mode(self, mode):
        """Wechselt zwischen Modi"""
        if self.is_running:
            messagebox.showwarning("Warnung", "Bitte stoppe zuerst den Auto-Clicker!")
            return

        self.current_mode = mode

        # Update Icon Colors
        self.kb_icon.config(bg='#8b5cf6' if mode == 'keyboard' else '#2d2d44')
        self.mouse_icon.config(bg='#8b5cf6' if mode == 'mouse' else '#2d2d44')
        self.perm_icon.config(bg='#8b5cf6' if mode == 'permanent' else '#2d2d44')

        # Lade entsprechenden Modus
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        if mode == 'keyboard':
            self.load_keyboard_mode()
        elif mode == 'mouse':
            self.load_mouse_mode()
        elif mode == 'permanent':
            self.load_permanent_mode()

    def load_keyboard_mode(self):
        """Lädt Keyboard Auto-Clicker UI"""
        main_frame = tk.Frame(self.content_frame, bg='#1a1a2e', padx=40, pady=40)
        main_frame.pack()

        # Titel
        title = tk.Label(main_frame, text="⌨️ KEYBOARD AUTO-CLICKER",
                        font=("Arial", 24, "bold"), bg='#1a1a2e', fg='#ff6ec7')
        title.grid(row=0, column=0, columnspan=2, pady=(0, 30))

        # Tastenauswahl
        key_label = tk.Label(main_frame, text="Taste zum Drücken:",
                            font=("Arial", 12, "bold"), bg='#1a1a2e', fg='#e0e0e0')
        key_label.grid(row=1, column=0, sticky=tk.W, pady=(10, 5))

        self.key_var = tk.StringVar(value="space")
        key_frame = tk.Frame(main_frame, bg='#1a1a2e')
        key_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        keys = [
            ("Leertaste", "space"), ("Enter", "enter"),
            ("A", "a"), ("B", "b"), ("C", "c"), ("D", "d"),
            ("E", "e"), ("F", "f"), ("W", "w"), ("S", "s"),
            ("1", "1"), ("2", "2"), ("3", "3"), ("4", "4"),
        ]

        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Custom.TCombobox', fieldbackground='#2d2d44',
                       background='#8b5cf6', foreground='white', borderwidth=0, arrowcolor='#ff6ec7')

        self.key_combo = ttk.Combobox(key_frame, textvariable=self.key_var,
                                      values=[k[0] for k in keys], state="readonly",
                                      width=40, font=("Arial", 12), style='Custom.TCombobox')
        self.key_combo.grid(row=0, column=0, sticky=(tk.W, tk.E))
        self.key_combo.current(0)
        self.key_mapping = {k[0]: k[1] for k in keys}

        self.create_common_controls(main_frame, start_row=3)

    def load_mouse_mode(self):
        """Lädt Maus Auto-Clicker UI"""
        main_frame = tk.Frame(self.content_frame, bg='#1a1a2e', padx=40, pady=40)
        main_frame.pack()

        # Titel
        title = tk.Label(main_frame, text="🖱️ MAUS AUTO-CLICKER",
                        font=("Arial", 24, "bold"), bg='#1a1a2e', fg='#ff6ec7')
        title.grid(row=0, column=0, columnspan=2, pady=(0, 30))

        # Maustastenauswahl
        btn_label = tk.Label(main_frame, text="Maustaste:",
                            font=("Arial", 12, "bold"), bg='#1a1a2e', fg='#e0e0e0')
        btn_label.grid(row=1, column=0, sticky=tk.W, pady=(10, 5))

        self.mouse_button_var = tk.StringVar(value="left")
        btn_frame = tk.Frame(main_frame, bg='#1a1a2e')
        btn_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Custom.TCombobox', fieldbackground='#2d2d44',
                       background='#8b5cf6', foreground='white', borderwidth=0, arrowcolor='#ff6ec7')

        mouse_combo = ttk.Combobox(btn_frame, textvariable=self.mouse_button_var,
                                   values=["Linke Maustaste", "Rechte Maustaste", "Mittlere Maustaste"],
                                   state="readonly", width=40, font=("Arial", 12), style='Custom.TCombobox')
        mouse_combo.grid(row=0, column=0, sticky=(tk.W, tk.E))
        mouse_combo.current(0)

        self.create_common_controls(main_frame, start_row=3)

    def load_permanent_mode(self):
        """Lädt Permanent Clicker UI"""
        main_frame = tk.Frame(self.content_frame, bg='#1a1a2e', padx=40, pady=40)
        main_frame.pack()

        title = tk.Label(main_frame, text="♾️ PERMANENT CLICKER",
                        font=("Arial", 24, "bold"), bg='#1a1a2e', fg='#ff6ec7')
        title.grid(row=0, column=0, columnspan=2, pady=(0, 30))

        info = tk.Label(main_frame, text="Klickt dauerhaft ohne Unterbrechung\nbis du ihn stoppst",
                       font=("Arial", 12), bg='#1a1a2e', fg='#a0a0a0', justify=tk.CENTER)
        info.grid(row=1, column=0, columnspan=2, pady=20)

        self.create_common_controls(main_frame, start_row=2, show_preset=False)

    def create_common_controls(self, parent, start_row=3, show_preset=True):
        """Erstellt gemeinsame UI-Elemente"""
        row = start_row

        # Frequenz
        freq_label = tk.Label(parent, text="Klicks pro Sekunde:",
                             font=("Arial", 12, "bold"), bg='#1a1a2e', fg='#e0e0e0')
        freq_label.grid(row=row, column=0, sticky=tk.W, pady=(25, 5))

        freq_frame = tk.Frame(parent, bg='#1a1a2e')
        freq_frame.grid(row=row+1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        self.frequency_var = tk.DoubleVar(value=1.0)

        style = ttk.Style()
        style.configure('Custom.TSpinbox', fieldbackground='#2d2d44',
                       background='#8b5cf6', foreground='white', borderwidth=0, arrowcolor='#ff6ec7')

        self.frequency_spinbox = ttk.Spinbox(freq_frame, from_=0.1, to=100.0,
                                             increment=0.1, textvariable=self.frequency_var,
                                             width=38, font=("Arial", 12), style='Custom.TSpinbox')
        self.frequency_spinbox.grid(row=0, column=0, sticky=(tk.W, tk.E))

        row += 2

        # Preset Buttons
        if show_preset:
            preset_frame = tk.Frame(parent, bg='#1a1a2e')
            preset_frame.grid(row=row, column=0, columnspan=2, pady=(10, 5))

            tk.Button(preset_frame, text="🐢 Langsam", command=lambda: self.frequency_var.set(1.0),
                     font=("Arial", 10, "bold"), bg='#3b82f6', fg='white',
                     activebackground='#2563eb', bd=0, padx=15, pady=8,
                     cursor='hand2', relief=tk.FLAT).grid(row=0, column=0, padx=5)

            tk.Button(preset_frame, text="⚡ Normal", command=lambda: self.frequency_var.set(5.0),
                     font=("Arial", 10, "bold"), bg='#8b5cf6', fg='white',
                     activebackground='#7c3aed', bd=0, padx=15, pady=8,
                     cursor='hand2', relief=tk.FLAT).grid(row=0, column=1, padx=5)

            tk.Button(preset_frame, text="🚀 Turbo", command=lambda: self.frequency_var.set(50.0),
                     font=("Arial", 10, "bold"), bg='#ef4444', fg='white',
                     activebackground='#dc2626', bd=0, padx=15, pady=8,
                     cursor='hand2', relief=tk.FLAT).grid(row=0, column=2, padx=5)

            row += 1

        # Intervall
        self.interval_label = tk.Label(parent, text="Intervall: 1.00 Sekunden",
                                      font=("Arial", 10), bg='#1a1a2e', fg='#a0a0a0')
        self.interval_label.grid(row=row, column=0, columnspan=2, pady=5)
        self.frequency_var.trace('w', self.update_interval_label)

        row += 1

        # Hotkey
        hotkey_label = tk.Label(parent, text="Start/Stop Hotkey:",
                               font=("Arial", 12, "bold"), bg='#1a1a2e', fg='#e0e0e0')
        hotkey_label.grid(row=row, column=0, sticky=tk.W, pady=(25, 5))

        hotkey_frame = tk.Frame(parent, bg='#1a1a2e')
        hotkey_frame.grid(row=row+1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        hotkeys = [("F6", Key.f6), ("F7", Key.f7), ("F8", Key.f8),
                   ("F9", Key.f9), ("F10", Key.f10), ("F11", Key.f11), ("F12", Key.f12)]

        self.hotkey_var = tk.StringVar(value="F6")
        self.hotkey_combo = ttk.Combobox(hotkey_frame, textvariable=self.hotkey_var,
                                         values=[h[0] for h in hotkeys], state="readonly",
                                         width=40, font=("Arial", 12), style='Custom.TCombobox')
        self.hotkey_combo.grid(row=0, column=0, sticky=(tk.W, tk.E))
        self.hotkey_combo.current(0)
        self.hotkey_mapping = {h[0]: h[1] for h in hotkeys}
        self.hotkey_var.trace('w', self.update_hotkey)

        row += 2

        # Start Button
        self.start_button = tk.Button(parent, text="▶ START", command=self.toggle_clicker,
                                      font=("Arial", 16, "bold"), bg='#8b5cf6', fg='white',
                                      activebackground='#7c3aed', bd=0, padx=40, pady=15,
                                      cursor='hand2', relief=tk.FLAT)
        self.start_button.grid(row=row, column=0, columnspan=2, pady=(30, 20), sticky=(tk.W, tk.E))

        # Status
        self.status_label = tk.Label(parent, text="● GESTOPPT", font=("Arial", 14, "bold"),
                                     bg='#1a1a2e', fg='#ef4444')
        self.status_label.grid(row=row+1, column=0, columnspan=2, pady=15)

        # Info
        self.info_label = tk.Label(parent, text="💡 Drücke F6 zum Starten/Stoppen",
                                  font=("Arial", 10), bg='#1a1a2e', fg='#9ca3af')
        self.info_label.grid(row=row+2, column=0, columnspan=2, pady=(10, 0))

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

    def animate_gradient(self):
        if self.canvas:
            self.canvas.delete("gradient")
            self.gradient_offset = (self.gradient_offset + 1) % 360

            for i in range(650):
                ratio = (i + self.gradient_offset) / 650
                angle = (ratio * 2 * math.pi)
                r = int(139 + (255 - 139) * (0.5 + 0.5 * math.sin(angle)))
                g = int(92 + (110 - 92) * (0.5 + 0.5 * math.sin(angle + 1)))
                b = int(246 + (199 - 246) * (0.5 + 0.5 * math.sin(angle + 2)))

                color = f'#{r:02x}{g:02x}{b:02x}'
                self.canvas.create_line(0, i, 750, i, fill=color, tags="gradient")

            self.canvas.tag_lower("gradient")

        self.root.after(50, self.animate_gradient)

    def on_key_press(self, key):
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

            # Disable inputs
            if hasattr(self, 'key_combo'):
                self.key_combo.config(state="disabled")
            self.frequency_spinbox.config(state="disabled")
            self.hotkey_combo.config(state="disabled")

            # Start thread
            self.thread = threading.Thread(target=self.click_loop, daemon=True)
            self.thread.start()

        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Starten: {str(e)}")
            self.is_running = False

    def stop_clicker(self):
        self.is_running = False
        self.start_button.config(text="▶ START", bg='#8b5cf6', activebackground='#7c3aed')
        self.status_label.config(text="● GESTOPPT", fg='#ef4444')

        # Enable inputs
        if hasattr(self, 'key_combo'):
            self.key_combo.config(state="readonly")
        self.frequency_spinbox.config(state="normal")
        self.hotkey_combo.config(state="readonly")

    def click_loop(self):
        interval = 1.0 / self.frequency_var.get()

        while self.is_running:
            try:
                if self.current_mode == 'keyboard':
                    selected_key_name = self.key_var.get()
                    key_to_press = self.key_mapping[selected_key_name]

                    if key_to_press == "space":
                        self.keyboard_controller.press(Key.space)
                        self.keyboard_controller.release(Key.space)
                    elif key_to_press == "enter":
                        self.keyboard_controller.press(Key.enter)
                        self.keyboard_controller.release(Key.enter)
                    else:
                        self.keyboard_controller.press(key_to_press)
                        self.keyboard_controller.release(key_to_press)

                elif self.current_mode == 'mouse':
                    button_map = {
                        "Linke Maustaste": Button.left,
                        "Rechte Maustaste": Button.right,
                        "Mittlere Maustaste": Button.middle
                    }
                    button = button_map[self.mouse_button_var.get()]
                    self.mouse_controller.click(button, 1)

                elif self.current_mode == 'permanent':
                    # Permanent mode - click continuously
                    self.mouse_controller.click(Button.left, 1)

                time.sleep(interval)
            except Exception as e:
                print(f"Fehler: {e}")
                break

    def on_closing(self):
        self.is_running = False
        if self.listener:
            self.listener.stop()
        self.root.destroy()

def main():
    root = tk.Tk()
    app = AutoClicker(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()

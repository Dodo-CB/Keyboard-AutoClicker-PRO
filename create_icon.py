"""
Erstellt ein Keyboard-Icon für die Anwendung
"""
from PIL import Image, ImageDraw, ImageFont
import os

def create_icon():
    # Erstelle ein 256x256 Icon
    size = 256
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Gradient Hintergrund (Lila zu Pink)
    for y in range(size):
        # Berechne Farbverlauf
        ratio = y / size
        r = int(139 + (255 - 139) * ratio)
        g = int(92 + (110 - 92) * ratio)
        b = int(246 + (199 - 246) * ratio)

        draw.rectangle([(0, y), (size, y+1)], fill=(r, g, b, 255))

    # Zeichne Keyboard Symbol
    # Tastatur Umriss
    keyboard_margin = 40
    keyboard_rect = [
        keyboard_margin,
        keyboard_margin + 30,
        size - keyboard_margin,
        size - keyboard_margin - 30
    ]

    # Keyboard Hintergrund
    draw.rounded_rectangle(keyboard_rect, radius=15, fill=(26, 26, 46, 230))
    draw.rounded_rectangle(keyboard_rect, radius=15, outline=(255, 255, 255, 200), width=4)

    # Zeichne Tasten
    key_size = 25
    key_margin = 8
    start_x = keyboard_margin + 20
    start_y = keyboard_margin + 50

    # 3 Reihen von Tasten
    for row in range(3):
        for col in range(5):
            x = start_x + col * (key_size + key_margin)
            y = start_y + row * (key_size + key_margin)

            # Zeichne Taste
            draw.rounded_rectangle(
                [x, y, x + key_size, y + key_size],
                radius=4,
                fill=(139, 92, 246, 255),
                outline=(255, 255, 255, 150),
                width=2
            )

    # Zeichne Leertaste
    spacebar_y = start_y + 3 * (key_size + key_margin)
    spacebar_width = 5 * key_size + 4 * key_margin
    draw.rounded_rectangle(
        [start_x, spacebar_y, start_x + spacebar_width, spacebar_y + key_size],
        radius=4,
        fill=(255, 110, 199, 255),
        outline=(255, 255, 255, 150),
        width=2
    )

    # Speichere als ICO
    icon_sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
    img.save('icon.ico', format='ICO', sizes=icon_sizes)
    print("✓ Icon erstellt: icon.ico")

if __name__ == "__main__":
    create_icon()

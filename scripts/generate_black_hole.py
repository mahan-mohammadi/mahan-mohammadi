#!/usr/bin/env python3
"""Generate assets/black-hole.gif: a looping ASCII accretion-disk animation."""
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont

W, H, FRAMES = 720, 390, 48
BG = (5, 8, 16)
OUT = Path(__file__).resolve().parents[1] / "assets" / "black-hole.gif"
FONT_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf",
]
font_path = next((p for p in FONT_PATHS if Path(p).exists()), None)
font = ImageFont.truetype(font_path, 13) if font_path else ImageFont.load_default()
chars = " .:-=+*#%@"
frames = []

for frame in range(FRAMES):
    im = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(im)
    phase = 2 * math.pi * frame / FRAMES
    cx, cy = W / 2, H / 2 + 5

    # Render a tilted, rotating ASCII disk using an elliptical polar field.
    for y in range(35, H - 35, 17):
        for x in range(22, W - 22, 10):
            dx, dy = x - cx, y - cy
            # Rotate coordinates to give the disk a subtle perspective tilt.
            angle = math.atan2(dy / 0.43, dx)
            radius = math.sqrt(dx * dx + (dy / 0.43) ** 2)
            if radius < 88 or radius > 290:
                continue
            spin = angle - phase + radius * 0.012
            wave = math.sin(spin * 3.2 + radius * 0.035) + 0.45 * math.cos(spin * 5.0 - radius * 0.018)
            intensity = max(0.0, min(1.0, (wave + 1.25) / 2.5))
            radial = max(0.0, 1.0 - abs(radius - 185) / 115)
            brightness = intensity * radial
            if brightness < 0.20:
                continue
            idx = min(len(chars) - 1, int(brightness * (len(chars) - 1)))
            char = chars[idx]
            # Warm near-side / cool far-side color contrast.
            front = math.sin(angle - phase) > 0
            if front:
                color = (int(120 + 135 * brightness), int(45 + 150 * brightness), int(18 + 50 * brightness))
            else:
                color = (int(20 + 70 * brightness), int(95 + 130 * brightness), int(145 + 105 * brightness))
            draw.text((x, y), char, font=font, fill=color)

    # Central shadow and thin photon-ring accents.
    draw.ellipse((cx - 78, cy - 34, cx + 78, cy + 34), fill=(0, 0, 0))
    draw.ellipse((cx - 91, cy - 40, cx + 91, cy + 40), outline=(230, 150, 70), width=2)
    draw.ellipse((cx - 85, cy - 36, cx + 85, cy + 36), outline=(65, 160, 205), width=1)

    title = "MAHAN  /  GRAVITY WELL"
    bbox = draw.textbbox((0, 0), title, font=font)
    draw.text(((W - (bbox[2] - bbox[0])) / 2, 12), title, font=font, fill=(165, 190, 210))
    footer = "LIGHT BENDS. CODE RENDERS."
    bbox = draw.textbbox((0, 0), footer, font=font)
    draw.text(((W - (bbox[2] - bbox[0])) / 2, H - 28), footer, font=font, fill=(90, 125, 150))
    frames.append(im.convert("P", palette=Image.Palette.ADAPTIVE, colors=128))

frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=70, loop=0, optimize=True)
print(f"Wrote {OUT}")

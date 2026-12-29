#!/usr/bin/env python3
"""Generate an animated ASCII black hole (spinning accretion disk) as a GIF.

Renders frames of a Kerr-like black hole with a rotating accretion disk
using ASCII density characters, then encodes them into a looping GIF.
"""
import math
import subprocess
import tempfile
from pathlib import Path

WIDTH, HEIGHT = 100, 50
FRAMES = 48          # frames per full rotation
FPS = 12             # playback speed
CHAR_SCALE = 0.55    # vertical squeeze to compensate for font aspect ratio

# Density ramp from faint to bright
RAMP = " .:-=+*#%@"

OUT = Path(__file__).resolve().parent.parent / "assets" / "blackhole.gif"


def render_frame(t: float) -> list[str]:
    """Render one frame. t is rotation phase in [0, 1)."""
    rows = []
    cx, cy = WIDTH / 2, HEIGHT / 2

    # Disk is a tilted ellipse around the hole
    disk_rx, disk_ry = 44.0, 9.0   # tilted (flattened) accretion disk
    hole_r = 6.0                   # event horizon radius
    horizon_ry = hole_r * CHAR_SCALE

    for y in range(HEIGHT):
        row = ""
        for x in range(WIDTH):
            dx = (x - cx) / disk_rx
            dy = (y - cy) / (disk_ry * 2)  # disk occupies band around center
            r = math.hypot(dx, dy)

            # Region inside event horizon: pure darkness
            hx = (x - cx) / hole_r
            hy = (y - cy) / horizon_ry
            if hx * hx + hy * hy < 1.0:
                row += " "
                continue

            # Distance to disk ellipse (horizontal squash)
            ex = (x - cx) / disk_rx
            ey = (y - cy) / disk_ry
            er = math.hypot(ex, ey)
            if er < 1.0:
                # Inside disk ellipse: spiral arms rotate with time
                ang = math.atan2(ey, ex) + t * 2 * math.pi
                # Spiral density: multiple arms + radial falloff, brighter inside
                spiral = math.cos(3 * ang - 6.0 * er) * 0.5 + 0.5
                rad = 1.0 - er                      # brighter near center
                doppler = 1.0 + 0.45 * math.sin(ang - t * 2 * math.pi)  # relativistic beaming
                v = spiral * (0.35 + 0.65 * rad) * doppler
                idx = int(max(0.0, min(1.0, v)) * (len(RAMP) - 1))
                row += RAMP[idx]
                continue

            # Photon ring: thin bright ring just outside horizon
            pr = math.hypot(hx, hy)
            if abs(pr - 1.25) < 0.28:
                row += "@"
                continue

            # Starfield: deterministic pseudo-random stars with slight twinkle
            h = math.sin(x * 12.9898 + y * 78.233) * 43758.5453
            s = h - math.floor(h)
            tw = 0.5 + 0.5 * math.sin(2 * math.pi * (t + s))
            if s > 0.965 and tw > 0.35:
                row += "+" if s > 0.99 else "."
            else:
                row += " "
        rows.append(row)
    return rows


def frames_to_gif(frame_list: list[list[str]], out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for i, rows in enumerate(frame_list):
            (tmp / f"frame_{i:03d}.txt").write_text("\n".join(rows))
        # Animate: each frame shown until the next replaces it (looping)
        script = "\n".join(
            f"cat {tmp}/frame_{i:03d}.txt" + ("; sleep 0.1" if False else "")
            for i in range(len(frame_list))
        )
        subprocess.run(["bash", "-c", script], capture_output=True)

        # Render with asciinema/agg style: use vhs-like approach via Pillow instead
        from PIL import Image, ImageDraw, ImageFont

        font_size = 10
        try:
            font = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", font_size
            )
        except OSError:
            font = ImageFont.load_default()
        cw = font_size  # monospace char width approx
        ch = int(font_size * 1.1)
        pad = 8
        W = WIDTH * cw + pad * 2
        H = HEIGHT * ch + pad * 2

        imgs = []
        for rows in frame_list:
            img = Image.new("RGB", (W, H), (8, 10, 16))
            d = ImageDraw.Draw(img)
            for yi, line in enumerate(rows):
                d.text(
                    (pad, pad + yi * ch),
                    line,
                    fill=(170, 200, 255),
                    font=font,
                )
            imgs.append(img)

        imgs[0].save(
            out,
            save_all=True,
            append_images=imgs[1:],
            duration=int(1000 / FPS),
            loop=0,
            optimize=True,
        )


if __name__ == "__main__":
    frames = [render_frame(i / FRAMES) for i in range(FRAMES)]
    frames_to_gif(frames, OUT)
    print(f"wrote {OUT}")

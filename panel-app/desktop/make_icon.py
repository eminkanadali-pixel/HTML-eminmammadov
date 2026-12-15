"""`app.ico` yaradır — kompas brend işarəsi (indigo-violet-pink gradient)."""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 512
HERE = Path(__file__).resolve().parent
STOPS = [(0.0, (67, 56, 202)), (0.5, (124, 58, 237)), (1.0, (236, 72, 153))]


def gradient_fill(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = img.load()
    for y in range(size):
        for x in range(size):
            t = (x + y) / (2 * (size - 1))
            for i in range(len(STOPS) - 1):
                t0, c0 = STOPS[i]
                t1, c1 = STOPS[i + 1]
                if t0 <= t <= t1:
                    f = (t - t0) / (t1 - t0)
                    px[x, y] = tuple(int(c0[k] + (c1[k] - c0[k]) * f) for k in range(3)) + (255,)
                    break
    return img


def _rot(point, cx, cy, deg):
    rad = math.radians(deg)
    x, y = point
    dx, dy = x - cx, y - cy
    return (cx + dx * math.cos(rad) - dy * math.sin(rad), cy + dx * math.sin(rad) + dy * math.cos(rad))


def build() -> Path:
    base = gradient_fill(SIZE)
    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, SIZE - 1, SIZE - 1), radius=120, fill=255)
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    img.paste(base, (0, 0), mask)

    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        (24, 24, SIZE - 24, SIZE - 24), radius=108, outline=(255, 255, 255, 60), width=10
    )
    s = SIZE / 48.0
    cx = cy = 24.0
    ring_r = 13.6 * s
    draw.ellipse(
        (cx * s - ring_r, cy * s - ring_r, cx * s + ring_r, cy * s + ring_r),
        outline=(255, 255, 255, 150),
        width=max(6, int(1.3 * s)),
    )
    north = [tuple(v * s for v in _rot(p, cx, cy, 38)) for p in [(24, 8.5), (27.6, 24), (20.4, 24)]]
    south = [tuple(v * s for v in _rot(p, cx, cy, 38)) for p in [(24, 39.5), (20.4, 24), (27.6, 24)]]
    draw.polygon(south, fill=(205, 190, 255, 255))
    draw.polygon(north, fill=(255, 255, 255, 255))
    r = 2.5 * s
    draw.ellipse((cx * s - r, cy * s - r, cx * s + r, cy * s + r), fill=(59, 42, 145, 255))
    r2 = 1.1 * s
    draw.ellipse((cx * s - r2, cy * s - r2, cx * s + r2, cy * s + r2), fill=(255, 209, 102, 255))

    target = HERE / "app.ico"
    img.save(
        target,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print(f"icon: {target}")
    return target


if __name__ == "__main__":
    build()

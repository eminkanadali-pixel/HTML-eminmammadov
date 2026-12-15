r"""iOS/Android PWA ikonlarını (PNG) yaradır — kompas brend işarəsi.

    backend\.venv\Scripts\python.exe panel-app\frontend\scripts\make-icons.py

Nəticə: `public/apple-touch-icon.png` (180), `icon-192.png`, `icon-512.png`.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / "public"
STOPS = [(0.0, (67, 56, 202)), (0.5, (124, 58, 237)), (1.0, (236, 72, 153))]


def gradient(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size))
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


def _rot(point: tuple[float, float], cx: float, cy: float, deg: float) -> tuple[float, float]:
    rad = math.radians(deg)
    x, y = point
    dx, dy = x - cx, y - cy
    return (cx + dx * math.cos(rad) - dy * math.sin(rad), cy + dx * math.sin(rad) + dy * math.cos(rad))


def render(size: int) -> Image.Image:
    img = gradient(size).convert("RGB")
    draw = ImageDraw.Draw(img)
    s = size / 48.0
    cx = cy = 24.0

    ring_r = 13.6 * s
    draw.ellipse(
        (cx * s - ring_r, cy * s - ring_r, cx * s + ring_r, cy * s + ring_r),
        outline=(255, 255, 255),
        width=max(2, int(1.3 * s)),
    )
    north = [tuple(v * s for v in _rot(p, cx, cy, 38)) for p in [(24, 8.5), (27.6, 24), (20.4, 24)]]
    south = [tuple(v * s for v in _rot(p, cx, cy, 38)) for p in [(24, 39.5), (20.4, 24), (27.6, 24)]]
    draw.polygon(south, fill=(205, 190, 255))
    draw.polygon(north, fill=(255, 255, 255))
    r = 2.5 * s
    draw.ellipse((cx * s - r, cy * s - r, cx * s + r, cy * s + r), fill=(59, 42, 145))
    r2 = 1.1 * s
    draw.ellipse((cx * s - r2, cy * s - r2, cx * s + r2, cy * s + r2), fill=(255, 209, 102))
    return img


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, size in (
        ("apple-touch-icon.png", 180),
        ("icon-192.png", 192),
        ("icon-512.png", 512),
    ):
        img = render(size)
        target = OUT / name
        img.save(target, format="PNG", optimize=True)
        print(f"{name}: {target.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

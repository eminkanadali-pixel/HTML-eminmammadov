r"""iOS/Android PWA ikonlarını (PNG) yaradır.

    backend\.venv\Scripts\python.exe panel-app\frontend\scripts\make-icons.py

Nəticə: `public/apple-touch-icon.png` (180), `icon-192.png`, `icon-512.png`.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / "public"
STOPS = [(0.0, (255, 122, 198)), (0.52, (168, 120, 255)), (1.0, (95, 227, 255))]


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


def render(size: int) -> Image.Image:
    img = gradient(size).convert("RGB")
    draw = ImageDraw.Draw(img)
    cx = cy = size / 2

    # dashed orbit ring
    ring = size * 0.34
    thick = max(2, int(size * 0.018))
    for start in range(0, 360, 44):
        draw.arc(
            (cx - ring, cy - ring, cx + ring, cy + ring),
            start=start,
            end=start + 24,
            fill=(255, 255, 255),
            width=thick,
        )

    # four-point sparkle (outer cardinal points, inner diagonal points)
    outer = size * 0.37
    inner = size * 0.075
    points = []
    for i in range(8):
        angle = -math.pi / 2 + i * math.pi / 4
        radius = outer if i % 2 == 0 else inner
        points.append((cx + math.cos(angle) * radius, cy + math.sin(angle) * radius))
    # smooth the sparkle with curved midpoints
    smooth = []
    for i, point in enumerate(points):
        prev = points[i - 1]
        nxt = points[(i + 1) % len(points)]
        q1 = ((prev[0] + point[0]) / 2, (prev[1] + point[1]) / 2)
        q2 = ((nxt[0] + point[0]) / 2, (nxt[1] + point[1]) / 2)
        steps = 10
        for s in range(steps + 1):
            t = s / steps
            x = (1 - t) ** 2 * q1[0] + 2 * (1 - t) * t * point[0] + t**2 * q2[0]
            y = (1 - t) ** 2 * q1[1] + 2 * (1 - t) * t * point[1] + t**2 * q2[1]
            smooth.append((x, y))
    draw.polygon(smooth, fill=(255, 255, 255))

    # cyan dot
    dot_r = size * 0.055
    dot_x, dot_y = cx + size * 0.28, cy - size * 0.28
    draw.ellipse((dot_x - dot_r, dot_y - dot_r, dot_x + dot_r, dot_y + dot_r), fill=(159, 240, 255))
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

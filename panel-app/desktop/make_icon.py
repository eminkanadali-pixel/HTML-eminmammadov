"""`app.ico` yaradır — Aurora brend işarəsi (bənövşəyi-çəhrayı gradient + ulduz)."""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 512
HERE = Path(__file__).resolve().parent
STOPS = [(0.0, (255, 122, 198)), (0.52, (168, 120, 255)), (1.0, (95, 227, 255))]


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


def sparkle_points(cx: float, cy: float, outer: float, inner: float, steps: int = 12):
    points = []
    for i in range(8):
        angle = -math.pi / 2 + i * math.pi / 4
        radius = outer if i % 2 == 0 else inner
        points.append((cx + math.cos(angle) * radius, cy + math.sin(angle) * radius))
    smooth = []
    for i, point in enumerate(points):
        prev = points[i - 1]
        nxt = points[(i + 1) % len(points)]
        q1 = ((prev[0] + point[0]) / 2, (prev[1] + point[1]) / 2)
        q2 = ((nxt[0] + point[0]) / 2, (nxt[1] + point[1]) / 2)
        for s in range(steps + 1):
            t = s / steps
            x = (1 - t) ** 2 * q1[0] + 2 * (1 - t) * t * point[0] + t**2 * q2[0]
            y = (1 - t) ** 2 * q1[1] + 2 * (1 - t) * t * point[1] + t**2 * q2[1]
            smooth.append((x, y))
    return smooth


def build() -> Path:
    base = gradient_fill(SIZE)
    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, SIZE - 1, SIZE - 1), radius=120, fill=255)
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    img.paste(base, (0, 0), mask)

    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        (24, 24, SIZE - 24, SIZE - 24),
        radius=108,
        outline=(255, 255, 255, 40),
        width=8,
    )
    ring = SIZE * 0.34
    for start in range(0, 360, 44):
        draw.arc(
            (SIZE / 2 - ring, SIZE / 2 - ring, SIZE / 2 + ring, SIZE / 2 + ring),
            start=start,
            end=start + 24,
            fill=(255, 255, 255, 140),
            width=8,
        )
    draw.polygon(sparkle_points(SIZE / 2, SIZE / 2, SIZE * 0.37, SIZE * 0.075), fill=(255, 255, 255, 255))
    dot = SIZE * 0.055
    dx, dy = SIZE / 2 + SIZE * 0.28, SIZE / 2 - SIZE * 0.28
    draw.ellipse((dx - dot, dy - dot, dx + dot, dy + dot), fill=(159, 240, 255, 255))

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

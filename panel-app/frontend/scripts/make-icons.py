r"""iOS/Android PWA ikonlarını (PNG) yaradır — "K" monogram brend işarəsi.

    backend\.venv\Scripts\python.exe panel-app\frontend\scripts\make-icons.py

Nəticə: `public/apple-touch-icon.png` (180), `icon-192.png`, `icon-512.png`.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / "public"
STOPS = [(0.0, (139, 92, 246)), (0.52, (99, 102, 241)), (1.0, (34, 211, 238))]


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
    s = size / 48.0

    def rect(x, y, w, h, r, fill):
        draw.rounded_rectangle((x * s, y * s, (x + w) * s, (y + h) * s), radius=r * s, fill=fill)

    rect(13.2, 12, 5.8, 24, 2.4, (255, 255, 255))
    draw.polygon(
        [
            (19.2 * s, 23.2 * s),
            (28.8 * s, 12 * s),
            (36.2 * s, 12 * s),
            (24.4 * s, 24 * s),
            (36.2 * s, 36 * s),
            (28.8 * s, 36 * s),
            (19.2 * s, 25.4 * s),
        ],
        fill=(255, 255, 255),
    )
    dot_r = 2.5 * s
    dx, dy = 37.2 * s, 11.2 * s
    draw.ellipse((dx - dot_r, dy - dot_r, dx + dot_r, dy + dot_r), fill=(255, 209, 102))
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

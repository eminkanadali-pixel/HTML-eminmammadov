"""`app.ico` yaradır — "K" monogram brend işarəsi (bənövşəyi-indigo-cyan gradient)."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 512
HERE = Path(__file__).resolve().parent
STOPS = [(0.0, (139, 92, 246)), (0.52, (99, 102, 241)), (1.0, (34, 211, 238))]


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
        outline=(255, 255, 255, 46),
        width=8,
    )
    s = SIZE / 48.0

    def rect(x, y, w, h, r, fill):
        draw.rounded_rectangle((x * s, y * s, (x + w) * s, (y + h) * s), radius=r * s, fill=fill)

    rect(13.2, 12, 5.8, 24, 2.4, (255, 255, 255, 255))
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
        fill=(255, 255, 255, 255),
    )
    dot = 2.5 * s
    dx, dy = 37.2 * s, 11.2 * s
    draw.ellipse((dx - dot, dy - dot, dx + dot, dy + dot), fill=(255, 209, 102, 255))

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

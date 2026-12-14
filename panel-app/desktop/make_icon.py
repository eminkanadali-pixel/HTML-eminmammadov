"""`app.ico` yaradır (Pillow ilə SVG-dəki dizayna uyğun sadə ikon)."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SIZE = 512
HERE = Path(__file__).resolve().parent


def gradient_fill(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = img.load()
    stops = [(0.0, (61, 70, 201)), (0.55, (109, 94, 252)), (1.0, (176, 107, 255))]
    for y in range(size):
        for x in range(size):
            t = (x + y) / (2 * (size - 1))
            for i in range(len(stops) - 1):
                t0, c0 = stops[i]
                t1, c1 = stops[i + 1]
                if t0 <= t <= t1:
                    f = (t - t0) / (t1 - t0)
                    px[x, y] = tuple(
                        int(c0[k] + (c1[k] - c0[k]) * f) for k in range(3)
                    ) + (255,)
                    break
    return img


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for name in ("segoeuib.ttf", "arialbd.ttf", "arial.ttf"):
        candidate = Path("C:/Windows/Fonts") / name
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


def build() -> Path:
    base = gradient_fill(SIZE)
    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, SIZE - 1, SIZE - 1), radius=112, fill=255
    )
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    img.paste(base, (0, 0), mask)

    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        (56, 56, SIZE - 56, SIZE - 56),
        radius=88,
        outline=(255, 255, 255, 46),
        width=6,
    )
    font_big = load_font(190)
    font_small = load_font(44)
    draw.text(
        (SIZE // 2, 250), "ŞK", font=font_big, fill=(255, 255, 255, 255), anchor="mm"
    )
    draw.text(
        (SIZE // 2, 368), "2.0", font=font_small, fill=(255, 255, 255, 184), anchor="mm"
    )

    target = HERE / "app.ico"
    img.save(
        target,
        format="ICO",
        sizes=[
            (16, 16),
            (24, 24),
            (32, 32),
            (48, 48),
            (64, 64),
            (128, 128),
            (256, 256),
        ],
    )
    print(f"icon: {target}")
    return target


if __name__ == "__main__":
    build()

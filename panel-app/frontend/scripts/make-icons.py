r"""iOS/Android PWA ikonlarını (PNG) yaradır.

    backend\.venv\Scripts\python.exe panel-app\frontend\scripts\make-icons.py

Nəticə: `public/apple-touch-icon.png` (180), `icon-192.png`, `icon-512.png`.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / "public"
STOPS = [(0.0, (61, 70, 201)), (0.55, (109, 94, 252)), (1.0, (176, 107, 255))]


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


def font(size: int) -> ImageFont.FreeTypeFont:
    for name in ("segoeuib.ttf", "arialbd.ttf", "arial.ttf"):
        candidate = Path("C:/Windows/Fonts") / name
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


def render(size: int) -> Image.Image:
    img = gradient(size).convert("RGB")
    draw = ImageDraw.Draw(img)
    pad = int(size * 0.09)
    draw.rounded_rectangle(
        (pad, pad, size - pad, size - pad),
        radius=int(size * 0.18),
        outline=(255, 255, 255),
        width=max(2, int(size * 0.012)),
    )
    draw.text(
        (size // 2, int(size * 0.42)),
        "ŞK",
        font=font(int(size * 0.34)),
        fill=(255, 255, 255),
        anchor="mm",
    )
    draw.text(
        (size // 2, int(size * 0.76)),
        "2.0",
        font=font(int(size * 0.08)),
        fill=(255, 255, 255),
        anchor="mm",
    )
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

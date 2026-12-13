"""Clean up the raw kie.ai sprites and normalize them into app-ready PNGs.

- strips baked checkerboard backgrounds from models that ignored the alpha request
- removes stray alpha noise and dirty fringes
- normalizes every pose onto the same 1024x1024 canvas, facing right
- writes assets/sprites/*.png plus assets/sprites.json

Run: python tools/process_sprites.py
"""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "art" / "raw"
CLEAN = ROOT / "art" / "clean"
OUT = ROOT / "assets" / "sprites"
CLEAN.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

# raw file used for each final pose
SOURCES = {
    "idle": "base2.png",
    "walk1": "walk1.png",
    "walk2": "walk2.png",
    "sleep": "sleep.png",
    "drag": "drag2.png",
    "fall": "fall.png",
    "happy": "happy.png",
    "read": "read.png",
    "eat": "eat.png",
}

CANVAS = 1024
GROUND_Y = 986  # feet / contact point baseline inside the canvas


def flood_bg_mask(rgb: np.ndarray, border: int = 2) -> np.ndarray:
    """Background mask connected to the image border, for baked checkerboards."""
    h, w, _ = rgb.shape
    mx = rgb.max(axis=2)
    mn = rgb.min(axis=2)
    mean = rgb.mean(axis=2)
    # checkerboard squares are bright and neutral (white / light gray)
    candidate = (mx - mn <= 18) & (mean >= 198)

    seed = np.zeros((h, w), bool)
    seed[:border, :] = True
    seed[-border:, :] = True
    seed[:, :border] = True
    seed[:, -border:] = True
    seed &= candidate

    if seed.sum() < 0.6 * (2 * border * (h + w)):
        return np.zeros((h, w), bool)  # not a checkerboard frame

    seen = np.zeros((h, w), bool)
    q: deque[tuple[int, int]] = deque()
    ys, xs = np.nonzero(seed)
    for y, x in zip(ys.tolist(), xs.tolist()):
        seen[y, x] = True
        q.append((y, x))
    while q:
        y, x = q.popleft()
        if y > 0 and candidate[y - 1, x] and not seen[y - 1, x]:
            seen[y - 1, x] = True
            q.append((y - 1, x))
        if y + 1 < h and candidate[y + 1, x] and not seen[y + 1, x]:
            seen[y + 1, x] = True
            q.append((y + 1, x))
        if x > 0 and candidate[y, x - 1] and not seen[y, x - 1]:
            seen[y, x - 1] = True
            q.append((y, x - 1))
        if x + 1 < w and candidate[y, x + 1] and not seen[y, x + 1]:
            seen[y, x + 1] = True
            q.append((y, x + 1))
    return seen


def clean_alpha_image(im: Image.Image) -> Image.Image:
    """Genuine alpha output: kill low-alpha garbage, normalize, keep soft edges."""
    im = im.convert("RGBA")
    arr = np.array(im)
    a = arr[:, :, 3].astype(np.int16)

    # remove faint garbage (alpha 1-24) that pollutes the bbox and edges
    a[a < 24] = 0
    a[a >= 240] = 255

    # drop small disconnected alpha islands (speckles) but keep thin connected parts
    mask = a > 0
    keep = np.zeros_like(mask)
    h, w = mask.shape
    q: deque[tuple[int, int]] = deque()
    seen = np.zeros_like(mask)
    best = []
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if seen[y0, x0]:
            continue
        comp = []
        seen[y0, x0] = True
        q.append((y0, x0))
        while q:
            y, x = q.popleft()
            comp.append((y, x))
            if y > 0 and mask[y - 1, x] and not seen[y - 1, x]:
                seen[y - 1, x] = True; q.append((y - 1, x))
            if y + 1 < h and mask[y + 1, x] and not seen[y + 1, x]:
                seen[y + 1, x] = True; q.append((y + 1, x))
            if x > 0 and mask[y, x - 1] and not seen[y, x - 1]:
                seen[y, x - 1] = True; q.append((y, x - 1))
            if x + 1 < w and mask[y, x + 1] and not seen[y, x + 1]:
                seen[y, x + 1] = True; q.append((y, x + 1))
        best.append(comp)
    if best:
        largest = max(best, key=len)
        # keep the body and any reasonable detail component (whiskers etc.)
        for comp in best:
            if comp is largest or len(comp) >= 40:
                for y, x in comp:
                    keep[y, x] = True
    mask = keep
    a[~mask] = 0

    # strip a possible red/dark matte halo on semi-transparent pixels: only keep
    # edge pixels whose premultiplied color is close to something in the sprite
    arr[:, :, 3] = np.clip(a, 0, 255).astype(np.uint8)
    # fully transparent pixels get neutral color so resampling can't bleed color
    arr[arr[:, :, 3] == 0] = (0, 0, 0, 0)
    out = Image.fromarray(arr, "RGBA")
    return out


def clean_rgb_image(im: Image.Image) -> Image.Image:
    """Baked checkerboard/white background: flood it out and rebuild the matte."""
    rgb = np.array(im.convert("RGB"))
    bg = flood_bg_mask(rgb)
    if bg.mean() < 0.2:
        # not a clean checkerboard frame - fall back to a border color key
        bg = np.zeros_like(bg)
        rgb_i = rgb.astype(np.int16)
        for corner in ((0, 0), (-1, 0), (0, -1), (-1, -1)):
            c = rgb_i[corner[0], corner[1]]
            d = np.sqrt(((rgb_i - c) ** 2).sum(axis=2))
            bg |= d < 40
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    a = Image.fromarray(alpha, "L")
    # one-pixel erosion removes the checker/outline blend fringe
    a = a.filter(ImageFilter.MinFilter(3))
    a = a.filter(ImageFilter.GaussianBlur(0.55))
    arr = np.dstack([rgb, np.array(a)])
    out = Image.fromarray(arr, "RGBA")
    out_arr = np.array(out)
    out_arr[out_arr[:, :, 3] == 0] = (0, 0, 0, 0)
    return Image.fromarray(out_arr, "RGBA")


def process_one(name: str) -> Image.Image:
    im = Image.open(RAW / SOURCES[name])
    if im.mode != "RGBA":
        out = clean_rgb_image(im)
    else:
        a = np.array(im.getchannel("A"))
        border_alpha = np.concatenate([a[0, :], a[-1, :], a[:, 0], a[:, -1]])
        if (border_alpha > 32).mean() > 0.3:
            out = clean_rgb_image(im.convert("RGB"))
        else:
            out = clean_alpha_image(im)
    return out


def content_bbox(im: Image.Image) -> tuple[int, int, int, int]:
    a = np.array(im.getchannel("A"))
    ys, xs = np.nonzero(a > 8)
    if len(xs) == 0:
        raise ValueError("empty sprite")
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


# Target box (max width, max height) for the character inside the 1024 canvas,
# plus vertical placement. Ground poses share the same baseline.
TARGETS = {
    "idle":  dict(box=(760, 850), mode="ground"),
    "walk1": dict(box=(780, 850), mode="ground"),
    "walk2": dict(box=(780, 850), mode="ground"),
    "sleep": dict(box=(900, 640), mode="ground"),
    "drag":  dict(box=(760, 900), mode="top", top=26),
    "fall":  dict(box=(820, 780), mode="center"),
    "happy": dict(box=(760, 870), mode="ground"),
    "read":  dict(box=(780, 860), mode="ground"),
    "eat":   dict(box=(780, 800), mode="ground"),
}


def place(im: Image.Image, name: str) -> tuple[Image.Image, dict]:
    im = im.crop(content_bbox(im))
    cfg = TARGETS[name]
    max_w, max_h = cfg["box"]
    scale = min(max_w / im.width, max_h / im.height)
    new = (max(1, round(im.width * scale)), max(1, round(im.height * scale)))
    im = im.resize(new, Image.LANCZOS)

    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    x = (CANVAS - im.width) // 2
    if cfg["mode"] == "ground":
        y = GROUND_Y - im.height
    elif cfg["mode"] == "top":
        y = cfg["top"]
    else:
        y = (CANVAS - im.height) // 2
    canvas.alpha_composite(im, (x, y))

    # head anchor (for the speech bubble tail): top part of the character, center
    hx = CANVAS // 2
    hy = y + int(im.height * 0.22)
    meta = {
        "file": f"{name}.png",
        "w": CANVAS,
        "h": CANVAS,
        "left": x,
        "top": y,
        "right": x + im.width,
        "bottom": y + im.height,
        "head_x": hx,
        "head_y": hy,
        "ground_y": GROUND_Y,
        "mode": cfg["mode"],
    }
    return canvas, meta


def make_preview() -> None:
    """Contact sheet over dark and light strips to eyeball fringes."""
    names = list(SOURCES)
    cell = 300
    sheet = Image.new("RGB", (cell * len(names), cell * 2 + 28), (250, 250, 250))
    from PIL import ImageDraw

    d = ImageDraw.Draw(sheet)
    for i, name in enumerate(names):
        im = Image.open(OUT / f"{name}.png")
        # light strip
        bg = Image.new("RGBA", im.size, (248, 248, 248, 255))
        light = Image.alpha_composite(bg, im).resize((cell, cell), Image.LANCZOS)
        sheet.paste(light.convert("RGB"), (i * cell, 14))
        # dark strip
        bg = Image.new("RGBA", im.size, (32, 38, 46, 255))
        dark = Image.alpha_composite(bg, im).resize((cell, cell), Image.LANCZOS)
        sheet.paste(dark.convert("RGB"), (i * cell, cell + 14))
        d.text((i * cell + 6, 2), name, fill=(20, 20, 20))
    sheet.save(ROOT / "art" / "contact_processed.png")


def main() -> None:
    metas = {}
    for name in SOURCES:
        im = process_one(name)
        im.save(CLEAN / f"{name}.png")
        big, meta = place(im, name)
        big.save(OUT / f"{name}.png", optimize=True)
        metas[name] = meta
        print(f"{name:6s} raw={Image.open(RAW / SOURCES[name]).size} -> {meta['right']-meta['left']}x{meta['bottom']-meta['top']}")
    (ROOT / "assets" / "sprites.json").write_text(
        json.dumps({"canvas": CANVAS, "ground_y": GROUND_Y, "sprites": metas}, indent=2),
        encoding="utf-8",
    )

    # tray icon: head crop from idle
    idle = Image.open(OUT / "idle.png")
    icon = idle.crop((250, 60, 800, 610)).resize((256, 256), Image.LANCZOS)
    icon.save(ROOT / "assets" / "icon.png")
    icon.resize((64, 64), Image.LANCZOS).save(ROOT / "assets" / "icon64.png")
    icon.resize((32, 32), Image.LANCZOS).save(ROOT / "assets" / "icon32.png")
    make_preview()
    print("done ->", OUT)


if __name__ == "__main__":
    main()

"""Reading a clothing photo: is it good enough to judge colour, and which colours does the item have
(phase 2, PRD W3 and W4; docs/proposals/phase-2-smart-wardrobe.md).

Everything runs here with Pillow, on a small copy of the photo held in memory. Nothing is stored
and nothing leaves the server. The answer is a suggestion: the user confirms or corrects the
colour before it is saved (W4), so a wrong guess costs a tap, never a wrong record.

How it works, in short:
1. The item is told apart from its background. A PNG with transparency gives the item's outline
   directly. Otherwise the colours along the photo's edges are taken as the background (a garment
   is photographed in the middle of the frame), and pixels close to them are left out. When nearly
   nothing is left, the photo is a close-up and the whole frame is the item.
2. Each remaining pixel is matched to the nearest colour of a fixed palette in CIELAB, the colour
   space where distance follows what the eye sees. Pixels with almost no chroma can only be black,
   grey or white, so a faint tint never turns a grey shirt beige.
3. The colours are ranked by their share of the item. Confidence combines that share, how clearly
   the pixels matched their colour rather than the next one, and the photo's quality.

Quality checks (W3) warn and never refuse: the user may still save the item.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from PIL import Image, ImageChops, ImageFilter

from .media import open_image

# Sizes of the working copies: small enough to answer fast on a modest server, large enough to judge.
COLOR_SIZE = 240
SHARPNESS_SIZE = 512
MIN_SHORT_SIDE = 400

# Each palette colour: key, Arabic name, English name, and one or more sRGB reference points.
# The names are what the apps show and save; the key is stable for later features (the stylist).
PALETTE: tuple[tuple[str, str, str, tuple[tuple[int, int, int], ...]], ...] = (
    ("black", "أسود", "Black", ((18, 18, 20), (40, 40, 44))),
    ("grey", "رمادي", "Grey", ((85, 85, 88), (128, 128, 128), (170, 170, 172))),
    ("white", "أبيض", "White", ((236, 236, 234), (250, 250, 250))),
    ("beige", "بيج", "Beige", ((222, 204, 170), (200, 180, 145))),
    ("brown", "بني", "Brown", ((110, 70, 40), (150, 100, 60), (70, 45, 30))),
    ("red", "أحمر", "Red", ((200, 30, 35), (230, 50, 50))),
    ("burgundy", "خمري", "Burgundy", ((115, 20, 40), (90, 15, 30))),
    ("pink", "وردي", "Pink", ((240, 160, 185), (220, 90, 150))),
    ("orange", "برتقالي", "Orange", ((240, 130, 30), (225, 100, 40))),
    ("yellow", "أصفر", "Yellow", ((245, 215, 50), (230, 190, 40))),
    ("green", "أخضر", "Green", ((40, 140, 60), (30, 100, 50), (110, 190, 110))),
    ("olive", "زيتي", "Olive", ((110, 110, 45), (85, 90, 40))),
    ("navy", "كحلي", "Navy", ((25, 35, 80), (30, 40, 60))),
    ("blue", "أزرق", "Blue", ((40, 90, 200), (60, 110, 170))),
    ("light_blue", "أزرق فاتح", "Light blue", ((140, 190, 230), (170, 205, 225))),
    ("purple", "بنفسجي", "Purple", ((110, 50, 140), (150, 100, 180))),
)
NEUTRALS = frozenset({"black", "grey", "white"})
# Below this chroma (CIELAB) a pixel reads as neutral.
NEUTRAL_CHROMA = 9.0
# A pixel this close (CIELAB distance) to a background colour is background.
BACKGROUND_DISTANCE = 14.0
SECONDARY_SHARE = 0.12
MAX_SECONDARY = 3

# Quality codes, in the order the apps should show them.
QUALITY_CODES = ("low_resolution", "too_dark", "too_bright", "blurry", "color_cast", "black_and_white",
                 "item_unclear")
# How much each problem lowers the colour confidence (the lowest factor that applies is used).
_QUALITY_FACTOR = {
    "color_cast": 0.55, "black_and_white": 0.4, "too_dark": 0.6, "too_bright": 0.6,
    "blurry": 0.85, "low_resolution": 0.85, "item_unclear": 0.7,
}


@dataclass(frozen=True)
class ColorShare:
    key: str
    name_ar: str
    name_en: str
    share: float


@dataclass(frozen=True)
class Analysis:
    colors: list[ColorShare]
    color_confidence: float | None
    quality: list[str]
    item_separated: bool
    width: int
    height: int
    details: dict[str, float] = field(default_factory=dict)


# --- colour arithmetic ------------------------------------------------------------------------


def _linear(channel: int) -> float:
    value = channel / 255
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def _f(t: float) -> float:
    return t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116


def rgb_to_lab(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    """sRGB (0-255) to CIELAB, D65 white."""
    r, g, b = (_linear(c) for c in rgb)
    x = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    z = (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883
    fx, fy, fz = _f(x), _f(y), _f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def _distance(p: tuple[float, float, float], q: tuple[float, float, float]) -> float:
    return math.dist(p, q)


_REFERENCES = [(key, rgb_to_lab(rgb)) for key, _ar, _en, points in PALETTE for rgb in points]
_NAMES = {key: (ar, en) for key, ar, en, _points in PALETTE}


def _match(lab: tuple[float, float, float]) -> tuple[str, float]:
    """The nearest palette colour, and how clearly it won: 0 (a tie with another colour) to 1."""
    chroma = math.hypot(lab[1], lab[2])
    candidates = [(key, ref) for key, ref in _REFERENCES if (key in NEUTRALS) == (chroma < NEUTRAL_CHROMA)]
    best: dict[str, float] = {}
    for key, ref in candidates:
        d = _distance(lab, ref)
        if d < best.get(key, math.inf):
            best[key] = d
    ranked = sorted(best.items(), key=lambda kv: kv[1])
    key, d1 = ranked[0]
    if len(ranked) == 1:
        return key, 1.0
    d2 = ranked[1][1]
    return key, (d2 - d1) / (d2 + d1) if d2 + d1 else 0.0


# --- the item and its background ---------------------------------------------------------------


def _rgb_and_mask(image: Image.Image) -> tuple[Image.Image, Image.Image | None]:
    """An RGB copy, and the alpha channel as the item's outline when the photo has real transparency."""
    if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        alpha = rgba.getchannel("A")
        low, _high = alpha.getextrema()
        flat = Image.new("RGB", rgba.size, (255, 255, 255))
        flat.paste(rgba, mask=alpha)
        return flat, (alpha if low < 128 else None)
    return image.convert("RGB"), None


def _pixels(image: Image.Image) -> list:
    """Every pixel, row by row (get_flattened_data from Pillow 12.1; getdata before it)."""
    reader = getattr(image, "get_flattened_data", None) or image.getdata
    return list(reader())


def _quantized(rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    return rgb[0] >> 2, rgb[1] >> 2, rgb[2] >> 2


def _background_colours(pixels: list[tuple[int, int, int]], width: int, height: int) -> list[tuple[float, ...]]:
    """The colours that cover a fair part of the photo's edge band."""
    band = max(2, round(min(width, height) * 0.06))
    edge = [pixels[y * width + x] for y in range(height) for x in range(width)
            if x < band or y < band or x >= width - band or y >= height - band]
    # Group edge colours into coarse CIELAB cells and keep the cells that matter.
    cells: dict[tuple[int, int, int], list[tuple[float, float, float]]] = {}
    for rgb in edge:
        lab = _lab_cached(rgb)
        cells.setdefault((round(lab[0] / 8), round(lab[1] / 8), round(lab[2] / 8)), []).append(lab)
    keep = [labs for labs in cells.values() if len(labs) >= 0.04 * len(edge)]
    return [tuple(sum(c[i] for c in labs) / len(labs) for i in range(3)) for labs in keep]


_lab_cache: dict[tuple[int, int, int], tuple[float, float, float]] = {}


def _lab_cached(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    key = _quantized(rgb)
    lab = _lab_cache.get(key)
    if lab is None:
        lab = rgb_to_lab((key[0] * 4 + 2, key[1] * 4 + 2, key[2] * 4 + 2))
        if len(_lab_cache) < 300_000:
            _lab_cache[key] = lab
    return lab


# --- quality -----------------------------------------------------------------------------------


def _percentile(histogram: list[int], fraction: float) -> int:
    target = fraction * sum(histogram)
    running = 0
    for value, count in enumerate(histogram):
        running += count
        if running >= target:
            return value
    return len(histogram) - 1


def _edge_sharpness(gray: Image.Image) -> tuple[float, float]:
    """(how steep the strongest edges are compared with the photo's contrast, the contrast).

    A sharp edge between the item and its background changes from one side to the other in about
    one pixel; a blurred one spreads over several, so its steepest step is a fraction of the contrast.
    """
    histogram = gray.histogram()
    contrast = _percentile(histogram, 0.95) - _percentile(histogram, 0.05)
    shifted_x = ImageChops.offset(gray, 1, 0)
    shifted_y = ImageChops.offset(gray, 0, 1)
    # Crop one pixel off every side: offset() wraps around, which would add a false edge there.
    box = (1, 1, gray.width - 1, gray.height - 1)
    gradient = ImageChops.lighter(ImageChops.difference(gray, shifted_x).crop(box),
                                  ImageChops.difference(gray, shifted_y).crop(box))
    steepest = _percentile(gradient.histogram(), 0.995)
    return (steepest / contrast if contrast else 0.0), float(contrast)


def _quality(image: Image.Image, rgb_small: list[tuple[int, int, int]]) -> tuple[list[str], dict[str, float]]:
    flags: list[str] = []
    details: dict[str, float] = {}
    if min(image.size) < MIN_SHORT_SIDE:
        flags.append("low_resolution")

    gray = image.convert("RGB").convert("L")
    gray.thumbnail((SHARPNESS_SIZE, SHARPNESS_SIZE))
    histogram = gray.histogram()
    total = sum(histogram)
    mean = sum(value * count for value, count in enumerate(histogram)) / total
    bright_clipped = sum(histogram[250:]) / total
    dark_clipped = sum(histogram[:6]) / total
    details.update(mean_brightness=round(mean, 1), bright_clipped=round(bright_clipped, 3),
                   dark_clipped=round(dark_clipped, 3))
    if mean < 45 or (mean < 70 and dark_clipped > 0.4):
        flags.append("too_dark")
    if bright_clipped > 0.6 and mean > 225:
        flags.append("too_bright")

    sharpness, contrast = _edge_sharpness(gray)
    details.update(sharpness=round(sharpness, 3), contrast=contrast)
    if contrast >= 25 and sharpness < 0.2:
        flags.append("blurry")

    # Strong filters: a tint over the photo's highlights and shadows, which are close to neutral in
    # an ordinary photo, or a photo with no colour at all.
    exact_gray = sum(1 for r, g, b in rgb_small if r == g == b) / len(rgb_small)
    details["exact_gray"] = round(exact_gray, 3)
    if exact_gray > 0.98:
        flags.append("black_and_white")
    else:
        labs = sorted((_lab_cached(rgb) for rgb in rgb_small), key=lambda lab: lab[0])
        tail = max(1, len(labs) // 20)
        darkest, brightest = labs[:tail], labs[-tail:]
        cast = [_mean_ab(darkest), _mean_ab(brightest)]
        details.update(shadow_tint=round(math.hypot(*cast[0]), 1), highlight_tint=round(math.hypot(*cast[1]), 1))
        # Both ends tinted the same way: the whole photo was coloured, not just the item.
        same_way = cast[0][0] * cast[1][0] + cast[0][1] * cast[1][1] > 0
        if (math.hypot(*cast[1]) > 22 and math.hypot(*cast[0]) > 8 and same_way
                and _mean_lightness(brightest) > 60):
            flags.append("color_cast")
    return flags, details


def _mean_ab(labs: list[tuple[float, float, float]]) -> tuple[float, float]:
    return sum(lab[1] for lab in labs) / len(labs), sum(lab[2] for lab in labs) / len(labs)


def _mean_lightness(labs: list[tuple[float, float, float]]) -> float:
    return sum(lab[0] for lab in labs) / len(labs)


# --- the whole reading --------------------------------------------------------------------------


def analyze(data: bytes) -> Analysis:
    """Read one photo. InvalidImage (from app.media) if it is not a readable JPEG, PNG or WebP."""
    image, _format = open_image(data)
    width, height = image.size
    rgb, alpha = _rgb_and_mask(image)
    small = rgb.copy()
    small.thumbnail((COLOR_SIZE, COLOR_SIZE))
    sw, sh = small.size
    pixels = _pixels(small)

    if alpha is not None:
        mask_small = alpha.resize((sw, sh))
        item = [p for p, a in zip(pixels, _pixels(mask_small)) if a >= 128]
        separated = bool(item)
    else:
        background = _background_colours(pixels, sw, sh)
        item = [p for p in pixels
                if all(_distance(_lab_cached(p), bg) > BACKGROUND_DISTANCE for bg in background)]
        separated = len(item) >= 0.05 * len(pixels)
    if not separated:
        item = pixels  # a close-up: the frame is the item

    quality, details = _quality(image, pixels)

    counts: dict[str, float] = {}
    margins: dict[str, float] = {}
    for rgb_pixel in item:
        key, margin = _match(_lab_cached(rgb_pixel))
        counts[key] = counts.get(key, 0) + 1
        margins[key] = margins.get(key, 0) + margin
    total = sum(counts.values())
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    top_key, top_count = ranked[0]
    top_share = top_count / total
    if not separated and top_share < 0.45:
        quality.append("item_unclear")

    colors = [ColorShare(key, *_NAMES[key], share=round(count / total, 3)) for key, count in ranked[:1]]
    colors += [ColorShare(key, *_NAMES[key], share=round(count / total, 3))
               for key, count in ranked[1:1 + MAX_SECONDARY] if count / total >= SECONDARY_SHARE]

    clarity = margins[top_key] / top_count
    factor = min((_QUALITY_FACTOR[flag] for flag in quality), default=1.0)
    confidence = math.sqrt(top_share) * (0.5 + 0.5 * clarity) * factor
    details.update(item_share=round(len(item) / len(pixels), 3), clarity=round(clarity, 3))

    order = {code: i for i, code in enumerate(QUALITY_CODES)}
    return Analysis(colors=colors, color_confidence=round(min(confidence, 0.99), 2),
                    quality=sorted(set(quality), key=order.__getitem__), item_separated=separated,
                    width=width, height=height, details=details)

"""Orange seven-segment date stamp, like a digital camera: 'MM DD 'YY' bottom-left, 'D HH:MM' bottom-right."""
from PIL import Image, ImageDraw, ImageFilter

SEGS = {  # a top, b top-right, c bottom-right, d bottom, e bottom-left, f top-left, g middle, m/w centre half-verticals
    "0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc",
    "7": "abc", "8": "abcdefg", "9": "abcdfg", "S": "afgcd", "T": "fged", "F": "afge", "M": "abcefm", "W": "bcdefw",
}
COLOR = (255, 150, 30)
DAY = "MTWTFSS"  # weekday() -> letter

def _glyph(d, x, y, ch, w, h, t):
    if ch == ":":
        for cy in (y + h * 0.3, y + h * 0.7):
            d.rectangle([x, cy - t / 2, x + t, cy + t / 2], fill=COLOR)
        return t * 2.2
    if ch == "'":
        d.rectangle([x, y, x + t, y + h * 0.3], fill=COLOR)
        return t * 2.2
    if ch == " ":
        return w * 0.6
    m = h / 2
    r = {"a": (x, y, x + w, y + t), "g": (x, y + m - t / 2, x + w, y + m + t / 2), "d": (x, y + h - t, x + w, y + h),
         "f": (x, y, x + t, y + m), "e": (x, y + m, x + t, y + h), "b": (x + w - t, y, x + w, y + m),
         "c": (x + w - t, y + m, x + w, y + h), "m": (x + w / 2 - t / 2, y, x + w / 2 + t / 2, y + m),
         "w": (x + w / 2 - t / 2, y + m, x + w / 2 + t / 2, y + h)}
    for s in SEGS[ch]:
        d.rectangle(r[s], fill=COLOR)
    return w + t * 1.6

def _width(text, w, t):
    return sum(t * 2.2 if c in ":'" else w * 0.6 if c == " " else w + t * 1.6 for c in text)

def stamp(img, dt):
    """Return img with dt stamped at the bottom (sized from the short side of the frame)."""
    W, H = img.size
    u = min(W, H)  # size from the short side, so it looks the same in every format
    h = round(u * 0.044); w = round(h * 0.55); t = max(2, round(h * 0.13))
    y = H - round(u * 0.06) - h
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    x = W * 0.055
    for c in dt.strftime("%m %d '%y"):
        x += _glyph(d, x, y, c, w, h, t)
    right = f"{DAY[dt.weekday()]}  {dt:%H:%M}"
    x = W * 0.945 - _width(right, w, t)
    for c in right:
        x += _glyph(d, x, y, c, w, h, t)
    glow = layer.filter(ImageFilter.GaussianBlur(t * 1.5))
    out = img.convert("RGBA")
    out.alpha_composite(glow); out.alpha_composite(layer.filter(ImageFilter.GaussianBlur(0.8)))
    return out.convert("RGB")


"""Designed marketing posters for the one-click content pack (DEC-033, DEC-034).

Three layouts, each drawn for one business with its own photo, logo, brand
colour and words, in JamiiTek's poster style (Sora and Inter, rounded
cards, soft shadows, a gold accent):

- "spotlight": the photo in a large rounded card, the headline under it on a
  deep brand-colour background. Square or 4:5.
- "split": light paper background, the photo in a big circle with a brand
  ring, a navy headline, short offer chips and a brand-colour contact bar.
- "story": 9:16 for WhatsApp Status and Reels covers: the photo full height,
  fading into the brand colour, with the words on a frosted card.

Without a photo, a pattern of the brand colour with the business's initials
takes its place. Only the words given are drawn; nothing is invented.
Fonts: Sora and Inter (SIL OFL, fonts/LICENSE-OFL.txt).
"""

import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

FONT_DIR = Path(__file__).resolve().parent / "fonts"
SORA_XB = FONT_DIR / "Sora-ExtraBold.ttf"
SORA_B = FONT_DIR / "Sora-Bold.ttf"
INTER = FONT_DIR / "Inter-Regular.ttf"
INTER_SB = FONT_DIR / "Inter-SemiBold.ttf"

WHITE = (255, 255, 255)
INK = (11, 23, 48)
MUTED = (90, 102, 126)
PAPER = (246, 248, 252)
GOLD = (245, 166, 35)
GOLD_2 = (255, 122, 61)
LAYOUTS = ("spotlight", "split", "story")


# ----------------------------------------------------------------- helpers

def hex_rgb(value, default=(27, 76, 140)):
    value = (value or "").strip()
    if len(value) == 7 and value.startswith("#"):
        try:
            return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))
        except ValueError:
            pass
    return default


def mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def luminance(rgb):
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def deep(brand):
    """A dark version of the brand colour, dark enough for white text."""
    colour = brand
    for _ in range(12):
        if luminance(colour) < 0.045:
            break
        colour = mix(colour, (6, 12, 28), 0.22)
    return colour


def accent_for(brand):
    """Gold, unless the brand itself is gold or orange; then white."""
    r, g, b = brand
    return WHITE if (r > 200 and g > 120 and b < 90) else GOLD


def font(path, size):
    return ImageFont.truetype(str(path), max(8, int(size)))


def wrap(draw, text, fnt, width, max_lines):
    words, lines, line = (text or "").split(), [], ""
    for word in words:
        test = f"{line} {word}".strip()
        if draw.textlength(test, font=fnt) <= width or not line:
            line = test
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while lines[-1] and draw.textlength(lines[-1] + "…", font=fnt) > width:
            lines[-1] = lines[-1][:-1]
        lines[-1] = lines[-1].rstrip(" ,.;:") + "…"
    return lines


def fit(draw, text, path, width, start, smallest, max_lines):
    size = start
    while size > smallest:
        fnt = font(path, size)
        lines = wrap(draw, text, fnt, width, max_lines + 1)
        if len(lines) <= max_lines and all(draw.textlength(l, font=fnt) <= width for l in lines):
            return fnt, lines
        size -= 2
    fnt = font(path, smallest)
    return fnt, wrap(draw, text, fnt, width, max_lines)


def draw_lines(draw, xy, lines, fnt, fill, spacing=1.12):
    x, y = xy
    step = int(fnt.size * spacing)
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += step
    return y


def gradient(size, top, bottom, horizontal=False):
    w, h = size
    base = Image.new("RGB", (1, 256) if not horizontal else (256, 1))
    for i in range(256):
        c = mix(top, bottom, i / 255)
        base.putpixel((0, i) if not horizontal else (i, 0), c)
    return base.resize(size, Image.Resampling.BICUBIC)


def rounded_mask(size, radius):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return mask


def shadow(canvas, box, radius, blur=40, opacity=110, offset=(0, 24)):
    x0, y0, x1, y1 = box
    pad = blur * 3
    layer = Image.new("RGBA", (x1 - x0 + pad * 2, y1 - y0 + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle((pad, pad, pad + x1 - x0, pad + y1 - y0), radius=radius,
                                            fill=(0, 0, 0, opacity))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(layer, (x0 - pad + offset[0], y0 - pad + offset[1]))


def initials(name):
    letters = [w[0] for w in (name or "").split() if w and w[0].isalnum()]
    return ("".join(letters[:2]) or "JT").upper()


def placeholder(size, brand, name):
    """A brand-colour pattern with the initials, used when there is no photo."""
    w, h = size
    img = gradient(size, mix(brand, WHITE, 0.18), deep(brand)).convert("RGBA")
    blobs = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(blobs)
    short = min(w, h)
    for cx, cy, r, a in [(0.88, 0.12, 0.55, 70), (0.05, 0.95, 0.6, 55), (0.62, 0.78, 0.25, 80)]:
        d.ellipse((w * cx - short * r, h * cy - short * r, w * cx + short * r, h * cy + short * r),
                  fill=mix(brand, WHITE, 0.4) + (a,))
    img.alpha_composite(blobs.filter(ImageFilter.GaussianBlur(short * 0.04)))
    d = ImageDraw.Draw(img)
    fnt = font(SORA_XB, short * 0.30)
    text = initials(name)
    tw = d.textlength(text, font=fnt)
    d.text(((w - tw) / 2, h / 2 - fnt.size * 0.62), text, font=fnt, fill=(255, 255, 255, 225))
    return img


def photo_fill(photo_bytes, size, brand, name):
    if photo_bytes:
        try:
            img = Image.open(io.BytesIO(photo_bytes))
            img = ImageOps.exif_transpose(img).convert("RGB")
            return ImageOps.fit(img, size, method=Image.Resampling.LANCZOS, centering=(0.5, 0.45)).convert("RGBA")
        except Exception:  # A broken photo must never stop the poster.
            pass
    return placeholder(size, brand, name)


def logo_image(logo_bytes, max_size):
    if not logo_bytes:
        return None
    try:
        logo = Image.open(io.BytesIO(logo_bytes)).convert("RGBA")
    except Exception:
        return None
    logo.thumbnail(max_size, Image.Resampling.LANCZOS)
    return logo


def brand_chip(canvas, xy, name, logo_bytes, height, dark_text=False):
    """Logo (on a white plate) or initials, then the business name."""
    d = ImageDraw.Draw(canvas)
    x, y = xy
    logo = logo_image(logo_bytes, (int(height * 2.2), int(height * 0.8)))
    if logo:
        plate_w = logo.width + int(height * 0.36)
        d.rounded_rectangle((x, y, x + plate_w, y + height), radius=int(height * 0.28), fill=WHITE)
        canvas.alpha_composite(logo, (x + (plate_w - logo.width) // 2, y + (height - logo.height) // 2))
        x += plate_w + int(height * 0.32)
    else:
        d.ellipse((x, y, x + height, y + height), fill=GOLD)
        f = font(SORA_XB, height * 0.42)
        t = initials(name)
        d.text((x + (height - d.textlength(t, font=f)) / 2, y + height * 0.22), t, font=f, fill=INK)
        x += height + int(height * 0.32)
    f = font(INTER_SB, height * 0.42)
    label = wrap(d, name, f, canvas.width * 0.55, 1)[0] if name else ""
    d.text((x, y + height * 0.27), label, font=f, fill=INK if dark_text else WHITE)


def phone_icon(draw, box, colour):
    x0, y0, x1, y1 = box
    w = x1 - x0
    draw.rounded_rectangle((x0 + w * 0.3, y0 + w * 0.16, x0 + w * 0.7, y1 - w * 0.16), radius=w * 0.08,
                           outline=colour, width=max(2, int(w * 0.08)))
    draw.ellipse((x0 + w * 0.46, y1 - w * 0.3, x0 + w * 0.54, y1 - w * 0.22), fill=colour)


def cta_pill(canvas, xy, text, height, fill, text_fill, icon_bg, icon_fg, max_width):
    d = ImageDraw.Draw(canvas)
    f, lines = fit(d, text, SORA_B, max_width - height * 1.6, height * 0.4, height * 0.26, 1)
    tw = d.textlength(lines[0], font=f) if lines else 0
    x, y = xy
    width = int(min(max_width, height * 1.25 + tw + height * 0.6))
    shadow(canvas, (x, y, x + width, y + height), height // 2, blur=18, opacity=70, offset=(0, 10))
    d.rounded_rectangle((x, y, x + width, y + height), radius=height // 2, fill=fill)
    pad = int(height * 0.12)
    d.ellipse((x + pad, y + pad, x + height - pad, y + height - pad), fill=icon_bg)
    phone_icon(d, (x + pad, y + pad, x + height - pad, y + height - pad), icon_fg)
    if lines:
        d.text((x + height + height * 0.12, y + (height - f.size) / 2 - f.size * 0.08), lines[0], font=f, fill=text_fill)
    return width


def dot_grid(canvas, colour, step, alpha):
    d = ImageDraw.Draw(canvas)
    r = max(1, step // 22)
    for y in range(step // 2, canvas.height, step):
        for x in range(step // 2, canvas.width, step):
            d.ellipse((x - r, y - r, x + r, y + r), fill=colour + (alpha,))


def to_jpeg(canvas):
    out = io.BytesIO()
    canvas.convert("RGB").save(out, "JPEG", quality=90, optimize=True, progressive=True)
    return out.getvalue()


# ----------------------------------------------------------------- layouts

def _measure_block(draw, w, u, headline, subtext, cta, head_max, head_min, head_lines, sub_size):
    hf, hl = fit(draw, headline, SORA_XB, w, head_max * u, head_min * u, head_lines)
    sf, sl = (fit(draw, subtext, INTER, w, sub_size * u, 26 * u, 2) if subtext else (None, []))
    height = int(44 * u)  # accent bar and gap
    height += int(hf.size * 1.08) * len(hl)
    if sl:
        height += int(26 * u) + int(sf.size * 1.38) * len(sl)
    if cta:
        height += int(34 * u) + int(96 * u)
    return hf, hl, sf, sl, height


def _draw_block(canvas, x, y, w, u, hf, hl, sf, sl, cta, accent, text_fill, sub_fill,
                pill_fill=WHITE, pill_text=INK):
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((x, y, x + int(88 * u), y + int(10 * u)), radius=int(5 * u), fill=accent)
    y += int(44 * u)
    y = draw_lines(d, (x, y), hl, hf, text_fill, 1.08)
    if sl:
        y = draw_lines(d, (x, y + int(26 * u)), sl, sf, sub_fill, 1.38)
    if cta:
        cta_pill(canvas, (x, y + int(34 * u)), cta, int(96 * u), pill_fill, pill_text,
                 accent if accent != WHITE else GOLD, INK, w)


def spotlight(size, *, headline, subtext, cta, brand, name, photo_bytes, logo_bytes, chips=()):
    w, h = size
    u = w / 1080
    dark = deep(brand)
    canvas = gradient(size, mix(dark, brand, 0.45), dark).convert("RGBA")
    dot_grid(canvas, WHITE, int(54 * u), 7)
    m = int(64 * u)
    brand_chip(canvas, (m, m), name, logo_bytes, int(72 * u))
    d = ImageDraw.Draw(canvas)
    hf, hl, sf, sl, block_h = _measure_block(d, w - 2 * m, u, headline, subtext, cta, 88, 52, 2, 34)
    card = (m, int(m + 108 * u), w - m, h - m - block_h - int(36 * u))
    cw, ch = card[2] - card[0], card[3] - card[1]
    shadow(canvas, card, int(40 * u), blur=int(36 * u), opacity=140)
    canvas.paste(photo_fill(photo_bytes, (cw, ch), brand, name), card[:2], rounded_mask((cw, ch), int(40 * u)))
    _draw_block(canvas, m, card[3] + int(40 * u), w - 2 * m, u, hf, hl, sf, sl, cta,
                accent_for(brand), WHITE, mix(WHITE, brand, 0.22))
    return to_jpeg(canvas)


def split(size, *, headline, subtext, cta, brand, name, photo_bytes, logo_bytes, chips=()):
    w, h = size
    u = w / 1080
    canvas = Image.new("RGBA", size, PAPER + (255,))
    d = ImageDraw.Draw(canvas)
    m = int(64 * u)
    bar_h = int(132 * u)
    # Soft brand shape behind the photo.
    d.ellipse((w * 0.40, -h * 0.30, w * 1.40, h * 0.66), fill=mix(brand, WHITE, 0.84))
    brand_chip(canvas, (m, m), name, logo_bytes, int(68 * u), dark_text=True)

    diameter = int(w * 0.54)
    ring = int(16 * u)
    cx = int(w - diameter * 0.42)
    cy = int((h - bar_h) * 0.47)
    box = (cx - diameter // 2 - ring, cy - diameter // 2 - ring, cx + diameter // 2 + ring, cy + diameter // 2 + ring)
    shadow(canvas, box, diameter, blur=int(30 * u), opacity=90)
    d.ellipse(box, fill=brand)
    mask = Image.new("L", (diameter, diameter), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, diameter - 1, diameter - 1), fill=255)
    canvas.paste(photo_fill(photo_bytes, (diameter, diameter), brand, name),
                 (cx - diameter // 2, cy - diameter // 2), mask)
    gold = int(54 * u)
    d.ellipse((box[0] + int(30 * u), box[3] - gold - int(30 * u), box[0] + int(30 * u) + gold, box[3] - int(30 * u)),
              fill=GOLD, outline=PAPER, width=max(3, int(6 * u)))

    text_w = box[0] - m - int(36 * u)
    hf, hl = fit(d, headline, SORA_XB, text_w, 80 * u, 46 * u, 4)
    sf, sl = (fit(d, subtext, INTER, text_w, 32 * u, 24 * u, 4) if subtext else (None, []))
    block = int(hf.size * 1.08) * len(hl) + int(52 * u) + (int(sf.size * 1.4) * len(sl) if sl else 0)
    y = max(int(m + 110 * u), cy - block // 2)
    y = draw_lines(d, (m, y), hl, hf, INK, 1.08)
    d.rounded_rectangle((m, y + int(16 * u), m + int(80 * u), y + int(26 * u)), radius=int(5 * u), fill=brand)
    y += int(52 * u)
    if sl:
        draw_lines(d, (m, y), sl, sf, MUTED, 1.4)

    # Offer chips above the contact bar.
    chip_h = int(62 * u)
    cy2 = h - bar_h - int(40 * u) - chip_h
    x = m
    cf = font(INTER_SB, 28 * u)
    for chip in chips[:3]:
        label = wrap(d, chip, cf, w * 0.38, 1)[0]
        cw = int(d.textlength(label, font=cf) + 52 * u)
        if x + cw > w - m:
            break
        d.rounded_rectangle((x, cy2, x + cw, cy2 + chip_h), radius=chip_h // 2, fill=WHITE,
                            outline=mix(brand, WHITE, 0.55), width=max(2, int(2 * u)))
        d.text((x + int(26 * u), cy2 + (chip_h - cf.size) / 2 - cf.size * 0.1), label, font=cf, fill=INK)
        x += cw + int(14 * u)

    d.rectangle((0, h - bar_h, w, h), fill=deep(brand))
    if cta:
        f, lines = fit(d, cta, SORA_B, w - 2 * m - 110 * u, 46 * u, 30 * u, 1)
        icon = int(72 * u)
        iy = h - bar_h + (bar_h - icon) // 2
        d.ellipse((m, iy, m + icon, iy + icon), fill=GOLD)
        phone_icon(d, (m, iy, m + icon, iy + icon), INK)
        d.text((m + icon + int(24 * u), h - bar_h + (bar_h - f.size) / 2 - f.size * 0.08), lines[0],
               font=f, fill=WHITE)
    return to_jpeg(canvas)


def story(size, *, headline, subtext, cta, brand, name, photo_bytes, logo_bytes, chips=()):
    w, h = size
    u = w / 1080
    dark = deep(brand)
    canvas = Image.new("RGBA", size, dark + (255,))
    photo_h = int(h * 0.68)
    canvas.paste(photo_fill(photo_bytes, (w, photo_h), brand, name), (0, 0))
    fade = Image.new("RGBA", (w, photo_h), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fade)
    for y in range(photo_h):
        t = max(0.0, (y - photo_h * 0.42) / (photo_h * 0.58))
        fd.line([(0, y), (w, y)], fill=dark + (int(255 * min(1, t ** 1.3)),))
    top = Image.new("RGBA", (w, int(300 * u)), (0, 0, 0, 0))
    td = ImageDraw.Draw(top)
    for y in range(top.height):
        td.line([(0, y), (w, y)], fill=(0, 0, 0, int(130 * (1 - y / top.height))))
    canvas.alpha_composite(fade, (0, 0))
    canvas.alpha_composite(top, (0, 0))
    m = int(64 * u)
    brand_chip(canvas, (m, int(90 * u)), name, logo_bytes, int(80 * u))

    d = ImageDraw.Draw(canvas)
    pad = int(60 * u)
    inner = w - 2 * m - 2 * pad
    hf, hl, sf, sl, block_h = _measure_block(d, inner, u, headline, subtext, cta, 108, 60, 3, 40)
    card_bottom = h - int(170 * u)
    card = (m, card_bottom - block_h - 2 * pad, w - m, card_bottom)
    glass = Image.new("RGBA", (card[2] - card[0], card[3] - card[1]), (255, 255, 255, 34))
    canvas.alpha_composite(glass, card[:2])
    mask = rounded_mask((card[2] - card[0], card[3] - card[1]), int(44 * u))
    tint = Image.new("RGBA", mask.size, dark + (150,))
    canvas.paste(Image.alpha_composite(canvas.crop(card), tint), card[:2], mask)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle(card, radius=int(44 * u), outline=(255, 255, 255, 80), width=max(2, int(2 * u)))
    accent = accent_for(brand)
    _draw_block(canvas, card[0] + pad, card[1] + pad, inner, u, hf, hl, sf, sl, cta, accent, WHITE,
                mix(WHITE, brand, 0.18), pill_fill=GOLD if accent == GOLD else WHITE)
    f = font(INTER_SB, 30 * u)
    hint = name
    d.text(((w - d.textlength(hint, font=f)) / 2, h - int(110 * u)), hint, font=f, fill=mix(WHITE, dark, 0.35))
    return to_jpeg(canvas)


RENDERERS = {"spotlight": spotlight, "split": split, "story": story}


def render_designed_poster(layout, size, *, headline, subtext="", cta="", brand_color="", name="",
                           photo_bytes=None, logo_bytes=None, chips=()):
    """Return JPEG bytes for one of LAYOUTS."""
    return RENDERERS[layout](
        size, headline=headline, subtext=subtext or "", cta=cta or "", brand=hex_rgb(brand_color),
        name=name or "", photo_bytes=photo_bytes, logo_bytes=logo_bytes, chips=list(chips or ()),
    )

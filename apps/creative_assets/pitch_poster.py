"""The premium pitch poster: "this is how your business could look online".

Made for LeadScout's first message to a business. It shows, at a glance:
  - who it is for (their name, what they are, their city),
  - what is being offered (a phone showing a sample website with their name,
    WhatsApp and call buttons and a map),
  - what the website would give them (three plain lines),
  - how to reach them (their own number, the one their customers would use),
  - who made it (JamiiTek, small, at the bottom).

Only facts we were given are drawn: name, category, city and phone. Nothing
about the business itself is invented. 1080x1350 (4:5), the shape WhatsApp and
Instagram show largest. Fonts: Sora and Inter (SIL OFL, fonts/LICENSE-OFL.txt).
"""

import io
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .posters import hex_to_rgb, readable_text_color

FONT_DIR = Path(__file__).resolve().parent / "fonts"
SORA_XB = FONT_DIR / "Sora-ExtraBold.ttf"
SORA_B = FONT_DIR / "Sora-Bold.ttf"
INTER = FONT_DIR / "Inter-Regular.ttf"
INTER_SB = FONT_DIR / "Inter-SemiBold.ttf"

W, H = 1080, 1350
NAVY_TOP = (11, 21, 48)
NAVY_BOTTOM = (20, 33, 74)
GOLD = (245, 183, 49)
WHITE = (255, 255, 255)
SOFT = (196, 205, 228)
WHATSAPP = (37, 211, 102)

BENEFITS = (
    "Tovuti yenye jina lenu",
    "Kitufe cha WhatsApp na simu",
    "Ramani ya kuwafikia",
)


def _font(path, size):
    return ImageFont.truetype(str(path), size)


def _wrap(draw, text, font, width, max_lines):
    words, lines, line = text.split(), [], ""
    for word in words:
        test = f"{line} {word}".strip()
        if draw.textlength(test, font=font) <= width:
            line = test
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while lines[-1] and draw.textlength(lines[-1] + "…", font=font) > width:
            lines[-1] = lines[-1][:-1]
        lines[-1] = lines[-1].rstrip() + "…"
    return lines


def _fit(draw, text, path, width, start, smallest, max_lines):
    size = start
    while size > smallest:
        font = _font(path, size)
        lines = _wrap(draw, text, font, width, max_lines + 1)
        if len(lines) <= max_lines:
            return font, lines
        size -= 4
    font = _font(path, smallest)
    return font, _wrap(draw, text, font, width, max_lines)


def _background(accent):
    img = Image.new("RGB", (W, H), NAVY_TOP)
    px = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        px.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(NAVY_TOP, NAVY_BOTTOM)))
    # Soft glows: the business's colour top right, gold bottom left.
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((W - 520, -260, W + 300, 520), fill=accent)
    g.ellipse((-360, H - 420, 380, H + 300), fill=(120, 86, 10))
    glow = glow.filter(ImageFilter.GaussianBlur(170))
    img = Image.blend(img, Image.composite(glow, img, glow.convert("L")), 0.55)
    # Fine dot grid for texture.
    d = ImageDraw.Draw(img)
    for y in range(40, H, 36):
        for x in range(40, W, 36):
            d.point((x, y), fill=(44, 58, 104))
    return img


def _shadow(img, box, radius, blur=40, offset=(0, 24), alpha=150):
    layer = Image.new("L", img.size, 0)
    x0, y0, x1, y1 = box
    ImageDraw.Draw(layer).rounded_rectangle(
        (x0 + offset[0], y0 + offset[1], x1 + offset[0], y1 + offset[1]), radius=radius, fill=alpha)
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    img.paste(Image.new("RGB", img.size, (2, 6, 18)), (0, 0), layer)


def _phone(img, accent, name, kind_line, phone):
    """A phone showing the sample website."""
    x0, y0, w, h = 590, 470, 400, 790
    x1, y1 = x0 + w, y0 + h
    _shadow(img, (x0, y0, x1, y1), 64)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, y0, x1, y1), radius=64, fill=(8, 10, 18))
    d.rounded_rectangle((x0 + 3, y0 + 3, x1 - 3, y1 - 3), radius=61, outline=(70, 78, 104), width=2)
    sx0, sy0, sx1, sy1 = x0 + 16, y0 + 16, x1 - 16, y1 - 16
    screen = Image.new("RGB", (sx1 - sx0, sy1 - sy0), (246, 247, 251))
    s = ImageDraw.Draw(screen)
    sw, sh = screen.size

    # Hero in the business colour.
    hero_h = 300
    for yy in range(hero_h):
        t = yy / hero_h
        c = tuple(int(a * (1 - 0.35 * t)) for a in accent)
        s.line([(0, yy), (sw, yy)], fill=c)
    s.ellipse((sw - 170, -90, sw + 90, 170), fill=tuple(min(255, int(a * 1.15) + 20) for a in accent))
    on_accent = readable_text_color(accent)
    # Browser bar.
    s.rounded_rectangle((18, 52, sw - 18, 92), radius=20, fill=(255, 255, 255))
    s.ellipse((32, 64, 48, 80), fill=(52, 199, 89))
    words = ["".join(ch for ch in w.lower() if ch.isalnum()) for w in name.split()]
    host = "".join(w for w in words[:2] if w)[:16] + ".co.tz"
    s.text((58, 61), host, font=_font(INTER_SB, 18), fill=(70, 78, 98))
    # Name on the hero.
    hf, hl = _fit(s, name, SORA_XB, sw - 48, 38, 24, 2)
    yy = 122
    for line in hl:
        s.text((24, yy), line, font=hf, fill=on_accent)
        yy += int(hf.size * 1.12)
    s.text((24, yy + 6), kind_line, font=_font(INTER, 19), fill=on_accent)

    # Buttons.
    by = hero_h + 26
    s.rounded_rectangle((20, by, sw - 20, by + 62), radius=31, fill=WHATSAPP)
    s.text((sw / 2, by + 31), "WhatsApp", font=_font(SORA_B, 24), fill=WHITE, anchor="mm")
    by += 78
    s.rounded_rectangle((20, by, sw - 20, by + 62), radius=31, outline=accent, width=3, fill=WHITE)
    s.text((sw / 2, by + 31), "Piga simu", font=_font(SORA_B, 24), fill=accent, anchor="mm")

    # Map card, drawn on its own tile so nothing spills past the corners.
    my = by + 84
    mw, mh = sw - 40, 150
    tile = Image.new("RGB", (mw, mh), (226, 233, 243))
    t = ImageDraw.Draw(tile)
    for i in range(-mh, mw, 46):
        t.line([(i, 0), (i + mh // 2, mh)], fill=(208, 218, 232), width=6)
    t.line([(0, 98), (mw, 70)], fill=(255, 255, 255), width=12)
    t.line([(mw * 0.62, 0), (mw * 0.55, mh)], fill=(255, 255, 255), width=9)
    tmask = Image.new("L", (mw, mh), 0)
    ImageDraw.Draw(tmask).rounded_rectangle((0, 0, mw, mh), radius=22, fill=255)
    screen.paste(tile, (20, my), tmask)
    cx, cy = sw // 2, my + 66
    s.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=(229, 57, 53))
    s.polygon([(cx - 16, cy + 10), (cx + 16, cy + 10), (cx, cy + 40)], fill=(229, 57, 53))
    s.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=WHITE)

    # Rows standing in for content.
    ry = my + 172
    for width in (sw - 60, sw - 120):
        s.rounded_rectangle((20, ry, 20 + width, ry + 16), radius=8, fill=(214, 220, 232))
        ry += 30

    mask = Image.new("L", screen.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, sw, sh), radius=50, fill=255)
    img.paste(screen, (sx0, sy0), mask)
    # Notch.
    d.rounded_rectangle((x0 + w / 2 - 60, y0 + 26, x0 + w / 2 + 60, y0 + 52), radius=13, fill=(8, 10, 18))


def _chat_icon(d, x, y, size):
    """WhatsApp-green circle with a white speech bubble."""
    d.ellipse((x, y, x + size, y + size), fill=WHATSAPP)
    b = size * 0.24
    d.rounded_rectangle((x + b, y + b, x + size - b, y + size - b * 1.25), radius=size * 0.12, fill=WHITE)
    d.polygon([(x + b * 1.3, y + size - b * 1.35), (x + b * 1.1, y + size - b * 0.55),
               (x + b * 2.1, y + size - b * 1.35)], fill=WHITE)


def _check(d, x, y, size, color):
    d.ellipse((x, y, x + size, y + size), fill=color)
    w = max(3, size // 9)
    d.line([(x + size * 0.27, y + size * 0.52), (x + size * 0.44, y + size * 0.69),
            (x + size * 0.74, y + size * 0.34)], fill=NAVY_TOP, width=w, joint="curve")


def render_pitch_poster(*, business_name, category_label="", city="", phone="",
                        accent="#2E5BFF"):
    """Return the poster as JPEG bytes."""
    accent_rgb = hex_to_rgb(accent)
    img = _background(accent_rgb)
    d = ImageDraw.Draw(img)
    margin = 72

    # Top: small brand line and the business chip.
    d.text((margin, 64), "JAMIITEK", font=_font(SORA_XB, 22), fill=GOLD)
    d.text((margin + 128, 66), "·  Mfano wa bure", font=_font(INTER_SB, 21), fill=SOFT)
    chip = " · ".join(p for p in (category_label.upper(), city.upper()) if p)
    if chip:
        cf = _font(INTER_SB, 22)
        cw = d.textlength(chip, font=cf) + 44
        d.rounded_rectangle((margin, 128, margin + cw, 174), radius=23,
                            fill=(255, 255, 255, 0), outline=GOLD, width=2)
        d.text((margin + 22, 151), chip, font=cf, fill=GOLD, anchor="lm")

    # Name, big.
    nf, nl = _fit(d, business_name, SORA_XB, W - 2 * margin, 96, 56, 3)
    y = 214
    for line in nl:
        d.text((margin, y), line, font=nf, fill=WHITE)
        y += int(nf.size * 1.08)

    # The promise.
    y += 18
    pf = _font(SORA_B, 40)
    for line in _wrap(d, "Sasa mtandaoni. Wateja wawapate Google, wawafikie WhatsApp.",
                      pf, 470, 4):
        d.text((margin, y), line, font=pf, fill=(255, 214, 120))
        y += 52

    # Benefits.
    y = max(y + 40, 780)
    bf = _font(INTER_SB, 30)
    for text in BENEFITS:
        _check(d, margin, y + 2, 36, GOLD)
        lines = _wrap(d, text, bf, 420, 2)
        for i, line in enumerate(lines):
            d.text((margin + 54, y + i * 38), line, font=bf, fill=WHITE)
        y += 38 * len(lines) + 34

    kind_line = " · ".join(p for p in (category_label, city) if p) or "Karibu"
    _phone(img, accent_rgb, business_name, kind_line, phone)
    d = ImageDraw.Draw(img)

    # Bottom card: their number.
    card = (margin, H - 196, 560, H - 92)
    _shadow(img, card, 26, blur=24, offset=(0, 12), alpha=120)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(card, radius=26, fill=WHITE)
    _chat_icon(d, card[0] + 24, card[1] + 28, 48)
    if phone:
        d.text((card[0] + 90, card[1] + 22), "Piga au WhatsApp", font=_font(INTER_SB, 20),
               fill=(96, 104, 128))
        d.text((card[0] + 90, card[1] + 50), phone, font=_font(SORA_B, 32), fill=NAVY_TOP)
    else:
        d.text((card[0] + 90, card[1] + 52), "Wasiliana nasi leo", font=_font(SORA_B, 30),
               fill=NAVY_TOP, anchor="lm")

    # Footer.
    d.text((margin, H - 56), "Mfano huu umeandaliwa bure na JamiiTek  ·  jamiitek.com",
           font=_font(INTER, 22), fill=SOFT)

    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=92, optimize=True, progressive=True)
    return buffer.getvalue()

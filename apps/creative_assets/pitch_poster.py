"""The premium pitch poster: "this is how your business could look online".

Made for LeadScout's first message to a business. The centre of the poster is
a laptop and a phone showing a full, modern website with the business's own
name, city and number: a navigation bar, a hero with call-to-action buttons,
a map card, a services row and a contact strip. Around it sit the name, one
promise, their number and a small JamiiTek credit.

Only facts we were given are drawn: name, category, city and phone. The website
shows features a site would have (buttons, map, sections), never claims about
the business (no ratings, prices or opening hours). 1080x1350 (4:5), the shape
WhatsApp and Instagram show largest. The website screens are drawn at twice
their size and scaled down so small text stays sharp. Fonts: Sora and Inter
(SIL OFL, fonts/LICENSE-OFL.txt).
"""

import io
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .posters import hex_to_rgb

FONT_DIR = Path(__file__).resolve().parent / "fonts"
SORA_XB = FONT_DIR / "Sora-ExtraBold.ttf"
SORA_B = FONT_DIR / "Sora-Bold.ttf"
INTER = FONT_DIR / "Inter-Regular.ttf"
INTER_SB = FONT_DIR / "Inter-SemiBold.ttf"

W, H = 1080, 1350
NAVY_TOP = (8, 15, 36)
NAVY_BOTTOM = (17, 28, 64)
GOLD = (245, 183, 49)
GOLD_SOFT = (255, 214, 120)
WHITE = (255, 255, 255)
SOFT = (190, 200, 226)
INK = (17, 24, 39)
GREY = (107, 114, 128)
LINE = (229, 231, 235)
PAPER = (248, 250, 252)
WHATSAPP = (37, 211, 102)
PIN = (229, 57, 53)

# What the website's main button offers, by the words in the category label.
CTA_BY_WORD = (
    (("wageni", "hoteli", "lodge", "hosteli", "apartment", "malazi"), "Weka chumba"),
    (("mgahawa", "cafe", "chakula", "baa", "ice cream"), "Agiza sasa"),
    (("kliniki", "daktari", "hospitali", "afya", "dawa", "meno"), "Panga miadi"),
    (("shule", "chuo"), "Jiunge nasi"),
    (("duka",), "Tazama bidhaa"),
    (("fundi",), "Omba huduma"),
)
SECTIONS = (
    ("Huduma zetu", "star"),
    ("Mahali tulipo", "pin"),
    ("Wasiliana nasi", "chat"),
)
MENU = ("Nyumbani", "Huduma", "Kuhusu", "Mawasiliano")


def _font(path, size):
    return ImageFont.truetype(str(path), int(size))


def _mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def _darker(c, t):
    return _mix(c, (0, 0, 0), t)


def _lighter(c, t):
    return _mix(c, (255, 255, 255), t)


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
        size -= 2
    font = _font(path, smallest)
    return font, _wrap(draw, text, font, width, max_lines)


def cta_for(category_label):
    label = (category_label or "").lower()
    for words, cta in CTA_BY_WORD:
        if any(w in label for w in words):
            return cta
    return "Wasiliana nasi"


def sample_host(name):
    words = ["".join(ch for ch in w.lower() if ch.isalnum()) for w in name.split()]
    return ("".join(w for w in words[:2] if w)[:18] or "biashara") + ".co.tz"


def _initials(name):
    letters = [w[0] for w in name.split() if w and w[0].isalnum()]
    return ("".join(letters[:2]) or "B").upper()


def _gradient(size, top, bottom, horizontal=False):
    w, h = size
    img = Image.new("RGB", size, top)
    d = ImageDraw.Draw(img)
    steps = w if horizontal else h
    for i in range(steps):
        c = _mix(top, bottom, i / max(1, steps - 1))
        if horizontal:
            d.line([(i, 0), (i, h)], fill=c)
        else:
            d.line([(0, i), (w, i)], fill=c)
    return img


def _rounded_paste(base, tile, xy, radius):
    mask = Image.new("L", tile.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, tile.size[0] - 1, tile.size[1] - 1),
                                           radius=radius, fill=255)
    base.paste(tile, (int(xy[0]), int(xy[1])), mask)


def _shadow(img, box, radius, blur=40, offset=(0, 24), alpha=150, color=(0, 3, 12)):
    layer = Image.new("L", img.size, 0)
    x0, y0, x1, y1 = box
    ImageDraw.Draw(layer).rounded_rectangle(
        (x0 + offset[0], y0 + offset[1], x1 + offset[0], y1 + offset[1]), radius=radius, fill=alpha)
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    img.paste(Image.new("RGB", img.size, color), (0, 0), layer)


# --- small icons -------------------------------------------------------------

def _icon(d, kind, cx, cy, r, color, bg=WHITE):
    if kind == "pin":
        d.ellipse((cx - r * 0.62, cy - r, cx + r * 0.62, cy + r * 0.24), fill=color)
        d.polygon([(cx - r * 0.5, cy - r * 0.1), (cx + r * 0.5, cy - r * 0.1), (cx, cy + r)],
                  fill=color)
        d.ellipse((cx - r * 0.24, cy - r * 0.62, cx + r * 0.24, cy - r * 0.14), fill=bg)
    elif kind == "chat":
        d.rounded_rectangle((cx - r, cy - r * 0.8, cx + r, cy + r * 0.5), radius=r * 0.35,
                            fill=color)
        d.polygon([(cx - r * 0.6, cy + r * 0.4), (cx - r * 0.75, cy + r),
                   (cx - r * 0.05, cy + r * 0.4)], fill=color)
        for k in (-0.45, 0, 0.45):
            d.ellipse((cx + r * k - r * 0.12, cy - r * 0.27, cx + r * k + r * 0.12,
                       cy - r * 0.03), fill=bg)
    elif kind == "phone":
        d.rounded_rectangle((cx - r * 0.55, cy - r, cx + r * 0.55, cy + r), radius=r * 0.22,
                            fill=color)
        d.rounded_rectangle((cx - r * 0.38, cy - r * 0.75, cx + r * 0.38, cy + r * 0.55),
                            radius=r * 0.08, fill=bg)
    else:  # star
        pts = []
        for i in range(10):
            ang = math.pi / 2 + i * math.pi / 5
            rad = r if i % 2 == 0 else r * 0.45
            pts.append((cx + rad * math.cos(ang), cy - rad * math.sin(ang)))
        d.polygon(pts, fill=color)


def _whatsapp_mark(d, cx, cy, r):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=WHITE, width=max(2, int(r * 0.2)))
    d.polygon([(cx - r * 0.75, cy + r * 0.55), (cx - r * 1.05, cy + r * 1.05),
               (cx - r * 0.35, cy + r * 0.85)], fill=WHITE)
    _icon(d, "phone", cx, cy, r * 0.5, WHITE, bg=WHATSAPP)


def _check(d, x, y, size, color, tick=NAVY_TOP):
    d.ellipse((x, y, x + size, y + size), fill=color)
    w = max(3, size // 8)
    d.line([(x + size * 0.27, y + size * 0.52), (x + size * 0.44, y + size * 0.69),
            (x + size * 0.74, y + size * 0.34)], fill=tick, width=w, joint="curve")


# --- the website itself ---------------------------------------------------

def _hero_art(size, accent):
    """A photo-like hero: deep colour, soft light, gentle depth. No real photo."""
    w, h = size
    art = _gradient(size, _darker(accent, 0.55), _darker(accent, 0.15), horizontal=True)
    glow = Image.new("RGB", size, (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((w * 0.48, -h * 0.4, w * 1.15, h * 0.85), fill=_lighter(accent, 0.25))
    g.ellipse((w * 0.62, h * 0.35, w * 1.05, h * 1.3), fill=_lighter(accent, 0.45))
    g.ellipse((-w * 0.2, h * 0.55, w * 0.35, h * 1.5), fill=_darker(accent, 0.2))
    glow = glow.filter(ImageFilter.GaussianBlur(h * 0.18))
    art = Image.composite(glow, art, glow.convert("L"))
    bokeh = Image.new("RGB", size, (0, 0, 0))
    b = ImageDraw.Draw(bokeh)
    for fx, fy, fr in ((0.7, 0.2, 0.05), (0.82, 0.55, 0.035), (0.9, 0.3, 0.025),
                       (0.62, 0.7, 0.03), (0.95, 0.75, 0.045), (0.55, 0.35, 0.02)):
        rr = h * fr * 2
        b.ellipse((w * fx - rr, h * fy - rr, w * fx + rr, h * fy + rr),
                  fill=_lighter(accent, 0.7))
    bokeh = bokeh.filter(ImageFilter.GaussianBlur(h * 0.012))
    art = Image.blend(art, Image.composite(bokeh, art, bokeh.convert("L")), 0.5)
    # Darken the left so white text reads.
    mask = Image.linear_gradient("L").rotate(90).resize(size).point(lambda v: int(v * 0.6))
    art = Image.composite(Image.new("RGB", size, (0, 0, 0)), art, mask)
    return art


def _map_tile(size):
    w, h = size
    tile = Image.new("RGB", size, (232, 238, 246))
    t = ImageDraw.Draw(tile)
    t.polygon([(0, h * 0.7), (w * 0.35, h * 0.55), (w * 0.4, h), (0, h)], fill=(214, 234, 214))
    t.ellipse((w * 0.68, -h * 0.2, w * 1.2, h * 0.35), fill=(204, 226, 245))
    for i in range(-h, w, max(20, int(w * 0.16))):
        t.line([(i, 0), (i + h * 0.5, h)], fill=(220, 228, 239), width=max(2, w // 90))
    t.line([(0, h * 0.62), (w, h * 0.42)], fill=WHITE, width=max(6, w // 26))
    t.line([(w * 0.58, 0), (w * 0.5, h)], fill=WHITE, width=max(5, w // 34))
    t.line([(w * 0.58, 0), (w * 0.5, h)], fill=(250, 214, 120), width=max(2, w // 120))
    _icon(t, "pin", w * 0.53, h * 0.41, h * 0.16, PIN)
    return tile


def _desktop_site(name, kind_line, city, accent, cta):
    """The site at 1740x1080 (shown at about half that size on the laptop)."""
    sw, sh = 1740, 1080
    site = Image.new("RGB", (sw, sh), PAPER)
    s = ImageDraw.Draw(site)

    # Browser bar.
    s.rectangle((0, 0, sw, 76), fill=(232, 235, 241))
    for i, c in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):
        s.ellipse((28 + i * 34, 26, 50 + i * 34, 48), fill=c)
    s.rounded_rectangle((200, 16, sw - 200, 60), radius=22, fill=WHITE)
    lx = 232
    s.rounded_rectangle((lx, 34, lx + 18, 50), radius=3, fill=(22, 163, 74))
    s.arc((lx + 2, 24, lx + 16, 40), 180, 360, fill=(22, 163, 74), width=3)
    s.text((lx + 32, 38), sample_host(name), font=_font(INTER_SB, 24), fill=(55, 65, 81),
           anchor="lm")

    # Navigation.
    ny = 76
    s.rectangle((0, ny, sw, ny + 108), fill=WHITE)
    s.line([(0, ny + 108), (sw, ny + 108)], fill=LINE, width=2)
    s.rounded_rectangle((64, ny + 24, 124, ny + 84), radius=16, fill=accent)
    s.text((94, ny + 54), _initials(name), font=_font(SORA_XB, 26), fill=WHITE, anchor="mm")
    lf, ll = _fit(s, name, SORA_B, 480, 30, 20, 1)
    s.text((142, ny + 54), ll[0], font=lf, fill=INK, anchor="lm")
    mf = _font(INTER_SB, 24)
    x = sw - 300 - sum(s.textlength(i, font=mf) + 46 for i in MENU)
    for i, item in enumerate(MENU):
        tw = s.textlength(item, font=mf)
        s.text((x, ny + 54), item, font=mf, fill=accent if i == 0 else (75, 85, 99),
               anchor="lm")
        if i == 0:
            s.line([(x, ny + 80), (x + tw, ny + 80)], fill=accent, width=4)
        x += tw + 46
    s.rounded_rectangle((sw - 270, ny + 26, sw - 64, ny + 82), radius=28, fill=accent)
    s.text((sw - 167, ny + 54), cta, font=_font(SORA_B, 22), fill=WHITE, anchor="mm")

    # Hero.
    hy, hh = ny + 110, 560
    site.paste(_hero_art((sw, hh), accent), (0, hy))
    s = ImageDraw.Draw(site)
    eyebrow = "KARIBU" + (f" · {city.upper()}" if city else "")
    ef = _font(INTER_SB, 24)
    ew = s.textlength(eyebrow, font=ef) + 44
    s.rounded_rectangle((90, hy + 70, 90 + ew, hy + 116), radius=23,
                        fill=_darker(accent, 0.35), outline=_lighter(accent, 0.5), width=2)
    s.text((112, hy + 93), eyebrow, font=ef, fill=WHITE, anchor="lm")
    hf, hl = _fit(s, name, SORA_XB, 860, 92, 52, 2)
    y = hy + 140
    for line in hl:
        s.text((88, y), line, font=hf, fill=WHITE)
        y += int(hf.size * 1.1)
    s.text((90, y + 14), kind_line, font=_font(INTER, 30), fill=(229, 231, 235))
    s.text((90, y + 58), "Tupate kwa urahisi, tuwasiliane kwa WhatsApp.",
           font=_font(INTER, 30), fill=(229, 231, 235))
    by = min(y + 124, hy + hh - 100)
    s.rounded_rectangle((90, by, 380, by + 72), radius=36, fill=WHATSAPP)
    s.text((235, by + 36), "WhatsApp", font=_font(SORA_B, 28), fill=WHITE, anchor="mm")
    s.rounded_rectangle((404, by, 694, by + 72), radius=36, outline=WHITE, width=3)
    s.text((549, by + 36), cta, font=_font(SORA_B, 28), fill=WHITE, anchor="mm")

    # Floating map card on the hero.
    cx0, cy0, cw, ch = sw - 620, hy + 70, 520, 420
    card = Image.new("RGB", (cw, ch), WHITE)
    c = ImageDraw.Draw(card)
    _rounded_paste(card, _map_tile((cw - 40, 250)), (20, 20), 18)
    c = ImageDraw.Draw(card)
    c.text((28, 300), "Mahali tulipo", font=_font(SORA_B, 30), fill=INK)
    c.text((28, 346), city or "Tanzania", font=_font(INTER, 26), fill=GREY)
    c.rounded_rectangle((cw - 200, 312, cw - 28, 372), radius=30, fill=accent)
    c.text((cw - 114, 342), "Njia", font=_font(SORA_B, 24), fill=WHITE, anchor="mm")
    _shadow(site, (cx0, cy0, cx0 + cw, cy0 + ch), 28, blur=30, offset=(0, 18), alpha=130)
    _rounded_paste(site, card, (cx0, cy0), 28)
    s = ImageDraw.Draw(site)

    # Services row.
    ry = hy + hh + 50
    s.text((sw / 2, ry), "Kila kitu mteja anahitaji, sehemu moja", font=_font(SORA_B, 38),
           fill=INK, anchor="mt")
    cw3, gap = 500, 40
    x = (sw - (3 * cw3 + 2 * gap)) / 2
    tint = _lighter(accent, 0.85)
    for title, icon in SECTIONS:
        s.rounded_rectangle((x, ry + 80, x + cw3, ry + 290), radius=24, fill=WHITE,
                            outline=LINE, width=2)
        s.rounded_rectangle((x + 32, ry + 112, x + 104, ry + 184), radius=20, fill=tint)
        _icon(s, icon, x + 68, ry + 148, 20, accent, bg=tint)
        s.text((x + 128, ry + 128), title, font=_font(SORA_B, 30), fill=INK)
        s.rounded_rectangle((x + 32, ry + 214, x + cw3 - 60, ry + 230), radius=8,
                            fill=(229, 231, 235))
        s.rounded_rectangle((x + 32, ry + 246, x + cw3 - 150, ry + 262), radius=8,
                            fill=(237, 239, 242))
        x += cw3 + gap
    return site


def _mobile_site(name, kind_line, phone, accent, cta):
    """The site on a phone at 600x1240 (shown at about a third of that)."""
    sw, sh = 600, 1240
    site = Image.new("RGB", (sw, sh), PAPER)
    s = ImageDraw.Draw(site)
    s.rectangle((0, 0, sw, 200), fill=WHITE)
    s.text((48, 56), "9:41", font=_font(SORA_B, 26), fill=INK, anchor="lm")
    for i in range(4):
        s.rectangle((sw - 140 + i * 12, 64 - i * 6, sw - 132 + i * 12, 68), fill=INK)
    s.rounded_rectangle((sw - 80, 48, sw - 40, 66), radius=5, outline=INK, width=3)
    s.rounded_rectangle((36, 108, 92, 164), radius=14, fill=accent)
    s.text((64, 136), _initials(name), font=_font(SORA_XB, 22), fill=WHITE, anchor="mm")
    lf, ll = _fit(s, name, SORA_B, 380, 26, 18, 1)
    s.text((108, 136), ll[0], font=lf, fill=INK, anchor="lm")
    for k in range(3):
        s.rounded_rectangle((sw - 82, 118 + k * 16, sw - 40, 124 + k * 16), radius=3, fill=INK)
    hh = 470
    site.paste(_hero_art((sw, hh), accent), (0, 200))
    s = ImageDraw.Draw(site)
    hf, hl = _fit(s, name, SORA_XB, sw - 80, 58, 34, 3)
    y = 250
    for line in hl:
        s.text((40, y), line, font=hf, fill=WHITE)
        y += int(hf.size * 1.12)
    kf = _font(INTER, 26)
    for line in _wrap(s, kind_line, kf, sw - 80, 2):
        s.text((40, y + 10), line, font=kf, fill=(229, 231, 235))
        y += 34
    by = max(y + 34, 200 + hh - 196)
    s.rounded_rectangle((40, by, sw - 40, by + 72), radius=36, fill=WHATSAPP)
    s.text((sw / 2, by + 36), "WhatsApp", font=_font(SORA_B, 28), fill=WHITE, anchor="mm")
    s.rounded_rectangle((40, by + 88, sw - 40, by + 160), radius=36, outline=WHITE, width=3)
    s.text((sw / 2, by + 124), cta, font=_font(SORA_B, 28), fill=WHITE, anchor="mm")
    _rounded_paste(site, _map_tile((sw - 80, 230)), (40, 200 + hh + 36), 24)
    s = ImageDraw.Draw(site)
    y = 200 + hh + 290
    tint = _lighter(accent, 0.85)
    s.rounded_rectangle((40, y, sw - 40, y + 110), radius=24, fill=WHITE, outline=LINE, width=2)
    s.ellipse((64, y + 25, 124, y + 85), fill=tint)
    _icon(s, "phone", 94, y + 55, 18, accent, bg=tint)
    s.text((146, y + 30), "Piga simu", font=_font(INTER_SB, 22), fill=GREY)
    s.text((146, y + 60), phone or "Wasiliana nasi", font=_font(SORA_B, 28), fill=INK)
    y += 136
    tw = (sw - 80 - 2 * 20) / 3
    for i, (title, icon) in enumerate(SECTIONS):
        x = 40 + i * (tw + 20)
        s.rounded_rectangle((x, y, x + tw, y + 150), radius=22, fill=WHITE, outline=LINE,
                            width=2)
        s.ellipse((x + tw / 2 - 30, y + 20, x + tw / 2 + 30, y + 80), fill=tint)
        _icon(s, icon, x + tw / 2, y + 50, 16, accent, bg=tint)
        s.text((x + tw / 2, y + 112), title.split()[0], font=_font(INTER_SB, 22), fill=INK,
               anchor="mm")
    return site


# --- devices ---------------------------------------------------------------

def _laptop(img, site, box):
    x0, y0, x1, y1 = box
    bezel = 16
    _shadow(img, (x0 - 20, y0, x1 + 20, y1 + 40), 30, blur=50, offset=(0, 40), alpha=170)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=24, fill=(20, 22, 30))
    d.rounded_rectangle((x0 + 2, y0 + 2, x1 - 2, y1 - 2), radius=23, outline=(66, 72, 92),
                        width=2)
    d.ellipse(((x0 + x1) / 2 - 3, y0 + 5, (x0 + x1) / 2 + 3, y0 + 11), fill=(50, 54, 70))
    sw, sh = x1 - x0 - 2 * bezel, y1 - y0 - 2 * bezel
    shown = site.resize((sw, int(site.size[1] * sw / site.size[0])), Image.LANCZOS)
    _rounded_paste(img, shown.crop((0, 0, sw, sh)), (x0 + bezel, y0 + bezel), 6)
    d = ImageDraw.Draw(img)
    bt, bb = y1, y1 + 28
    d.polygon([(x0 - 60, bt), (x1 + 60, bt), (x1 + 34, bb), (x0 - 34, bb)], fill=(170, 177, 192))
    d.rectangle((x0 - 60, bt, x1 + 60, bt + 7), fill=(214, 219, 230))
    cx = (x0 + x1) / 2
    d.rounded_rectangle((cx - 80, bt, cx + 80, bt + 10), radius=5, fill=(146, 152, 168))


def _phone(img, site, box):
    x0, y0, x1, y1 = box
    _shadow(img, box, 44, blur=36, offset=(0, 26), alpha=200)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=44, fill=(10, 12, 18))
    d.rounded_rectangle((x0 + 3, y0 + 3, x1 - 3, y1 - 3), radius=41, outline=(84, 90, 114),
                        width=2)
    sw, sh = x1 - x0 - 20, y1 - y0 - 20
    shown = site.resize((sw, int(site.size[1] * sw / site.size[0])), Image.LANCZOS)
    _rounded_paste(img, shown.crop((0, 0, sw, sh)), (x0 + 10, y0 + 10), 34)
    d = ImageDraw.Draw(img)
    cx = (x0 + x1) / 2
    d.rounded_rectangle((cx - 36, y0 + 18, cx + 36, y0 + 36), radius=9, fill=(10, 12, 18))


# --- the poster ----------------------------------------------------------

def _background(accent):
    img = _gradient((W, H), NAVY_TOP, NAVY_BOTTOM)
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((W - 560, 260, W + 340, 1060), fill=_darker(accent, 0.1))
    g.ellipse((-420, 520, 420, 1300), fill=(90, 64, 8))
    glow = glow.filter(ImageFilter.GaussianBlur(190))
    img = Image.blend(img, Image.composite(glow, img, glow.convert("L")), 0.6)
    d = ImageDraw.Draw(img)
    for y in range(30, H, 34):
        for x in range(30, W, 34):
            d.point((x, y), fill=(34, 46, 88))
    return img


def render_pitch_poster(*, business_name, category_label="", city="", phone="",
                        accent="#2E5BFF"):
    """Return the poster as JPEG bytes."""
    accent_rgb = hex_to_rgb(accent)
    name = (business_name or "Biashara yenu").strip()
    kind_line = " · ".join(p for p in (category_label, city) if p) or "Karibu"
    cta = cta_for(category_label)

    img = _background(accent_rgb)
    d = ImageDraw.Draw(img)
    m = 64

    d.text((m, 58), "JAMIITEK", font=_font(SORA_XB, 22), fill=GOLD)
    d.text((m + 124, 60), "·  Mfano wa tovuti, bure", font=_font(INTER_SB, 21), fill=SOFT)
    if category_label or city:
        chip = " · ".join(p for p in (category_label.upper(), city.upper()) if p)
        cf = _font(INTER_SB, 20)
        cw = d.textlength(chip, font=cf) + 40
        d.rounded_rectangle((W - m - cw, 48, W - m, 90), radius=21, outline=GOLD, width=2)
        d.text((W - m - cw / 2, 69), chip, font=cf, fill=GOLD, anchor="mm")

    nf, nl = _fit(d, name, SORA_XB, W - 2 * m, 84, 50, 2)
    y = 126
    for line in nl:
        d.text((m, y), line, font=nf, fill=WHITE)
        y += int(nf.size * 1.08)
    pf = _font(SORA_B, 34)
    for line in _wrap(d, "Hivi ndivyo tovuti yenu inavyoweza kuonekana mtandaoni.", pf,
                      W - 2 * m, 2):
        d.text((m, y + 8), line, font=pf, fill=GOLD_SOFT)
        y += 44

    top = max(y + 56, 380)
    lap = (70, top, 870, top + 500)
    _laptop(img, _desktop_site(name, kind_line, city, accent_rgb, cta), lap)
    ph = (800, top + 130, 1030, top + 130 + 480)
    _phone(img, _mobile_site(name, kind_line, phone, accent_rgb, cta), ph)
    d = ImageDraw.Draw(img)

    fy = max(lap[3] + 76, ph[3] + 40)
    ff = _font(INTER_SB, 25)
    x = m
    for f in ("Google", "WhatsApp", "Ramani", "Simu na kompyuta"):
        _check(d, x, fy, 30, GOLD)
        d.text((x + 40, fy + 15), f, font=ff, fill=WHITE, anchor="lm")
        x += 40 + d.textlength(f, font=ff) + 34

    card = (m, H - 186, W - m, H - 94)
    _shadow(img, card, 26, blur=24, offset=(0, 12), alpha=110)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(card, radius=26, fill=WHITE)
    d.ellipse((card[0] + 22, card[1] + 18, card[0] + 78, card[1] + 74), fill=WHATSAPP)
    _whatsapp_mark(d, card[0] + 50, card[1] + 46, 17)
    if phone:
        d.text((card[0] + 98, card[1] + 20), "Wateja wenu watawafikia hapa",
               font=_font(INTER_SB, 20), fill=GREY)
        d.text((card[0] + 98, card[1] + 48), phone, font=_font(SORA_B, 30), fill=INK)
    else:
        d.text((card[0] + 98, card[1] + 46), "Wateja watawafikia kwa kubofya mara moja",
               font=_font(SORA_B, 26), fill=INK, anchor="lm")
    d.text((m, H - 56), "Mfano huu umeandaliwa bure na JamiiTek  ·  jamiitek.com",
           font=_font(INTER, 22), fill=SOFT)

    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=92, optimize=True, progressive=True)
    return buffer.getvalue()

"""Drawing the still layers of each scene with Pillow.

Each scene has a background (a photo filling the frame, or a brand-colour
gradient) that FFmpeg slowly zooms, and a transparent text layer drawn on
top: the on-screen text near the top and the caption (the narration text)
at the bottom, each on a dark band so it stays readable over any photo.
"""

import io

from PIL import Image, ImageDraw

from apps.creative_assets.posters import (
    BOLD_FONT,
    REGULAR_FONT,
    photo_or_gradient,
    fit_text,
    hex_to_rgb,
    readable_text_color,
)

BAND_ALPHA = 165  # dark band behind text: white text stays above 4.5:1 on any photo


def background_layer(size, brand_color, photo_bytes=None):
    photo = Image.open(io.BytesIO(photo_bytes)) if photo_bytes else None
    return photo_or_gradient(size, hex_to_rgb(brand_color), photo)


def _band_text(layer, draw, lines, font, line_height, top, margin, fill=(255, 255, 255)):
    width = layer.width
    pad = int(font.size * 0.5)
    block_height = line_height * len(lines)
    draw.rectangle((0, top - pad, width, top + block_height + pad), fill=(0, 0, 0, BAND_ALPHA))
    for i, line in enumerate(lines):
        text_width = draw.textlength(line, font=font)
        draw.text(((width - text_width) / 2, top + i * line_height), line, font=font, fill=fill)


def text_layer(size, on_screen_text="", caption=""):
    """Transparent RGBA layer with the scene's texts."""
    width, height = size
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    short = min(size)
    margin = int(short * 0.07)
    if on_screen_text:
        font, lines = fit_text(draw, on_screen_text, BOLD_FONT, width - 2 * margin,
                                int(short * 0.085), int(short * 0.05), 3)
        line_height = int(font.size * 1.2)
        _band_text(layer, draw, lines, font, line_height, int(height * 0.12), margin)
    if caption:
        font, lines = fit_text(draw, caption, REGULAR_FONT, width - 2 * margin,
                                int(short * 0.05), int(short * 0.032), 3)
        line_height = int(font.size * 1.3)
        top = height - margin - line_height * len(lines)
        _band_text(layer, draw, lines, font, line_height, top, margin)
    return layer


def end_card(size, brand_color, call_to_action="", logo_bytes=None):
    """A closing frame: logo and call to action on the brand colour."""
    width, height = size
    brand = hex_to_rgb(brand_color)
    card = Image.new("RGB", size, brand)
    draw = ImageDraw.Draw(card)
    short = min(size)
    y = height // 2
    if logo_bytes:
        logo = Image.open(io.BytesIO(logo_bytes)).convert("RGBA")
        logo.thumbnail((int(width * 0.5), int(height * 0.22)))
        pad = int(short * 0.025)
        plate = Image.new("RGBA", (logo.width + 2 * pad, logo.height + 2 * pad), (255, 255, 255, 255))
        plate.alpha_composite(logo, (pad, pad))
        top = int(height * 0.5) - plate.height - int(short * 0.04)
        card.paste(plate, ((width - plate.width) // 2, max(int(short * 0.05), top)), plate)
    if call_to_action:
        font, lines = fit_text(draw, call_to_action, BOLD_FONT, width * 0.84,
                                int(short * 0.07), int(short * 0.04), 3)
        line_height = int(font.size * 1.25)
        color = readable_text_color(brand)
        for i, line in enumerate(lines):
            text_width = draw.textlength(line, font=font)
            draw.text(((width - text_width) / 2, y + i * line_height), line, font=font, fill=color)
    return card


# ---------------------------------------------------------------------------
# Designed style (DEC-034): used by the one-click content pack.
# ---------------------------------------------------------------------------

def designed_text_layer(size, on_screen_text="", caption="", *, brand_color="#1b4c8c", name="",
                        logo_bytes=None, index=0, total=1):
    """Transparent overlay: story progress bars, brand chip, and a brand panel with big text."""
    from apps.creative_assets import designs as ds

    width, height = size
    u = width / 1080
    brand = ds.hex_rgb(brand_color)
    dark = ds.deep(brand)
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    m = int(56 * u)

    # Top shade so the bars and the name read on bright photos.
    shade_h = int(height * 0.16)
    for y in range(shade_h):
        draw.line([(0, y), (width, y)], fill=(0, 0, 0, int(110 * (1 - y / shade_h))))
    # Story-style progress bars.
    gap = int(10 * u)
    bar_w = (width - 2 * m - gap * (total - 1)) / max(1, total)
    for i in range(total):
        x0 = m + i * (bar_w + gap)
        draw.rounded_rectangle((x0, int(40 * u), x0 + bar_w, int(48 * u)), radius=int(4 * u),
                               fill=(255, 255, 255, 235 if i <= index else 90))
    ds.brand_chip(layer, (m, int(76 * u)), name, logo_bytes, int(72 * u))

    # Bottom brand panel.
    panel_top = int(height * 0.52)
    for y in range(panel_top, height):
        t = min(1.0, (y - panel_top) / (height * 0.22))
        draw.line([(0, y), (width, y)], fill=dark + (int(235 * t),))
    inner = width - 2 * m
    y = height - int(130 * u)
    blocks = []
    if caption:
        cf, cl = ds.fit(draw, caption, ds.INTER, inner, 40 * u, 30 * u, 3)
        blocks.append((cf, cl, (255, 255, 255, 225), 1.36))
    if on_screen_text:
        hf, hl = ds.fit(draw, on_screen_text, ds.SORA_XB, inner, 96 * u, 58 * u, 3)
        blocks.append((hf, hl, (255, 255, 255, 255), 1.06))
    for fnt, lines, fill, spacing in blocks:  # bottom up
        y -= int(fnt.size * spacing) * len(lines)
        ds.draw_lines(draw, (m, y), lines, fnt, fill, spacing)
        y -= int(26 * u)
    if blocks:
        draw.rounded_rectangle((m, y - int(14 * u), m + int(96 * u), y - int(4 * u)), radius=int(5 * u),
                               fill=ds.accent_for(brand) + (255,))
    return layer


def designed_end_card(size, *, brand_color="#1b4c8c", call_to_action="", name="", logo_bytes=None):
    from apps.creative_assets import designs as ds

    width, height = size
    u = width / 1080
    brand = ds.hex_rgb(brand_color)
    dark = ds.deep(brand)
    card = ds.gradient(size, ds.mix(dark, brand, 0.5), dark).convert("RGBA")
    ds.dot_grid(card, (255, 255, 255), int(54 * u), 9)
    draw = ImageDraw.Draw(card)
    cy = int(height * 0.36)
    logo = ds.logo_image(logo_bytes, (int(width * 0.5), int(height * 0.14)))
    if logo:
        pad = int(34 * u)
        plate = (int((width - logo.width) / 2 - pad), cy - logo.height // 2 - pad,
                 int((width + logo.width) / 2 + pad), cy + logo.height // 2 + pad)
        ds.shadow(card, plate, int(36 * u), blur=int(30 * u), opacity=120)
        draw.rounded_rectangle(plate, radius=int(36 * u), fill=(255, 255, 255))
        card.alpha_composite(logo, ((width - logo.width) // 2, cy - logo.height // 2))
        y = plate[3] + int(60 * u)
    else:
        d = int(220 * u)
        draw.ellipse(((width - d) // 2, cy - d // 2, (width + d) // 2, cy + d // 2), fill=ds.GOLD)
        f = ds.font(ds.SORA_XB, d * 0.38)
        t = ds.initials(name)
        draw.text(((width - draw.textlength(t, font=f)) / 2, cy - f.size * 0.62), t, font=f, fill=ds.INK)
        y = cy + d // 2 + int(60 * u)
    if name:
        nf, nl = ds.fit(draw, name, ds.SORA_XB, width - 2 * int(80 * u), 78 * u, 44 * u, 2)
        for line in nl:
            draw.text(((width - draw.textlength(line, font=nf)) / 2, y), line, font=nf, fill=(255, 255, 255))
            y += int(nf.size * 1.1)
    if call_to_action:
        pill_h = int(104 * u)
        f, lines = ds.fit(draw, call_to_action, ds.SORA_B, width - 2 * int(80 * u) - pill_h, 42 * u, 28 * u, 1)
        pill_w = int(pill_h * 1.3 + draw.textlength(lines[0], font=f) + pill_h * 0.5)
        ds.cta_pill(card, ((width - pill_w) // 2, y + int(50 * u)), call_to_action, pill_h, ds.GOLD, ds.INK,
                    (255, 255, 255), ds.INK, width - 2 * int(80 * u))
    return card.convert("RGB")

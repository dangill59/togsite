"""Generate the TOG Hero Squad invite graphic for Facebook.

Output: public/fanclub-invite.png  (1200x630, Facebook-feed sized)

Post this as a PHOTO with the link in the message text, not as a link post —
Facebook throttles reach on link previews, which is the same reason the show
cron posts photos with `message` rather than `caption`.

The band stands in front of a wall of amps: Darby left, Mr P centre, Dano
right. The amp wall is drawn procedurally rather than sourced, so it stays
on-brand (heavy outlines, warm palette) and needs no extra asset.
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os

from gen_flyers import (
    W, H, FONT,
    COL_CREAM, COL_GOLD, COL_RED, COL_DARK, COL_BROWN,
    make_growing_text, draw_centered_text, add_burst, paste_character,
)

OUT = 'public/fanclub-invite.png'


def draw_centered_text_at(img, text, cx, y, size, color, halo=(0, 0, 0, 220), halo_r=2):
    """Like draw_centered_text but centred on an arbitrary x, not the canvas."""
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, size)
    bbox = font.getbbox(text)
    x = cx - (bbox[2] - bbox[0]) // 2
    for ox in range(-halo_r, halo_r + 1):
        for oy in range(-halo_r, halo_r + 1):
            if ox or oy:
                d.text((x + ox, y + oy), text, fill=halo, font=font)
    d.text((x, y), text, fill=color, font=font)

CAB_FACE = (52, 36, 27)      # cabinet vinyl
CAB_GRILLE = (104, 78, 56)   # grille cloth
CAB_PANEL = (34, 24, 19)     # control panel
OUTLINE = (12, 8, 6)


def draw_amp_stack(d, x, y, w, h):
    """One cabinet: vinyl body, grille cloth, control strip with knobs."""
    d.rounded_rectangle([x, y, x + w, y + h], radius=6, fill=CAB_FACE, outline=OUTLINE, width=4)

    d.line([x + 6, y + 3, x + w - 6, y + 3], fill=(96, 72, 54), width=2)

    # Control panel strip across the top
    panel_h = int(h * 0.20)
    d.rounded_rectangle([x + 8, y + 8, x + w - 8, y + panel_h], radius=4,
                        fill=CAB_PANEL, outline=OUTLINE, width=3)
    # Knobs — spaced along the panel, with a gold pointer dot
    knob_r = max(5, panel_h // 4)
    ky = y + 8 + panel_h // 2 - 4
    n_knobs = max(3, w // 46)
    for i in range(n_knobs):
        kx = x + 22 + i * ((w - 44) // max(1, n_knobs - 1))
        d.ellipse([kx - knob_r, ky - knob_r, kx + knob_r, ky + knob_r],
                  fill=(120, 96, 70), outline=OUTLINE, width=2)
        d.line([kx, ky, kx, ky - knob_r + 1], fill=COL_GOLD, width=2)

    # Grille cloth
    gx0, gy0 = x + 10, y + panel_h + 8
    gx1, gy1 = x + w - 10, y + h - 10
    d.rounded_rectangle([gx0, gy0, gx1, gy1], radius=4, fill=CAB_GRILLE, outline=OUTLINE, width=3)
    # Woven texture — cheap crosshatch reads as grille cloth at feed size
    for gx in range(gx0 + 4, gx1 - 2, 7):
        d.line([gx, gy0 + 4, gx, gy1 - 4], fill=(78, 58, 42), width=1)
    for gy in range(gy0 + 4, gy1 - 2, 7):
        d.line([gx0 + 4, gy, gx1 - 4, gy], fill=(78, 58, 42), width=1)

    # Corner protectors
    for cx, cy in [(gx0, gy0), (gx1, gy0), (gx0, gy1), (gx1, gy1)]:
        d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(96, 78, 58), outline=OUTLINE, width=2)


def make_amp_wall():
    """A full-bleed wall of cabinets, darkened so type stays legible."""
    img = Image.new('RGBA', (W, H), (22, 14, 10, 255))
    d = ImageDraw.Draw(img)

    cols, rows = 6, 3
    cw = W // cols
    ch = H // rows
    for r in range(rows):
        # Stagger alternate rows so it reads as stacked gear, not floor tiles
        offset = -cw // 2 if r % 2 else 0
        for c in range(-1, cols + 1):
            draw_amp_stack(d, c * cw + offset + 4, r * ch + 4, cw - 8, ch - 8)

    # Warm stage glow from above, then a vignette to push the edges back
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(H):
        a = int(90 * (1 - i / H))
        gd.line([0, i, W, i], fill=(232, 100, 27, a))
    img = Image.alpha_composite(img, glow)

    vign = Image.new('L', (W, H), 0)
    vd = ImageDraw.Draw(vign)
    vd.ellipse([-W // 3, -H // 2, W + W // 3, H + H // 2], fill=225)
    vign = vign.filter(ImageFilter.GaussianBlur(90))
    dark = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    dark.putalpha(Image.eval(vign, lambda v: 255 - v))
    img = Image.alpha_composite(img, dark)

    # Extra scrim behind the headline so cream type holds up over the grille
    scrim = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    for i in range(300):
        sd.line([0, i, W, i], fill=(0, 0, 0, int(120 * (1 - i / 300))))
    return Image.alpha_composite(img, scrim)


def main():
    bg = make_amp_wall()

    # halftone overlay, same as the show flyers
    dots = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(dots)
    for y in range(0, H, 8):
        for x in range(0, W, 8):
            d.ellipse([x, y, x + 2, y + 2], fill=(0, 0, 0, 30))
    bg = Image.alpha_composite(bg, dots)

    draw_centered_text(bg, "THOSE ONE GUYS PRESENT", 18, size=25, color=COL_GOLD, halo_radius=2)

    # PIL rotates counter-clockwise on positive angles, so +4 tilts the
    # wordmark upward to the right (the flyers use -4, tilting down).
    # canvas_h must clear the rotation swing: at +4 the left end of the
    # wordmark drops well below the baseline, and a 115px crop sheared the
    # bottoms off TOG. 155 leaves room for the descent.
    title = make_growing_text("TOG HERO SQUAD", base_size=24, growth=4,
                              angle=4, canvas_w=W, canvas_h=155)
    bg.paste(title, (0, 22), title)

    draw_centered_text(bg, "GET YOUR OWN HERO CARD", 172, size=36, color=COL_CREAM, halo_radius=3)
    draw_centered_text(bg, "FLASH IT AT THE SHOW - SCORE SURPRISE MERCH", 214, size=25, color=COL_GOLD, halo_radius=2)

    # The band. Mr P centre and slightly taller so he reads as the front man.
    # bar_y is H-52; feet must clear it or the bar slices their shoes off.
    paste_character(bg, 'public/darby.png', 210, 429, 290)
    paste_character(bg, 'public/dano.png', W - 210, 429, 290)
    paste_character(bg, 'public/p.png', W // 2, 419, 310)

    # QR top-left, on its own cream plate. The plate matters: a QR needs a
    # light quiet zone to scan, and the amp wall behind is nearly black.
    qr = Image.open('public/fanclub-qr.png').convert('RGBA')
    qr_size = 150
    qr = qr.resize((qr_size, qr_size), Image.LANCZOS)
    px, py, pad = 30, 30, 11
    plate = ImageDraw.Draw(bg)
    plate.rounded_rectangle(
        [px - pad, py - pad, px + qr_size + pad, py + qr_size + pad],
        radius=8, fill=COL_CREAM, outline=OUTLINE, width=4)
    bg.paste(qr, (px, py), qr)
    draw_centered_text_at(bg, "SCAN TO JOIN", px + qr_size // 2, py + qr_size + pad + 8,
                          size=22, color=COL_GOLD)

    # FREE! burst tucked top-right so it doesn't fight the band
    draw = ImageDraw.Draw(bg)
    add_burst(draw, W - 118, 150, "FREE!", COL_RED, COL_CREAM, size=76, font_div=3)

    # Bottom bar carries the call to action clear of the artwork
    bar_y = H - 52
    draw.rectangle([0, bar_y, W, H], fill=(14, 9, 7))
    draw.line([0, bar_y, W, bar_y], fill=COL_GOLD, width=4)
    draw_centered_text(bg, "THOSEONEGUYS.BAND/FANCLUB", bar_y + 10, size=32,
                       color=COL_CREAM, halo_radius=2)

    bg.convert('RGB').save(OUT, 'PNG', optimize=True)
    print(f"saved {OUT} ({os.path.getsize(OUT)/1024:.1f} KB)")


if __name__ == '__main__':
    main()

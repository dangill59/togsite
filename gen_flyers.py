"""Generate a per-show announcement flyer for every show in shows.ts.

Output: public/flyers/{show-slug}.png  (1200x630, Facebook-feed sized)

Style: same warm gradient + halftone + characters as the OG share card so
the brand is consistent, but with the date front-and-center and the venue +
city replacing the generic tagline. Each show announcement post uses the
flyer matching its slug; other post kinds (reminder, thanks) still use the
OG share card.

Re-run this whenever you add a show to src/lib/shows.ts — the script parses
that file directly so there's one source of truth.
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from datetime import datetime
import re
import math
import os

W, H = 1200, 630
FONT = 'C:/Windows/Fonts/impact.ttf'
SHOWS_TS = 'src/lib/shows.ts'

COL_BROWN = (92, 51, 23)
COL_DARK = (26, 10, 5)
COL_CREAM = (253, 245, 230)
COL_ORANGE = (232, 100, 27)
COL_GOLD = (245, 166, 35)
COL_PLUM = (107, 45, 91)
COL_RED = (232, 37, 27)
COL_YELLOW = (255, 225, 53)


def show_slug(date: str, venue: str) -> str:
    s = f"{date}-{venue}".lower()
    s = re.sub(r'[^a-z0-9]+', '-', s)
    s = s.strip('-')
    return s


def parse_shows():
    """Pull date/isoDate/venue/city out of shows.ts with a simple regex.
    Adding fields to the TS interface won't break this as long as the four
    leading fields stay in their current order."""
    with open(SHOWS_TS, 'r', encoding='utf-8') as f:
        src = f.read()
    pattern = re.compile(
        r'\{\s*date:\s*"([^"]+)",\s*isoDate:\s*"([^"]+)",\s*venue:\s*"([^"]+)",\s*city:\s*"([^"]+)"'
    )
    shows = []
    for m in pattern.finditer(src):
        date, iso, venue, city = m.groups()
        shows.append({
            'date': date,
            'isoDate': iso,
            'venue': venue,
            'city': city,
            'slug': show_slug(date, venue),
        })
    return shows


def make_gradient(w, h):
    img = Image.new('RGB', (w, h), COL_DARK)
    px = img.load()
    stops = [
        (0.00, COL_DARK),
        (0.20, COL_BROWN),
        (0.50, COL_PLUM),
        (0.80, COL_ORANGE),
        (1.00, COL_GOLD),
    ]
    for y in range(h):
        for x in range(w):
            t = ((x / w) + (y / h)) / 2
            for i in range(len(stops) - 1):
                t0, c0 = stops[i]
                t1, c1 = stops[i + 1]
                if t0 <= t <= t1:
                    k = (t - t0) / (t1 - t0)
                    r = int(c0[0] + (c1[0] - c0[0]) * k)
                    g = int(c0[1] + (c1[1] - c0[1]) * k)
                    b = int(c0[2] + (c1[2] - c0[2]) * k)
                    px[x, y] = (r, g, b)
                    break
    return img


def make_growing_text(text, base_size, growth, angle=-4, canvas_w=1100, canvas_h=200):
    canvas_size = int(max(canvas_w, canvas_h) * 1.6)
    canvas = Image.new('RGBA', (canvas_size, canvas_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    letters = list(text)
    widths = []
    total_w = 0
    for i, letter in enumerate(letters):
        size = base_size + i * growth
        font = ImageFont.truetype(FONT, size)
        bbox = font.getbbox(letter)
        lw = bbox[2] - bbox[0]
        if letter == ' ':
            lw = size // 3
        widths.append(lw)
        total_w += lw + 6

    x = (canvas_size - total_w) // 2
    baseline_y = canvas_size // 2 + 40

    for i, letter in enumerate(letters):
        size = base_size + i * growth
        font = ImageFont.truetype(FONT, size)
        bbox = font.getbbox(letter)
        lh = bbox[3] - bbox[1]

        if letter == ' ':
            x += size // 3
            continue

        y = baseline_y - lh
        for ox, oy in [(5, 5), (4, 4), (3, 3)]:
            draw.text((x + ox, y + oy), letter, fill=(0, 0, 0, 200), font=font)
        for ox in range(-3, 4):
            for oy in range(-3, 4):
                if ox * ox + oy * oy <= 9:
                    draw.text((x + ox, y + oy), letter, fill=COL_ORANGE, font=font)
        draw.text((x, y), letter, fill=COL_CREAM, font=font)
        x += widths[i] + 6

    canvas = canvas.rotate(angle, resample=Image.BICUBIC, expand=False)
    left = (canvas_size - canvas_w) // 2
    top = (canvas_size - canvas_h) // 2
    return canvas.crop((left, top, left + canvas_w, top + canvas_h))


def draw_centered_text(img, text, y, size, color, halo_color=(0, 0, 0, 220), halo_radius=2):
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, size)
    bbox = font.getbbox(text)
    tw = bbox[2] - bbox[0]
    x = (W - tw) // 2
    for ox in range(-halo_radius, halo_radius + 1):
        for oy in range(-halo_radius, halo_radius + 1):
            if ox * ox + oy * oy <= halo_radius * halo_radius:
                draw.text((x + ox, y + oy), text, fill=halo_color, font=font)
    draw.text((x, y), text, fill=color, font=font)


def add_burst(draw, cx, cy, text, bg_color, text_color, size=70, font_div=3):
    points = []
    for i in range(16):
        angle = (i / 16) * 2 * math.pi - math.pi / 2
        r = size if i % 2 == 0 else size * 0.6
        points.append((cx + math.cos(angle) * r, cy + math.sin(angle) * r))
    draw.polygon(points, fill=bg_color, outline=(30, 20, 10, 255))

    font = ImageFont.truetype(FONT, max(size // font_div, 16))
    bbox = font.getbbox(text)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text((cx - tw // 2, cy - th // 2 - 4), text, fill=text_color, font=font)


def paste_character(canvas, path, cx, cy, target_h):
    if not os.path.exists(path):
        return  # missing character art — skip rather than crash
    char = Image.open(path).convert('RGBA')
    cw, ch = char.size
    scale = target_h / ch
    new_w = int(cw * scale)
    new_h = int(ch * scale)
    char = char.resize((new_w, new_h), Image.LANCZOS)

    shadow = Image.new('RGBA', (new_w, new_h), (0, 0, 0, 0))
    alpha = char.split()[3]
    shadow.putalpha(alpha.point(lambda a: int(a * 0.55)))
    canvas.paste(shadow, (cx - new_w // 2 + 6, cy - new_h // 2 + 6), shadow)

    canvas.paste(char, (cx - new_w // 2, cy - new_h // 2), char)


def weekday_short(iso_date: str) -> str:
    """Returns SUN/MON/TUE/etc for the show date. Helps the burst feel like
    an event listing rather than a generic logo."""
    try:
        d = datetime.strptime(iso_date, "%Y-%m-%d")
        return d.strftime("%a").upper()
    except Exception:
        return ""


# === Shared "amp wall" layout ===================================================
# Used by both the per-show flyers and the fanclub invite so every graphic the
# band posts reads as one set. Drawn procedurally rather than sourced: no extra
# asset to store, and it stays in the flyer palette.

CAB_FACE = (52, 36, 27)      # cabinet vinyl
CAB_GRILLE = (104, 78, 56)   # grille cloth
CAB_PANEL = (34, 24, 19)     # control panel
OUTLINE = (12, 8, 6)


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


def draw_amp_stack(d, x, y, w, h):
    """One cabinet: vinyl body, grille cloth, control strip with knobs."""
    d.rounded_rectangle([x, y, x + w, y + h], radius=6, fill=CAB_FACE, outline=OUTLINE, width=4)
    d.line([x + 6, y + 3, x + w - 6, y + 3], fill=(96, 72, 54), width=2)

    panel_h = int(h * 0.20)
    d.rounded_rectangle([x + 8, y + 8, x + w - 8, y + panel_h], radius=4,
                        fill=CAB_PANEL, outline=OUTLINE, width=3)
    knob_r = max(5, panel_h // 4)
    ky = y + 8 + panel_h // 2 - 4
    n_knobs = max(3, w // 46)
    for i in range(n_knobs):
        kx = x + 22 + i * ((w - 44) // max(1, n_knobs - 1))
        d.ellipse([kx - knob_r, ky - knob_r, kx + knob_r, ky + knob_r],
                  fill=(120, 96, 70), outline=OUTLINE, width=2)
        d.line([kx, ky, kx, ky - knob_r + 1], fill=COL_GOLD, width=2)

    gx0, gy0 = x + 10, y + panel_h + 8
    gx1, gy1 = x + w - 10, y + h - 10
    d.rounded_rectangle([gx0, gy0, gx1, gy1], radius=4, fill=CAB_GRILLE, outline=OUTLINE, width=3)
    for gx in range(gx0 + 4, gx1 - 2, 7):
        d.line([gx, gy0 + 4, gx, gy1 - 4], fill=(78, 58, 42), width=1)
    for gy in range(gy0 + 4, gy1 - 2, 7):
        d.line([gx0 + 4, gy, gx1 - 4, gy], fill=(78, 58, 42), width=1)

    for cx, cy in [(gx0, gy0), (gx1, gy0), (gx0, gy1), (gx1, gy1)]:
        d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(96, 78, 58), outline=OUTLINE, width=2)


def make_amp_wall():
    """A full-bleed wall of cabinets, darkened so type stays legible."""
    img = Image.new('RGBA', (W, H), (22, 14, 10, 255))
    d = ImageDraw.Draw(img)

    cols, rows = 6, 3
    cw, ch = W // cols, H // rows
    for r in range(rows):
        offset = -cw // 2 if r % 2 else 0   # stagger so it reads as stacked gear
        for c in range(-1, cols + 1):
            draw_amp_stack(d, c * cw + offset + 4, r * ch + 4, cw - 8, ch - 8)

    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(H):
        gd.line([0, i, W, i], fill=(232, 100, 27, int(90 * (1 - i / H))))
    img = Image.alpha_composite(img, glow)

    vign = Image.new('L', (W, H), 0)
    ImageDraw.Draw(vign).ellipse([-W // 3, -H // 2, W + W // 3, H + H // 2], fill=225)
    vign = vign.filter(ImageFilter.GaussianBlur(90))
    dark = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    dark.putalpha(Image.eval(vign, lambda v: 255 - v))
    img = Image.alpha_composite(img, dark)

    scrim = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    for i in range(300):
        sd.line([0, i, W, i], fill=(0, 0, 0, int(120 * (1 - i / 300))))
    return Image.alpha_composite(img, scrim)


def apply_halftone(bg):
    dots = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(dots)
    for y in range(0, H, 8):
        for x in range(0, W, 8):
            d.ellipse([x, y, x + 2, y + 2], fill=(0, 0, 0, 30))
    return Image.alpha_composite(bg, dots)


def draw_qr_plate(bg, qr_path, label, px=30, py=30, qr_size=150, pad=11):
    """QR on a cream plate. The plate is required, not decorative: a QR needs a
    light quiet zone and the amp wall behind it is nearly black."""
    qr = Image.open(qr_path).convert('RGBA').resize((qr_size, qr_size), Image.LANCZOS)
    ImageDraw.Draw(bg).rounded_rectangle(
        [px - pad, py - pad, px + qr_size + pad, py + qr_size + pad],
        radius=8, fill=COL_CREAM, outline=OUTLINE, width=4)
    bg.paste(qr, (px, py), qr)
    draw_centered_text_at(bg, label, px + qr_size // 2, py + qr_size + pad + 8,
                          size=22, color=COL_GOLD)


def draw_band(bg):
    """Darby left, Mr P centre (taller, front man), Dano right. Feet clear the
    bottom bar — drawn over the artwork, it otherwise slices their shoes off."""
    paste_character(bg, 'public/darby.png', 210, 429, 290)
    paste_character(bg, 'public/dano.png', W - 210, 429, 290)
    paste_character(bg, 'public/p.png', W // 2, 419, 310)


def draw_bottom_bar(bg, text):
    d = ImageDraw.Draw(bg)
    bar_y = H - 52
    d.rectangle([0, bar_y, W, H], fill=(14, 9, 7))
    d.line([0, bar_y, W, bar_y], fill=COL_GOLD, width=4)
    draw_centered_text(bg, text, bar_y + 10, size=32, color=COL_CREAM, halo_radius=2)


def gen_flyer(show):
    """Same layout as the fanclub invite so the two read as one set:
    amp wall, QR top-left, wordmark angled up, the whole band, bottom bar.
    The show's variables map onto that structure — venue and city become the
    two strap lines, and the date takes the burst slot."""
    print(f"  {show['slug']}: {show['date']} @ {show['venue']}")

    bg = apply_halftone(make_amp_wall())

    draw_centered_text(bg, "LIVE AT", 18, size=25, color=COL_GOLD, halo_radius=2)

    # +4 tilts upward (PIL rotates counter-clockwise on positive angles).
    # canvas_h has to clear the swing or the left end of the word gets sheared.
    title = make_growing_text("THOSE ONE GUYS", base_size=24, growth=4,
                              angle=4, canvas_w=W, canvas_h=155)
    bg.paste(title, (0, 22), title)

    draw_centered_text(bg, show['venue'].upper(), 172, size=36, color=COL_CREAM, halo_radius=3)
    draw_centered_text(bg, show['city'].upper(), 214, size=25, color=COL_GOLD, halo_radius=2)

    draw_band(bg)

    draw_qr_plate(bg, 'public/shows-qr.png', "SCAN FOR DATES")

    # The date is the whole point of a show flyer, so it gets the burst slot
    # the invite uses for FREE! — sized up, since this is the information
    # someone has to retain from a thumbnail.
    weekday = weekday_short(show['isoDate'])
    burst_text = f"{weekday} {show['date']}".strip() if weekday else show['date']
    draw = ImageDraw.Draw(bg)
    add_burst(draw, W - 142, 158, burst_text, COL_RED, COL_CREAM, size=120, font_div=4)

    draw_bottom_bar(bg, "THOSEONEGUYS.BAND/SHOWS")

    out = f'public/flyers/{show["slug"]}.png'
    bg.convert('RGB').save(out, 'PNG', optimize=True)
    print(f"    saved {out} ({os.path.getsize(out) / 1024:.1f} KB)")


def main():
    os.makedirs('public/flyers', exist_ok=True)
    shows = parse_shows()
    print(f"Generating {len(shows)} show flyer(s):")
    for show in shows:
        gen_flyer(show)
    print("Done.")


if __name__ == '__main__':
    main()

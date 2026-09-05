"""Generate the TOG Hero Squad invite graphic for Facebook.

Output: public/fanclub-invite.png  (1200x630, Facebook-feed sized)

Post this as a PHOTO with the link in the message text, not as a link post —
Facebook throttles reach on link previews, which is the same reason the show
cron posts photos with `message` rather than `caption`.

Shares its layout with the per-show flyers (see gen_flyers.py): amp wall, QR
top-left, wordmark angled up, the whole band, bottom bar. Only the copy and
the burst differ, so the two read as one set.
"""
from PIL import ImageDraw
import os

from gen_flyers import (
    W, H,
    COL_CREAM, COL_GOLD, COL_RED,
    make_growing_text, draw_centered_text, add_burst,
    make_amp_wall, apply_halftone, draw_qr_plate, draw_band, draw_bottom_bar,
)

OUT = 'public/fanclub-invite.png'


def main():
    bg = apply_halftone(make_amp_wall())

    draw_centered_text(bg, "THOSE ONE GUYS PRESENT", 18, size=25, color=COL_GOLD, halo_radius=2)

    # +4 tilts upward (PIL rotates counter-clockwise on positive angles), and
    # canvas_h has to clear that swing or the left end gets sheared off.
    title = make_growing_text("TOG HERO SQUAD", base_size=24, growth=4,
                              angle=4, canvas_w=W, canvas_h=155)
    bg.paste(title, (0, 22), title)

    draw_centered_text(bg, "GET YOUR OWN HERO CARD", 172, size=36, color=COL_CREAM, halo_radius=3)
    draw_centered_text(bg, "FLASH IT AT THE SHOW - SCORE SURPRISE MERCH", 214, size=25, color=COL_GOLD, halo_radius=2)

    draw_band(bg)
    draw_qr_plate(bg, 'public/fanclub-qr.png', "SCAN TO JOIN")

    # Where a show flyer puts its date, the invite puts the price.
    add_burst(ImageDraw.Draw(bg), W - 142, 158, "FREE!", COL_RED, COL_CREAM, size=100, font_div=3)

    draw_bottom_bar(bg, "THOSEONEGUYS.BAND/FANCLUB")

    bg.convert('RGB').save(OUT, 'PNG', optimize=True)
    print(f"saved {OUT} ({os.path.getsize(OUT)/1024:.1f} KB)")


if __name__ == '__main__':
    main()

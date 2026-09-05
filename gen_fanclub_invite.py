"""Generate the TOG Hero Squad invite graphic for Facebook.

Output: public/fanclub-invite.png  (1200x630, Facebook-feed sized)

Post this as a PHOTO with the link in the message text, not as a link post —
Facebook throttles reach on link previews, which is the same reason the show
cron posts photos with `message` rather than `caption`.

Reuses the helpers in gen_flyers.py so the brand stays consistent with the
per-show flyers and the OG share card.
"""
from PIL import Image, ImageDraw, ImageFont
import os

from gen_flyers import (
    W, H, FONT,
    COL_CREAM, COL_GOLD, COL_RED,
    make_gradient, make_growing_text, draw_centered_text, add_burst, paste_character,
)

OUT = 'public/fanclub-invite.png'


def main():
    bg = make_gradient(W, H).convert('RGBA')

    # halftone overlay, same as the show flyers
    dots = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(dots)
    for y in range(0, H, 8):
        for x in range(0, W, 8):
            d.ellipse([x, y, x + 2, y + 2], fill=(0, 0, 0, 30))
    bg = Image.alpha_composite(bg, dots)

    # 1. Kicker
    draw_centered_text(bg, "THOSE ONE GUYS PRESENT", 28, size=26, color=COL_GOLD, halo_radius=2)

    # 2. The name — the thing people are joining
    title = make_growing_text("TOG HERO SQUAD", base_size=26, growth=4,
                              angle=-4, canvas_w=W, canvas_h=130)
    bg.paste(title, (0, 62), title)

    # 3. Burst: the actual hook, not a generic "join us"
    draw = ImageDraw.Draw(bg)
    add_burst(draw, W // 2, 268, "FREE!", COL_RED, COL_CREAM, size=78, font_div=3)

    # 4. The three-step promise, straight from /fanclub
    draw_centered_text(bg, "GET YOUR OWN HERO CARD", 366, size=40, color=COL_CREAM, halo_radius=2)
    draw_centered_text(bg, "FLASH IT AT THE SHOW - SCORE SURPRISE MERCH", 424, size=27, color=COL_GOLD, halo_radius=2)

    # 5. Flanking characters, same placement as the flyers
    char_h = 200
    char_y = H - 100
    paste_character(bg, 'public/p.png', 130, char_y, char_h)
    paste_character(bg, 'public/darby.png', W - 130, char_y, char_h)

    # 6. The URL, centered and large — this is the call to action, so it gets
    #    more weight than the bottom-right kicker the show flyers use.
    draw_centered_text(bg, "THOSEONEGUYS.BAND/FANCLUB", 545, size=38, color=COL_CREAM, halo_radius=3)

    bg.convert('RGB').save(OUT, 'PNG', optimize=True)
    print(f"saved {OUT} ({os.path.getsize(OUT)/1024:.1f} KB)")


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""make_cover.py — render a 1080x1920 episode cover to the locked spec.

Locked geometry (identical on every episode so the show looks like one
show): heavy condensed caps, font size 170, line height 184, title-block
centre at y=934 (48.6% of frame height), horizontally centred, white words
with a black outline, ONE keyword in brand red, brand tag top-right.

Usage:
  make_cover.py --base base.jpg --out cover.jpg \
      --hook "THE MAN THE TOWN LOCKED OUT" --red LOCKED [--tag "AI CRAFT"]
"""
import argparse
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
RED = (245, 1, 3)
SIZE = 170
LINE_H = 184
CENTRE_Y = 934

ap = argparse.ArgumentParser()
ap.add_argument("--base", required=True, help="base image (any size; centre-cropped to 1080x1920)")
ap.add_argument("--out", required=True)
ap.add_argument("--hook", required=True, help="hook words, uppercase")
ap.add_argument("--red", default="", help="the one word to render in brand red")
ap.add_argument("--tag", default="AI CRAFT")
ap.add_argument("--font", default="/usr/share/fonts/truetype/noto/NotoSansDisplay-CondensedBlack.ttf")
ap.add_argument("--tag-font", default="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
args = ap.parse_args()

base = Image.open(args.base).convert("RGB")
bw, bh = base.size
scale = max(W / bw, H / bh)
base = base.resize((round(bw * scale), round(bh * scale)), Image.LANCZOS)
x = (base.size[0] - W) // 2
y = (base.size[1] - H) // 2
img = base.crop((x, y, x + W, y + H))
d = ImageDraw.Draw(img)

WORDS = [(w, RED if w == args.red else None) for w in args.hook.split()]
fnt = ImageFont.truetype(args.font, SIZE)

def text_w(s):
    return d.textbbox((0, 0), s, font=fnt)[2]

lines, cur = [], ""
for w, _c in WORDS:
    t = (cur + " " + w).strip()
    if text_w(t) <= W - 90 or not cur:
        cur = t
    else:
        lines.append(cur); cur = w
lines.append(cur)
print("lines:", lines)

y = CENTRE_Y - (len(lines) * LINE_H) // 2
print("block top y:", y, "| block centre:", y + (len(lines) * LINE_H) / 2)
redmap = dict(WORDS)
for ln in lines:
    ws = ln.split()
    widths = [text_w(w) for w in ws]
    space = text_w(" ")
    total = sum(widths) + space * (len(ws) - 1)
    x = (W - total) // 2
    for w, tw in zip(ws, widths):
        col = redmap.get(w)
        fill = col if col else (255, 255, 255)
        d.text((x, y), w, font=fnt, fill=fill, stroke_width=max(4, SIZE // 14),
               stroke_fill=(0, 0, 0))
        x += tw + space
    y += LINE_H

tag = args.tag
fTag = ImageFont.truetype(args.tag_font, 44)
tw = d.textbbox((0, 0), tag, font=fTag)[2]
th = d.textbbox((0, 0), tag, font=fTag)[3]
pad_x, pad_y = 26, 14
x1 = W - 48 - (tw + pad_x * 2)
y1 = 64
d.rectangle([x1, y1, W - 48, y1 + th + pad_y * 2], fill=RED)
d.text((x1 + pad_x, y1 + pad_y - 6), tag, font=fTag, fill=(255, 255, 255))

img.save(args.out, quality=92)
print("cover saved ->", args.out)

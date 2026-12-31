"""The start window's own pictures, in place of two that carry the console maker's marks: a small mark (port/assets/brand_game.tga, two
wings and a sword in the colours of our menu) and a plain controller without a name (port/assets/pad.tga; the drawing is that of the
Demon's Crest port, same maintainer). python3 tools/make_mark.py [PREVIEW.png]     (WSL, Pillow)"""
import os
import sys

from PIL import Image, ImageDraw

S = 4
W, H = 176, 132
m = Image.new('RGBA', (W * S, H * S))
d = ImageDraw.Draw(m)


def poly(points, colour):
    for f in (lambda x: x, lambda x: W - x):                    # the same on both sides
        d.polygon([(f(x) * S, y * S) for x, y in points], fill=colour)


for i, c in enumerate(['#A5A6C6', '#CFCFE0', '#F4F4FA']):        # three feathers a side, the longest at the back
    top, out = 14 + i * 22, 4 + i * 14
    poly([(80, 62 + i * 10), (out + 26, top + 10), (out, top), (out + 10, top + 24), (80, 82 + i * 10)], c)
blade, gold = '#42A6C6', '#E7C65A'
poly([(88, 4), (80, 18), (80, 88), (88, 88)], blade)
d.line([(88 * S, 10 * S), (88 * S, 86 * S)], fill='#DDF4FF', width=2 * S)
poly([(88, 86), (62, 86), (66, 96), (88, 96)], gold)
poly([(88, 96), (83, 96), (83, 118), (88, 118)], '#AD0000')
d.ellipse([80 * S, 114 * S, 96 * S, 130 * S], fill=gold)
m = m.resize((W, H), Image.LANCZOS)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'port', 'assets')
m.save(OUT + '/brand_game.tga')


def pad():
    s, w, h = 8, 191, 113
    im = Image.new('RGBA', (w * s, h * s))
    d = ImageDraw.Draw(im)
    disc = lambda x, y, r, c: d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=c)
    box = lambda x0, y0, x1, y1, r, c: d.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s], r * s, fill=c)
    edge, body, dark, mid = '#5C5458', '#B0A8A4', '#342E32', '#8E8684'
    box(26, 5, 72, 20, 7, dark), box(119, 5, 165, 20, 7, dark)                      # shoulder buttons
    for grow, c in ((2, edge), (0, body)):
        disc(47, 57, 40 + grow, c), disc(144, 57, 40 + grow, c), box(47, 17 - grow, 144, 84 + grow, 4, c)
    disc(44, 50, 24, mid), disc(145, 51, 34, mid)
    box(28, 45, 60, 55, 2, dark), box(39, 34, 49, 66, 2, dark)                      # the cross
    for x in (80, 100):                                                             # Select, Start
        d.line([(x * s, 60 * s), ((x + 9) * s, 52 * s)], fill=dark, width=6 * s)
        disc(x, 60, 3, dark), disc(x + 9, 52, 3, dark)
    for x, y, c in ((149, 33, '#4A548C'), (126, 50, '#4A7858'), (166, 52, '#A42C28'), (148, 69, '#C4963A')):
        disc(x, y, 10, edge), disc(x, y, 8.5, c)
    return im.resize((w, h), Image.LANCZOS)


p = pad()
p.save(OUT + '/pad.tga')
if len(sys.argv) > 1:
    b = Image.new('RGBA', (W + p.width + 10, H), '#0D0C14')
    b.alpha_composite(m)
    b.alpha_composite(p, (W + 5, 10))
    b.resize((b.width * 2, H * 2)).save(sys.argv[1])

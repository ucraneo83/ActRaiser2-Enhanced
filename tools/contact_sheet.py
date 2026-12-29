#!/usr/bin/env python3
"""Put captured frames on one labelled sheet (needs Pillow).

    contact_sheet.py FRAME_DIR OUT.png [COLUMNS] [FIRST_FRAME]
"""
import glob
import os
import re
import sys

from PIL import Image, ImageDraw

if len(sys.argv) < 3:
    sys.exit(__doc__)
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 8
first = int(sys.argv[4]) if len(sys.argv) > 4 else 0


def number(path):
    return int((re.findall(r'\d+', os.path.basename(path)) or ['0'])[-1])


files = sorted((f for f in glob.glob(os.path.join(sys.argv[1], '*.png')) if number(f) >= first), key=number)
if not files:
    sys.exit('no frames found')
W, H = 320, 180
sheet = Image.new('RGB', (W * cols, (H + 14) * ((len(files) + cols - 1) // cols)))
draw = ImageDraw.Draw(sheet)
for i, f in enumerate(files):
    x, y = i % cols * W, i // cols * (H + 14)
    sheet.paste(Image.open(f).convert('RGB').resize((W, H)), (x, y + 14))
    draw.text((x + 4, y + 1), str(number(f)), fill='white')
sheet.save(sys.argv[2])
print(len(files), 'frames ->', sys.argv[2])

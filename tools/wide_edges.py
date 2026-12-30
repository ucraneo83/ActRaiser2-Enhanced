"""The edges of a wide run: python3 tools/wide_edges.py DIR [SHEET.png] [FROM TO]   (WSL, no emulator, ~20 s for 800 pictures)

DIR is a run of tools/wide_check.py (~/ar2-recomp/ref/wide_NAME). A layer, a colour effect or a sprite that stops or changes
at the border of the original picture leaves a line there, always at the same column, while everything else in the picture
moves. So for every 8 pictures in a row this compares the step in brightness at both borders with that at the columns
around: "x times" the usual step. More than 1.6 is reported: look at those pictures. It cannot see a wrong but smooth
picture, so the sheet (both edges of the pictures FROM to TO, twice the size, the border marked at top and bottom) is to be
looked at as well."""
import glob
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

SIDE, TOP, GROUP = 43, 48, 8


def main():
    pics = sorted(glob.glob(os.path.expanduser(sys.argv[1]) + '/cap/*.png'))
    num = lambda p: int(os.path.basename(p)[-10:-4])
    steps = {0: [], 1: []}
    for p in pics:
        a = np.asarray(Image.open(p).convert('RGB')).astype(int)
        w = a.shape[1]
        d = np.abs(np.diff(a[TOP:], axis=1)).sum(2).mean(0)           # d[c]: between the columns c and c + 1
        for side, c in ((0, SIDE - 1), (1, w - SIDE - 1)):
            part = a[TOP:, :SIDE] if side == 0 else a[TOP:, w - SIDE:]
            if part.any(2).mean() > .2:                               # not a black side
                steps[side].append((num(p), d[c], np.delete(d[c - 20:c + 21], 20)))
    found = 0
    for side, name in ((0, 'left'), (1, 'right')):
        s, worst = steps[side], []
        for i in range(0, len(s) - GROUP + 1, GROUP // 2):
            g = s[i:i + GROUP]
            if g[-1][0] - g[0][0] > GROUP * 60 * 4:
                continue
            here, around = np.mean([x[1] for x in g]), np.mean([x[2] for x in g], 0)
            worst.append((here / max(np.median(around), .5), g[0][0], g[-1][0]))
        bad = [x for x in worst if x[0] > 1.6]
        found += len(bad)
        print(f'{name}: {len(s)} pictures with a side, {len(worst)} groups, a line at the border in {len(bad)};',
              'middle value %.2f' % np.median([x[0] for x in worst]) if worst else '',
              ' '.join(f'{a}-{b}:{x:.1f}' for x, a, b in sorted(bad, reverse=True)[:12]))
    if len(sys.argv) > 2:
        a, b = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10 ** 9)
        use = [p for p in pics if a <= num(p) <= b]
        use = use[::max(1, len(use) // 20)][:20]
        m = Image.new('RGB', (5 * 316, 4 * 464))
        for i, p in enumerate(use):
            im = Image.open(p).convert('RGB')
            w, x, y = im.width, i % 5 * 316, i // 5 * 464
            for k, c in ((0, 0), (1, w - 76)):
                m.paste(im.crop((c, 0, c + 76, 224)).resize((152, 448), 0), (x + k * 156, y + 12))
            t = ImageDraw.Draw(m)
            t.text((x, y), str(num(p)), fill='white')
            for c in (x + SIDE * 2, x + 156 + (76 - SIDE) * 2):
                t.line((c, y + 6, c, y + 12), fill='yellow')
                t.line((c, y + 460, c, y + 464), fill='yellow')
        m.save(sys.argv[2])
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())

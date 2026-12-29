"""Compare pictures of a route (tools/stages.py) already captured from our build with the Snes9x core's.
Run in WSL: python3 tools/picture_compare.py NAME ...     (pictures in ~/ar2-recomp/our/NAME/cap, 256x224)

The two programs differ by a few frames, so each of our pictures is compared with Snes9x's 12 frames before to 12
after and the best one counts. A dot differs when a colour channel is more than 12 of 255 apart. After the first
real slowdown the two games play differently; from there on the numbers say nothing about drawing.
Pairs that differ by more than 1 % go to ~/ar2-recomp/ref/pics_NAME (Snes9x left, ours right).
"""
import glob
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref import Ref  # noqa: E402

REACH = 12


def main():
    g = Ref()
    for name in sys.argv[1:]:
        out = g.path('pics_' + name)
        shutil.rmtree(out, ignore_errors=True)
        os.makedirs(out)
        ours = {}
        for p in glob.glob(os.path.expanduser(f'~/ar2-recomp/our/{name}/cap/*.png')):
            ours[int(p[-10:-4])] = np.asarray(Image.open(p).convert('RGB')).astype(np.int16)
        best = {n: (101., 0, None) for n in ours}
        near = {}
        for n in ours:
            for f in range(n - REACH, n + REACH + 1):
                near.setdefault(f, []).append(n)
        g.power_on()
        f = 0
        for b, k in json.load(open(g.path(name + '_walk.s9x.json'))):
            for _ in range(k):
                g.run(1, *b)
                f += 1
                if f not in near:
                    continue
                w, h, px = g.r.rgb()
                a = np.frombuffer(bytes(px), dtype='u1').reshape(h, w, 3)[:224].astype(np.int16)
                for n in near[f]:
                    d = (np.abs(a - ours[n]).max(2) > 12).mean() * 100
                    if d < best[n][0]:
                        best[n] = (d, f - n, a)
        rows = [(n, *best[n]) for n in sorted(best) if best[n][2] is not None]
        for n, d, o, a in rows:
            if d > 1:
                Image.fromarray(np.hstack([a, ours[n]]).astype(np.uint8)).save(f'{out}/{n:06d}.png')
        print(name, 'pictures', len(rows), 'same', sum(d == 0 for _, d, *_ in rows),
              'under 1 %', sum(d < 1 for _, d, *_ in rows))
        print('  ', ' '.join(f'{n}:{d:.1f}@{o:+}' for n, d, o, _ in rows))


if __name__ == '__main__':
    main()

"""Compare two folders of captured pictures by name: how many are identical, and where they differ.
     python3 compare_frames.py DIR_A DIR_B
Also counts, in each folder, jumps of the picture's mean brightness of 20 of 255 and more from one picture to the next."""
import glob
import hashlib
import os
import sys

import numpy as np
from PIL import Image

a, b = sys.argv[1:3]
load = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(np.int16)
names = sorted(os.path.basename(p) for p in glob.glob(a + '/*.png'))
other = {os.path.basename(p) for p in glob.glob(b + '/*.png')}
assert names and set(names) == other, (len(names), len(other), 'the folders do not hold the same pictures')
same, kinds, runs, before, jumps = 0, set(), [], None, [[], []]
for i, n in enumerate(names):
    x, y = load(f'{a}/{n}'), load(f'{b}/{n}')
    kinds.add(hashlib.md5(x.tobytes()).digest())
    mx, my = float(x.mean()), float(y.mean())
    if (x == y).all():
        same += 1
    else:
        d = int(abs(x - y).max())
        if runs and runs[-1][1] == i - 1:
            r = runs[-1]
            r[1], r[2], r[3] = i, max(r[2], d), max(r[3], abs(mx - my))
        else:
            runs.append([i, i, d, abs(mx - my)])
    if before:
        for k, m in enumerate((mx, my)):
            if abs(m - before[k]) >= 20:
                jumps[k].append(names[i])
    before = mx, my
print(f'{same} of {len(names)} identical ({len(kinds)} distinct); brightness jumps {len(jumps[0])} and {len(jumps[1])}')
print('  jumps in the first folder:', *jumps[0][:20])
for s, e, d, m in runs[:40]:
    print(f'  {names[s]} to {names[e]} ({e - s + 1}): largest difference {d}, of the mean {m:.1f}')

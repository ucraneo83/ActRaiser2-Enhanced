"""Two builds on the same buttons in the wide picture, every picture compared: what has changed, and where?   python3 tools/wide_before_after.py OLD_PROGRAM OUT_DIR START [PICTURES]
(WSL, two processes, ~1 minute for 900 pictures, ticket.)  START: a state of tools/rules_off.py. Made for the hands of the goblins in stage 1, which vanished for two pictures at the old edge (the user,
2026-12-31). Said: pictures that differ, and whether any dot inside the original 256 columns does (none may). OUT_DIR/START.png: the greatest changes, old above new, the old edges marked; to be looked at."""
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gf_compare import EXE  # noqa: E402

A = os.path.expanduser('~/ar2-recomp')
old, out, base, n = sys.argv[1], os.path.abspath(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 900
os.makedirs(out, exist_ok=True)
T, runs = f'/dev/shm/ar2ba{base}', []
shutil.rmtree(T, ignore_errors=True)
for name, exe in (('old', old), ('new', EXE)):
    d = f'{T}/{name}'
    os.makedirs(d + '/data'), os.makedirs(d + '/cap')
    open(d + '/data/config.ini', 'w').write('[Graphics]\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n')
    open(d + '/data/menu.ini', 'w').write('aspect=2\ngodmode=1\n')
    with open(d + '/in.txt', 'w') as f:
        f.writelines(x for x in open(A + '/ref/gf_whole/script.txt') if base - 200 <= int(x.split()[0]) <= base + n + 50)
    runs.append(subprocess.Popen(['nice', '-n', '19', exe, '--rom', A + '/ActRaiser2.sfc', '--no-launcher', '--data-dir', d + '/data', '--config', d + '/data/config.ini', '--input-script', d + '/in.txt', '--unpaced',
                                  '--load-state', f'{A}/ref/bases/state_{base:06d}.state', '--exit-at-frame', str(n), '--capture-out', d + '/cap', '--capture-size', '342x224', '--capture-every', '1'],
                                 env=dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1', SNESRECOMP_GAME_FRAME_START=str(base)),
                                 stdout=open(d + '/log.txt', 'w'), stderr=subprocess.STDOUT))
for r in runs:
    r.wait()
load = lambda name, i: np.asarray(Image.open(f'{T}/{name}/cap/frame_{i:06d}.png').convert('RGB')).astype(int)
found, inside = [], 0
for i in range(1, n):
    a, b = load('old', i), load('new', i)
    d = np.abs(a - b).max(2) > 12
    if d.any():
        x = np.flatnonzero(d.any(0))
        k = [int(d[:, :43].sum()), int(d[:, 299:].sum())]
        middle = int(d[:, 43:299].sum())
        inside += middle > 0
        found.append((sum(k), i, *k, middle, int(x.mean()), int(np.flatnonzero(d.any(1)).mean())))
print(f'{base}: {len(found)} of {n - 1} pictures differ, {sum(f[4] > 0 for f in found)} of them between columns 43 and 299 (with the view at a room\'s end the old columns lie elsewhere: look); most dots {max((f[0] for f in found), default=0)}')
tiles, used = [], []
for f in sorted(found, reverse=True):
    if all(abs(f[1] - u) > 12 for u in used) and len(tiles) < 16:
        used.append(f[1])
        x0, y0 = min(max(f[5] - 40, 0), 342 - 80), min(max(f[6] - 40, 0), 224 - 80)
        t = Image.new('RGB', (240, 486), (90, 0, 90))
        for k, name in enumerate(('old', 'new')):
            im = Image.fromarray(load(name, f[1]).astype('u1')).crop((x0, y0, x0 + 80, y0 + 80)).resize((240, 240), 0)
            pen = ImageDraw.Draw(im)
            for e in (43, 299):
                pen.line([((e - x0) * 3, 0), ((e - x0) * 3, 8)], fill='red')
            pen.text((2, 226), f'{name} {f[1]}: {f[0]}', fill='yellow')
            t.paste(im, (0, k * 243))
        tiles.append(t)
if tiles:
    s = Image.new('RGB', (8 * 244, -(-len(tiles) // 8) * 490), (90, 0, 90))
    for k, t in enumerate(tiles):
        s.paste(t, (k % 8 * 244, k // 8 * 490))
    s.save(f'{out}/{base}.png')
shutil.rmtree(T)

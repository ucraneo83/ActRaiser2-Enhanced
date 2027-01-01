#!/usr/bin/env python3
"""The settings a player gets (SHAPE AUTO, SPRITE LIMIT REMOVED) beside the console's limit of sprites: what does the limit hide?    python3 tools/sprite_limit.py NEW_DIR [START ...]
(WSL, two processes, about 20 s a start, ticket.) START: a state in ref/bases (every stage) or ref/bosses (before every fight); without any: all stages. FIGHTS=1: all fights.
The same build plays the recorded whole game twice on the same buttons, God mode on, wide: once with the limit, once without. Game memory must be the same (the game never learns of it).
Pictures: the limit may only take sprites away. Each start gives a sheet of the pictures with the greatest differences, with the limit above and without below, to be looked at: is there
anything the game wanted hidden, as a man vanishing behind a door? That is for a person; the script counts."""
import concurrent.futures as cf, glob, os, re, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
A = os.path.expanduser('~/ar2-recomp')
EXE = os.environ.get('AR2_EXE', A + '/projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp')
out, N, EVERY = os.path.abspath(sys.argv[1]), int(os.environ.get('N', 1500)), 5
WHERE = 'bosses' if os.environ.get('FIGHTS') else 'bases'
os.makedirs(out)
SCRIPT = [(int(x.split()[0]), x) for x in open(A + '/ref/gf_whole/script.txt')]
W = 342


def go(base, limit):
    d = f'/dev/shm/ar2lim{base}_{limit}'
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d + '/cap')
    open(d + '/menu.ini', 'w').write(f'aspect=2\ngodmode=1\nlimitsprites={limit}\n')
    open(d + '/config.ini', 'w').write('[Graphics]\nRenderer = software\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n')
    open(d + '/in.txt', 'w').writelines(x for t, x in SCRIPT if base - 200 <= t <= base + N + 50)
    marks = range(base + 100, base + N * 2 // 3, 100)
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1', SNESRECOMP_GAME_FRAME_START=str(base), SNESRECOMP_RAM_SAVE=f'{d}:' + ','.join(map(str, marks)))
    rc = subprocess.run(['nice', '-n', '19', EXE, '--rom', A + '/ActRaiser2.sfc', '--no-launcher', '--data-dir', d, '--config', d + '/config.ini', '--input-script', d + '/in.txt', '--unpaced', '--load-state',
                         f'{A}/ref/{WHERE}/state_{base:06d}.state', '--exit-at-frame', str(N), '--capture-out', d + '/cap', '--capture-size', f'{W}x224', '--capture-every', str(EVERY)],
                        env=env, stdout=open(d + '/log', 'w'), stderr=subprocess.STDOUT, timeout=300).returncode
    return rc, d, {m: np.fromfile(f'{d}/wram_{m:06d}.bin', 'u1') for m in marks if os.path.exists(f'{d}/wram_{m:06d}.bin')}


bases = [int(x) for x in sys.argv[2:]] or sorted(int(re.search(r'state_(\d+)', x)[1]) for x in glob.glob(f'{A}/ref/{WHERE}/state_*.state'))
if not bases:
    sys.exit('no starts')
bad = 0
for base in bases:
    with cf.ThreadPoolExecutor(2) as ex:
        on, off = [j.result() for j in [ex.submit(go, base, x) for x in (1, 0)]]
    both = [m for m in on[2] if m in off[2]]
    apart = [m for m in both if (on[2][m] != off[2][m])[0x200:].any()]
    found, n = [], 0
    for p in sorted(glob.glob(on[1] + '/cap/*.png')):
        q = off[1] + '/cap/' + os.path.basename(p)
        if os.path.exists(q):
            a, b = (np.asarray(Image.open(f).convert('RGB')).astype(int) for f in (p, q))
            n += a.shape == b.shape == (224, W, 3)
            k = int((np.abs(a - b).max(2) > 12).sum()) if a.shape == b.shape else 10 ** 6
            if k:
                found.append((k, int(p[-10:-4]), a.astype('u1'), b.astype('u1')))
    wrong = bool(on[0] or off[0] or not both or apart or n < N // EVERY * 9 // 10)
    bad += wrong
    print('WRONG ' if wrong else 'ok    ', f'start {base}: exit {on[0]} {off[0]}, game memory the same at {len(both) - len(apart)} of {len(both)} marks; {len(found)} of {n} pictures differ, at most {max((f[0] for f in found), default=0)} dots', flush=True)
    used, tiles = [], []
    for k, i, a, b in sorted(found, key=lambda f: -f[0]):
        if all(abs(i - u) > 40 for u in used) and len(tiles) < 8:
            used.append(i)
            t = Image.new('RGB', (W, 450))
            t.paste(Image.fromarray(a), (0, 0)), t.paste(Image.fromarray(b), (0, 226))
            box = np.argwhere(np.abs(a.astype(int) - b).max(2) > 12)
            (y0, x0), (y1, x1) = box.min(0), box.max(0)
            pen = ImageDraw.Draw(t)
            pen.rectangle([x0 - 2, y0 + 224, x1 + 2, y1 + 228], outline='red'), pen.text((2, 436), f'{base}+{i}: {k} dots', fill='yellow')
            tiles.append(t)
    if tiles:
        s = Image.new('RGB', (4 * (W + 4), -(-len(tiles) // 4) * 454), (60, 90, 120))
        for j, t in enumerate(tiles):
            s.paste(t, (j % 4 * (W + 4), j // 4 * 454))
        s.save(f'{out}/{base:06d}.png')
    for d in (on[1], off[1]):
        shutil.rmtree(d, ignore_errors=True)
print('all as wanted; look at the sheets' if not bad else f'{bad} WRONG')
sys.exit(bad > 0)

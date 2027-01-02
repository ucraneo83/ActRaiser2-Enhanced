"""Every choice of SHAPE, measured in the whole window, in play and with the menu open:   python3 tools/test_shapes.py EXE NEW_DIR [STATE]      (WSL, ticket, ~2 minutes)

Asked for by UI Master (2026-12-31), after the user found 4:3 drawn 3:4 in another project's Android app. EXE: a build with the wide picture. For the Steam Deck, a
television, a phone sideways and upright, and a tablet: the picture's width against its height (4:3 = 1.333, 16:9 = 1.777, AUTO = the one of the two that fills more of the screen), its middle in
the window's middle, and the original columns as wide as they should be. The state must be a place where the picture is bright up to its edges: the start of Death Field.
Android itself: tools/test_android.sh (its place for the picture is compiled only there)."""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HOME = os.path.expanduser('~/ar2-recomp/')
SIZES = {'deck': (1280, 800), 'tv': (1920, 1080), 'phone': (2340, 1080), 'tablet': (2048, 1536), 'upright': (1080, 2340)}
SHAPES = {0: ('auto', None), 1: ('4x3', 4 / 3), 2: ('16x9', 16 / 9), 3: ('was16x10', 16 / 9)}          # 3: the older settings' 16:10 becomes 16:9
exe, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
state = sys.argv[3] if len(sys.argv) > 3 else HOME + 'ref/bases/state_128417.state'
os.makedirs(out)
bad, tiles = 0, []


def box(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(int).max(2) > 12
    x, y = np.flatnonzero(a.mean(0) > .05), np.flatnonzero(a.mean(1) > .05)
    return (x[0], y[0], x[-1] + 1, y[-1] + 1) if len(x) and len(y) else (0, 0, 1, 1)


def wanted(shape, w, h):
    if w < h * 1.15:
        return 4 / 3                                                   # held upright: never wide (the user, 2026-12-31)
    return SHAPES[shape][1] or (16 / 9 if (w / h) ** 2 > 4 / 3 * 16 / 9 else 4 / 3)         # AUTO: the one that leaves less of the screen empty (the user, 2027-01-01)


for size, (w, h) in SIZES.items():
    for shape, (name, _) in SHAPES.items():
        d = f'{out}/{size}_{name}'
        os.makedirs(d)
        # 4:3 is kept as "Widescreen = 0", as the menu writes it
        open(d + '/config.ini', 'w').write(f'[Graphics]\nOutputMethod = SDL-Software\nWindowSize = {w}x{h}\nWidescreen = {int(shape != 1)}\n')
        open(d + '/menu.ini', 'w').write(f'aspect={shape}\ngodmode=0\n')
        env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_HEADLESS_PRESENT='1', QM_SHARP='1', QM_OPEN='420', QM_SCRIPT='..s DA..s' + ('R...s' * 2 if not shape else ''),
                   SNESRECOMP_DUMP_DIR=d, **({'AR2_TEST_PHONE': '1'} if size in ('phone', 'tablet', 'upright') else {}), AR2_TEST_HINT=d + '/hint.ppm')
        subprocess.run(['nice', '-n', '19', exe, '--rom', HOME + 'ActRaiser2.sfc', '--no-launcher', '--data-dir', d, '--config', d + '/config.ini', '--load-state', state,
                        '--exit-at-frame', '620'], env=env, stdout=open(d + '/run.log', 'w'), stderr=subprocess.STDOUT, timeout=180)
        # From AUTO the other shapes are chosen one after another on the page: the paused picture must take each at once (Quintet's did not).
        looks = [('hint', 'in play', shape), ('window_00', 'menu', shape), ('window_01', 'widescreen page', shape)]
        looks += [(f'window_{k + 1:02d}', f'changed to {SHAPES[k][0]}', k) for k in (1, 2)] if not shape else []
        for f, what, now in looks:
            want = wanted(now, w, h)
            p = f'{d}/{f}.ppm'
            if not os.path.exists(p):
                print(f'{size:7}{name:6}{what:18} NO PICTURE')
                bad += 1
                continue
            im = Image.open(p).convert('RGB')
            x0, y0, x1, y1 = box(p)
            full = min(h, w / want)                                    # height of a picture that fits
            is_ = (x1 - x0) / (y1 - y0)
            # Changed on the page: the paused picture has nothing to show at new sides, they stay black until the menu closes (at a room's end one side). Its height tells the shape.
            part = f[-2:] in ('02', '03') and is_ < want
            ok = im.size == (w, h) and (part or abs(is_ / want - 1) < .02 and abs(x0 + x1 - w) <= 6) and abs(y0 + y1 - h) <= 6 and abs((y1 - y0) / full - 1) < .02
            bad += not ok
            print(f'{size:7}{name:6}{what:18} window {im.size}, picture {x1 - x0} x {y1 - y0} = {is_:.3f}, wanted {want:.3f}', 'ok' if ok else 'NOT AS WANTED', flush=True)
            im.save(p[:-3] + 'png')
            os.remove(p)
            im.thumbnail((430, 330))
            t = Image.new('RGB', (440, 345), (90, 0, 90))
            t.paste(im, (5, 13))
            ImageDraw.Draw(t).text((5, 0), f'{size} {name} {what}: {is_:.2f}', fill='white')
            tiles.append(t)
sheet = Image.new('RGB', (440 * 6, 345 * -(-len(tiles) // 6)))
for i, t in enumerate(tiles):
    sheet.paste(t, (i % 6 * 440, i // 6 * 345))
sheet.save(out + '/sheet.png')
print('all shapes as wanted' if not bad else f'{bad} NOT AS WANTED', out + '/sheet.png')
sys.exit(bool(bad))

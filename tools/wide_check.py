"""The wide picture against the original one: python3 tools/wide_check.py NAME [LAST_GAME_FRAME]   (WSL; needs a ticket)

Plays the route of an earlier tools/gf_compare.py NAME once more in the build (AR2_WIDE_EXE), at 16:9,
and compares it with that run of our own build: game memory must be the same, and so must the middle 256 columns of every
picture. Pictures in ~/ar2-recomp/ref/wide_NAME/cap, sheets of them in sheet_N.png. OUT_ONLY=1: only compare again."""
import glob
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HOME = os.path.expanduser('~/ar2-recomp/')
EXE = os.environ.get('AR2_WIDE_EXE', HOME + 'projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp')
W, SIDE = 342, 43


def main():
    name = sys.argv[1]
    old, out = HOME + 'ref/gf_' + name, HOME + 'ref/wide_' + name
    marks = sorted(int(p[-10:-4]) for p in glob.glob(old + '/our/wram_*.bin'))
    end = int(sys.argv[2]) if len(sys.argv) > 2 else marks[-1] + 1
    marks = [n for n in marks if n < end]
    if not os.environ.get('OUT_ONLY'):
        shutil.rmtree(out, ignore_errors=True)
        for d in ('our', 'cap', 'data'):
            os.makedirs(f'{out}/{d}')
        god = 'godmode=1' in open(old + '/data/menu.ini').read()
        open(out + '/data/menu.ini', 'w').write(f'aspect=2\ngodmode={int(god)}\nlimitsprites=1\nslowdown=1\n')          # 2: 16:9
        open(out + '/data/config.ini', 'w').write('[Graphics]\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\nWidescreen = 1\n')
        if not os.path.exists(old + '/sync.txt'):                                           # a run from before 2026-12-30
            os.environ.setdefault('STEADY', '1')
            import json
            from gf_compare import ROOM, Ref, script_of
            g, held, left = Ref(god=god), [], end + end // 8 + 3000
            for b, k in json.load(open(g.path(name + '_walk.s9x.json'))):
                held.append((b, min(k, max(left, 0))))
                left -= k
            g.power_on()
            open(old + '/sync.txt', 'w').write(f'{ROOM:x}:' + ','.join(script_of(g, held)[2]))
        sync = open(old + '/sync.txt').read()
        env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30', AR2_WIDE_LOG='1', AR2_WIDE_RULES=os.environ.get('AR2_WIDE_RULES', '0'),
                   AR2_TEST_STEADY=os.environ.get('STEADY', '1'), SNESRECOMP_INPUT_SYNC=sync,
                   SNESRECOMP_RAM_SAVE=f'{out}/our:' + ','.join(map(str, marks)),
                   SNESRECOMP_INPUT_CLOCK_LOG=out + '/clock.txt', SNESRECOMP_EXIT_AFTER_GAME_FRAME=str(end))
        with open(out + '/run.log', 'w') as log:
            r = subprocess.run(['nice', '-n', '15', EXE, '--rom', HOME + 'ActRaiser2.sfc', '--no-launcher', '--data-dir', out + '/data',
                                '--config', out + '/data/config.ini', '--input-script', old + '/script.txt',
                                '--capture-out', out + '/cap', '--capture-size', f'{W}x224', '--capture-every', '60',
                                '--exit-at-frame', str(end * 2 + 4000), '--unpaced'], env=env, stdout=log, stderr=log)
        print('exit', r.returncode)
        if r.returncode:
            return 1
    a, b = (open(d + '/clock.txt').read().split('\n') for d in (old, out))
    first = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), None)
    print('clock the same for', len(b) if first in (None, len(b) - 1) else first, 'of', len(b), 'frames')
    bad, lost = [], 0
    for n in marks:
        p = [f'{d}/our/wram_{n:06d}.bin' for d in (old, out)]
        if os.path.exists(p[0]) != os.path.exists(p[1]):       # one of the two did not get so far
            lost += 1
        elif os.path.exists(p[1]):
            d = np.where(np.fromfile(p[0], 'u1') != np.fromfile(p[1], 'u1'))[0]
            if len(d):
                bad.append((n, len(d), [hex(x) for x in d[:4]]))
    print('memory compared at', len(marks), 'places, different at', len(bad), bad[:5], 'kept by one only:', lost)
    pics, diff, sides, narrow, compared = sorted(glob.glob(out + '/cap/*.png')), [], 0, 0, 0
    for p in pics:
        q = old + '/cap/' + os.path.basename(p)
        x = np.asarray(Image.open(p).convert('RGB')).astype(int)
        if x.shape[1] != W:                                     # a picture that is not wide proves nothing
            narrow += 1
            continue
        sides += x[:, :SIDE].any() or x[:, W - SIDE:].any()
        if os.path.exists(q):
            compared += 1
            y = np.asarray(Image.open(q).convert('RGB')).astype(int)
            e = (np.abs(x[:, SIDE:SIDE + 256] - y).max(2) > 0).mean() * 100
            if e:
                diff.append((os.path.basename(p)[-10:-4], round(e, 2)))
    print(len(pics), 'pictures of size', Image.open(pics[0]).size, 'with something at the sides', sides, '; not wide:', narrow, '; middle compared in', compared, 'different in', len(diff), diff[:12])
    fault = first not in (None, len(b) - 1) or bad or diff or not sides or narrow or not compared or lost
    for i in range(0, len(pics), 30):
        m = Image.new('RGB', (6 * 262, 5 * 186))
        for k, p in enumerate(pics[i:i + 30]):
            at = (k % 6 * 262, k // 6 * 186)
            m.paste(Image.open(p).convert('RGB').resize((260, 170)), (at[0], at[1] + 12))
            ImageDraw.Draw(m).text(at, os.path.basename(p)[-10:-4], fill='white')
        m.save(f'{out}/sheet_{i // 30}.png')
    return 1 if fault else 0


if __name__ == '__main__':
    sys.exit(main())

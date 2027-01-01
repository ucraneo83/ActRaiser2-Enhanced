#!/usr/bin/env python3
"""REWIND (Select + R3, left, then the lower button): WSL, two cores, about 20 s, ticket:     python3 tools/test_rewind.py NEW_DIR [EXE]
From the start of stage 1, wide, nobody at the controls but the pretend controller that opens the strip, goes back and accepts. The test's frame clock only
counts forward, so going back is looked for in the game itself: after it, work memory at every mark must be that of a run without rewind one and the same number of frames earlier. With God mode off and on, and with fast
forward running, which must be off afterwards. One picture after it, wide."""
import concurrent.futures as cf, os, re, subprocess, sys
import numpy as np
from PIL import Image
A = os.path.expanduser('~/ar2-recomp')
HERE = os.path.dirname(os.path.abspath(__file__))
out = os.path.abspath(sys.argv[1])
os.makedirs(out)
EXE = sys.argv[2] if len(sys.argv) > 2 else A + '/projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp'
subprocess.run(f'gcc -O2 -shared -fPIC -w {HERE}/pad_shim.c -o {out}/pad.so $(sdl2-config --cflags) -ldl', shell=True, check=True)
BASE, N = 3919, 480
EACH, MARKS = range(BASE + 20, BASE + N), range(BASE + 20, BASE + N, 20)
SELECT, R3, LEFT, ACCEPT, R2 = 4, 8, 13, 0, 101
REWIND = [(4000, SELECT, 1), (4050, R3, 1), (4150, R3, 0), (4200, SELECT, 0)] + [(5000 + 200 * i + d, LEFT, 1 - d // 100) for i in range(20) for d in (0, 100)] + [(9500, ACCEPT, 1), (9600, ACCEPT, 0)]


def go(name, god, pad):
    marks = MARKS if pad else EACH
    d = f'{out}/{name}'
    os.makedirs(d + '/our')
    open(d + '/menu.ini', 'w').write(f'aspect=2\ngodmode={god}\n')
    open(d + '/config.ini', 'w').write('[Graphics]\nRenderer = software\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n')
    open(d + '/in.txt', 'w').write('1 -\n')
    open(d + '/pad.txt', 'w').writelines(f'{t} {b} {v}\n' for t, b, v in sorted(pad) or [(0, 0, 0)])
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', LD_PRELOAD=out + '/pad.so', PAD_SCRIPT=d + '/pad.txt', SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1',
               SNESRECOMP_GAME_FRAME_START=str(BASE), SNESRECOMP_INPUT_CLOCK_LOG=d + '/clock.txt', SNESRECOMP_RAM_SAVE=f'{d}/our:' + ','.join(map(str, marks)),
               SNESRECOMP_SCREENSHOT=d + '/shot.ppm', SNESRECOMP_SCREENSHOT_FRAME=str(N + 60))
    rc = subprocess.run([EXE, '--rom', A + '/ActRaiser2.sfc', '--no-launcher', '--data-dir', d, '--config', d + '/config.ini', '--load-state', f'{A}/ref/bases/state_{BASE:06d}.state',
                         '--exit-at-frame', str(N + 100)], cwd=d, env=env, stdout=open(d + '/log', 'w'), stderr=subprocess.STDOUT, timeout=90).returncode
    c = [tuple(map(int, x.split())) for x in open(d + '/clock.txt') if x.strip()]
    ram = {m: np.fromfile(f'{d}/our/wram_{m:06d}.bin', 'u1') for m in marks if os.path.exists(f'{d}/our/wram_{m:06d}.bin')}
    for m in ram:
        os.remove(f'{d}/our/wram_{m:06d}.bin')
    return rc, c, ram, d


bad = 0


def ok(what, good, got=''):
    global bad
    bad += not good
    print('ok    ' if good else 'WRONG ', what, got, flush=True)


with cf.ThreadPoolExecutor(2) as ex:
    J = {n: ex.submit(go, n, *a) for n, a in dict(plain=(0, []), back=(0, REWIND), plaingod=(1, []), backgod=(1, REWIND), backfast=(0, [(3000, R2, 1), (3100, R2, 0)] + REWIND)).items()}
    R = {k: j.result() for k, j in J.items()}
for n, ref, what in (('back', 'plain', 'God mode off'), ('backgod', 'plaingod', 'God mode on'), ('backfast', 'plain', 'out of fast forward')):
    rc, c, ram, d = R[n]
    was = R[ref][2]
    late = [m for m in ram if m > BASE + 300]                       # the strip opens in the 4th second, about frame 250; what follows is after it
    same = lambda a, b: not (a != b)[0x200:].any()
    found = [b for b in range(0, 250) if late and all(m - b in was and same(ram[m], was[m - b]) for m in late)]
    ok(f'{what}: the game goes back and plays on as it did from there', rc == 0 and len(late) > 5 and len(found) == 1 and 60 < found[0] < 180, f'exit {rc}, {found} frames back, the same at all {len(late)} marks after it' if found else f'exit {rc}, no such moment')
    sim = re.search(r'simulations=(\d+) presentations=(\d+) seconds=([0-9.]+)', open(d + '/log', errors='replace').read())
    if n == 'backfast':                                              # 3 s at normal speed, 1 s at twice that, 5.4 s in the strip, then 274 frames: 4.6 s; 2.3 s if it were still fast
        ok(f'{what}: normal speed again', bool(sim) and float(sim[3]) > 12.2, f'{sim[3] if sim else 0} seconds in all')
    im = np.asarray(Image.open(d + '/shot.ppm').convert('RGB')) if os.path.exists(d + '/shot.ppm') else np.zeros((224, 1, 3), 'u1')
    ok(f'{what}: the picture afterwards is wide and has something at both sides', im.shape[1] == 342 and im[:, :30].max() > 60 and im[:, -30:].max() > 60, im.shape)
print('all as wanted' if not bad else f'{bad} WRONG')
sys.exit(bad > 0)

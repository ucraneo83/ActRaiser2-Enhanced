"""RUN-AHEAD (CONTROLS) must not change the game:   python3 tools/test_run_ahead.py NEW_DIR [GAME_FRAMES]      (WSL, two processes, about a minute, ticket)

The same buttons from saved points of three stages with run-ahead 0, 1 and 3, in the wide picture, once plain and once with God mode: the work memory is compared at many game frames, and
the picture shown with run-ahead must be the one shown that many frames later without it. Also how long each run takes: the work grows with each frame looked ahead."""
import concurrent.futures as cf
import os
import subprocess
import sys
import time

import numpy as np

A = os.path.expanduser('~/ar2-recomp')
EXE = os.environ.get('AR2_EXE', A + '/projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp')
out, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 900
os.makedirs(out)


def go(base, ahead, god):
    d = f'{out}/{base}_{ahead}_{god}'
    os.makedirs(d + '/data')
    open(d + '/data/config.ini', 'w').write(f'[Graphics]\nRenderer = software\nOutputMethod = SDL-Software\n[General]\nRunAhead = {ahead}\n')
    open(d + '/data/menu.ini', 'w').write(f'aspect=2\ngodmode={god}\n')
    with open(d + '/in.txt', 'w') as f:
        f.writelines(x for x in open(A + '/ref/gf_whole/script.txt') if base - 200 <= int(x.split()[0]) <= base + n + 50)
    marks = range(base + 30, base + n - 20, 30)
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1', SNESRECOMP_GAME_FRAME_START=str(base), SNESRECOMP_RAM_SAVE=f'{d}:' + ','.join(map(str, marks)),
               SNESRECOMP_EXIT_AFTER_GAME_FRAME=str(base + n))
    t = time.time()
    rc = subprocess.run(['nice', '-n', '19', EXE, '--rom', A + '/ActRaiser2.sfc', '--no-launcher', '--data-dir', d + '/data', '--config', d + '/data/config.ini', '--input-script', d + '/in.txt', '--unpaced', '--load-state',
                         f'{A}/ref/bases/state_{base:06d}.state', '--exit-at-frame', str(n * 2 + 2000)], env=env, stdout=open(d + '/log', 'w'), stderr=subprocess.STDOUT).returncode
    t = time.time() - t
    m = {k: np.fromfile(f'{d}/wram_{k:06d}.bin', 'u1') for k in marks if os.path.exists(f'{d}/wram_{k:06d}.bin')}
    for k in m:
        os.remove(f'{d}/wram_{k:06d}.bin')
    return rc, t, m, f'[runahead] {ahead} frame' in open(d + '/log', errors='replace').read()


def pictures(base, ahead, k=220):
    import glob
    from PIL import Image
    d = f'{out}/pic{base}_{ahead}'
    os.makedirs(d + '/data')
    open(d + '/data/config.ini', 'w').write(f'[Graphics]\nRenderer = software\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n[General]\nRunAhead = {ahead}\n')
    open(d + '/data/menu.ini', 'w').write('aspect=2\ngodmode=1\n')
    with open(d + '/in.txt', 'w') as f:
        f.writelines(x for x in open(A + '/ref/gf_whole/script.txt') if base - 200 <= int(x.split()[0]) <= base + 20)          # then the buttons stay as they are: what is looked ahead is what comes
    subprocess.run(['nice', '-n', '19', EXE, '--rom', A + '/ActRaiser2.sfc', '--no-launcher', '--data-dir', d + '/data', '--config', d + '/data/config.ini', '--input-script', d + '/in.txt', '--unpaced', '--load-state',
                    f'{A}/ref/bases/state_{base:06d}.state', '--exit-at-frame', str(k), '--capture-out', d, '--capture-size', '342x224', '--capture-every', '1'],
                   env=dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1', SNESRECOMP_GAME_FRAME_START=str(base)), stdout=open(d + '/log', 'w'), stderr=subprocess.STDOUT)
    p = [np.asarray(Image.open(f).convert('RGB')) for f in sorted(glob.glob(d + '/frame_*.png'))]
    for f in glob.glob(d + '/frame_*.png'):
        os.remove(f)
    return p


bad = 0
with cf.ThreadPoolExecutor(2) as ex:
    J = {(b, a, g): ex.submit(go, b, a, g) for b in (3919, 128417, 231609) for g in (0, 1) for a in (0, 1, 3)}
    for (b, a, g), j in J.items():
        rc, t, m, on = j.result()
        if a == 0:
            continue
        ref = J[b, 0, g].result()
        d = {k: int((m[k] != ref[2][k])[0x200:].sum()) for k in ref[2] if k in m}
        ok = rc == 0 and on and len(d) >= len(ref[2]) > 8 and not any(d.values())
        bad += not ok
        print('ok    ' if ok else 'WRONG ', f'{"" if on else "RUN-AHEAD WAS NOT ON: "}stage from {b}, God mode {"on" if g else "off"}, run-ahead {a}: memory the same at {sum(v == 0 for v in d.values())} of {len(d)} places; {t:.0f} s against {ref[1]:.0f} s without', flush=True)
with cf.ThreadPoolExecutor(2) as ex:
    P = {(b, a): ex.submit(pictures, b, a) for b in (3919, 231609) for a in (0, 2)}
    for b in (3919, 231609):
        p, q = P[b, 0].result(), P[b, 2].result()
        same = [bool((q[i] == p[i + 2]).all()) for i in range(60, min(len(q), len(p) - 2))]
        moving = sum((p[i] != p[i + 1]).any() for i in range(60, len(p) - 1))
        ok = len(same) > 100 and sum(same) >= len(same) - 1 and moving > 50
        bad += not ok
        print('ok    ' if ok else 'WRONG ', f'stage from {b}: with run-ahead 2 {sum(same)} of {len(same)} pictures are those shown two later without it, sides included ({moving} of them differ from the next)')
print('all as wanted' if not bad else f'{bad} WRONG')
sys.exit(bool(bad))

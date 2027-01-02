#!/usr/bin/env python3
"""Every stage with the picture turned again and again (AR2_TEST_TURN): does anything get stuck, and what flies on or goes on? WSL, no window, two cores, about 3 minutes, ticket:
    python3 tools/turn_all.py NEW_DIR [GAME_FRAMES] [EVERY]          FROM=bosses: from the 48 places before the boss fights (tools/bosses_off.py)
From the 14 starting points of tools/gf_compare.py whole, on the recorded buttons, God mode on: wide and upright by turns, EVERY steps each. Counts what widescreen.c says it did and looks for a game
that stands still."""
import collections, concurrent.futures as cf, glob, os, re, subprocess, sys
A = os.path.expanduser('~/ar2-recomp/'); EXE = os.environ.get('AR2_EXE', A + 'projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp')
out = os.path.abspath(sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv) > 2 else 2400; EVERY = int(sys.argv[3]) if len(sys.argv) > 3 else 120; os.makedirs(out); FROM = A + 'ref/' + os.environ.get('FROM', 'bases')
rooms = [x.split('+')[0].split('@') + [x] for x in open(A + 'ref/gf_whole/sync.txt').read().split(':', 1)[1].split(',')]


def go(base):
    d = f'{out}/{base}'; os.makedirs(d)
    open(d + '/menu.ini', 'w').write('aspect=2\ngodmode=1\n'); open(d + '/config.ini', 'w').write('[Graphics]\nRenderer = software\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n')
    sync = [f'{[v for v, n, _ in rooms if int(n) <= base][-1]}@{base}'] + [x for _, n, x in rooms if base < int(n) <= base + N]
    plan = ' '.join(f'{(base + i * EVERY) & 0xFFFF}:{(342, 256)[i % 2]}' for i in range(N // EVERY + 1))
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1', AR2_WIDE_LOG='1', AR2_TEST_TURN=plan, SNESRECOMP_INPUT_SYNC='51a:' + ','.join(sync),
               SNESRECOMP_GAME_FRAME_START=str(base), SNESRECOMP_INPUT_CLOCK_LOG=d + '/clock.txt', SNESRECOMP_EXIT_AFTER_GAME_FRAME=str(base + N))
    rc = subprocess.run(['nice', '-n', '19', EXE, '--rom', A + 'ActRaiser2.sfc', '--no-launcher', '--data-dir', d, '--config', d + '/config.ini', '--input-script', A + 'ref/gf_whole/script.txt', '--unpaced',
                         '--load-state', f'{FROM}/state_{base:06d}.state', '--exit-at-frame', str(N * 3), '--capture-out', d, '--capture-size', '342x224', '--capture-every', '200'],
                        env=env, stdout=open(d + '/log', 'w'), stderr=subprocess.STDOUT, timeout=170).returncode
    c = [tuple(map(int, l.split())) for l in open(d + '/clock.txt')]; still = run = 0
    for (h, g), (h2, g2) in zip(c, c[1:]):
        run = run + 1 if g2 == g else 0; still = max(still, run)
    ev = [(int(a), b, w, int(x), int(y), pc) for a, b, w, x, y, pc in re.findall(r'\[kept\] step (\d+): (\w+) ([a-z ]+) at (-?\d+),(-?\d+) by (\w+)', open(d + '/log', errors='replace').read())]
    return base, rc, c[-1][1] - c[0][1], still, collections.Counter(w for _, _, w, *_ in ev), sorted({pc for _, _, w, _, _, pc in ev if w == 'goes on'})


with cf.ThreadPoolExecutor(2) as ex:
    for base, rc, steps, still, n, places in ex.map(go, sorted(int(re.search(r'_(\d+)', p).group(1)) for p in glob.glob(FROM + '/state_*.state'))):
        print(f'start {base}: exit {rc}, {steps} steps, longest standstill {still} pictures | {dict(n)} | {" ".join(places)}', flush=True)

#!/usr/bin/env python3
"""Does the game keep its speed whatever the screen does? At a Steam Deck's frame limit of 40 it ran at two thirds of its speed, with crackling sound (the user, 2027-01-01).
WSL, no window, in real time, ticket (about 9 s a case; after ActRaiser 1's test, with OpenGL added, which a Deck uses with HD MODE 7 on):
    python3 tools/test_screen.py NEW_DIR PROGRAM [PROGRAM ...]          HZ=40,60 for some screens only, WAY=sdl or gl for one way of drawing only, QUEUE=0,2 for
    how many finished pictures the graphics driver keeps waiting (real ones one to three), SIDE=n for n test runs side by side
Wanted at every screen: 60.1 steps a second (1 % allowed), as many pictures as the screen takes (at most 60), and an ordinary screen (59.79 Hz and more) loses none (one is allowed: the start)."""
import os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
A = os.path.expanduser('~/ar2-recomp/'); D = os.path.dirname(os.path.abspath(__file__)); out = os.path.abspath(sys.argv[1]); os.makedirs(out); bad = 0; N = int(os.environ.get('FRAMES', '480'))
subprocess.run(['cc', '-O2', '-shared', '-fPIC', D + '/screen_shim.c', '-o', out + '/screen.so', '-ldl', '-lm'], check=True)
ways = {'sdl': ('Renderer = software\nOutputMethod = SDL-Software', dict(SDL_VIDEODRIVER='dummy', SDL_RENDER_DRIVER='software', SNESRECOMP_HEADLESS_PRESENT='1')), 'gl': ('Renderer = opengl', dict(SDL_VIDEODRIVER='offscreen'))}


def one(case):
    k, exe, way, hz, q = case; d = f'{out}/{k}_{way}_{hz}_{q}'; os.makedirs(d); open(d + '/config.ini', 'w').write('[Graphics]\n' + ways[way][0] + '\n'); open(d + '/menu.ini', 'w').write('aspect=2\n')
    r = subprocess.run([exe, '--rom', A + 'ActRaiser2.sfc', '--no-launcher', '--load-state', A + 'ref/bases/state_003919.state', '--data-dir', d, '--config', d + '/config.ini', '--exit-at-frame', str(N)],
                       cwd=d, stdout=open(d + '/log', 'w'), stderr=subprocess.STDOUT, timeout=120, env=dict(os.environ, SDL_AUDIODRIVER='dummy', LD_PRELOAD=out + '/screen.so', SCREEN_HZ=hz, SCREEN_QUEUE=q, **ways[way][1]))
    t = open(d + '/log', errors='replace').read(); m = re.search(r'simulations=(\d+) presentations=(\d+) seconds=([\d.]+)', t); left = re.search(r'left out for a slower screen: (\d+)', t)
    if not m: return False, f'WRONG program {k} {way} {hz}: no totals, exit {r.returncode}'
    h = re.search(r'screen_shim: (\d+) pictures held', t)          # a test that holds nothing proves nothing (ActRaiser 1 found it so)
    if float(hz) and int(h[1] if h else 0) < .9 * int(m[2]): return False, f'THE SCREEN WAS NOT IMITATED: program {k} {way} {hz}'
    s, p, sec = int(m[1]) / float(m[3]), int(m[2]) / float(m[3]), float(m[3]); want = min(float(hz) or 60, 60)
    ok = r.returncode == 0 and abs(s - 60.1) < .6 and p >= want * .95 and not (left and (float(hz) or 60) > 59.5 and int(left[1]) > 1)
    return ok, ('ok   ' if ok else 'WRONG') + f' program {k}, {way}, screen {hz if float(hz) else "free":>5}, {q} waiting: {s:5.1f} steps, {p:5.1f} pictures a second' + (f' ({left[1]} left out)' if left else '')


cases = [(k, exe, way, hz, q) for k, exe in enumerate(sys.argv[2:]) for way in os.environ.get('WAY', 'sdl,gl').split(',')
         for q in os.environ.get('QUEUE', '0,2').split(',') for hz in os.environ.get('HZ', '30,40,45,50,59.79,59.94,60,90,120,0').split(',')]
with ThreadPoolExecutor(int(os.environ.get('SIDE', '1'))) as pool:
    for ok, line in pool.map(one, cases): bad += not ok; print(line, flush=True)
sys.exit(bad > 0)

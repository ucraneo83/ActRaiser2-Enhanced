#!/usr/bin/env python3
"""How much of the processor's time a picture takes: is there room on a Steam Deck? WSL, no window, ONE run at a time, nothing else running, ticket:
    python3 tools/cost.py NAME=PROGRAM [NAME=PROGRAM ...]          (about 15 s a program)
Intro with the blue fireballs, stage 1 and Death Field on the recorded buttons, at 16:10 as on a Deck: milliseconds of processor time a picture, on average over 600 of them (the starting of the program taken off).
16.7 ms are there; a Steam Deck's processor needs roughly half as much time again as this PC (an estimate)."""
import os, resource, subprocess, sys
A = os.path.expanduser('~/ar2-recomp/')
rooms = [x.split('+')[0].split('@') + [x] for x in open(A + 'ref/gf_whole/sync.txt').read().split(':', 1)[1].split(',')]


def go(exe, base, first, n, d):
    os.makedirs(d, exist_ok=True)
    open(d + '/menu.ini', 'w').write('aspect=3\ngodmode=1\n'); open(d + '/config.ini', 'w').write('[Graphics]\nRenderer = software\nOutputMethod = SDL-Software\n'); open(d + '/in.txt', 'w').write('0 -\n')
    a = [exe, '--rom', A + 'ActRaiser2.sfc', '--no-launcher', '--data-dir', d, '--config', d + '/config.ini', '--unpaced', '--exit-at-frame', str(first + n)]
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy')
    if base:
        env.update(SNESRECOMP_INPUT_CLOCK='ram:30', SNESRECOMP_GAME_FRAME_START=str(base), SNESRECOMP_INPUT_SYNC='51a:' + f'{[v for v, m, _ in rooms if int(m) <= base][-1]}@{base}'); a += ['--input-script', A + 'ref/gf_whole/script.txt', '--load-state', f'{A}ref/bases/state_{base:06d}.state']
    else:
        a += ['--input-script', d + '/in.txt']
    b = resource.getrusage(resource.RUSAGE_CHILDREN)
    rc = subprocess.run(a, cwd=d, env=env, stdout=open(d + '/log', 'w'), stderr=subprocess.STDOUT, timeout=120).returncode
    e = resource.getrusage(resource.RUSAGE_CHILDREN); return rc, (e.ru_utime + e.ru_stime - b.ru_utime - b.ru_stime) * 1000


for one in sys.argv[1:]:
    name, exe = one.split('=', 1); said = []
    for what, base, a, b in (('intro, fireballs', 0, 3050, 3650), ('stage 1', 3919, 60, 660), ('Death Field', 128417, 60, 660)):
        d = f'/tmp/cost/{name}'; rc1, t1 = go(exe, base, 0, a, d); rc2, t2 = go(exe, base, 0, b, d)
        said.append(f'{what} {(t2 - t1) / (b - a):.1f} ms' + ('' if rc1 == rc2 == 0 else f' EXIT {rc1} {rc2}'))
    print(f'{name:10}', ' | '.join(said), flush=True)

#!/usr/bin/env python3
"""HD MODE 7 on the PICTURE page (port/src/fine_map.c): off by default (the user, 2027-01-01). WSL, two cores, ticket:
     python3 tools/test_fine_map.py NEW_DIR [EXE]                (the map, about 2 minutes)
     STAGES=1 python3 tools/test_fine_map.py NEW_DIR [EXE]       (every stage, about 3 minutes)
The map: the recorded whole game (ref/gf_whole/script.txt) from power-on to the map, in a window of 1280 x 800 that nobody sees, as on a Steam Deck with RENDERER = AUTO. The
window's own picture is kept twice a second and the places are counted where a column differs from the one beside it: the console's picture, enlarged, has at most two for each of
its own 256 columns (the edge between two may be a mixed dot, sharp_scale.h): 512; a finer map has far more. Only pictures with black sides count: the map is 4:3, the opening film
is wide. Cases: nothing chosen, with the framework's own line "Mode7Enabled = 1" and our older line hdmode7=1, which must not count; switched on, with that line at 0; on with REDUCED FLASHING, which must show the
filtered picture; switched on in the menu, for the next start. Game memory must be the same in all.
The stages: the same window pictures with it on and off, both through OpenGL: only a turning ground may differ, nothing else, the MENU button included (the message beside it is left out: it goes by the clock).
Needs click_shim.c and what gf_compare.py left."""
import concurrent.futures as cf, glob, os, re, subprocess, sys
import numpy as np
from PIL import Image
A = os.path.expanduser('~/ar2-recomp')
HERE = os.path.dirname(os.path.abspath(__file__))
out = os.path.abspath(sys.argv[1])
os.makedirs(out)
EXE = sys.argv[2] if len(sys.argv) > 2 else A + '/projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp'
subprocess.run(f'gcc -O2 -shared -fPIC -w {HERE}/click_shim.c -o {out}/click.so $(sdl2-config --cflags) -ldl', shell=True, check=True)
END, MARKS = 1300, (700, 800, 1000)                          # the map is there from game frame 625 to 3319
SCRIPT = [x for x in open(A + '/ref/gf_whole/script.txt') if int(x.split()[0]) < END]


def go(name, ini, menu='', own=1):
    d = f'{out}/{name}'
    os.makedirs(d + '/f')
    open(d + '/menu.ini', 'w').write('aspect=0\n' + ini)
    open(d + '/config.ini', 'w').write(f'[Graphics]\nRenderer = auto\nOutputMethod = SDL\nMode7Enabled = {own}\nMode7Scale = 8\n')
    open(d + '/in.txt', 'w').writelines(SCRIPT)
    e = dict(os.environ, HOME=d, SDL_VIDEODRIVER='offscreen', SDL_AUDIODRIVER='dummy', LD_PRELOAD=out + '/click.so', SHOTS=d + '/f', WIN_W='1280', WIN_H='800', SNESRECOMP_HEADLESS_PRESENT='1',
             SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1', SNESRECOMP_RAM_SAVE=f'{d}:' + ','.join(map(str, MARKS)))
    if menu:
        e.update(QM_OPEN='30', QM_SCRIPT=menu)
    subprocess.run(['nice', '-n', '19', EXE, '--rom', A + '/ActRaiser2.sfc', '--no-launcher', '--data-dir', d, '--config', d + '/config.ini', '--input-script', d + '/in.txt', '--unpaced', '--exit-at-frame', str(END + 500)],
                   cwd=d, env=e, stdout=open(d + '/log', 'w'), stderr=subprocess.STDOUT, timeout=240)
    log, fine, best = open(d + '/log', errors='replace').read(), 0, None
    for p in sorted(glob.glob(d + '/f/*.ppm')):
        x = np.asarray(Image.open(p).convert('RGB')).astype(int)
        if x[:, :60].max() > 8 or x[:, -60:].max() > 8 or x.max() < 100:
            continue
        n = int((np.abs(x[300:620, 1:] - x[300:620, :-1]).max(2) > 2).any(0).sum())
        if n >= fine:
            fine, best = n, p
    memory = [open(f, 'rb').read() for f in sorted(glob.glob(d + '/wram_*.bin'))]
    drawn = re.search(r'renderer initialized: (\w+)', log)
    return dict(columns=fine, best=best, memory=memory, drawn=drawn.group(1) if drawn else '?', shots=len(glob.glob(d + '/f/*.ppm')), filter='[reduced flashing] active' in log, log=log)


bad = 0


def ok(what, good, got=''):
    global bad
    bad += not good
    print('ok    ' if good else 'WRONG ', what, got, flush=True)


def stage(base, on):
    d = f'{out}/{base}_{on}'
    os.makedirs(d + '/f')
    open(d + '/menu.ini', 'w').write(f'aspect=0\ngodmode=1\n{"hdmap=1" if on else ""}\n')
    open(d + '/config.ini', 'w').write('[Graphics]\nRenderer = opengl\nOutputMethod = OpenGL\n')
    open(d + '/in.txt', 'w').writelines(x for x in open(A + '/ref/gf_whole/script.txt') if base - 200 <= int(x.split()[0]) <= base + 700)
    e = dict(os.environ, HOME=d, SDL_VIDEODRIVER='offscreen', SDL_AUDIODRIVER='dummy', LD_PRELOAD=out + '/click.so', SHOTS=d + '/f', EVERY='50', WIN_W='1280', WIN_H='800', SNESRECOMP_HEADLESS_PRESENT='1', QM_TOUCH='1',
             SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1', SNESRECOMP_GAME_FRAME_START=str(base))
    rc = subprocess.run(['nice', '-n', '19', EXE, '--rom', A + '/ActRaiser2.sfc', '--no-launcher', '--data-dir', d, '--config', d + '/config.ini', '--input-script', d + '/in.txt', '--unpaced', '--load-state',
                         f'{A}/ref/bases/state_{base:06d}.state', '--exit-at-frame', '610'], cwd=d, env=e, stdout=open(d + '/log', 'w'), stderr=subprocess.STDOUT, timeout=240).returncode
    log = open(d + '/log', errors='replace').read()
    return rc, 'renderer initialized: opengl' in log, 'HD GPU available' in log, d


if os.environ.get('STAGES'):
    bases = sorted(int(re.search(r'state_(\d+)', x)[1]) for x in glob.glob(A + '/ref/bases/state_*.state'))
    with cf.ThreadPoolExecutor(2) as ex:
        J = {(b, x): ex.submit(stage, b, x) for b in bases for x in (0, 1)}
        for b in bases:
            off, on = J[b, 0].result(), J[b, 1].result()
            pair = [(p, on[3] + '/f/' + os.path.basename(p)) for p in sorted(glob.glob(off[3] + '/f/*.ppm'))]
            pair = [(np.asarray(Image.open(p)).astype(int), np.asarray(Image.open(q)).astype(int)) for p, q in pair if os.path.exists(q)]
            for a, c in pair:                                                 # the message how to open the menu goes by the clock, not by the picture
                a[:54, 100:832] = c[:54, 100:832] = 0
            apart = [int((np.abs(a - c).max(2) > 2).sum()) if a.shape == c.shape else 10 ** 7 for a, c in pair]
            bright = sum(a.max() > 100 for a, _ in pair)
            ok(f'stage from {b}', off[:2] == on[:2] == (0, True) and on[2] and len(pair) == 12 and bright > 8 and not any(apart), f'{len(pair)} pictures, {sum(map(bool, apart))} differ, at most {max(apart, default=0)} dots')
            for k, (a, c) in enumerate(pair):
                if apart[k] == max(apart) and apart[k]:
                    Image.fromarray(np.hstack([a, c]).astype('u1')).save(f'{out}/{b}.png')
            for d in (off[3], on[3]):
                for f in glob.glob(d + '/f/*.ppm'):
                    os.remove(f)
    print('all as wanted' if not bad else f'{bad} WRONG: left off, right on, in NEW_DIR/<stage>.png')
    sys.exit(bad > 0)

with cf.ThreadPoolExecutor(2) as ex:
    J = dict(on=ex.submit(go, 'on', 'hdmap=1\n', own=0), first=ex.submit(go, 'first', 'hdmode7=1\n'), soft=ex.submit(go, 'soft', 'hdmap=1\n', '..DD..A..R...B..B..'), pick=ex.submit(go, 'pick', '', '..A..DDDDDDDD..sR..s.B..B..'))
    R = {k: j.result() for k, j in J.items()}
said = {k: f"{r['columns']} places, {r['shots']} pictures, drawn by {r['drawn']}" for k, r in R.items()}
ok("ON, the framework's line says off: finer, through OpenGL", R['on']['columns'] > 800 and R['on']['drawn'] == 'opengl', said['on'])
ok("nothing chosen, the framework's line and our older one say on: the console's picture, no OpenGL", 300 < R['first']['columns'] <= 520 and R['first']['drawn'] != 'opengl', said['first'])
ok('on with REDUCED FLASHING: the filtered picture, not the finer one', R['soft']['filter'] and 300 < R['soft']['columns'] <= 520, said['soft'])
ok('switched on in the menu: kept for the next start, this run stays as it was', 'hdmap=1' in open(out + '/pick/menu.ini').read() and 300 < R['pick']['columns'] <= 520, said['pick'])
m = R['on']['memory']
ok('game memory the same in all', len(m) == len(MARKS) and all(r['memory'] == m for k, r in R.items()), ' '.join(f"{k}:{len(r['memory'])}" for k, r in R.items()))
s = Image.new('RGB', (2 * 644, 3 * 404), (60, 90, 120))
for i, r in enumerate(R.values()):
    if r['best']:
        s.paste(Image.open(r['best']).resize((640, 400)), (i % 2 * 644, i // 2 * 404))
s.save(out + '/sheet.png')
if R['on']['best']:
    Image.open(R['on']['best']).save(out + '/fine.png')
for d in glob.glob(out + '/*/f/*.ppm'):
    os.remove(d)
print('all as wanted; look at sheet.png' if not bad else f'{bad} WRONG')
sys.exit(bad > 0)

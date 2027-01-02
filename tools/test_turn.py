#!/usr/bin/env python3
"""The phone is turned while playing: what was awake beside the picture must live on. WSL, no window, two cores, about a minute, ticket:
    python3 tools/test_turn.py NEW_DIR [START [GAME_FRAMES]]
The user, 2027-01-01: turned and turned back at once, nothing that was there may be gone; held still, and with nothing left outside, the game goes by 4:3; turned sideways, what should be there is
there in the very first picture. From a starting point of tools/gf_compare.py whole, on the recorded buttons, God mode on, the picture changes its width by itself (AR2_TEST_TURN).
  always   wide all the time                     blink    for 8 steps narrow, every 100 steps: every creature awake before is awake after, at the same place
  long     narrow for 150 steps, then wide again: every creature that was there is there, unless it is gone in a wide run too
  upright  narrow all the time                   beside SHAPE 4:3 ORIGINAL: what lives beside the picture is kept there, in the picture the same creatures
  back     narrow from the start, then wide      the first wide picture has its sprites at the sides
  ahead    as blink, with RUN-AHEAD 2: the same memory"""
import concurrent.futures as cf, glob, os, re, subprocess, sys
import numpy as np
A = os.path.expanduser('~/ar2-recomp/'); EXE = os.environ.get('AR2_EXE', A + 'projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp')
out = os.path.abspath(sys.argv[1]); BASE = int(sys.argv[2]) if len(sys.argv) > 2 else 3919; N = int(sys.argv[3]) if len(sys.argv) > 3 else 1200
os.makedirs(out); bad = 0; W = 342
rooms = [x.split('+')[0].split('@') + [x] for x in open(A + 'ref/gf_whole/sync.txt').read().split(':', 1)[1].split(',')]
TURNS = range(BASE + 150, BASE + N - 60, 100)
PLANS = dict(always=f'0:{W}', blink=f'{BASE}:{W} ' + ' '.join(f'{t}:256 {t + 8}:{W}' for t in TURNS), long=f'{BASE}:{W} {BASE + 300}:256 {BASE + 450}:{W}', upright=f'{BASE}:256', original=f'{BASE}:256', back=f'{BASE}:256 {BASE + 300}:{W}')
PLANS['always'] = f'{BASE}:{W}'; PLANS['ahead'] = PLANS['blink']
if os.environ.get('ONLY') == 'blink': PLANS = {k: PLANS[k] for k in ('always', 'blink')}          # for going through many places


def go(name):
    d = f'{out}/{name}'; os.makedirs(d + '/ram')
    open(d + '/menu.ini', 'w').write(f'aspect={1 if name == "original" else 2}\ngodmode=1\n')
    open(d + '/config.ini', 'w').write('[Graphics]\nRenderer = software\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n' + ('RunAhead = 2\n' if name == 'ahead' else ''))
    sync = [f'{[v for v, n, _ in rooms if int(n) <= BASE][-1]}@{BASE}'] + [x for _, n, x in rooms if BASE < int(n) <= BASE + N]
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1', AR2_WIDE_LOG='1', AR2_TEST_TURN=PLANS[name], SNESRECOMP_INPUT_SYNC='51a:' + ','.join(sync),
               SNESRECOMP_GAME_FRAME_START=str(BASE), SNESRECOMP_RAM_SAVE=f'{d}/ram:' + ','.join(map(str, range(BASE + 2, BASE + N))), SNESRECOMP_INPUT_CLOCK_LOG=d + '/clock.txt', SNESRECOMP_EXIT_AFTER_GAME_FRAME=str(BASE + N))
    rc = subprocess.run(['nice', '-n', '19', EXE, '--rom', A + 'ActRaiser2.sfc', '--no-launcher', '--data-dir', d, '--config', d + '/config.ini', '--input-script', A + 'ref/gf_whole/script.txt', '--unpaced',
                         '--load-state', f'{A}ref/bases/state_{BASE:06d}.state', '--exit-at-frame', str(N * 3), '--capture-out', d, '--capture-size', f'{W}x224', '--capture-every', '100'],
                        env=env, stdout=open(d + '/log', 'w'), stderr=subprocess.STDOUT, timeout=170).returncode
    ram = {int(p[-10:-4]): np.fromfile(p, 'u1') for p in glob.glob(d + '/ram/wram_*.bin')}          # there are dumps of other memories beside them
    for p in glob.glob(d + '/ram/*.bin'): os.remove(p)
    log = [tuple(map(int, m)) for m in re.findall(r'sides (\d+)\+(\d+) of (\d+), pieces (\d+) of (\d+), rules (\d+)\+(\d+), kept to (\d+)\+(\d+)', open(d + '/log', errors='replace').read())]
    clock = {}
    for l in open(d + '/clock.txt'):
        h, g = map(int, l.split()); clock.setdefault(g, h)
    return rc, ram, log, clock


def objects(r):
    w = lambda a: int(r[a]) | int(r[a + 1]) << 8
    o, got, k = w(0x87F), {}, 0
    while o and o < 0x2000 and k < 256:
        got[o] = (w(o), w(o + 2), w(o + 4) & 0x8000, w(0x10012 + o)); o = w(o + 0x2C); k += 1
    return got


def ok(what, good, got=''):
    global bad
    bad += not good
    print('ok    ' if good else 'WRONG ', what, '|', got, flush=True)


with cf.ThreadPoolExecutor(2) as ex:
    R = dict(zip(PLANS, ex.map(go, PLANS)))
ok('all runs end as they should, and the game list can be read at every step', all(r[0] == 0 and len(r[1]) > N * .8 and all(objects(x) for x in r[1].values()) for r in R.values()), {k: (r[0], len(r[1])) for k, r in R.items()})
ram = R['blink'][1]; lost, seen = [], 0
for t in TURNS:
    if t - 1 in ram and t + 10 in ram:
        a, b, c = objects(ram[t - 1]), objects(ram[t + 10]), objects(R['always'][1][t + 10]) if t + 10 in R['always'][1] else {}
        awake = [o for o in a if not a[o][2]]; seen += len(awake)
        lost += [(t, hex(o)) for o in awake if (o not in b or b[o][2]) and (o in c and not c[o][2])]          # unless the same happens without turning
ok(f'turned and back at once, {len(TURNS)} times: nobody is lost', not lost and seen >= len(TURNS), f'{seen} awake at the turns, lost {lost[:6]}')
same = [int((R['blink'][1][t] != R['always'][1][t]).sum()) for t in TURNS if t in R['blink'][1] and t in R['always'][1]]
print('       bytes that differ from a run without turning, at each turn:', same)
if len(PLANS) == 2: sys.exit(bad > 0)
a, b, c = objects(R['long'][1][BASE + 299]), objects(R['long'][1][BASE + 455]), objects(R['always'][1][BASE + 455])
gone = [hex(o) for o in a if o not in b and o in c]
ok('narrow for 150 steps, then wide: nobody is lost', not gone and bool(b) and bool(c), f'{len(a)} there before, {len(b)} after, {len(c)} in a run without turning; lost {gone}')
inside = lambda r: {o: v for o, v in objects(r).items() if not v[2]}
U, O = R['upright'][1], R['original'][1]; both = sorted(set(U) & set(O)); same = sum(inside(U[t]) == inside(O[t]) for t in both); more = [len(objects(U[t])) - len(objects(O[t])) for t in both]
print(f'       upright against 4:3 ORIGINAL: the same creatures at the same places in the picture in {same} of {len(both)} steps; kept beside it: up to {max(more)} more')
hurt = [t for t in both if U[t][0x91d] != O[t][0x91d]]
print('       health of the hero differs from 4:3 ORIGINAL at', len(hurt), 'steps', hurt[:3])
rc, ram, log, clock = R['back']; first = log[0] if log else None
ok('from narrow to wide: the first wide picture has its sprites', bool(log) and (first[3] > 0 or max(l[3] for l in log[:30]) == 0), f'pieces in the first pictures: {[l[3] for l in log[:8]]}')
common = [t for t in R['blink'][1] if t in R['ahead'][1]]; diff = [t for t in common if (R['blink'][1][t][0x200:] != R['ahead'][1][t][0x200:]).any()]
ok('with RUN-AHEAD the same game', len(common) > N * .8 and not diff, f'{len(common)} steps compared, {len(diff)} differ, first {diff[:1]}')
print('all as wanted' if not bad else f'{bad} WRONG'); sys.exit(bad > 0)

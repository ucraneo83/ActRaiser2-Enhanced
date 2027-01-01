#!/usr/bin/env python3
"""SLOWDOWN = REMOVED against ORIGINAL (PICTURE page). WSL, no window, two cores, ticket:

    python3 tools/slowdown.py NEW_DIR [GAME_FRAMES] [START ...]          (about 20 s a start and 2400 game frames)

From the starting points of tools/gf_compare.py whole both play the recorded buttons, which go by the game's own frame counter: the same step of the game gets the same
button in both. Counted: pictures in which that counter stood still, up to 8 in a row (more is a loading or a fade), and how often Native Pace helped. Compared at every
100th step: the whole work memory. The stack and a few counters of pictures may differ; an object, the health or the score may not: what differs is listed.
WAV=1: records the sound too. Method of ActRaiser 1's tools/slowdown.py (same maintainer)."""
import concurrent.futures as cf, glob, os, re, subprocess, sys, time
import numpy as np
A = os.path.expanduser('~/ar2-recomp/')
EXE = os.environ.get('AR2_EXE', A + 'projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp')
ROUTE, BASES = A + 'ref/gf_whole', A + 'ref/bases'
rooms = [x.split('+')[0].split('@') + [x] for x in open(ROUTE + '/sync.txt').read().split(':', 1)[1].split(',')]


def run(out, base, end, original):
    for d in ('our', 'data', 'cap'):
        os.makedirs(f'{out}/{d}')
    open(out + '/data/menu.ini', 'w').write(f'aspect=1\ngodmode=1\nlimitsprites=1\nslowdown={original}\n')
    open(out + '/data/config.ini', 'w').write('[Graphics]\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n')
    sync = [f'{[v for v, n, _ in rooms if int(n) <= base][-1]}@{base}'] + [x for _, n, x in rooms if base < int(n) <= end]
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1', AR2_TEST_PACE=os.environ.get('TRACE', '1'),
               SNESRECOMP_INPUT_SYNC='51a:' + ','.join(sync), SNESRECOMP_RAM_SAVE=f'{out}/our:' + ','.join(map(str, range(base + 100, end, 100))),
               SNESRECOMP_INPUT_CLOCK_LOG=out + '/clock.txt', SNESRECOMP_EXIT_AFTER_GAME_FRAME=str(end), SNESRECOMP_GAME_FRAME_START=str(base))
    t = time.time()
    with open(out + '/run.log', 'w') as log:
        rc = subprocess.run(['nice', '-n', '19', EXE, '--rom', A + 'ActRaiser2.sfc', '--no-launcher', '--data-dir', out + '/data', '--config', out + '/data/config.ini',
                             '--input-script', ROUTE + '/script.txt', '--exit-at-frame', str((end - base) * 2 + 4000), '--unpaced', '--load-state', f'{BASES}/state_{base:06d}.state',
                             '--capture-out', out + '/cap', '--capture-size', '256x224', '--capture-every', '400'] + (['--capture-wav', out + '/s.wav'] if 'WAV' in os.environ else []),
                            env=env, stdout=log, stderr=log).returncode
    c = [tuple(map(int, x.split())) for x in open(out + '/clock.txt') if x.strip()]
    slow = load = n = 0
    for (h, g), (h2, g2) in zip(c, c[1:]):
        if g2 == g:
            n += 1
        elif n:
            slow, load, n = slow + (n if n <= 8 else 0), load + (n if n > 8 else 0), 0
    said = re.findall(r'slowdown: (.*)', open(out + '/run.log', errors='replace').read())
    ram = {int(p[-10:-4]): np.fromfile(p, 'u1') for p in glob.glob(out + '/our/wram_*.bin')}
    for p in glob.glob(out + '/our/wram_*.bin'):
        os.remove(p)
    return dict(rc=rc, pictures=len(c), steps=c[-1][1] - c[0][1], slow=slow, load=load, said=said[-1] if said else '', ram=ram, ms=1000 * (time.time() - t) / max(1, len(c)))


def spans(at):
    out = []
    for a in at:
        if out and a - out[-1][1] <= 16:
            out[-1][1] = a
        else:
            out.append([a, a])
    return [f'{a:x}' if a == b else f'{a:x}-{b:x}' for a, b in out]


if __name__ == '__main__':
    out, length = os.path.abspath(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 2400
    starts = [int(x) for x in sys.argv[3:]] or sorted(int(re.search(r'_(\d+)', p).group(1)) for p in glob.glob(BASES + '/state_*.state'))
    os.makedirs(out)
    with cf.ThreadPoolExecutor(int(os.environ.get('JOBS', 2))) as ex:
        J = {(b, o): ex.submit(run, f'{out}/{b:06d}_{"original" if o else "removed"}', b, b + length, o) for b in starts for o in (1, 0)}
        for b in starts:
            o, r = J[b, 1].result(), J[b, 0].result()
            room = [v for v, n, _ in rooms if int(n) <= b][-1]
            print(f'start {b} room {room}: ORIGINAL stood still {o["slow"]} of {o["pictures"]} (loading {o["load"]}), REMOVED {r["slow"]} of {r["pictures"]} (loading {r["load"]}); '
                  f'{o["ms"]:.1f} and {r["ms"]:.1f} ms a picture; steps {o["steps"]} / {r["steps"]}, exit {o["rc"]} {r["rc"]}\n      {r["said"]}')
            both = sorted(set(o['ram']) & set(r['ram'])); diff = {m: np.flatnonzero(o['ram'][m] != r['ram'][m]) for m in both}
            first = next((m for m in both if len(diff[m]) > 400), None)
            often = {}
            for d in diff.values():
                for a in d.tolist():
                    often[a & ~15] = often.get(a & ~15, 0) + 1
            print(f'      memory: {len(both)} moments, {sum(not len(d) for d in diff.values())} the same to the byte, at most {max(map(len, diff.values()), default=0)} bytes differ' + (f', first more than 400 at step {first}' if first else '') +
                  '; where: ' + ' '.join(spans(sorted(often))[:24]), flush=True)

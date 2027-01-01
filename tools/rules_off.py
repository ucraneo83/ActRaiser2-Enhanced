"""The game's own rules with God mode OFF, in every stage: Snes9x beside our build on the same buttons, whole work memory compared.
     STEADY=1 python3 tools/rules_off.py [GAME_FRAMES] [START ...]      (WSL, one process, ticket: about 40 s a stage at 3000)

Starts from the states kept by tools/gf_compare.py whole (SAVE=auto) and plays that route's buttons. They were found with God mode on, so without it the hero is
hit, loses health and lives and begins again: that is wanted. Said for each stage: how often he was hit, lives lost, in Snes9x, and
at how many places the memory of the two differs. Damage, death, clock, score, enemies and loot are all in that memory. Build 17: 136 hits, 16 lives lost, the same at 1,666 of 1,677 places; at the
others one to three working bytes ($7E, $80, $06B6, $0742 and the like) that are the same again at the next place: the two are not stopped at the same instruction."""
import json
import os
import re
import shutil
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gf_compare import COUNTERS, EXE, ROOM, count  # noqa: E402
from ref import ROM, STEADY, Ref  # noqa: E402

LIVES, HEALTH = 0x91b, 0x91d
STEP = 25


def word(g, a):
    return g.ram(a) | g.ram(a + 1) << 8


def walk(g, held, base, length, where='bases', step=STEP, each=None, over=0):
    """The route's buttons in Snes9x from the state kept at game frame `base`. each(n, emulator frame) after each game frame. over: that many
    game frames more once the game is over, with B now and then."""
    g.load(f'{where}/{base}.s9x')
    f = skip = int(open(g.path(f'{where}/{base}.frame')).read())
    n, end, ended = base, base + length, None
    room, last = word(g, ROOM), count(g)
    script, rooms, ref, seen = [], [f'{room:x}@{base}'], {}, []
    was, hits, lost = (word(g, HEALTH), word(g, LIVES)), 0, 0
    for b, k in held + [[[], 10 ** 6]]:
        if skip >= k:
            skip -= k
            continue
        for _ in range(k - skip):
            if ended:                            # all lives gone: no route any more
                b = ['b'] if (n - ended) % 120 < 8 else []               # turns the angel's pages
            g.run(1, *b)
            f += 1
            c = count(g)
            if c != last:
                n += 1
                if not script or script[-1][1] != b:
                    script.append((n, b))
                if n % step == 0:
                    ref[n] = np.frombuffer(g.r.wram(), dtype='u1').copy()
                now = word(g, HEALTH), word(g, LIVES)
                hits += now[0] < was[0] and now[1] == was[1]
                lost += now[1] < was[1]
                was = now
                if each:
                    each(n, f)
            last = c
            r = word(g, ROOM)
            if r != room:
                rooms.append(f'{r:x}@{n}' + ''.join(f'+{a:x}={word(g, a):x}' for a in COUNTERS))
                seen.append(r)
            room = r
            if n < end and not ended and room < 20:            # game over, or the map: not a stage any more
                ended, end = n, n + over
            if n >= end:
                break
        skip = 0
        if n >= end:
            break
    return dict(base=base, end=end, script=script, rooms=rooms, ref=ref, seen=seen, hits=hits, lost=lost, was=was, over=ended)


def ours(g, w, out, where='bases', god=0, save=(), pictures=0, extra=()):
    """The same buttons in our build, from its own state of that place, and the memory of both compared:
    exit code, places, missing, [(game frame, bytes that differ, first of them)], places where leftovers on the stack differ."""
    shutil.rmtree(out, ignore_errors=True)
    for d in ('our', 'data', 'cap'):
        os.makedirs(f'{out}/{d}')
    base, end, ref = w['base'], w['end'], w['ref']
    open(out + '/script.txt', 'w').writelines(f"{m} {'+'.join(x.upper() for x in b) or '-'}\n" for m, b in w['script'])
    open(out + '/data/menu.ini', 'w').write(f'aspect=1\ngodmode={god}\nlimitsprites=1\nslowdown=1\n')
    open(out + '/data/config.ini', 'w').write('[Graphics]\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n')
    marks = sorted(m for m in ref if m < end - 5)
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1',
               SNESRECOMP_RAM_SAVE=f'{out}/our:' + ','.join(map(str, marks)), SNESRECOMP_INPUT_SYNC=f'{ROOM:x}:' + ','.join(w['rooms']),
               SNESRECOMP_INPUT_CLOCK_LOG=out + '/clock.txt', SNESRECOMP_EXIT_AFTER_GAME_FRAME=str(end), SNESRECOMP_GAME_FRAME_START=str(base))
    if save:
        env['SNESRECOMP_STATE_SAVE'] = g.path(where) + ':' + ','.join(map(str, save))
    with open(out + '/run.log', 'w') as log:
        rc = subprocess.run(['nice', '-n', '19', EXE, '--rom', ROM, '--no-launcher', '--data-dir', out + '/data', '--config', out + '/data/config.ini',
                             '--input-script', out + '/script.txt', '--exit-at-frame', str((end - base) * 2 + 4000), '--unpaced',
                             *(['--capture-out', out + '/cap', '--capture-size', '256x224', '--capture-every', str(pictures)] if pictures else []),
                             *extra, '--load-state', g.path(f"{w.get('from', where)}/state_{base:06d}.state")], env=env, stdout=log, stderr=log).returncode
    bad, missing, stack = [], 0, 0
    for m in marks:
        p = f'{out}/our/wram_{m:06d}.bin'
        if not os.path.exists(p):
            missing += 1
            continue
        d = np.where(ref[m] != np.fromfile(p, dtype='u1'))[0]
        d = d[(d >= 0x10) & ~((d >= 0x1f00) & (d < 0x2000))]             # not the scratch bytes
        stack += bool(((d >= 0x100) & (d < 0x200)).any())
        d = d[(d < 0x100) | (d >= 0x200)]                                # what an interrupt or a finished routine left below the stack's end
        if len(d):
            bad.append((m, len(d), [f'{i:x}' for i in d[:6]]))
        os.remove(p)
    return rc, len(marks), missing, bad, stack


def stage(g, held, base, length, out):
    w = walk(g, held, base, length)
    rc, marks, missing, bad, stack = ours(g, w, out)
    return rc, marks, missing, bad, w['hits'], w['lost'], w['was'], w['end'] - base, w['seen'], stack


def main():
    assert STEADY, 'STEADY=1 is needed'
    length = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    g, t0, wrong, total = Ref(god=False), time.time(), 0, [0, 0]
    held = json.load(open(g.path('whole_walk.s9x.json')))
    bases = [int(x) for x in sys.argv[2:]] or sorted(int(x[:-6]) for x in os.listdir(g.path('bases')) if re.fullmatch(r'\d+\.frame', x))
    if not bases:
        sys.exit('no starts: nothing was compared (gf_compare.py with SAVE=auto makes them)')
    for base in bases:
        rc, marks, missing, bad, hits, lost, was, played, seen, stack = stage(g, held, base, length, g.path(f'rules_off/{base:06d}'))
        wrong += bool(bad or rc or missing or not marks)
        total[0] += hits
        total[1] += lost
        print(f'{time.time() - t0:4.0f}s start {base}: {played} game frames, hit {hits} times, lives lost {lost}, at the end health {was[0]}, lives {was[1]}, rooms {seen};',
              f'memory the same at {marks - missing - len(bad)} of {marks} places (leftovers on the stack differ at {stack})' + (f'; exit {rc}, missing {missing}, first {bad[:3]}' if bad or rc or missing else ''), flush=True)
    print(f'hit {total[0]} times, {total[1]} lives lost;', 'the same game everywhere' if not wrong else f'{wrong} stages NOT THE SAME')
    return bool(wrong)


if __name__ == '__main__':
    sys.exit(main())

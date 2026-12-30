"""Play a route of tools/stages.py in the Snes9x core and in our build on the game's own frame count, and compare
work memory and pictures. Run in WSL: python3 tools/gf_compare.py NAME [STEP]     (GOD=1: both with God mode;
STEADY=1: both with one interrupt a step, see tools/ref.py; the routes of tools/playthrough.py need it)

A game frame is one step of the game's counter at $30. It stands still while the game loads or lags, so slowdown in
one of the two programs does not shift the buttons. Our build needs patches/snesrecomp-host.patch (clock ram:ADDR).
Results in ~/ar2-recomp/ref/gf_NAME: script.txt, memory of both, pairs of pictures (Snes9x left, ours right).
"""
import json
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref import ROM, Ref  # noqa: E402

EXE = os.environ.get('AR2_EXE', os.path.expanduser(
    '~/ar2-recomp/projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp'))


ROOM = 0x51a
COUNTERS = 0x30, 0xa8a              # the only values that differed in Benefic after a loading that ended a refresh later


def count(g):
    return g.ram(0x30) | g.ram(0x31) << 8


def script_of(g, held):
    """The route's buttons per game frame: [(game frame, buttons)], the number of game frames, and at which of them the
    room changed: there our build's count and the game's two running counters are put right (SNESRECOMP_INPUT_SYNC), because
    loading ends a refresh sooner or later in one of the two programs. Without such a difference it changes nothing."""
    n, last, out, room, rooms = 0, None, [], None, []
    for b, k in held:
        for _ in range(k):
            g.run(1, *b)
            c = count(g)
            if last is not None and c != last:
                n += 1
                if not out or out[-1][1] != b:
                    out.append((n, b))
            last = c
            r = g.ram(ROOM) | g.ram(ROOM + 1) << 8
            if r != room and n:
                rooms.append(f'{r:x}@{n}' + ''.join(f'+{a:x}={g.ram(a) | g.ram(a + 1) << 8:x}' for a in COUNTERS))
            room = r
    return out, n, rooms


def play(g, script, end, seen, took):
    """Power-on to game frame `end`; the buttons of game frame n are held until it is done. seen(n) after each.
    took gets how many frames each game frame took."""
    g.power_on()
    n, last, i, now = 0, None, 0, []
    first = f = 0
    while n < end:
        while i < len(script) and script[i][0] <= n + 1:
            now = script[i][1]
            i += 1
        g.run(1, *now)
        f += 1
        c = count(g)
        if last is not None and c != last:
            n += 1
            took.append(f - first)
            first = f
            seen(n)
        last = c


def main():
    name, step = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 100
    god = os.environ.get('GOD', '0') != '0'
    g = Ref(god=god)
    out = g.path('gf_' + name)
    shutil.rmtree(out, ignore_errors=True)
    for d in ('ref', 'our', 'cap', 'data'):
        os.makedirs(os.path.join(out, d))
    g.power_on()
    script, end, rooms = script_of(g, json.load(open(g.path(name + '_walk.s9x.json'))))
    with open(out + '/script.txt', 'w') as s:
        s.writelines(f"{n} {'+'.join(x.upper() for x in b) or '-'}\n" for n, b in script)
    open(out + '/sync.txt', 'w').write(f'{ROOM:x}:' + ','.join(rooms))          # for tools/wide_check.py
    marks = range(step, end, step)
    if os.environ.get('ONLY'):                      # ONLY=FROM-TO: memory at each of these game frames, and stop there
        a, end = map(int, os.environ['ONLY'].split('-'))
        marks = range(a, end)
    open(out + '/data/menu.ini', 'w').write(f'godmode={int(god)}\n')
    open(out + '/data/config.ini', 'w').write('[Graphics]\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n')
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30',
               AR2_TEST_STEADY=os.environ.get('STEADY', '0'),
               SNESRECOMP_RAM_SAVE=f'{out}/our:' + ','.join(map(str, marks)),
               SNESRECOMP_INPUT_SYNC=f'{ROOM:x}:' + ','.join(rooms), SNESRECOMP_INPUT_CLOCK_LOG=out + '/clock.txt', SNESRECOMP_EXIT_AFTER_GAME_FRAME=str(end))
    with open(out + '/run.log', 'w') as log:
        r = subprocess.run(['nice', '-n', '15', EXE, '--rom', ROM, '--no-launcher', '--data-dir', out + '/data',
                            '--config', out + '/data/config.ini', '--input-script', out + '/script.txt',
                            '--capture-out', out + '/cap', '--capture-size', '256x224', '--capture-every', '60',
                            '--exit-at-frame', str(end * 2 + 4000), '--unpaced'], env=env, stdout=log, stderr=log)

    for line in open(out + '/run.log', errors='replace'):
        if line.startswith('[input sync]'):
            print(line.strip())
    host = {}                                       # host frame -> game frame played in it
    for line in open(out + '/clock.txt'):
        h, n = map(int, line.split())
        host[h] = n
    ours = {}                                       # game frame -> host frames it took
    for n in host.values():
        ours[n] = ours.get(n, 0) + 1
    want = {}                                       # game frame -> picture of the host frame that finished it
    for p in sorted(os.listdir(out + '/cap')):
        h = int(p.split('_')[-1][:-4])
        if host.get(h + 1, host.get(h)) != host.get(h):
            want[host[h]] = p
    ram, pics = [], []

    def seen(n):
        p = f'{out}/our/wram_{n:06d}.bin'
        if n in marks and os.path.exists(p):
            a = np.frombuffer(g.r.wram(), dtype='u1')
            b = np.fromfile(p, dtype='u1')
            open(f'{out}/ref/wram_{n:06d}.bin', 'wb').write(a.tobytes())
            d = np.where(a != b)[0]
            d = d[(d >= 0x10) & ~((d >= 0x1f00) & (d < 0x2000))]
            ram.append((n, len(d), [hex(i) for i in d[:6]], a[0x94d], b[0x94d]))
            if os.environ.get('ONLY'):
                d = d[(d < 0x148) | (d > 0x1cd)]    # not the leftovers on the stack
                print(n, 'frames', took[-1], ours.get(n), 'differ', ' '.join(f'{i:x}:{a[i]:02x}/{b[i]:02x}' for i in d[:24]))
        if n in want:
            w, h, px = g.r.rgb()
            a = np.frombuffer(bytes(px), dtype='u1').reshape(h, w, 3)[:224]
            b = np.asarray(Image.open(out + '/cap/' + want[n]).convert('RGB'))[:224]
            pics.append((n, (np.abs(a.astype(int) - b).max(2) > 12).mean() * 100))
            Image.fromarray(np.hstack([a, b])).save(f'{out}/ref/pair_{n:06d}.png')

    took = []
    play(g, script, end, seen, took)
    print(name, 'exit', r.returncode, 'game frames', end, 'frames: Snes9x', sum(took), 'ours', len(host))
    print('extra frames (loading, slowdown) per 500 game frames, Snes9x/ours:',
          ' '.join(f'{sum(took[i:i + 500]) - len(took[i:i + 500])}/'
                   f'{sum(ours.get(j + 1, 1) - 1 for j in range(i, min(i + 500, end)))}' for i in range(0, end, 500)))
    print('memory, bytes that differ:', ' '.join(f'{n}:{d}' for n, d, *_ in ram))
    for x in [x for x in ram if x[3] != x[4]][:3]:
        print('  timer differs', x)
    print('pictures, % of dots that differ:', ' '.join(f'{n}:{d:.1f}' for n, d in pics))


if __name__ == '__main__':
    main()

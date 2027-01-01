"""Play a route of tools/stages.py in the Snes9x core and in our build on the game's own frame count, and compare
work memory and pictures. Run in WSL: python3 tools/gf_compare.py NAME [STEP]     (GOD=1: both with God mode;
STEADY=1: both with one interrupt a step, see tools/ref.py; the routes of tools/playthrough.py need it)

A game frame is one step of the game's counter at $30. It stands still while the game loads or lags, so slowdown in
one of the two programs does not shift the buttons. Our build needs patches/snesrecomp-host.patch (clock ram:ADDR).
SAVE=N1,N2 also keeps the state of both programs at these game frames (in the middle of a stage, never on the map: it loads in the
background) in ~/ar2-recomp/ref/bases; FROM=N then starts there instead of at power-on.
REF_ONLY=1: only the Snes9x half again, against what our build left in the results. SAVE=auto: 600 game frames into every stage.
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
COUNTERS = 0x30, 0xa8a, *range(0x508, 0x518, 2)      # differ after a loading that ended a refresh later: Benefic; the random numbers: Almetha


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


def play(g, held, end, seen, took, base=None):
    """The route again, emulator frame by emulator frame as script_of() played it, up to game frame `end`; seen(n, frame) after each game
    frame. Given to Snes9x by game frame, presses during the loading on the map got lost, and from Almetha on it went its own way
    (2026-12-31). took gets how many frames each game frame took."""
    n, last, at = 0, None, 0
    if base:
        n, at = base, int(open(g.path(f'bases/{base}.frame')).read())
        g.load(f'bases/{n}.s9x')
        last = count(g)
    else:
        g.power_on()
    f = first = at
    skip = at
    for b, k in held:
        if skip >= k:
            skip -= k
            continue
        for _ in range(k - skip):
            g.run(1, *b)
            f += 1
            c = count(g)
            if last is not None and c != last:
                n += 1
                took.append(f - first)
                first = f
                seen(n, f)
                if n >= end:
                    return
            last = c
        skip = 0


def main():
    name, step = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 100
    god = os.environ.get('GOD', '0') != '0'
    g = Ref(god=god)
    out = g.path('gf_' + name)
    again, held = 'REF_ONLY' in os.environ, json.load(open(g.path(name + '_walk.s9x.json')))
    if again:
        shutil.rmtree(out + '/ref', ignore_errors=True)
        end, rooms = int(open(out + '/end.txt').read()), open(out + '/sync.txt').read().split(':', 1)[1].split(',')
        script = []
    else:
        shutil.rmtree(out, ignore_errors=True)
        for d in ('our', 'cap', 'data'):
            os.makedirs(os.path.join(out, d))
        g.power_on()
        script, end, rooms = script_of(g, held)
        open(out + '/end.txt', 'w').write(str(end))
    os.makedirs(out + '/ref')
    with open(out + ('/unused.txt' if again else '/script.txt'), 'w') as s:
        s.writelines(f"{n} {'+'.join(x.upper() for x in b) or '-'}\n" for n, b in script)
    open(out + '/sync.txt', 'w').write(f'{ROOM:x}:' + ','.join(rooms))          # for tools/wide_check.py
    base = int(os.environ.get('FROM', 0))
    if os.environ.get('SAVE') == 'auto':
        at = [x.split('+')[0].split('@') for x in rooms]
        save = [int(n) + 600 for (was, _), (v, n) in zip(at, at[1:]) if was == 'a' and int(v, 16) > 10 and int(n) + 600 < end]
        print('states kept at', *save, flush=True)
    else:
        save = [int(x) for x in os.environ.get('SAVE', '').split(',') if x]
    os.makedirs(g.path('bases'), exist_ok=True)
    if base:                                        # the room there first, then only what is to come
        at = [x.split('+')[0].split('@') for x in rooms]
        rooms = [f'{[v for v, n in at if int(n) <= base][-1]}@{base}'] + [x for x, (_, n) in zip(rooms, at) if int(n) > base]
    marks = range(base // step * step + step, end, step)
    if os.environ.get('ONLY'):                      # ONLY=FROM-TO: memory at each of these game frames, and stop there
        a, end = map(int, os.environ['ONLY'].split('-'))
        marks = range(a, end)
    open(out + '/data/menu.ini', 'w').write(f'aspect=1\ngodmode={int(god)}\nlimitsprites=1\nslowdown=1\n')          # 4:3, and the console's limit, as in Snes9x
    open(out + '/data/config.ini', 'w').write('[Graphics]\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n')
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30',
               AR2_TEST_STEADY=os.environ.get('STEADY', '0'),
               SNESRECOMP_RAM_SAVE=f'{out}/our:' + ','.join(map(str, marks)),
               SNESRECOMP_INPUT_SYNC=f'{ROOM:x}:' + ','.join(rooms), SNESRECOMP_INPUT_CLOCK_LOG=out + '/clock.txt', SNESRECOMP_EXIT_AFTER_GAME_FRAME=str(end))
    if save:
        env['SNESRECOMP_STATE_SAVE'] = g.path('bases') + ':' + ','.join(map(str, save))
    if base:
        env['SNESRECOMP_GAME_FRAME_START'] = str(base)
    with open(out + ('/unused.txt' if again else '/run.log'), 'w') as log:
        r = subprocess.run(['true'] if again else ['nice', '-n', '15', EXE, '--rom', ROM, '--no-launcher', '--data-dir', out + '/data',
                            '--config', out + '/data/config.ini', '--input-script', out + '/script.txt',
                            '--capture-out', out + '/cap', '--capture-size', '256x224', '--capture-every', '60',
                            '--exit-at-frame', str((end - base) * 2 + 4000), '--unpaced',
                            *(['--load-state', g.path(f'bases/state_{base:06d}.state')] if base else [])], env=env, stdout=log, stderr=log)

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
    ram, pics, lost = [], [], 0

    def seen(n, frame):
        if n in save:
            open(g.path(f'bases/{n}.frame'), 'w').write(str(frame))
            g.save(f'bases/{n}.s9x')
            if os.path.exists(g.path(f'bases/{n}.s9x.god')):       # a new process of our build remembers no ground either
                os.remove(g.path(f'bases/{n}.s9x.god'))
        p = f'{out}/our/wram_{n:06d}.bin'
        if n in marks and os.path.exists(p):
            a = np.frombuffer(g.r.wram(), dtype='u1')
            b = np.fromfile(p, dtype='u1')
            open(f'{out}/ref/wram_{n:06d}.bin', 'wb').write(a.tobytes())
            d = np.where(a != b)[0]
            d = d[(d >= 0x10) & ~((d >= 0x1f00) & (d < 0x2000))]
            ram.append((n, len(d), [hex(i) for i in d[:6]], a[0x94d], b[0x94d], int(((d < 0x100) | (d >= 0x200)).sum())))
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
    play(g, held, end, seen, took, base)
    lost = sum(base < m <= end and not os.path.exists(f'{out}/our/wram_{m:06d}.bin') for m in marks)
    print(name, 'exit', r.returncode, 'game frames', base, 'to', end, 'frames: Snes9x', sum(took), 'ours', len(host))
    print('extra frames (loading, slowdown) per 500 game frames, Snes9x/ours:',
          ' '.join(f'{sum(took[i:i + 500]) - len(took[i:i + 500])}/'
                   f'{sum(ours.get(base + j + 1, 1) - 1 for j in range(i, min(i + 500, end - base)))}' for i in range(0, end - base, 500)))
    print('memory, bytes that differ:', ' '.join(f'{n}:{d}' for n, d, *_ in ram))
    for x in [x for x in ram if x[3] != x[4]][:3]:
        print('  timer differs', x)
    print('pictures, % of dots that differ:', ' '.join(f'{n}:{d:.1f}' for n, d in pics))
    # What counts: ours went on to the end, every mark was there, and nothing but the stack differs. At each change of room our counters are set to those of Snes9x
    # (SNESRECOMP_INPUT_SYNC), so a drift of the counters alone is not seen here; "extra frames" above shows it. Pictures: a person looks at those over 0.5 %.
    wrong = [x[0] for x in ram if x[5]]
    fault = bool(r.returncode or lost or not ram or wrong)
    print('memory the same at', len(ram) - len(wrong), 'of', len(ram), 'places' + (f', {lost} missing' if lost else '') + (f', not at {wrong[:8]}' if wrong else '') + f"; pictures over 0.5 %: {sum(d > .5 for _, d in pics)} of {len(pics)}:", 'NOT THE SAME' if fault else 'the same game')
    return fault


if __name__ == '__main__':
    sys.exit(main())

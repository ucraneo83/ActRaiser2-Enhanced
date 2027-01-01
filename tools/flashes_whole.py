"""Flashes in the whole game, bosses and stage ends included, as they are and with REDUCED FLASHING.   STEADY=1 python3 tools/flashes_whole.py START ...    (WSL, ticket)

Plays the whole game by script (God mode on) in the Snes9x core from the states of tools/rules_off.py, one stage each, and puts every picture through the filter of
our build (tools/flash_filter.c). Our build's pictures are the same as the core's (docs/STAGES.md). A change counts as in tools/find_flashes.py (after WCAG
2.3.1): at least a quarter of the picture lighter or darker by 0.1 within 5 pictures; two opposite ones are a flash; more than 6 changes = 3 flashes in any second are
too many. Scrolling past bright things counts too: look at the pictures (OUT/START_FRAME.png: the moments with most changes). A guide for looking, no safety test.
EVERY=2, 3, 4: as fast forward shows it, every second, third or fourth picture at 60 a second. FIGHT=N: only from a state of tools/bosses_off.py, 4,000 pictures."""
import ctypes as C
import json
import os
import re
import sys
import time
import zlib

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref import STEADY, Ref  # noqa: E402
from rules_off import ROOM, word  # noqa: E402

LIB = os.path.expanduser('~/ar2-recomp/fast/flash_filter.so')
KINDS = 'off', 'standard', 'maximum'
EVERY = int(os.environ.get('EVERY', 1))


class Changes:
    def __init__(self):
        self.last, self.hist, self.at = None, [], []

    def see(self, f, now):
        self.hist = self.hist[-5:] + [now]
        old = np.array(self.hist)
        low, high = old.min(0), old.max(0)
        up, down = ((now - low >= .1) & (low < .8)).mean(), ((high - now >= .1) & (now < .8)).mean()
        way = 1 if up >= .25 and up >= down else -1 if down >= .25 else 0
        if way and way != self.last:
            self.at.append(f)
            self.last, self.hist = way, self.hist[-1:]

    def seconds(self):
        """[(changes within 60 pictures, first of them)], the busiest first, not overlapping."""
        a, out = np.array(self.at), []
        while len(a):
            n = [int(((a >= x) & (a < x + 60)).sum()) for x in a]
            i = int(np.argmax(n))
            out.append((n[i], int(a[i])))
            a = a[(a < a[i] - 60) | (a >= a[i] + 60)]
        return out


def stage(g, lib, held, base, stop, out):
    where = 'bosses' if 'FIGHT' in os.environ else 'bases'
    g.load(f'{where}/{base}.s9x')
    f = skip = int(open(g.path(f'{where}/{base}.frame')).read())
    stop = min(stop, f + 4000) if where == 'bosses' else stop
    see, buf, rooms, kept = [Changes() for _ in KINDS], np.zeros(672, 'f4'), {}, {}
    lib.ff_reset()
    for b, k in held:
        if skip >= k:
            skip -= k
            continue
        for _ in range(k - skip):
            g.run(1, *b)
            f += 1
            d, w, h, pitch = g.r.frame
            if w == 256 and f % EVERY == 0:
                lib.ff_step(d, pitch // 2, buf.ctypes.data_as(C.c_void_p))
                for i, s in enumerate(see):
                    s.see(f // EVERY, buf[i * 224:i * 224 + 224].copy())
            if EVERY == 1 and see[0].at and f - see[0].at[-1] < 3:                   # the pictures around a change
                kept[f] = zlib.compress(d, 1), w, h, pitch
            r = word(g, ROOM)
            rooms[r] = rooms.get(r) or f
        skip = 0
        if f >= stop:
            break
    print(f'{base}: ' + '; '.join(f'{n}: {len(s.at)} changes, most in a second {(s.seconds() or [(0, 0)])[0][0]}, seconds with more than 6: {sum(c > 6 for c, _ in s.seconds())}' for n, s in zip(KINDS, see)))
    names = sorted((v, k) for k, v in rooms.items())
    for c, at in [x for x in see[0].seconds() if x[0] >= 4 and EVERY == 1][:12]:
        room = [k for v, k in names if v <= at][-1]
        left = [sum(at - 5 <= a < at + 65 for a in s.at) for s in see[1:]]
        print(f'   picture {at}, room {room}: {c} changes; with the option {left[0]}, at MAXIMUM {left[1]}')
        ps = [a for a in see[0].at if at <= a < at + 60 and a in kept][:12]
        sheet = Image.new('RGB', (6 * 258, 2 * 226))
        for i, a in enumerate(ps):
            d, *size = kept[a]
            g.r.frame = (zlib.decompress(d), *size)
            pw, ph, px = g.r.rgb()
            im = Image.frombytes('RGB', (pw, ph), px)
            ImageDraw.Draw(im).text((3, 212), str(a), fill='yellow')
            sheet.paste(im, (i % 6 * 258, i // 6 * 226))
        sheet.save(f'{out}/{base:06d}_{at}.png')
    sys.stdout.flush()


def main():
    assert STEADY, 'STEADY=1 is needed'
    g, t0 = Ref(god=True), time.time()
    lib = C.CDLL(LIB)
    held, out = json.load(open(g.path('whole_walk.s9x.json'))), g.path('flashes')
    os.makedirs(out, exist_ok=True)
    first = {int(v[:-6]): int(open(g.path('bases/' + v)).read()) for v in os.listdir(g.path('bases')) if re.fullmatch(r'\d+\.frame', v)}
    if 'FIGHT' in os.environ:
        return stage(g, lib, held, int(os.environ['FIGHT']), 10 ** 9, out)
    for b in [int(v) for v in sys.argv[1:]] or sorted(first):
        stage(g, lib, held, b, min([v for v in first.values() if v > first[b]], default=10 ** 9), out)
    print(f'{time.time() - t0:.0f}s')


if __name__ == '__main__':
    main()

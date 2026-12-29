"""Look for flashes in the routes of tools/stages.py, in the Snes9x core. Run in WSL: python3 tools/find_flashes.py [NAME ...]

A change counts when the relative luminance of at least a quarter of the picture (blocks of 16x16 dots) goes up or down
by 0.1 or more, from a darker value below 0.8, within 5 frames (WCAG 2.3.1's general flash). Two opposite changes are
one flash. Printed: number of flashes, most in one second, and where. A guide for looking, not a safety test.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref import Ref  # noqa: E402
from stages import AT  # noqa: E402

LIN = np.array([(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in np.arange(256) / 255])


def blocks(g):
    data, w, h, pitch = g.r.frame                       # RGB565
    a = np.frombuffer(data, dtype='<u2').reshape(h, pitch // 2)[:224, :256]
    lum = (.2126 * LIN[(a >> 11) << 3] + .7152 * LIN[(a >> 5 & 63) << 2] + .0722 * LIN[(a & 31) << 3])
    return lum.reshape(14, 16, 16, 16).mean((1, 3))


def scan(g, held):
    """[(frame, +1 or -1)] of the large changes."""
    ext = None                                          # per block: last extreme
    out, f, last = [], 0, None
    hist = []
    for b, k in held:
        for _ in range(k):
            g.run(1, *b)
            f += 1
            hist.append(blocks(g))
            if len(hist) > 6:
                hist.pop(0)
            now, old = hist[-1], np.array(hist)
            up = ((now - old.min(0) >= .1) & (old.min(0) < .8)).mean()
            down = ((old.max(0) - now >= .1) & (now < .8)).mean()
            way = 1 if up >= .25 and up >= down else -1 if down >= .25 else 0
            if way and way != last:
                out.append((f, way))
                last = way
                hist = hist[-1:]
    return out


def main():
    g = Ref()
    for n in sys.argv[1:] or AT:
        g.load(n + '_in.s9x')
        start = g.frame
        held = json.load(open(g.path(n + '_walk.s9x.json')))
        skip, play = start, []
        for b, k in held:                               # only what comes after the _in state
            cut = min(k, skip)
            skip -= cut
            if k > cut:
                play.append([b, k - cut])
        ch = scan(g, play)
        at = [start + f for f, _ in ch]
        most = max((sum(a <= x < a + 60 for x in at) for a in at), default=0)
        print(f'{n:9} changes {len(at):3} = flashes {len(at) // 2:3}, most changes in a second {most}', at[:24])


if __name__ == '__main__':
    main()

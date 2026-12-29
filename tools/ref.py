"""ActRaiser 2 in the Snes9x core, driven from Python without a window, and the same buttons for our build.

Built on FF4 Ultimate's test/retro.py (same maintainer), imported from ~/ff4/test. Run in WSL with python3.

    from ref import Ref
    g = Ref(); g.run(600); g.tap('start'); g.run(20, 'right', 'b'); g.shot('x.png')
    g.save('map.s9x'); g.load('map.s9x')            # a state remembers the buttons that led to it
    g.route('route.txt')                            # all buttons since power-on, for --input-script of our build
"""
import json
import os
import sys

sys.path.insert(0, os.path.expanduser('~/ff4/test'))
import ctypes as C  # noqa: E402
from retro import BUTTONS, CORES, Retro  # noqa: E402

ROM = os.path.expanduser('~/ar2-recomp/ActRaiser2.sfc')


class Core(Retro):
    def _audio(self, data, frames):
        if self.sound is not None and data and frames:
            self.sound += C.string_at(data, frames * 4)      # 16-bit stereo, 32040 a second
        return frames

    sound = None


class Ref:
    def __init__(self, rom=ROM, work='~/ar2-recomp/ref'):
        self.work = os.path.expanduser(work)
        os.makedirs(self.work, exist_ok=True)
        self.r = Core(CORES['.sfc'], rom, sysdir=self.work)
        self.r.skip_film = self.r.flat = False       # FF4's own: START at the film, window colours
        self.held = []                               # [[buttons, frames], ...] since power-on
        self.r.save_state(self.path('poweron.s9x'))

    @property
    def frame(self):
        return sum(n for _, n in self.held)

    def power_on(self):
        """Back to power-on."""
        self.r.load_state(self.path('poweron.s9x'))
        self.held = []

    def run(self, n=1, *buttons):
        b = sorted(buttons)
        self.r.held = {BUTTONS[x] for x in b}
        self.r.run(n)
        if self.held and self.held[-1][0] == b:
            self.held[-1][1] += n
        else:
            self.held.append([b, n])

    def tap(self, *buttons, hold=6, wait=14):
        self.run(hold, *buttons)
        self.run(wait)

    def path(self, name):
        return name if os.path.isabs(name) else os.path.join(self.work, name)

    def save(self, name):
        self.r.save_state(self.path(name))
        json.dump(self.held, open(self.path(name) + '.json', 'w'))

    def load(self, name):
        self.r.load_state(self.path(name))
        self.held = json.load(open(self.path(name) + '.json'))

    def ram(self, addr, n=1):
        d = self.r.wram()[addr:addr + n]
        return d[0] if n == 1 else bytes(d)

    def shot(self, name):
        self.r.frame_png(self.path(name))

    def route(self, name):
        names = {k: k.upper() for k in BUTTONS}
        f = 0
        with open(self.path(name), 'w') as out:
            for b, n in self.held:
                out.write(f"{f} {'+'.join(names[x] for x in b) or '-'}\n")
                f += n

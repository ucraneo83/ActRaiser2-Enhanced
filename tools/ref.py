"""ActRaiser 2 in the Snes9x core, driven from Python without a window, and the same buttons for our build.

Built on FF4 Ultimate's test/retro.py (same maintainer), imported from ~/ff4/test. Run in WSL with python3.

    from ref import Ref
    g = Ref(); g.run(600); g.tap('start'); g.run(20, 'right', 'b'); g.shot('x.png')
    g.save('map.s9x'); g.load('map.s9x')            # a state remembers the buttons that led to it
    g.route('route.txt')                            # all buttons since power-on, for --input-script of our build
    Ref(god=True)                                   # with our build's God mode (needs tools/fastcore.c built)
"""
import json
import os
import sys

sys.path.insert(0, os.path.expanduser('~/ff4/test'))
import ctypes as C  # noqa: E402
from retro import BUTTONS, CORES, Retro  # noqa: E402

ROM = os.path.expanduser('~/ar2-recomp/ActRaiser2.sfc')
STEADY = os.environ.get('STEADY', '0') != '0'


def rom_for_test():
    """STEADY=1 in the environment: a copy of the ROM, on this PC only, in which one refresh interrupt belongs to one
    step of the game. The wait at C0:BDDC first reads $4210; a refresh just before that read runs the interrupt but is
    then not seen, and the game waits for a second one. Whether that happens in slowdown depends on a few processor
    cycles, so two programs come apart there. Without the read (four NOPs) the refresh is seen. Slowdown stays as it is.
    Our build does the same in memory with AR2_TEST_STEADY=1 (port/src/main.c)."""
    if not STEADY:
        return ROM
    d, name = bytearray(open(ROM, 'rb').read()), ROM[:-4] + '-steady.sfc'
    assert d[0xbde0:0xbde8] == bytes.fromhex('af104200') * 2
    d[0xbde0:0xbde4] = b'\xea' * 4
    if not os.path.exists(name) or open(name, 'rb').read() != d:
        open(name + '.new', 'wb').write(d)
        os.replace(name + '.new', name)
    return name


class Core(Retro):
    def _audio(self, data, frames):
        if self.sound is not None and data and frames:
            self.sound += C.string_at(data, frames * 4)      # 16-bit stereo, 32040 a second
        return frames

    sound = None


class Ref:
    def __init__(self, rom=None, work='~/ar2-recomp/ref', god=False):
        self.work = os.path.expanduser(work)
        os.makedirs(self.work, exist_ok=True)
        self.r = Core(CORES['.sfc'], rom or rom_for_test(), sysdir=self.work)
        self.r.skip_film = self.r.flat = False       # FF4's own: START at the film, window colours
        self.held = []                               # [[buttons, frames], ...] since power-on
        self.r.save_state(self.path('poweron.s9x'))
        self.god = None
        if god:
            self.god = C.CDLL(os.path.expanduser('~/ar2-recomp/fast/fastcore.so'))
            self.god.god_size.restype = C.c_size_t
            self.god.fc_god(1)
            self.wram = C.c_void_p(self.r.lib.retro_get_memory_data(2))

    @property
    def frame(self):
        return sum(n for _, n in self.held)

    def power_on(self):
        """Back to power-on."""
        self.r.load_state(self.path('poweron.s9x'))
        self.held = []
        if self.god:
            self.god.god_put(None)

    def run(self, n=1, *buttons):
        b = sorted(buttons)
        self.r.held = {BUTTONS[x] for x in b}
        if self.god:
            for _ in range(n):
                self.r.run(1)
                self.god.god_frame(self.wram)
        else:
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
        if self.god:
            b = C.create_string_buffer(self.god.god_size())
            self.god.god_get(b)
            open(self.path(name) + '.god', 'wb').write(b.raw)

    def load(self, name):
        self.r.load_state(self.path(name))
        self.held = json.load(open(self.path(name) + '.json'))
        if self.god:
            p = self.path(name) + '.god'
            self.god.god_put(open(p, 'rb').read() if os.path.exists(p) else None)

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

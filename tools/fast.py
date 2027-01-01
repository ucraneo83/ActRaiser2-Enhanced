"""The Snes9x core without pictures or sound, for route searches: about ten times the speed of tools/ref.py. States are the
same as Ref's. Build tools/fastcore.c first (its second line) into ~/ar2-recomp/fast/fastcore.so."""
import ctypes as C
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref import rom_for_test  # noqa: E402

HOME = os.path.expanduser('~/ar2-recomp')
CORE = os.environ.get('FF4U_SNES_CORE', '/usr/lib/x86_64-linux-gnu/libretro/snes9x_libretro.so')
BIT = dict(b=1, y=2, select=4, start=8, up=16, down=32, left=64, right=128, a=256, x=512, l=1024, r=2048)


def mask(*b):
    return sum(BIT[x] for x in b)


def names(m):
    return sorted(k for k, v in BIT.items() if m & v)


class Fast:
    def __init__(self, rom=None):
        rom = rom or rom_for_test()
        lib = os.environ.get('FASTCORE')
        if not lib:                                          # built from our God mode: an older one would test an older God mode
            lib, here = HOME + '/fast/fastcore.so', os.path.dirname(os.path.abspath(__file__))
            newer = [f for f in (here + '/fastcore.c', here + '/../port/src/god_mode.c') if os.path.getmtime(f) > os.path.getmtime(lib)]
            if newer and not os.environ.get('FASTCORE_OLD'):
                raise RuntimeError(f'{lib} is older than {newer}: build it again (second line of tools/fastcore.c); FASTCORE_OLD=1 takes it all the same')
        self.lib = C.CDLL(lib)
        self.data = open(rom, 'rb').read()
        if not self.lib.fc_open(CORE.encode(), rom.encode(), self.data, C.c_size_t(len(self.data))):
            raise RuntimeError('the core refused the ROM')
        self.lib.fc_ram.restype = C.POINTER(C.c_uint8)
        self.lib.fc_size.restype = C.c_size_t
        self.m = C.cast(self.lib.fc_ram(), C.POINTER(C.c_uint8 * 0x20000))[0]
        self.n = self.lib.fc_size()
        self.buf = C.create_string_buffer(self.n)

    def god(self, on=True):
        """Our build's God mode (port/src/god_mode.c). Part of the states of this class, not of tools/ref.py's."""
        self.lib.fc_god(int(on))

    def run(self, m, n=1):
        self.lib.fc_run(m, n)

    def save(self):
        self.lib.fc_save(self.buf, C.c_size_t(self.n))
        return self.buf.raw

    def load(self, s):
        if not self.lib.fc_load(s, C.c_size_t(len(s))):
            raise RuntimeError('loading the state failed')

    def w(self, a):
        return self.m[a] | self.m[a + 1] << 8

    def s(self, a):
        v = self.w(a)
        return v - 65536 if v & 32768 else v

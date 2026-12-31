"""God mode: falling again while he still blinks from the rescue before. Up to build 15 he then fell for ever (Death Field, among the ships; Almetha, in the lava).
    python3 tools/test_god_fall.py          (WSL, a few seconds, no ticket; needs pt_death_in.s9x and pt_almetha_in.s9x of tools/playthrough.py and tools/fastcore.c)
FASTCORE=<another fastcore.so> tries another God mode."""
import os
import sys

os.environ.setdefault('STEADY', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fast import Fast, mask  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.expanduser('~/ar2-recomp/ref/')
bad = 0
for state, route in (('pt_death_in', 'god_fall.txt'), ('pt_almetha_in', 'god_fall_lava.txt')):
    f = Fast()
    f.god(True)
    f.load(open(f'{REF}{state}.s9x', 'rb').read() + open(f'{REF}{state}.s9x.god', 'rb').read())
    deepest, falls, was = 0, 0, 0
    for line in list(open(f'{HERE}/../routes/{route}')) + ['60 -']:
        n, b = line.split()
        for _ in range(int(n)):
            f.run(0 if b == '-' else mask(*b.split('+')), 1)
            deep = f.s(0x1032) - f.w(0x560) * 16            # below the room's lower edge
            deepest = max(deepest, deep)
            falls += was > 60 and deep < 0
            was = deep
    ok = deepest < 220 and was < 0 and f.w(0x91b) == 3
    bad += not ok
    print(f'{route}: rescued {falls} times, deepest {deepest} below the room, at the end {was}, lives {f.w(0x91b)}:', 'ok' if ok else 'WRONG: he falls on')
sys.exit(bad)

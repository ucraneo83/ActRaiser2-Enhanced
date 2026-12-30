"""God mode puts the hero back without harming the game's objects: python3 tools/test_god_rescue.py   (WSL, about 15 s)

Plays routes/god_rescue.txt (from New Game to the snail of Benefic) in the Snes9x core with God mode; in the last fight the
hero is put back twice. After every frame the game's chain of objects must be whole: each names the next (+$2C) and the one
before (+$2E), and no object in it has its slot on the list of free ones ($78). Builds 2 to 8 fail: the second rescue brought
back old links, and the game crashed 150 frames later."""
import os
import sys

os.environ['STEADY'] = '1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explore as E  # noqa: E402
from fast import Fast, mask  # noqa: E402

FIRST, FREE, NEXT, BEFORE = 0x87f, 0x78, 0x2c, 0x2e


def follow(f, x, off=NEXT):
    out = []
    while x and x not in out and len(out) < 200:
        out.append(x)
        x = f.w(x + off)
    return out, x


def fault(f):
    chain, end = follow(f, f.w(FIRST))
    if end:
        return f'the chain runs in a circle at {end:x}'
    wrong = [x for x, before in zip(chain, [0] + chain) if f.w(x + BEFORE) != before]
    if wrong:
        return f'wrong link back at {wrong[0]:x}'
    p, free = f.w(FREE), set()
    while f.w(p) and len(free) < 200:
        free.add(f.w(p))
        p += 2
    both = free & set(chain)
    return f'slot {min(both):x} is in use and free' if both else None


def main():
    f = Fast()
    f.god(True)
    t = rescues = 0
    last = None
    steps = [x.split() for x in open(os.path.dirname(os.path.abspath(__file__)) + '/../routes/god_rescue.txt')]
    for n, b in steps + [('900', '-')]:
        m = 0 if b == '-' else mask(*b.split('+'))
        for _ in range(int(n)):
            f.run(m, 1)
            t += 1
            if f.w(E.ROOM2) != 23 or f.w(E.HERO) != E.HERO_SLOT or t < 27000:       # the snail's room, after loading
                continue
            x = f.w(E.HX), f.w(E.HY)
            rescues += last is not None and max(abs(x[0] - last[0]), abs(x[1] - last[1])) > 40
            last = x
            bad = fault(f)
            if bad:
                print('FAULT  frame', t, bad, 'rescues', rescues)
                return 1
    print('ok     frames', t, 'rescues', rescues)
    return 0 if rescues >= 2 and f.w(E.ROOM2) == 23 else 1


if __name__ == '__main__':
    sys.exit(main())

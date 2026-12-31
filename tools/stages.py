"""Enter every stage from its password in the Snes9x core (tools/ref.py), by buttons only, and write the button
route of each for our build. Run in WSL: python3 tools/stages.py [NAME ...]

For each stage: NAME_in.s9x (state at the start of the stage), NAME.txt (route from power-on) in ~/ar2-recomp/ref.
The passwords come from public guides and stay out of this repository: ~/ar2-recomp/ref/passwords.txt, one
"NAME PASSWORD" per line.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref import Ref  # noqa: E402

KEYS = ['BCDFGH', 'JKLMNP', 'QRSTVW', 'XYZ!.']
PLACE = 0x971                   # number of the map place below the palace, 0 for none
MAP_X, MAP_Y = 0x46, 0x48
TIMER = 0x94d                   # seconds left in a stage, BCD; stands at $99 until play begins
AT = dict(industen=(700, 364), benefic=(740, 268), tortoise=(425, 348), altheria=(540, 330), modero=(755, 554),
          demon=(805, 500), death=(220, 308), almetha=(310, 244), palace=(105, 508), palace2=(105, 508),
          gratis=(300, 756), storm=(230, 684), tower=(530, 804), heim=(495, 610))
FIRST = dict(tower=(535, 834))  # a town whose people must be heard before the stage shows on the map (Humbleton)


def word(g, a):
    return g.ram(a) | g.ram(a + 1) << 8


def password(g, text):
    """From the title menu (state title.s9x) to the map."""
    g.tap('down', wait=20)
    g.tap('start', wait=200)
    x = y = 0
    for c in text:
        ty = next(j for j, r in enumerate(KEYS) if c in r)
        tx = KEYS[ty].index(c)
        while y != ty:
            g.tap('down' if ty > y else 'up', hold=4, wait=8)
            y += 1 if ty > y else -1
        while x != tx:
            g.tap('right' if tx > x else 'left', hold=4, wait=8)
            x += 1 if tx > x else -1
        g.tap('a', hold=4, wait=10)
    g.tap('start', wait=250)


def to_map(g):
    """Through the angel's words until the palace answers to the pad."""
    for _ in range(60):
        g.tap('b', wait=20)
        for _ in range(6):                      # B on the map would open the town's words again
            x = word(g, MAP_X)
            g.run(4, 'left')
            if word(g, MAP_X) == x - 4:
                return True
            g.run(20)
    return False


def go(g, tx, ty):
    for _ in range(3000):
        x, y = word(g, MAP_X), word(g, MAP_Y)
        b = [('right' if tx > x else 'left')] * (x != tx) + [('down' if ty > y else 'up')] * (y != ty)
        if not b:
            return True
        g.run(1, *b)
    return False


def walk(g, frames, seed):
    """To the right with jumps, blows and now and then a look around: the same for a name every time."""
    r = random.Random(seed)
    end = g.frame + frames
    while g.frame < end:
        way = r.choices(['right', 'left', 'down'], [8, 1, 1])[0]
        act = r.choice(['', 'b', 'y', 'y', 'bb'])
        if act == 'bb':                         # second press in the air: wings
            g.run(18, way, 'b')
            g.run(3, way)
            g.run(30, way, 'b')
        elif act:
            g.run(r.randrange(10, 26) if act == 'b' else 5, way, act)
        g.run(r.randrange(6, 30), way)


def main():
    table = dict(line.split() for line in open(os.path.expanduser('~/ar2-recomp/ref/passwords.txt')))
    names = sys.argv[1:] or list(AT)
    g = Ref()
    g.run(800)
    for _ in range(3):
        g.tap('start', wait=100)
    g.save('title.s9x')
    os.makedirs(g.path('in'), exist_ok=True)
    for n in names:
        g.load('title.s9x')
        if n in table:
            password(g, table[n])
        else:
            g.tap('start', wait=400)
        if AT[n] and not (n == 'heim' and n in table):  # with its password Deatheim starts by itself
            print(n, 'map', to_map(g), 'there', go(g, *AT[n]), 'place', g.ram(PLACE), end=' ')
            g.run(20)
            for _ in range(9):
                g.tap('a', wait=64)
        else:
            for _ in range(20):
                g.tap('b', wait=40)
        for _ in range(200):
            if g.ram(TIMER) == 0x98:
                break
            g.run(10)
        g.shot(f'in/{list(AT).index(n):02d}.png')
        g.save(n + '_in.s9x')
        start = g.frame
        walk(g, 3600, n)
        g.save(n + '_walk.s9x')
        g.route(n + '.txt')
        print('timer %02x' % g.ram(TIMER), 'play from', start, 'to', g.frame)


if __name__ == '__main__':
    main()

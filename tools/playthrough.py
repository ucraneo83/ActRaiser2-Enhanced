"""The whole game by script in the Snes9x core, New Game to credits: python3 tools/playthrough.py [STAGE ...]

Each stage: from the world map to its place, land, find a way through with explore.py, then play that way again from the
start of the stage without loading states. pt_STAGE.s9x (and .json, all buttons since power-on) is the state on the map
after it. Without arguments: every stage not beaten yet, in the order below. Nothing is written into the game.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explore as E  # noqa: E402
import stages as S  # noqa: E402
from fast import Fast, names  # noqa: E402
from ref import Ref  # noqa: E402

MAP = 10                                                    # $51a on the world map
LIMIT = float(os.environ.get('LIMIT', 1500))                # seconds of search a stage
WORKERS = int(os.environ.get('WORKERS', 2))


def say(*x):
    print(time.strftime('%H:%M:%S'), *x, flush=True)


def ended(f, z):
    """Does this state end on the world map by itself? (the last boss of a stage is beaten)"""
    f.load(E.zlib.decompress(z))
    for _ in range(300):
        f.run(0, 10)
        if f.w(E.ROOM2) == MAP:
            return f.w(E.HP) > 0
    return False


def enter(g, name):
    """From the map into the stage. False: the place does not let us in."""
    if not S.to_map(g):
        return False
    if S.AT[name] and not S.go(g, *S.AT[name]):
        return False
    say(name, 'place', g.ram(S.PLACE), 'at', S.word(g, S.MAP_X), S.word(g, S.MAP_Y))
    g.run(20)
    for _ in range(12):
        g.tap('a', wait=64)
        if g.ram(E.ROOM2) != MAP:
            break
    for _ in range(300):
        if g.ram(E.HPMAX) and g.ram(S.TIMER) == 0x98 and S.word(g, E.HERO) == E.HERO_SLOT:
            return True
        g.run(10)
    return False


def beat(g, name):
    start = open(g.path(f'pt_{name}_in.s9x'), 'rb').read()
    f, tried = Fast(), {}

    def stop(arch, rooms):
        for k, n in list(arch.items()):
            q = k[:3]
            if k[2] and k[3] == -99 and tried.get(q, (0, 0))[0] < 4 and (tried.get(q, (0, 0))[1] != id(n)):
                if q != list(rooms)[-1] and q in tried:
                    continue
                tried[q] = (tried.get(q, (0, 0))[0] + 1, id(n))
                if ended(f, n[4]):
                    stop.node = n
                    return True
        return False
    stop.node = None
    arch, rooms = E.explore(start, LIMIT, WORKERS, say, stop, keep=g.path(f'x_{name}.pkl'))
    if not stop.node:
        return False
    g.load(f'pt_{name}_in.s9x')
    for m, c in E.way(stop.node):
        g.run(c, *names(m))
    hp = g.ram(E.HP)
    for _ in range(300):
        g.run(10)
        if S.word(g, E.ROOM2) == MAP:
            break
    else:
        say(name, 'the way does not hold without loading states')
        return False
    g.run(1200)
    say(name, 'BEATEN health', hp, 'lives', g.ram(E.LIVES), 'frames', stop.node[1])
    g.save(f'pt_{name}.s9x')
    return True


def main():
    g = Ref()
    todo = sys.argv[1:] or list(S.AT)
    last = open(g.path('pt_last')).read().strip() if os.path.exists(g.path('pt_last')) else None
    if last is None:
        g.run(800)
        for _ in range(3):
            g.tap('start', wait=100)
        g.tap('start', wait=400)
        g.save('pt_new.s9x')
        last = 'new'
    for name in todo:
        if os.path.exists(g.path(f'pt_{name}.s9x')):
            continue
        g.load(f'pt_{last}.s9x')
        if not os.path.exists(g.path(f'pt_{name}_in.s9x')) and not enter(g, name):
            g.shot(f'pt_{name}_no.png')
            say(name, 'not open yet, or the way there failed')
            continue
        if not os.path.exists(g.path(f'pt_{name}_in.s9x')):
            g.save(f'pt_{name}_in.s9x')
            g.shot(f'pt_{name}_in.png')
        if not beat(g, name):
            say(name, 'NOT beaten')
            return 1
        last = name
        open(g.path('pt_last'), 'w').write(last)
    return 0


if __name__ == '__main__':
    sys.exit(main())

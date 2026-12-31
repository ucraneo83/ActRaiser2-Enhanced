"""A boss on whom tools/playthrough.py makes no progress:  FOE="46:1120" python3 tools/boss.py STAGE [SECONDS]     (WSL, one process, ticket)

tools/explore.py tries the whole room. This always goes on from the few states in which the boss has the least health, with short random
play, and puts what it finds into the stage's archive (x_STAGE.pkl) as places of the fight. Then start tools/playthrough.py again.
A boss who flees from room to room (Palace, second visit): name them all, FOE="69:1060/70:1060/71:1060".
A guard in one hall of a large room (Gratis): AREA=60,290,340,520 = start only from places in there (left, top, right, bottom).
CHARGE=0.4: that share of the moves are charged attacks (attack held, then let go), for a boss out of the sword's reach.
SLASH=0.6: that share are blows towards the boss, standing or in a jump: with full health the sword sends out a flash (Tanzra)."""
import os
import pickle
import random
import sys
import time
import zlib

os.environ.setdefault('STEADY', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explore as E  # noqa: E402

name, seconds = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 240
keep = os.path.expanduser(f'~/ar2-recomp/ref/x_{name}.pkl')
arch, rooms = pickle.load(open(keep, 'rb'))
f, r, t0 = E.core(), random.Random(), time.time()
AREA = [int(v) for v in os.environ.get('AREA', '-9999,-9999,99999,99999').split(',')]
area = lambda k: AREA[0] <= k[4] * 24 + 12 <= AREA[2] and AREA[1] <= k[5] * 24 + 12 <= AREA[3]
last = max((k[:3] for k in arch if k[1] in E.FOE and area(k)), key=lambda q: q[2])
level = {}                                                  # health of the boss -> [node, ...], the quickest first
for k, n in arch.items():
    if k[1] in E.FOE and k[2] == last[2] and k[3] != -99 and area(k):
        level.setdefault(-k[3], []).append(n)
if not level:                                               # places found while nobody counted as a boss
    for n in sorted((n for k, n in arch.items() if k[:3] == last and area(k)), key=lambda n: n[1])[:80]:
        f.load(zlib.decompress(n[4]))
        if E.boss(f):
            level.setdefault(E.boss(f), []).append(n)
print('health of the boss: places', {h: len(level[h]) for h in sorted(level)}, flush=True)
done = None


CHARGE, SLASH = float(os.environ.get('CHARGE', 0)), float(os.environ.get('SLASH', 0))


def move():
    if r.random() < SLASH:
        way, Y, B = E.mask('right' if f.s(E.FOE[f.w(E.ROOM2)]) > f.s(E.HX) else 'left') if f.w(E.ROOM2) in E.FOE else 0, E.mask('y'), E.mask('b')
        m = [(way, r.randrange(1, 4))]
        if r.random() < .4:                                 # in a jump
            m += [(r.choice([way, 0, 0]) | B, r.randrange(4, 26))]
        for _ in range(r.randrange(1, 4)):
            m += [(way * (r.random() < .3) | Y, 5), (0, r.randrange(6, 24))]
        return m
    if r.random() >= CHARGE:
        return E.macro(r)
    way, Y, B, D, U = r.choice([E.mask('right'), E.mask('left'), 0]), E.mask('y'), E.mask('b'), E.mask('down'), E.mask('up')
    m = [(way | Y, r.randrange(2, 20)), (Y, r.randrange(30, 110))]
    k = r.random()
    if k < .4:                                              # let go standing, crouching, looking up
        m += [(r.choice([0, 0, D, U, D | Y]), r.randrange(4, 16))]
    elif k < .7:                                            # let go in a jump
        m += [(way | B | Y, r.randrange(6, 28)), (r.choice([way, 0, D]), r.randrange(4, 30))]
    else:                                                   # let go in the air, with the wings
        m += [(way | B | Y, r.randrange(10, 28)), (way | Y, r.randrange(2, 8)), (way | B | Y, r.randrange(6, 40)), (r.choice([way, 0, D]), r.randrange(4, 30))]
    return m + [(0, r.randrange(0, 30))]


def health():
    """The boss's health, None while the rooms change"""
    if f.w(E.ROOM2) not in E.FOE or f.w(E.ROOM) or f.w(E.HERO) != E.HERO_SLOT or not f.w(E.FOE[f.w(E.ROOM2)] + 4):
        return None
    return E.boss(f)


while time.time() - t0 < seconds and not done:
    h = r.choices(sorted(level)[:3], [6, 2, 1][:len(level)])[0]
    n = r.choice(level[h][:40])
    f.load(zlib.decompress(n[4]))
    lives, acts, t = f.w(E.LIVES), [], 0
    for _ in range(r.choice([6, 10, 16, 24])):
        for m, c in move():
            f.run(m, c)
            acts.append((m, c))
            t += c
        if not E.alive(f, lives):
            break
        if len(E.FOE) > 1:                                  # he may flee: wait until the next room is there
            for _ in range(60):
                if f.w(E.HERO) == E.HERO_SLOT and not f.w(E.ROOM) and f.w(E.HPMAX):
                    break
                f.run(0, 10)
                acts.append((0, 10))
                t += 10
        now = health() if len(E.FOE) > 1 else E.boss(f)
        if now is not None and now < h:
            new = [f.w(E.HP), n[1] + t, n, list(acts), zlib.compress(f.save(), 1), 0, E.bcd(f.m[E.TIMER])]
            c = E.cell(f, last[2] + (now == 0))
            if now == 0:
                done = c
            if now not in level:
                print(f'{time.time() - t0:5.0f}s boss {now} hero at {f.s(E.HX)},{f.s(E.HY)} route {new[1]}', flush=True)
            level.setdefault(now, []).append(new)
            level[now].sort(key=lambda x: x[1])
            old = arch.get(c)
            if old is None or new[1] < old[1]:
                arch[c] = new
            if c[:3] not in rooms:
                rooms[c[:3]] = len(rooms)
            break
pickle.dump((arch, rooms), open(keep + '.new', 'wb'))
os.replace(keep + '.new', keep)
print('beaten' if done else 'not yet', done, {h: len(level[h]) for h in sorted(level)}, f'{time.time() - t0:.0f} s')

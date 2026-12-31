"""Moving platforms on which tools/playthrough.py makes no progress, because one has to wait for them:
HOPS="89:640,592,970,570;990,1060,520,556" python3 tools/hops.py STAGE X,Y [SECONDS]     (WSL, one process, ticket)

From the place of the stage's archive nearest to X,Y it goes from goal to goal: left, right, top, bottom of where the hero has to stand
next. Each try waits a while, then jumps, mostly with a second press for the wings. Tries that end where they began, on the same car a
while later, are gone on from too: some cars meet only after a long ride. What it finds goes into the archive."""
import os
import pickle
import random
import sys
import time
import zlib

os.environ.setdefault('STEADY', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explore as E  # noqa: E402

name, seconds = sys.argv[1], float(sys.argv[3]) if len(sys.argv) > 3 else 60
sx, sy = map(int, sys.argv[2].split(','))
room, goals = os.environ['HOPS'].split(':')
room, goals = int(room), [tuple(map(int, g.split(','))) for g in goals.split(';')]
keep = os.path.expanduser(f'~/ar2-recomp/ref/x_{name}.pkl')
arch, rooms = pickle.load(open(keep, 'rb'))
f, r, t0 = E.core(), random.Random(), time.time()
R, L, B, Y = E.mask('right'), E.mask('left'), E.mask('b'), E.mask('y')
top = max(k[2] for k in arch if k[1] == room)
k = min((k for k in arch if k[1] == room and k[2] == top and not k[6]), key=lambda k: abs(k[4] * 24 + 12 - sx) + abs(k[5] * 24 + 12 - sy))
nodes = [arch[k]]                                           # the quickest places on the platform reached last
print('from', k, 'route', arch[k][1], flush=True)


def there(g):
    return g[0] <= f.s(E.HX) <= g[1] and g[2] <= f.s(E.HY) <= g[3] and not f.w(E.HMOVE) & 0x200


for i, g in enumerate(goals):
    found, tries, t1, limit, first, later = [], 0, None, {}, nodes, []
    while time.time() - t0 < seconds and (len(found) < 6 and not (t1 and time.time() - t1 > 6)):
        n = r.choice(later if later and r.random() < .6 else first)
        f.load(zlib.decompress(n[4]))
        lives, acts, t, tries = f.w(E.LIVES), [], 0, tries + 1
        wait, y = r.randrange(0, limit.get(id(n), 600)), f.s(E.HY)      # he rides; which way to jump shows only after that
        f.run(0, wait)
        acts, t = [(0, wait)], wait
        if abs(f.s(E.HY) - y) > 12:                         # a pillar pushed him off: never wait that long again
            limit[id(n)] = max(wait, 8)
            continue
        if r.random() < .3:                                 # a while longer on the car: a blow, a step or a small jump
            for m, c in ((r.choice([0, R, L]) | Y, 5), (r.choice([0, R, L]), r.randrange(2, 12)), (r.choice([0, B]), r.randrange(4, 10)), (0, 30)):
                f.run(m, c)
                acts.append((m, c))
                t += c
        if t > 40 and abs(f.s(E.HY) - y) < 4 and not f.w(E.HMOVE) & 0x200 and E.alive(f, lives):
            later.append([f.w(E.HP), n[1] + t, n, list(acts), zlib.compress(f.save(), 1), 0, E.bcd(f.m[E.TIMER])])
            later = later[-60:]
        x = f.s(E.HX)
        way = r.choice([R, L, 0]) if g[0] < x < g[1] or r.random() < .1 else R if x <= g[0] else L
        plan = [(way, r.choice([0, 0, r.randrange(1, 24)]))]
        if r.random() < .9:
            plan += [(way | B, r.randrange(10, 30)), (r.choice([way, 0]), r.randrange(2, 12))]
            if r.random() < .8:
                plan += [(r.choice([way, way, 0, R, L]) | B, r.randrange(8, 90))]
            plan += [(r.choice([way, 0, R, L]), r.randrange(4, 40)), (0, 24)]
        for m, c in plan:
            while c > 0:
                d = min(c, 4)
                f.run(m, d)
                acts.append((m, d))
                t, c = t + d, c - d
                if there(g) or not E.alive(f, lives) or f.w(E.ROOM2) != room:
                    break
            else:
                continue
            break
        if there(g) and E.alive(f, lives) and f.w(E.ROOM2) == room:
            f.run(0, 8)
            acts.append((0, 8))
            if there(g):
                found.append([f.w(E.HP), n[1] + t + 8, n, acts, zlib.compress(f.save(), 1), 0, E.bcd(f.m[E.TIMER])])
                arch[E.cell(f, top)] = found[-1]
                t1 = t1 or time.time()
    print(f'{time.time() - t0:5.0f}s goal {i + 1} {g}: {len(found)} ways in {tries} tries', 'quickest', min((n[1] for n in found), default=None), flush=True)
    if not found:
        break
    nodes = found
pickle.dump((arch, rooms), open(keep + '.new', 'wb'))
os.replace(keep + '.new', keep)

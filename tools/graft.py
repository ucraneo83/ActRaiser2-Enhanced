"""Use an old way through a room again:  python3 tools/graft.py STAGE ROOM OLD_ARCHIVE.pkl [SECONDS]     (WSL, one process, ticket)

A way found from another start (other random numbers) does not hold as a whole, but its difficult pieces often do. This plays each piece of
the old way from the places of the new archive nearest to where it began, after waits of different length, and keeps what gets
further along the old way. Then start tools/playthrough.py again."""
import os
import pickle
import random
import sys
import time
import zlib

os.environ.setdefault('STEADY', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explore as E  # noqa: E402

name, room = sys.argv[1], int(sys.argv[2])
seconds = float(sys.argv[4]) if len(sys.argv) > 4 else 240
keep = os.path.expanduser(f'~/ar2-recomp/ref/x_{name}.pkl')
old, _ = pickle.load(open(sys.argv[3], 'rb'))
key = {id(n): k for k, n in old.items()}
n, way = min((n for k, n in old.items() if k[1] != room and n[2] is not None and key.get(id(n[2]), (0, 0))[1] == room), key=lambda n: n[1]), []
while n[2] is not None and key.get(id(n[2]), (0, 0))[1] == room:
    way.append((key[id(n[2])], n[3], key.get(id(n))))       # from, buttons, to
    n = n[2]
way.reverse()
del old, key
arch, rooms = pickle.load(open(keep, 'rb'))
f, r, t0 = E.core(), random.Random(), time.time()
far = lambda a, b: max(abs(a[4] - b[4]), abs(a[5] - b[5]))
best, last = 0, max((q for q in rooms if q[1] == room), key=lambda q: rooms[q])
print(len(way), 'pieces from', way[0][0][4] * 24, way[0][0][5] * 24, flush=True)
while time.time() - t0 < seconds and best < len(way):
    near = {}
    for i in range(max(0, best - 2), min(len(way), best + 3)):
        ks = [k for k in arch if k[1] == room and k[3] == -99 and far(k, way[i][0]) <= 2 and k[6] <= way[i][0][6]]
        if ks:
            near[i] = ks
    if not near:
        best += 1
        continue
    i = r.choice(sorted(near)[-2:])
    k = r.choice(near[i])
    n = arch[k]
    f.load(zlib.decompress(n[4]))
    lives, acts, t = f.w(E.LIVES), [], 0
    for m, c in [(0, r.choice([0, 0, 1, 2, 4, 8, 16, 32, 64]))] + [(m, max(1, c + r.choice([0, 0, 0, -1, 1, -2, 2]))) for m, c in way[i][1]]:
        if c:
            f.run(m, c)
            acts.append((m, c))
            t += c
    if not E.alive(f, lives) or (f.w(E.HERO) != E.HERO_SLOT and f.w(E.ROOM2) == room):
        continue
    if f.w(E.ROOM2) != room or f.w(E.ROOM):                 # through the exit: wait for the hero
        for _ in range(60):
            f.run(0, 10)
            acts.append((0, 10))
            t += 10
            if f.w(E.HERO) == E.HERO_SLOT and f.w(E.HPMAX) and not f.w(E.ROOM):
                break
    c = E.cell(f, last[2])
    if c not in arch or n[1] + t < arch[c][1]:
        arch[c] = [f.w(E.HP), n[1] + t, n, acts, zlib.compress(f.save(), 1), 0, E.bcd(f.m[E.TIMER])]
        rooms.setdefault(c[:3], len(rooms))
    if way[i][2] and (c[1] != room and way[i][2][1] == c[1] or c[1] == room and far(c, way[i][2]) <= 2) and i + 1 > best:
        best = i + 1
        print(f'{time.time() - t0:5.0f}s piece {best} of {len(way)}: room {c[1]} at {c[4] * 24},{c[5] * 24} route {n[1] + t}', flush=True)
pickle.dump((arch, rooms), open(keep + '.new', 'wb'))
os.replace(keep + '.new', keep)
print('through' if best == len(way) else 'not through', f'{time.time() - t0:.0f} s')

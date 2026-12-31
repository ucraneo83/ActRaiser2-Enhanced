"""Find a way through a stage in the Snes9x core by exploring: python3 tools/explore.py STATE OUT [SECONDS] [WORKERS]

STATE: a state of tools/ref.py (needs STATE.json, the buttons since power-on). The archive keeps, for every place in the
stage (room and a square of 24 dots), the best way there for each quarter of the health. Places seldom tried are tried first.
In a boss fight the place also counts the boss's health, so every hit on it is a step forward.
OUT.pkl gets the archive. Buttons only; with God mode (GOD=0 in the environment turns it off) as in our build.
The core runs in the worker processes alone: a second one in the same process would share its memory with the first.
"""
import multiprocessing as mp
import os
import pickle
import random
import sys
import time
import zlib

sys.setrecursionlimit(100000)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fast import Fast, mask  # noqa: E402

HERO, HX, HY, HSTATE, HMOVE = 0x649, 0x1030, 0x1032, 0x1034, 0x1036
LIVES, HP, HPMAX, ROOM, ROOM2, TIMER, BOSS = 0x91b, 0x91d, 0x91f, 0x518, 0x51a, 0x94d, 0x953
R, L, U, D, B, Y = (mask(x) for x in ('right', 'left', 'up', 'down', 'b', 'y'))


def macro(r):
    """A short piece of play: [(buttons, frames), ...]"""
    way = r.choices([R, L, 0], [5, 4, 1])[0]
    k = r.random()
    if k < .10:
        return [(way, r.randrange(6, 40))]
    if k < .28:                                             # a jump goes 48 dots high, 80 after a run
        way, back = r.choice([(R, L), (L, R)])
        m = [(back, r.randrange(6, 40))] * (r.random() < .5) + [(way, r.randrange(16, 44)), (way | B, r.randrange(16, 30))]
        if r.random() < .7:
            way = r.choice([way, way, back])
            m += [(way, r.randrange(1, 16)), (way | B, r.randrange(4, 70))]
        return m
    if k < .45:
        return [(way | B, r.randrange(4, 26)), (way, r.randrange(2, 24))]
    if k < .60:                                             # wings: second press in the air, held
        way2 = r.choice([way, way, R, L, 0])
        return [(way | B, r.randrange(10, 30)), (r.choice([way, 0, way2]), r.randrange(2, 14)),
                (way2 | B, r.randrange(10, 80)), (r.choice([way2, 0]), r.randrange(1, 16))]
    if k < .78:
        return [(way | Y, 5), (way, r.randrange(4, 16))]
    if k < .86:
        return [(way | B, r.randrange(6, 20)), (way | Y, 5), (way, r.randrange(4, 14))]
    if k < .92:                                             # dive with the sword
        return [(way | B, r.randrange(10, 24)), (D | Y, 6), (D, r.randrange(4, 24))]
    if k < .95:
        return [(D, r.randrange(4, 12)), (D | Y, 5), (D, r.randrange(4, 14))]
    if k < .97:
        return [(U, r.randrange(4, 40))]
    if k < .98:
        return [(D | B, 6), (0, r.randrange(4, 16))]
    return [(0, r.randrange(4, 50))]


# A boss among small enemies: FOE="29:1060" = in room 29 ($051A) follow the health of the object at $1060 (it is at
# $7F2014 + the object's address), not that of the enemy last hit. tools/room_map.py shows the objects.
FOE = {int(r): int(o, 16) for r, o in (x.split(':') for x in filter(None, os.environ.get('FOE', '').split('/')))}


def boss(f):
    """Health of the enemy last hit, if it is a big one; 0 for none"""
    if f.w(ROOM2) in FOE:
        o = FOE[f.w(ROOM2)]
        return 0 if f.w(o + 4) & 0x100 else f.w(0x12014 + o)  # $0100: it is dying; the health may be full again then
    return f.w(BOSS) if f.w(BOSS + 2) >= 8 else 0


def cell(f, won):
    """(room, room, bosses beaten, minus the boss's health, x, y, in the air,
    quarter of the health), so that healthy ways go on beside faster ones that were hit: the first four order the progress"""
    h, q = boss(f), 24
    if h:
        q = 48
    air = f.w(HMOVE) >> 9 & 1
    return (f.w(ROOM), f.w(ROOM2), won, -h if h else -99, f.s(HX) // q, f.s(HY) // q, air, 0 if h else (f.w(HP) + 4) // 5)


def alive(f, lives):
    return f.w(LIVES) >= lives and f.w(HP) > 0 and not f.w(HSTATE) & 0x100


def bcd(v):
    return (v >> 4) * 10 + (v & 15)


_f = None
GOD = os.environ.get('GOD', '1') != '0'


def core():
    global _f
    if _f is None:
        _f = Fast()
        _f.god(GOD)
    return _f


def first(state):
    """The start state, with God mode's part, as the archive wants it: cell, health, timer, state"""
    f = core()
    f.load(state)
    return cell(f, 0), f.w(HP), bcd(f.m[TIMER]), zlib.compress(f.save(), 1)


def ended(z, room, wait=300):
    """Does this state come to a room by itself within wait * 10 frames, alive?"""
    f = core()
    f.load(zlib.decompress(z))
    for _ in range(wait):
        f.run(0, 10)
        if f.w(ROOM2) == room:
            return f.w(HP) > 0
    return False


def work(job):
    """From one state, several short random walks. Returns the cells reached with score, buttons and state."""
    f, (z, seed, tries, length, won0) = core(), job
    s = zlib.decompress(z)
    r = random.Random(seed)
    f.load(s)
    lives, found, frames = f.w(LIVES), {}, 0
    for _ in range(tries):
        f.load(s)
        acts, t, won, was = [], 0, won0, boss(f)
        for _ in range(length):
            for m, n in macro(r):
                f.run(m, n)
                acts.append((m, n))
                t += n
            if not alive(f, lives):
                break
            if f.w(HERO) != HERO_SLOT or f.w(ROOM):         # between rooms: wait for the hero
                for _ in range(60):
                    f.run(0, 10)
                    acts.append((0, 10))
                    t += 10
                    if f.w(HERO) == HERO_SLOT and f.w(HPMAX) and not f.w(ROOM):
                        break
            now = boss(f)
            won += was > 0 and now == 0
            was = now
            c, v = cell(f, won), (f.w(HP), -t)
            if c not in found or v > found[c][0]:
                found[c] = (v, list(acts), t, bcd(f.m[TIMER]), zlib.compress(f.save(), 1))
        frames += t
    return found, frames


HERO_SLOT = 0x1030


# Waypoints seen on a picture of the room (tools/level_map.py): GUIDE="23:700,580;630,530" = in room 23 ($051A) first to
# x 700, y 580, then on. The search then mostly goes on from the places nearest to the first point not reached yet.
GUIDE = {}
for part in filter(None, os.environ.get('GUIDE', '').split('/')):
    GUIDE[int(part.split(':')[0])] = [tuple(map(int, p.split(','))) for p in part.split(':')[1].split(';')]


def pull(ks, room):
    """How much a place is preferred: a factor for each"""
    far = lambda k, p: max(abs(k[4] * 24 + 12 - p[0]), abs(k[5] * 24 + 12 - p[1]))
    for p in GUIDE.get(room, []):
        d = [far(k, p) for _, k in ks]
        if min(d) > 30:
            return [.03 + 2 ** ((min(d) - x) / 40) for x in d]
    if room in GUIDE:                                       # all reached: stay about the last one, an exit or a boss
        return [.1 + 2 ** (-far(k, GUIDE[room][-1]) / 60) for _, k in ks]
    return [1] * len(ks)


# Where gates lead back into a room seen before (Gratis): FRONT=58 = the search goes on there, whatever is newest.
FRONT = int(os.environ.get('FRONT', 0))


def advance(rooms):
    """The parts of the stage, the furthest last: by when their room was first seen, then by when they were. An enemy
    beaten late in an earlier room makes a new part there, but is no step forward."""
    seen = {}
    for q, i in rooms.items():
        seen[q[1]] = min(i, seen.get(q[1], i))
    return sorted(rooms, key=lambda q: (q[1] == FRONT, seen[q[1]], rooms[q]))


def choose(arch, rooms, low, r):
    """The place to go on from: mostly in the newest part of the stage, but the last fights are played again and again
    for a better health at their end. With God mode health does not matter: only the newest fight, mostly its last steps."""
    parts = {}
    for i, k in enumerate(arch):
        parts.setdefault(k[:3], []).append((i, k))
    order = [q for q in advance(rooms) if q in parts]
    p = r.random()
    q = order[-1]
    fights = [] if GOD else [x for x in order[:-1] if x in low]
    if p > .92:
        q = r.choice(order)
    elif p > .62 and fights:
        q = fights[-1] if r.random() < .7 else r.choice(fights)
    here = parts[q]
    fight = [k for _, k in here if k[3] != -99]
    if fight and (q != order[-1] and r.random() < .85 or r.random() < (.9 if GOD else .6)):
        steps = sorted({-k[3] for k in fight})              # the boss's health, lowest first
        h = r.choices(steps, [(.5 if GOD else .8) ** n for n in range(len(steps))])[0]
        ks = [k for k in fight if k[3] == -h]
        top = max(arch[k][0] for k in ks)
        return r.choices(ks, [(1 + arch[k][5]) ** -.6 * .6 ** (top - arch[k][0]) for k in ks])[0]
    ks = [(i, k) for i, k in here if k[3] == -99]
    if not ks:
        return r.choice(fight)
    n = len(arch)
    return r.choices(ks, [(1 + arch[k][5]) ** -.8 * (.1 + (arch[k][0] / 20) ** 1.5) * (.08 + 2 ** ((i - n) / 40)) * ((.12 if q[1] in GUIDE else .5) if k[6] else 1) * w
                          for (i, k), w in zip(ks, pull(ks, q[1]))])[0][1]


def explore(state, seconds, workers=2, log=print, stop=None, seed=0, keep=None):
    """keep: a file for the archive, to go on from after a break"""
    pool = mp.get_context('spawn').Pool(workers)
    c0, hp, tm, z = pool.apply(first, (state,))
    # cell -> [health, time, parent, buttons, state, visits, timer]
    arch = {c0: [hp, 0, None, [], z, 0, tm]}
    rooms = {c0[:3]: 0}                                     # (room, room, bosses beaten): order of discovery
    low = {}                                                # the same: lowest health of its boss
    if keep and os.path.exists(keep):
        arch, rooms = pickle.load(open(keep, 'rb'))
        arch = {k: n for k, n in arch.items() if not k[0]}
        rooms = {q: i for i, q in enumerate(q for q in rooms if not q[0])}
        for k in arch:
            if k[3] != -99:
                low[k[:3]] = min(low.get(k[:3], 99), -k[3])
        log('goes on with', len(arch), 'cells')
    r, t0, total, last = random.Random(seed), time.time(), 0, time.time()
    kept = last
    if GUIDE:
        log('waypoints', GUIDE)
    with pool:
        busy = []
        while time.time() - t0 < seconds:
            while len(busy) < workers * 2:
                k = choose(arch, rooms, low, r)
                arch[k][5] += 1
                busy.append((k, arch[k], pool.apply_async(work, ((arch[k][4], r.random(), *r.choice([(20, 1), (12, 2), (8, 4), (5, 7)]), k[2]),))))
            ready = [b for b in busy if b[2].ready()]
            if not ready:
                time.sleep(.002)
                continue
            for b in ready:
                busy.remove(b)
                k, node, res = b
                found, n = res.get()
                total += n
                for c, (v, acts, t, tm, z) in found.items():
                    if c[3] != -99:
                        low[c[:3]] = min(low.get(c[:3], 99), -c[3])
                    if c[:3] not in rooms:
                        rooms[c[:3]] = len(rooms)
                        log(f'{time.time() - t0:6.0f}s room {c[:2]} beaten {c[2]} at {c[4] * 24},{c[5] * 24} health {v[0]} timer {tm} route {node[1] + t}')
                    old = arch.get(c)
                    # health counts, but time does too: one health point is worth 300 frames
                    new = v[0] * 300 - (node[1] + t)
                    if old is None or new > old[0] * 300 - old[1] + 60:
                        arch[c] = [v[0], node[1] + t, node, acts, z, 0 if old is None or v[0] > old[0] + 1 else old[5] * .8, tm]
                if stop and stop(arch, rooms, pool):
                    return arch, rooms
            if time.time() - last > 30:
                last = time.time()
                if keep and last - kept > 150:              # hundreds of MB
                    kept = last
                    pickle.dump((arch, rooms), open(keep + '.new', 'wb'))
                    os.replace(keep + '.new', keep)
                q = advance(rooms)[-1]
                here = [c for c in arch if c[:3] == q and c[3] == -99]
                for x in [x for x in low if x in advance(rooms)[-3:]]:
                    lad = {}
                    for c, n in arch.items():
                        if c[:3] == x and c[3] != -99:
                            lad[-c[3]] = max(lad.get(-c[3], 0), n[0])
                    log('       fight', x, 'boss:hero', ' '.join(f'{h}:{lad[h]}' for h in sorted(lad)))
                log(f'{last - t0:6.0f}s cells {len(arch)} rooms {len(rooms)} frames {total} now {q} boss {low.get(q)} best health '
                    f'{max(arch[c][0] for c in arch if c[:3] == q)}', here and f'x {min(c[4] for c in here) * 24}..{max(c[4] for c in here) * 24} '
                    f'y {min(c[5] for c in here) * 24}..{max(c[5] for c in here) * 24}')
    if keep:
        pickle.dump((arch, rooms), open(keep, 'wb'))
    return arch, rooms


def way(node):
    out = []
    while node[2] is not None:
        out = node[3] + out
        node = node[2]
    return out


if __name__ == '__main__':
    st = open(sys.argv[1], 'rb').read()
    a, rm = explore(st, float(sys.argv[3]) if len(sys.argv) > 3 else 120, int(sys.argv[4]) if len(sys.argv) > 4 else 2,
                    lambda *x: print(*x, flush=True))
    pickle.dump((a, rm), open(sys.argv[2] + '.pkl', 'wb'))

"""After a change of God mode: throw out of a stage's archive what no longer holds:  python3 tools/recheck.py STAGE [ROOM ...]
(WSL, one process, about a minute for 2,000 places)   Every place of these rooms is played again from the one before it; where the result
differs, it goes, with all that was built on it."""
import os
import pickle
import sys
import zlib

os.environ.setdefault('STEADY', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explore as E  # noqa: E402

keep = os.path.expanduser(f'~/ar2-recomp/ref/x_{sys.argv[1]}.pkl')
arch, rooms = pickle.load(open(keep, 'rb'))
only, f = set(map(int, sys.argv[2:])), E.core()
state = {}                                                  # id of a node -> does it hold


def look():
    return f.w(E.ROOM2), f.s(E.HX), f.s(E.HY), f.w(0x30), f.w(E.HSTATE), f.w(E.HMOVE), f.w(E.HP)


def holds(n):
    path = []
    while id(n) not in state and n[2] is not None:
        path.append(n)
        n = n[2]
    ok = state.setdefault(id(n), True)
    for n in reversed(path):
        if ok:
            f.load(zlib.decompress(n[4]))
            want = look()
            f.load(zlib.decompress(n[2][4]))
            if not only or f.w(E.ROOM2) in only or want[0] in only:
                for m, c in n[3]:
                    f.run(m, c)
                ok = look() == want
        state[id(n)] = ok
    return ok


good = {k: n for k, n in arch.items() if holds(n)}
left = {k[:3] for k in good}
rooms = {q: i for i, q in enumerate(q for q in rooms if q in left)}
pickle.dump((good, rooms), open(keep + '.new', 'wb'))
os.replace(keep + '.new', keep)
print(len(arch), 'places,', len(good), 'hold;', rooms)

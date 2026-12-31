"""Where does the way through a stage not hold in one go?  python3 tools/chain.py STAGE     (WSL, one process, under a minute)

Plays the way of the furthest place from the start of the stage without loading states and compares it at every link with the state kept
there; a link that differs is also played from the state before it, which shows whether the link itself is recorded wrongly."""
import os
import pickle
import sys
import zlib

os.environ.setdefault('STEADY', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explore as E  # noqa: E402

name = sys.argv[1]
arch, rooms = pickle.load(open(os.path.expanduser(f'~/ar2-recomp/ref/x_{name}.pkl'), 'rb'))
f = E.core()
part = E.advance(rooms)[-1]
n = min((n for k, n in arch.items() if k[:3] == part), key=lambda n: n[1])
path = [n]
while path[-1][2] is not None:
    path.append(path[-1][2])
path.reverse()
print('to', part, len(path), 'links', n[1], 'frames')


def look():
    return f.w(E.ROOM2), f.s(E.HX), f.s(E.HY), f.w(0x30), '%04x' % f.w(E.HSTATE), '%04x' % f.w(E.HMOVE), f.w(E.HP), f.w(0x508)


f.load(zlib.decompress(path[0][4]))
bad = 0
for i, n in enumerate(path[1:], 1):
    for m, c in n[3]:
        f.run(m, c)
    now, on = look(), f.save()
    f.load(zlib.decompress(n[4]))
    want = look()
    if now != want:
        f.load(zlib.decompress(path[i - 1][4]))
        for m, c in n[3]:
            f.run(m, c)
        print('link', i, 'route', n[1], 'kept', want, 'in one go', now, 'this link alone', 'holds' if look() == want else look(), 'buttons', len(n[3]), n[3][:3])
        bad += 1
        if bad == 4:
            break
    f.load(on)
print('done', bad)

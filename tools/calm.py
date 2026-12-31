"""Forget the fights of a room in a stage's archive:  python3 tools/calm.py STAGE ROOM KEEP_PART
Then FOE="ROOM:1ff0" for tools/playthrough.py: no enemy there counts as a boss (serpents in the chasm of the palace)."""
import os, pickle, sys
n, room, part = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); p = os.path.expanduser(f'~/ar2-recomp/ref/x_{n}.pkl'); a, rooms = pickle.load(open(p, 'rb')); was = len(a)
first = min((k for k in a if k[1] == room), key=lambda k: a[k][1])
if first[3] != -99:                                         # the way in stays, also when a fight is on there at once
    a[first[:3] + (-99,) + first[4:]] = a[first]
a = {k: v for k, v in a.items() if k[1] != room or (k[2] <= part and k[3] == -99)}; left = {k[:3] for k in a}
rooms = {q: i for i, q in enumerate(q for q in rooms if q in left)}
pickle.dump((a, rooms), open(p + '.new', 'wb')); os.replace(p + '.new', p); print(was, '->', len(a), list(rooms)[-3:])

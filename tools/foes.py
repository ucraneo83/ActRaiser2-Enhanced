"""The objects of a room with their health, for FOE of tools/explore.py:  python3 tools/foes.py STAGE ROOM     (WSL, seconds)"""
import os, pickle, sys, zlib, collections
os.environ.setdefault('STEADY', '1'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explore as E
n, room = sys.argv[1], int(sys.argv[2]); a, rooms = pickle.load(open(os.path.expanduser(f'~/ar2-recomp/ref/x_{n}.pkl'), 'rb')); f = E.core()
ks = [k for k in a if k[1] == room]; print(len(ks), 'places', collections.Counter((k[2], k[3]) for k in ks).most_common(14))
for k in sorted(ks, key=lambda k: a[k][1])[:: max(1, len(ks) // 5)][:6]:
    f.load(zlib.decompress(a[k][4])); print(k, 'frame', a[k][1], 'hero', f.s(E.HX), f.s(E.HY), 'last hit', f.w(0x953), '/', f.w(0x955), 'cam', f.w(0x538), f.w(0x53c))
    o, seen = f.w(0x87f), 0
    while 0x1000 <= o < 0x2000 and seen < 60:
        h = f.w(0x12014 + o)
        if h: print(f'   {o:04x} x {f.s(o)} y {f.s(o + 2)} health {h} flags {f.w(o + 4):04x} pic {f.w(0x10012 + o):04x}')
        o, seen = f.w(o + 0x2c), seen + 1

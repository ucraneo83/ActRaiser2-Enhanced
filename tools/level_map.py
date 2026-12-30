"""A map of a room, put together from the screens of a search: python3 tools/level_map.py STAGE OUT.png [ROOM_NUMBER_FROM_0]   (WSL, ~5 s)

Reads the archive x_STAGE.pkl that tools/playthrough.py keeps in ~/ar2-recomp/ref. Positions on the map plus the corner it
prints are the game's own, as GUIDE of tools/explore.py wants them. The pictures come from the game: never commit them."""
import os
import pickle
import sys
import tempfile
import zlib

os.environ.setdefault('STEADY', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explore as E  # noqa: E402
from PIL import Image  # noqa: E402
from ref import Ref  # noqa: E402

CAMERA_X, CAMERA_Y = 0x538, 0x53c


def main():
    g = Ref(god=True)
    size = os.path.getsize(g.path('pt_new.s9x'))            # the core's own state, without God mode's part behind it
    arch, rooms = pickle.load(open(g.path(f'x_{sys.argv[1]}.pkl'), 'rb'))
    q = list(rooms)[int(sys.argv[3]) if len(sys.argv) > 3 else -1]
    seen, shots, tmp = [], [], tempfile.mkdtemp()
    for k in sorted((k for k in arch if k[:3] == q), key=lambda k: (k[5], k[4])):
        s = 24 if k[3] == -99 else 48                       # as in explore.cell
        x, y = k[4] * s, k[5] * s
        if any(abs(x - a) <= 90 and abs(y - b) <= 70 for a, b in seen):
            continue
        seen.append((x, y))
        open(tmp + '/s', 'wb').write(zlib.decompress(arch[k][4])[:size])
        g.r.load_state(tmp + '/s')
        g.run(2)
        g.shot(tmp + '/p.png')
        w = g.r.wram()
        shots.append((w[CAMERA_X] | w[CAMERA_X + 1] << 8, w[CAMERA_Y] | w[CAMERA_Y + 1] << 8,
                      Image.open(tmp + '/p.png').convert('RGB').resize((256, 224))))
    left, top = min(x for x, _, _ in shots), min(y for _, y, _ in shots)
    m = Image.new('RGB', (max(x for x, _, _ in shots) + 256 - left, max(y for _, y, _ in shots) + 224 - top))
    for x, y, p in shots:
        m.paste(p.crop((0, 40, 256, 224)), (x - left, y - top + 40))       # without the row of numbers
    m.save(sys.argv[2])
    print('rooms', list(rooms), 'this one', q, 'corner', left, top, 'size', m.size, 'screens', len(shots))


if __name__ == '__main__':
    main()

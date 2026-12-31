"""The option "Smooth crouch slash" off and on, frame by frame: python3 tools/test_smooth_crouch.py OUT_DIR   (WSL, 1-2 minutes, two processes, ticket)

The same buttons twice in our build, without a screen: crouch and strike at several rhythms, facing both ways, and Down let go
in every frame around the end of a strike. With the option
  - the game's memory must be the same in every frame, but for the sprite table, the list of transfers and passing values;
  - the picture may differ only in a frame in which the hero stands after a strike with Down held, or right after it.
LOOK AT OUT_DIR/pairs.png: above without, below with the option."""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gf_compare import EXE, ROOM, script_of  # noqa: E402
from ref import ROM, Ref  # noqa: E402

assert os.environ.get('STEADY') == '1', 'STEADY=1, see tools/ref.py'
out = os.path.abspath(sys.argv[1])
os.makedirs(out)
g = Ref()
held = json.load(open(g.path('benefic_walk.s9x.json'))) + [[[], 40]]
D, S = ['down'], ['down', 'y']


def strikes(every, n):
    for _ in range(n):
        held.extend([[S, 4], [D, every - 4]])


held.append([D, 30])
strikes(32, 3)
strikes(20, 4)
strikes(18, 4)
for at in range(15, 24):                    # Down let go so many frames after the strike began; the hero stands after 19
    held.extend([[D, 25], [S, 4], [D, at - 4], [[], 30]])
held.extend([[['left'], 12], [[], 10], [D, 30]])
strikes(30, 3)
held.extend([[['right'], 12], [[], 10], [D, 30]])
strikes(30, 3)
held = [[sorted(b), n] for b, n in held]
g.power_on()
script, end, rooms = script_of(g, held)
with open(out + '/script.txt', 'w') as s:
    s.writelines(f"{n} {'+'.join(x.upper() for x in b) or '-'}\n" for n, b in script)
start = next(n for n, b in script if 'down' in b and n > end - 1100)
marks = range(start, end)


FROM = sum(n for _, n in held) - 1300               # films from here on only


def begin(on):
    d = f'{out}/{on}'
    for x in ('ram', 'cap', 'data'):
        os.makedirs(f'{d}/{x}')
    open(d + '/data/menu.ini', 'w').write(f'aspect=1\nsmoothcrouch={on}\n')
    open(d + '/data/config.ini', 'w').write('[Graphics]\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n')
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1',
               SNESRECOMP_RAM_SAVE=d + '/ram:' + ','.join(map(str, marks)), SNESRECOMP_INPUT_SYNC=f'{ROOM:x}:' + ','.join(rooms),
               SNESRECOMP_INPUT_CLOCK_LOG=d + '/clock.txt', SNESRECOMP_EXIT_AFTER_GAME_FRAME=str(end))
    with open(d + '/log.txt', 'w') as log:
        return subprocess.Popen(['nice', '-n', '15', EXE, '--rom', ROM, '--no-launcher', '--data-dir', d + '/data', '--config', d + '/data/config.ini',
                        '--input-script', out + '/script.txt', '--capture-out', d + '/cap', '--capture-size', '256x224',
                        '--capture-every', '1', '--capture-from', str(FROM), '--exit-at-frame', str(end * 2 + 4000), '--unpaced'], env=env, stdout=log, stderr=log)


def result(on):
    d = f'{out}/{on}'
    host = [tuple(map(int, x.split())) for x in open(d + '/clock.txt')]
    pics = {int(p.split('_')[-1][:-4]): p for p in os.listdir(d + '/cap')}
    ram = {n: np.fromfile(f'{d}/ram/wram_{n:06d}.bin', dtype='u1') for n in marks if os.path.exists(f'{d}/ram/wram_{n:06d}.bin')}
    return host, pics, ram


for p in [begin(0), begin(1)]:
    p.wait()
h0, p0, r0 = result(0)
h1, p1, r1 = result(1)
word = lambda r, a: int(r[a]) | int(r[a + 1]) << 8
ok = h0 == h1 and len(r0) == len(r1) > 500
print('same timing:', h0 == h1, ' game frames with memory:', len(r0), len(r1))
passing = [(0x00, 0x20), (0x74, 0x9a), (0x65d, 0x87f), (0x88b, 0x91b), (0x1f00, 0x2000)]
places = {}
stands = [n for n in sorted(r0) if n - 1 in r0 and word(r0[n], 0x11042) == 0x827f and word(r0[n - 1], 0x11042) == 0x87fc and word(r0[n], 0x601) & 0x400]
# After a hit he blinks: not drawn in every other frame.
seen = [n for n in stands if not word(r0[n], 0x1205e) or r0[n][0x30] & 1]
for n in r0:
    for a in np.where(r0[n] != r1[n])[0]:
        if not any(x <= a < y for x, y in passing):
            places.setdefault(int(a), []).append(n)
print('memory that differs:', {hex(a): len(n) for a, n in places.items()} or 'none')
ok &= not places
game = dict(h0)
differ, dots = [], {}
for h in sorted(p0):
    if h not in p1 or game.get(h, 0) < start:
        continue
    a, b = (np.asarray(Image.open(f'{out}/{i}/cap/{p[h]}').convert('RGB')).astype(int) for i, p in ((0, p0), (1, p1)))
    k = int((np.abs(a - b).max(2) > 0).sum())
    if k:
        differ.append(h)
        dots[h] = k
print(f'the hero stands after a strike with Down held in {len(stands)} frames, {len(seen)} of them visible; the picture differs in {len(differ)}')
print('game frames of the first:', stands)
print('pictures of the second (host frame, its game frame, dots):', [(h, game.get(h), dots[h]) for h in differ])
near = all(any(0 <= game.get(h, 0) - s <= 2 for s in stands) for h in differ)
print('differ only there:', near, ' as many as there should be:', len(differ) == len(seen))
ok &= near and len(differ) == len(seen) > 5
if differ:
    def box(h):
        r = r0[game[h]]
        x, y = (word(r, a) - word(r, b) for a, b in ((0x1030, 0x538), (0x1032, 0x53c)))
        x, y = max(0, min(x - 45, 166)), max(0, min(y - 60, 144))
        return x, y, x + 90, y + 80
    show = [h for c in (differ[0], differ[len(differ) // 2], differ[-1]) for h in range(c - 2, c + 3)]
    sheet = Image.new('RGB', (len(show) * 122, 2 * 110), (90, 90, 160))
    for r, (i, p) in enumerate(((0, p0), (1, p1))):
        for c, h in enumerate(show):
            sheet.paste(Image.open(f'{out}/{i}/cap/{p[h]}').convert('RGB').crop(box(h)).resize((120, 107), 0), (c * 122, r * 110))
    sheet.save(out + '/pairs.png')
print('ALL GOOD' if ok else 'NOT AS WANTED')
sys.exit(not ok)

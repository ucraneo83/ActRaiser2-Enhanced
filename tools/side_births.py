#!/usr/bin/env python3
"""The wide picture: does a creature appear or vanish in full view at the sides? The user, 2027-01-01, Steam Deck, stage 1: "The flying insects kn stage one repeat sometomes on the
edges and one kjst dissaprared on the rigt".      python3 tools/side_births.py NEW_DIR START [FRAMES] [stand|walk]        (WSL, one core, about 20 s a place, ticket)
START: a state of ref/bases. Plays it in our build, God mode on, 16:9, and reads the game's list of objects (see widescreen.c) after every game frame. An object is
known by its slot; said is every one that enters or leaves the list while a part of it stands in the shown picture, and where: L and R are the sides beyond the original 256 columns.
A picture of each such moment (the frame before and after) goes on NEW_DIR/sheet.png, to be looked at. AR2_EXE: another program."""
import glob, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
A = os.path.expanduser('~/ar2-recomp')
EXE = os.environ.get('AR2_EXE', A + '/projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp')
out, base, n, way = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 600, sys.argv[4] if len(sys.argv) > 4 else 'walk'
W = int(os.environ.get('WIDE', 342))
os.makedirs(out + '/cap'), os.makedirs(out + '/ram')
open(out + '/menu.ini', 'w').write('aspect=%d\ngodmode=1\n' % {256: 1, 342: 2}[W])
open(out + '/config.ini', 'w').write('[Graphics]\nRenderer = software\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n')
with open(out + '/in.txt', 'w') as f:
    if way == 'walk':
        f.writelines(x for x in open(A + '/ref/gf_whole/script.txt') if base - 200 <= int(x.split()[0]) <= base + n + 50)
    else:
        f.write(os.environ.get('KEYS', '1 -').replace(';', '\n') + '\n')
marks = range(base + 2, base + n)
env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1', AR2_WIDE_LOG='1', SNESRECOMP_GAME_FRAME_START=str(base),
           SNESRECOMP_RAM_SAVE=f'{out}/ram:' + ','.join(map(str, marks)), SNESRECOMP_INPUT_CLOCK_LOG=out + '/clock.txt')
rc = subprocess.run(['nice', '-n', '19', EXE, '--rom', A + '/ActRaiser2.sfc', '--no-launcher', '--data-dir', out, '--config', out + '/config.ini', '--input-script', out + '/in.txt', '--unpaced', '--load-state',
                     f'{A}/ref/bases/state_{base:06d}.state', '--exit-at-frame', str(n), '--capture-out', out + '/cap', '--capture-size', f'{W}x224', '--capture-every', '1'],
                    env=env, stdout=open(out + '/log', 'w'), stderr=subprocess.STDOUT, timeout=400).returncode
host = {}
for line in open(out + '/clock.txt'):
    h, g = map(int, line.split())
    host[g] = h
sides = [tuple(map(int, m)) for m in re.findall(r'\[wide\].*? sides (\d+)\+(\d+) of', open(out + '/log', errors='replace').read())]


def objects(m):
    r = np.fromfile(f'{out}/ram/wram_{m:06d}.bin', 'u1')
    word = lambda a: int(r[a]) | int(r[a + 1]) << 8
    signed = lambda v: ((v + 0x8000) & 0xFFFF) - 0x8000
    cx, got, o, k = word(0x540), {}, word(0x87F), 0
    while o and o < 0x2000 and k < 256:
        pic = word(0x10012 + o)
        if pic and not word(o + 4) & 0x4000:
            got[o] = (signed(word(o) - cx), signed(word(o + 2) - word(0x544)), word(o + 4), pic, int(r[o + 0xC]), signed(word(o) - word(o + 0x10) - cx), word(o), word(o + 2))
        o, k = word(o + 0x2C), k + 1
    return got


signed16 = lambda v: ((v + 0x8000) & 0xFFFF) - 0x8000
was, events, lives = None, [], {}
middle = set()          # drawings that come or go in the middle of the picture too: that is their way, not the edge's doing
have = [m for m in marks if os.path.exists(f'{out}/ram/wram_{m:06d}.bin')]
for m in have:
    now = objects(m)
    h = host.get(m, 0)
    left, right = sides[h - 1] if 0 < h <= len(sides) else (26, 26)
    if was is not None:
        for o in sorted(set(was) ^ set(now)):
            x, y, flags, pic, bank, corner = (was if o in was else now)[o][:6]
            if 0 <= x < 256 and -16 < y < 240: middle.add((pic, bank))
            if -left - 8 < x < 256 + right + 8 and -16 < y < 240 and not 0 <= x < 256:
                events.append((m, h, 'gone' if o in was else 'born', o, x, y, pic, bank, 'L' if x < 128 else 'R'))
        # the same slot somewhere else at once: the game has put it there, as it does with flyers that come again
        for o in set(was) & set(now):
            a, b = was[o], now[o]
            if abs(signed16(b[6] - a[6])) > 20 or abs(signed16(b[7] - a[7])) > 20:
                seen = lambda q: -left - 8 < q[0] < 256 + right + 8 and -16 < q[1] < 240
                if seen(a) or seen(b):
                    events.append((m, h, f'jumps from {a[0]},{a[1]}', o, b[0], b[1], b[3], b[4], 'L' if b[0] < 128 else 'R'))
    was = now
for f in [] if os.environ.get('KEEP') else glob.glob(out + '/ram/*'):
    os.remove(f)
print(f'exit {rc}, {len(have)} game frames, sides {sorted(set(sides))[:6]}; in view at the sides: {sum(e[2] == "born" for e in events)} appear, {sum(e[2] == "gone" for e in events)} vanish; {sum(e[2].startswith("jumps") for e in events)} jump')
only = [e for e in events if (e[6], e[7]) not in middle and not e[2].startswith('jumps')]
print(f'  of these {len(only)} by drawings that never do so in the middle')
for e in only[:14]:
    print('  game frame %d, picture %d: %s, object %04x at %d,%d, drawing %04x of bank %02x, side %s' % e)
tiles = []
for m, h, what, o, x, y, pic, bank, side in only[:16]:
    for d in (-1, 0, 1):
        p = f'{out}/cap/frame_{h + d:06d}.png'
        if os.path.exists(p):
            i = Image.open(p).convert('RGB')
            ImageDraw.Draw(i).text((2, 212), f'{what} {h + d} x {x}', fill='yellow')
            tiles.append(i)
if tiles:
    s = Image.new('RGB', (6 * (W + 4), -(-len(tiles) // 6) * 228), (60, 90, 120))
    for k, i in enumerate(tiles):
        s.paste(i, (k % 6 * (W + 4), k // 6 * 228))
    s.save(out + '/sheet.png')
sys.exit(bool(rc or not have))

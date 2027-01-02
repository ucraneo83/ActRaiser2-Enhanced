"""The wide picture in every stage, from the starting points of tools/gf_compare.py whole (SAVE=auto):
     python3 tools/wide_stages.py [ASPECT] [GAME_FRAMES] [START ...]          (WSL, one process, ticket: about 10 minutes for all 14 stages and 2400 frames)

ASPECT: 1 = 4:3, 2 = 16:9, as in the settings menu. From each point both programs play the same buttons: AR2_EXE, if wanted an older build, in the
original shape and AR2_WIDE_EXE in the wide one. Timing, game memory and the middle 256 columns must be the same. Pictures in
~/ar2-recomp/ref/wide_stages/START, sheets of the wide ones in ~/ar2-recomp/ref/wide_stages/sheet_START.png, to be looked at: only the eye sees whether the
sides are right. At a room's end the view stops against it, so the original columns are looked for in the picture, below the status lines (48), which stay in
the middle of the screen; AR2_WIDE_CENTRE=1 keeps them in the middle and compares the whole height. OUT_ONLY=1: only compare again."""
import glob
import os
import re
import shutil
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

HOME = os.path.expanduser('~/ar2-recomp/')
P = HOME + 'projects/Actraiser2SNESRecomp/'
EXE = os.environ.get('AR2_EXE', P + 'build-deck/Actraiser2SNESRecomp')
WIDE = os.environ.get('AR2_WIDE_EXE', P + 'build-deck/Actraiser2SNESRecomp')
ROUTE, BASES, OUT = HOME + 'ref/gf_whole', HOME + 'ref/bases', os.environ.get('AR2_WIDE_OUT', HOME + 'ref/wide_stages')
WIDTH = {1: 256, 2: 342}                            # columns asked for; the program may give fewer
rooms = [x.split('+')[0].split('@') + [x] for x in open(ROUTE + '/sync.txt').read().split(':', 1)[1].split(',')]


def run(exe, out, base, end, aspect, width):
    shutil.rmtree(out, ignore_errors=True)
    for d in ('our', 'cap', 'data'):
        os.makedirs(f'{out}/{d}')
    open(out + '/data/menu.ini', 'w').write(f'aspect={aspect or 1}\n' + 'godmode=1\nlimitsprites=1\nslowdown=1\n')
    open(out + '/data/config.ini', 'w').write('[Graphics]\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n' + ('Widescreen = 1\n' if aspect > 1 else ''))
    sync = [f'{[v for v, n, _ in rooms if int(n) <= base][-1]}@{base}'] + [x for _, n, x in rooms if base < int(n) <= end]
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1', AR2_WIDE_LOG='1', AR2_WIDE_RULES=os.environ.get('AR2_WIDE_RULES', '0'),
               SNESRECOMP_INPUT_SYNC='51a:' + ','.join(sync), SNESRECOMP_RAM_SAVE=f'{out}/our:' + ','.join(map(str, range(base + 200, end, 200))),
               SNESRECOMP_INPUT_CLOCK_LOG=out + '/clock.txt', SNESRECOMP_EXIT_AFTER_GAME_FRAME=str(end), SNESRECOMP_GAME_FRAME_START=str(base))
    with open(out + '/run.log', 'w') as log:
        return subprocess.run(['nice', '-n', '19', exe, '--rom', HOME + 'ActRaiser2.sfc', '--no-launcher', '--data-dir', out + '/data', '--config', out + '/data/config.ini',
                               '--input-script', ROUTE + '/script.txt', '--capture-out', out + '/cap', '--capture-size', f'{width}x224', '--capture-every', '60',
                               '--exit-at-frame', str((end - base) * 2 + 4000), '--unpaced', '--load-state', f'{BASES}/state_{base:06d}.state'],
                              env=env, stdout=log, stderr=log).returncode


CENTRE = 'AR2_WIDE_CENTRE' in os.environ


def place(x, y, side):
    """Where the original picture y stands in the wide one x: the place with the fewest different dots on every fifth line."""
    return min(range(2 * side + 1), key=lambda i: (np.abs(x[48::5, i:i + 256] - y[48::5]).max(2) > 0).sum() * 1000 + abs(i - side))


def compare(o, w, width):
    said = []
    a, b = (open(d + '/clock.txt').read().split() for d in (o, w))
    if a != b:
        said.append(f'timing differs from line {next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b))) // 2} of {len(a) // 2}/{len(b) // 2}')
    mem = [p[-10:-4] for p in sorted(glob.glob(o + '/our/wram_*.bin')) if open(p, 'rb').read() != open(p.replace(o, w), 'rb').read()]
    if mem or not os.listdir(o + '/our'):
        said.append(f'memory differs at {mem[:4]}')
    pics, diff, sides, side, places = sorted(glob.glob(w + '/cap/*.png')), [], 0, (width - 256) // 2, {}
    for p in pics:
        x, q = np.asarray(Image.open(p).convert('RGB')).astype(int), p.replace(w, o)
        if x.shape[1] != width or not os.path.exists(q):
            said.append(f'{os.path.basename(p)}: {x.shape[1]} columns or no picture to compare')
            break
        y = np.asarray(Image.open(q).convert('RGB')).astype(int)
        at = side if CENTRE else place(x, y, side)
        places[at] = places.get(at, 0) + 1
        sides += bool(x[:, :at].any() or x[:, at + 256:].any())
        top = 0 if CENTRE else 48
        e = (np.abs(x[top:, at:at + 256] - y[top:]).max(2) > 0).mean() * 100
        if e:
            diff.append((os.path.basename(p)[-10:-4], round(e, 2)))
    if diff:
        said.append(f'middle differs in {len(diff)}: {diff[:6]}')
    if not sides and side:
        said.append('nothing at the sides')
    s = Image.new('RGB', (6 * 346, -(-len(pics) // 6) * 240))
    for i, p in enumerate(pics):
        m = Image.open(p).convert('RGB')
        s.paste(m.resize((344, 344 * 224 // width)) if width > 344 else m, (i % 6 * 346, i // 6 * 240 + 12))
        ImageDraw.Draw(s).text((i % 6 * 346, i // 6 * 240), os.path.basename(p)[-10:-4], fill='yellow')
    s.save(f'{OUT}/sheet_{os.path.basename(os.path.dirname(w))}.png')
    return len(pics), sides, said, places


def main():
    aspect, length = int(sys.argv[1]) if len(sys.argv) > 1 else 2, int(sys.argv[2]) if len(sys.argv) > 2 else 2400
    bases = [int(x) for x in sys.argv[3:]] or sorted(int(re.search(r'(\d+)', os.path.basename(p)).group(1)) for p in glob.glob(BASES + '/state_*.state'))
    t0, bad = time.time(), 0
    os.makedirs(OUT, exist_ok=True)
    for base in bases:
        end, d = base + length, f'{OUT}/{base:06d}'
        codes = [0, 0] if os.environ.get('OUT_ONLY') else [run(EXE, d + '/original', base, end, 0, 256), run(WIDE, d + '/wide', base, end, aspect, WIDTH[aspect])]
        room = int([v for v, n, _ in rooms if int(n) <= base][-1], 16)
        n, sides, said, places = compare(d + '/original', d + '/wide', WIDTH[aspect])
        bad += bool(said) or any(codes)
        print(f'{time.time() - t0:4.0f}s start {base} room {room}: exit {codes}, {n} pictures, {sides} with something at the sides, {places.get(0, 0)} at the left end, {places.get(WIDTH[aspect] - 256, 0)} at the right:', '; '.join(said) or 'the same', flush=True)
    print('all the same' if not bad else f'{bad} NOT AS WANTED')
    return bool(bad)


if __name__ == '__main__':
    sys.exit(main())

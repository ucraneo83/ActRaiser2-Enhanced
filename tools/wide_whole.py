"""The wide picture through the whole game:  python3 tools/wide_whole.py [ASPECT] [GAME_FRAMES]      (WSL, one process, ticket: about an hour for everything)

Plays the route of tools/gf_compare.py whole from power-on and compares its timing, frame by frame, with the run in the
original shape (clock.txt): the same to the end means that the game went the same way. Pictures every 90 host frames; one sheet for each room in
~/ar2-recomp/ref/wide_whole/room_NN_FRAME.png, to be looked at. SHEETS_ONLY=1: only the sheets again. The pictures take about 1 GB: delete them afterwards."""
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw

HOME = os.path.expanduser('~/ar2-recomp/')
WIDE = os.environ.get('AR2_WIDE_EXE', HOME + 'projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp')
OLD, OUT, WIDTH = HOME + 'ref/gf_whole', HOME + 'ref/wide_whole', {2: 342, 3: 308, 4: 448}
aspect = int(sys.argv[1]) if len(sys.argv) > 1 else 2
end = int(sys.argv[2]) if len(sys.argv) > 2 else int(open(OLD + '/end.txt').read())
sync = open(OLD + '/sync.txt').read()
if 'SHEETS_ONLY' not in os.environ:
    shutil.rmtree(OUT, ignore_errors=True)
    for d in ('cap', 'data'):
        os.makedirs(f'{OUT}/{d}')
    open(OUT + '/data/menu.ini', 'w').write(f'aspect={aspect}\ngodmode=1\nlimitsprites=1\nslowdown=1\n')
    open(OUT + '/data/config.ini', 'w').write('[Graphics]\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\nWidescreen = 1\n')
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1', SNESRECOMP_INPUT_SYNC=sync,
               SNESRECOMP_INPUT_CLOCK_LOG=OUT + '/clock.txt', SNESRECOMP_EXIT_AFTER_GAME_FRAME=str(end))
    with open(OUT + '/run.log', 'w') as log:
        r = subprocess.run(['nice', '-n', '19', WIDE, '--rom', HOME + 'ActRaiser2.sfc', '--no-launcher', '--data-dir', OUT + '/data', '--config', OUT + '/data/config.ini',
                            '--input-script', OLD + '/script.txt', '--capture-out', OUT + '/cap', '--capture-size', f'{WIDTH[aspect]}x224', '--capture-every', '90',
                            '--exit-at-frame', str(end * 2 + 4000), '--unpaced'], env=env, stdout=log, stderr=log)
    print('exit', r.returncode)
    if r.returncode:
        sys.exit('the program did not end as it should')
a, b = (open(d + '/clock.txt').read().split('\n') for d in (OLD, OUT))
first = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), None)
print('timing the same for all', len(b), 'frames' if first in (None, len(b) - 1) else f'NOT: differs from frame {first}')
host = dict(map(int, x.split()) for x in b if x)
rooms = [(int(x.split('+')[0].split('@')[1]), int(x.split('@')[0], 16)) for x in sync.split(':', 1)[1].split(',')]
pics = sorted((host.get(int(p[-10:-4]), -1), p) for p in os.listdir(OUT + '/cap'))
for p in os.listdir(OUT):
    if p.startswith('room_'):
        os.remove(f'{OUT}/{p}')
for (n, room), (m, _) in zip(rooms, rooms[1:] + [(10 ** 9, 0)]):
    q = [x for x in pics if n <= x[0] < m]
    if len(q) < 2:
        continue
    s = Image.new('RGB', (6 * 346, -(-len(q) // 6) * 240))
    for i, (k, p) in enumerate(q):
        im = Image.open(f'{OUT}/cap/{p}').convert('RGB')
        s.paste(im if im.width <= 344 else im.resize((344, 344 * 224 // im.width)), (i % 6 * 346, i // 6 * 240 + 12))
        ImageDraw.Draw(s).text((i % 6 * 346, i // 6 * 240), str(k), fill='yellow')
    s.save(f'{OUT}/room_{room:02d}_{n:06d}.png')
print(len(pics), 'pictures,', len([p for p in os.listdir(OUT) if p.startswith('room_')]), 'sheets')
sys.exit(first not in (None, len(b) - 1) or not pics)

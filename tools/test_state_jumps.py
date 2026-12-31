"""Save states from different places, loaded one after another in one run: python3 tools/test_state_jumps.py MAKER_EXE NEW_DIR EXE [EXE ...]
(WSL; needs a ticket, ~6 minutes for one program)

A state must look the same whatever was on the screen before it. MAKER_EXE plays the route of an earlier tools/gf_compare.py
pt_altheria and saves states at the game frames of AT. Each EXE then loads every state alone, in a fresh start, and all of
them in one run, forwards and backwards; no buttons are pressed. Pictures 2, 30 and 100 frames after each load are compared.
AR2_ASPECT=2 (16:9) or 3 (16:10): the same in the wide picture, with programs that have it."""
import glob
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

H = os.path.expanduser('~/ar2-recomp/')
ROM, OLD = H + 'ActRaiser2.sfc', H + 'ref/gf_pt_altheria'
AT = [1200, 3300, 5000, 10200, 13000, 17300, 18500, 22500, 24500]
LOOK = (2, 30, 100)
GAP = 130
ASPECT = int(os.environ.get('AR2_ASPECT', 0))
WIDTH = {0: 256, 2: 342, 3: 308}[ASPECT]


def start(exe, d, script=None, end=0, every=1, first=None, env=(), more=()):
    os.makedirs(d + '/data', exist_ok=True)
    if not os.path.exists(d + '/data/config.ini'):
        open(d + '/data/config.ini', 'w').write('[Graphics]\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n' + 'Widescreen = 1\n' * bool(ASPECT))
        open(d + '/data/menu.ini', 'w').write(f'aspect={ASPECT or 1}\n')
    a = ['nice', '-n', '15', exe, '--rom', ROM, '--no-launcher', '--data-dir', d + '/data', '--config', d + '/data/config.ini', '--unpaced', *more]
    if script:
        open(d + '/s.txt', 'w').write(script)
        a += ['--script', d + '/s.txt']
    if first:
        a += ['--load-state', first]
    if end:
        a += ['--capture-out', d + '/cap', '--capture-size', f'{WIDTH}x224', '--capture-every', str(every), '--exit-at-frame', str(end)]
    e = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', **dict(env))
    return subprocess.run(a, env=e, stdout=open(d + '/run.log', 'w'), stderr=subprocess.STDOUT).returncode


def picture(d, n):
    p = f'{d}/cap/frame_{n:06d}.png'
    return np.asarray(Image.open(p).convert('RGB')).astype(int) if os.path.exists(p) else None


def main():
    maker, out, exes = sys.argv[1], os.path.abspath(sys.argv[2]), sys.argv[3:]
    st = out + '/st'
    if not os.path.isdir(st):
        os.makedirs(st)
        os.makedirs(out + '/make/data')
        open(out + '/make/data/menu.ini', 'w').write('godmode=1\n')
        rc = start(maker, out + '/make', env=dict(SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1', SNESRECOMP_INPUT_SYNC=open(OLD + '/sync.txt').read(),
                   SNESRECOMP_STATE_SAVE=f'{st}:' + ','.join(map(str, AT)), SNESRECOMP_EXIT_AFTER_GAME_FRAME=str(AT[-1] + 5)).items(),
                   more=['--input-script', OLD + '/script.txt', '--exit-at-frame', '60000'])
        print('states made, exit', rc)
    states = [f'{st}/state_{n}.state' if os.path.exists(f'{st}/state_{n}.state') else sorted(glob.glob(f'{st}/*{n}*'))[0] for n in AT]
    fault = 0
    for k, exe in enumerate(exes):
        d = f'{out}/x{k}'
        alone = []
        for i, s in enumerate(states):
            start(exe, f'{d}/a{i}', end=GAP, first=s)
            alone.append([picture(f'{d}/a{i}', n) for n in LOOK])
        # the program's own slots 1 to 9 hold the states
        probe = f'{d}/probe'
        start(exe, probe, 'wait 30\nsavestate 0\nwait 30\n', end=70)
        slot = sorted(glob.glob(probe + '/data/saves/*.sav') + glob.glob(probe + '/data/saves/*.state'))[0]
        name = os.path.basename(slot)
        sheet = Image.new('RGB', (len(AT) * 172, 2 * 340), (40, 40, 40))
        for way, order in enumerate((list(range(len(AT))), list(range(len(AT)))[::-1])):
            r = f'{d}/way{way}'
            os.makedirs(r + '/data/saves')
            for i, s in enumerate(states):
                open(f'{r}/data/saves/' + name.replace('0', str(i + 1), 1), 'wb').write(open(s, 'rb').read())
            start(exe, r, f'wait 20\n' + ''.join(f'loadstate {i + 1}\nwait {GAP}\n' for i in order), end=20 + GAP * len(AT) + 40)
            for j, i in enumerate(order):
                best = None
                for shift in range(-14, 27):       # every load moves the count a little
                    v = [picture(r, 20 + GAP * j + n + shift) for n in LOOK]
                    e = [100. if x is None or y is None else (np.abs(x - y).max(2) > 12).mean() * 100 for x, y in zip(alone[i], v)]
                    if best is None or sum(e) < sum(best[0]):
                        best = e, v
                bad = max(best[0]) > .5
                fault |= bad
                if bad:
                    print(f'  {os.path.basename(os.path.dirname(exe))} way {way}: state of game frame {AT[i]} after', AT[order[j - 1]] if j else 'the start',
                          'differs:', ' '.join(f'{x:.1f} %' for x in best[0]))
                for row, v in ((0, alone[i][2]), (1, best[1][2])):
                    if v is not None:
                        sheet.paste(Image.fromarray(v.astype('u1')).resize((170, 150)), (i * 172, way * 340 + row * 155 + 14))
                ImageDraw.Draw(sheet).text((i * 172, way * 340), str(AT[i]) + (' DIFFERS' if bad else ''), fill='white')
        sheet.save(f'{d}/sheet.png')
        print(exe, 'done, sheet', f'{d}/sheet.png')
    print('A STATE KEEPS SOMETHING OF THE SCENE BEFORE IT' if fault else 'every state looks the same after any other')
    return int(fault)


if __name__ == '__main__':
    sys.exit(main())

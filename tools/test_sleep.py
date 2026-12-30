"""Sleep and wake, as a Steam Deck does to a running game: python3 tools/test_sleep.py [SECONDS_ASLEEP] (WSL, about 70 s)

After Quintet Recomp's tests/suspend.py. Our program plays the opening at its real speed, is stopped with SIGSTOP and goes
on with SIGCONT. Afterwards the game must run at its usual pace (no rush to catch up), new pictures must come, and the
sound must go on without a hole or a piece that repeats. The Deck itself may still behave differently."""
import csv
import os
import shutil
import signal
import subprocess
import sys
import time

import numpy as np

W = os.path.expanduser('~/ar2-recomp')
EXE = os.environ.get('AR2_EXE', W + '/projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp')


def main():
    nap, frames = float(sys.argv[1]) if len(sys.argv) > 1 else 20, 2700
    d = W + '/sleep'
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d + '/data')
    open(d + '/data/config.ini', 'w').write('[Graphics]\nOutputMethod = SDL-Software\n')
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='disk', SDL_DISKAUDIOFILE=d + '/sound.raw',
               SNESRECOMP_FRAME_TIMING=d + '/times.csv')
    with open(d + '/run.log', 'w') as log:
        p = subprocess.Popen([EXE, '--rom', W + '/ActRaiser2.sfc', '--no-launcher', '--data-dir', d + '/data', '--config',
                              d + '/data/config.ini', '--exit-at-frame', str(frames)], env=env, stdout=log, stderr=log)
        time.sleep(22)
        p.send_signal(signal.SIGSTOP)
        size = os.path.getsize(d + '/sound.raw')
        time.sleep(nap)
        p.send_signal(signal.SIGCONT)
        try:
            rc = p.wait(90)
        except subprocess.TimeoutExpired:
            p.kill()
            rc = 'did not end'
    t = np.array([float(r['present_seconds']) for r in csv.DictReader(open(d + '/times.csv'))])
    gap = np.diff(t)
    k = int(gap.argmax())
    print('exit', rc, 'pictures', len(t), f'longest gap {gap[k]:.1f} s at picture {k}')
    for name, g in (('before', gap[60:k - 5]), ('first second after', gap[k + 1:k + 61]), ('after', gap[k + 61:])):
        print(f'{name}: {1 / g.mean():.2f} pictures a second, longest wait {g.max() * 1000:.0f} ms')
    s = np.fromfile(d + '/sound.raw', '<i2').reshape(-1, 2).astype(float)
    cut, block = size // 4, 4096
    for name, x in (('before', s[cut // 2:cut]), ('after', s[cut:cut + (len(s) - cut) // block * block])):
        x = x[:len(x) // block * block].reshape(-1, block * 2)
        loud = np.sqrt((x ** 2).mean(1))
        print(f'sound {name}: {len(x)} pieces, silent {(loud < 1).sum()}, the same as the piece before '
              f'{(np.abs(np.diff(x, axis=0)).max(1) == 0).sum()}, loudness {np.median(loud):.0f}')


if __name__ == '__main__':
    main()

"""Are the enlarged picture's pixels even? python3 tools/test_even.py EXE [OUT_DIR(new)]   (WSL; needs a ticket, ~1 minute)

Runs the opening at the size of a Steam Deck, once plain (SDL's nearest dot) and once with sharp_scale.h, and compares both
with the exact enlargement of the original 256 x 224 picture, worked out here. An uneven column or line shows as a
displacement of dots; with even pixels almost nothing is left. SDL's software renderer stands in for the graphics card
(QM_SHARP=1 switches the filter on there), so this proves the method in the program, not the card's own drawing. The OpenGL way is drawn by whatever OpenGL
the display has."""
import glob
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

ROM = os.path.expanduser('~/ar2-recomp/ActRaiser2.sfc')
exe, out = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp()


def run(name, size, sharp, way='SDL-Software'):
    d = f'{out}/{name}'
    os.makedirs(d + '/data')
    open(d + '/data/config.ini', 'w').write(f'[Graphics]\nOutputMethod = {way}\nWidescreen = 0\nLinearFiltering = 0\n'
                                            + ('IgnoreAspectRatio = 1\n' if size == '256x224' else ''))
    env = dict(os.environ, SDL_AUDIODRIVER='dummy', QM_SHARP=str(int(sharp)))
    if way != 'OpenGL':                                  # OpenGL needs a real (or WSL's) display; a window appears
        env['SDL_VIDEODRIVER'] = 'dummy'
    r = subprocess.run(['nice', '-n', '15', exe, '--rom', ROM, '--no-launcher', '--data-dir', d + '/data', '--config', d + '/data/config.ini',
                        '--capture-out', d + '/cap', '--capture-size', size, '--capture-every', '200', '--exit-at-frame', '1801',
                        '--unpaced'], env=env, stdout=open(d + '/run.log', 'w'), stderr=subprocess.STDOUT)
    return r.returncode, sorted(glob.glob(d + '/cap/*.png'))


def exact(a, w, h):
    """Each dot of the screen gets the mean of what it covers: even by definition"""
    for axis, n in ((0, h), (1, w)):
        k = a.shape[axis]
        c = np.concatenate([np.zeros_like(a.take([0], axis)), np.cumsum(a, axis)], axis)
        at = np.arange(n + 1) * k / n
        i = np.minimum(at.astype(int), k - 1)
        f = (at - i).reshape((-1, 1, 1) if axis == 0 else (1, -1, 1))
        e = c.take(i, axis) + f * a.take(i, axis)
        a = np.diff(e, axis=axis) * n / k
    return a


base = run('small', '256x224', False)
err = {}
for name, sharp, way in (('plain', False, 'SDL-Software'), ('even', True, 'SDL-Software'), ('opengl', False, 'OpenGL')):
    rc, pics = run(name, '1280x800', sharp, way)
    e = []
    for p, q in zip(base[1], pics):
        a, b = (np.asarray(Image.open(x).convert('RGB')).astype(float) for x in (p, q))
        if a.max() < 60:
            continue
        w, h = 1067, 800
        left = (b.shape[1] - w) // 2
        e.append(min(np.abs(b[:, left + o:left + o + w] - exact(a, w, h)).mean() for o in (-1, 0, 1)))
    err[name] = np.mean(e)
    print(f'{name}: exit {rc}, {len(e)} pictures, mean distance from the even enlargement {err[name]:.2f} of 255')
ok = err['even'] < err['plain'] * .6 and err['opengl'] < err['plain'] * .6      # not max(): a run without pictures is nan, and max() drops that
print('EVEN' if ok else 'NOT EVEN')
sys.exit(not ok)

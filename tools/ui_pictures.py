"""Pictures of every screen of ours, from a finished package, for the interface check.   python3 tools/ui_pictures.py PACKAGE.tar.gz ROM OUT_DIR
(WSL, about 1 minute, ticket)   Steam Deck size, without a screen.
For Windows: tools/launch_windows.ps1 -Pages takes the same pages from the real window. OUT_DIR gets PREFIX_name.png."""
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

NAMES = 'settings picture widescreen accessibility controls controller gameoptions savestates savestates2 savestates_confirm savestates_replaced'.split()
SCRIPT = '..s A..s B D A..s B D A..s B DDD A..s D A..s B B D A..s B D A..s A...s A..s A...s'       # letters: see ScriptStep in quintet_menu.c


def collect(folder, out, prefix):
    for i, n in enumerate(NAMES):
        Image.open(f'{folder}/window_{i:02d}.ppm').convert('RGB').save(f'{out}/{prefix}_{n}.png')
    Image.open(folder + '/hint.ppm').convert('RGB').save(f'{out}/{prefix}_hint.png')


if __name__ == '__main__':
    if sys.argv[1] == 'collect':                                # FOLDER OUT PREFIX
        collect(*sys.argv[2:5])
        sys.exit()
    pack, rom, out = map(os.path.abspath, sys.argv[1:4])
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['tar', '-xzf', pack, '-C', d, '--strip-components=1'], check=True)
        ini = '[Graphics]\nOutputMethod = SDL-Software\nWindowSize = 1280x800\n'
        open(d + '/config.ini', 'w').write(ini)
        os.makedirs(d + '/my roms')                              # so that no folder of this PC is in the pictures
        rom = shutil.copy(rom, d + '/my roms')
        exe = ['nice', '-n', '15', './Actraiser2SNESRecomp', '--rom', rom]
        env = dict(os.environ, SDL_AUDIODRIVER='dummy')
        subprocess.run(exe + ['--launcher'], cwd=d, env=dict(env, SDL_VIDEODRIVER='dummy', SDL_RENDER_DRIVER='software', START_SIZE='1280x800', START_SHOTS=d, START_SCRIPT='..wDA..w.'),
                       timeout=90, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for i, n in enumerate(['start', 'choose_rom']):
            Image.open(f'{d}/window_{i:02d}.ppm').save(f'{out}/deck_{n}.png')
            os.remove(f'{d}/window_{i:02d}.ppm')
        open(d + '/config.ini', 'w').write(ini)
        subprocess.run(exe + ['--no-launcher', '--exit-at-frame', '1500'], cwd=d, timeout=120, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       env=dict(env, SDL_VIDEODRIVER='dummy', SNESRECOMP_HEADLESS_PRESENT='1', QM_SHARP='1', QM_OPEN='760', QM_SCRIPT=SCRIPT, SNESRECOMP_DUMP_DIR=d, AR2_TEST_HINT=d + '/hint.ppm'))
        collect(d, out, 'deck')
    print(sorted(os.listdir(out)))

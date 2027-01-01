"""The MENU button for touch screens (Steam Deck, touch PCs) in the finished Linux program:   python3 tools/test_menu_button.py NEW_DIR [EXE]     (WSL, about a minute, ticket)

tools/click_shim.c clicks in the window and keeps its pictures. Checked: the button is there in play and with the menu open; a press opens, the same touch sent twice does
nothing more, a press closes, a press in the picture does nothing; hidden it is gone, a tap on its place shows it for some seconds, the next opens the menu; without a touch
screen there is none; with a controller and at fast forward it stays; the line MENU BUTTON hides it and writes it down. GL=1: drawn by OpenGL. What a finger does on a real Steam Deck is not covered. After Quintet's."""
import concurrent.futures as cf
import glob
import os
import re
import subprocess
import sys
import time

from PIL import Image

A = os.path.expanduser('~/ar2-recomp')
HERE = os.path.dirname(os.path.abspath(__file__))
out = os.path.abspath(sys.argv[1])
os.makedirs(out)
EXE = sys.argv[2] if len(sys.argv) > 2 else A + '/projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp'
GL, bad = os.environ.get('GL') == '1', 0
subprocess.run(f'gcc -O2 -shared -fPIC -w {HERE}/click_shim.c -o {out}/click.so $(sdl2-config --cflags) -ldl', shell=True, check=True)
B, W = '53:53', '.' * 10


subprocess.run(f'gcc -O2 -shared -fPIC -w {HERE}/pad_shim.c -o {out}/pad.so $(sdl2-config --cflags) -ldl', shell=True, check=True)


def go(name, secs, clicks='', ini='', touch='1', script='', size=(1280, 800), pad=''):
    d = f'{out}/{name}'
    os.makedirs(d + '/f')
    open(d + '/menu.ini', 'w').write(ini)
    open(d + '/config.ini', 'w').write('[Graphics]\n' + ('Renderer = opengl\nOutputMethod = OpenGL\n' if GL else 'Renderer = software\nOutputMethod = SDL-Software\n'))
    e = dict(os.environ, HOME=d, SDL_VIDEODRIVER='offscreen' if GL else 'dummy', SDL_AUDIODRIVER='dummy', LD_PRELOAD=out + '/click.so', CLICKS=clicks, SHOTS=d + '/f', WIN_W=str(size[0]), WIN_H=str(size[1]),
             QM_TOUCH=touch, SNESRECOMP_HEADLESS_PRESENT='1')
    e.pop('SteamDeck', None)
    if pad:                                                  # a pretend controller too (tools/pad_shim.c)
        open(d + '/pad.txt', 'w').write(pad)
        e.update(LD_PRELOAD=out + '/click.so:' + out + '/pad.so', PAD_SCRIPT=d + '/pad.txt')
    if script:
        e.update(QM_OPEN='30', QM_SCRIPT=script)
    p = subprocess.Popen([EXE, '--rom', A + '/ActRaiser2.sfc', '--no-launcher', '--data-dir', d, '--config', d + '/config.ini', '--load-state', A + '/ref/bases/state_128417.state'], cwd=d, env=e, stdout=open(d + '/log', 'w'),
                         stderr=subprocess.STDOUT)
    time.sleep(secs)
    p.terminate()
    p.wait(20)
    log = open(d + '/log', errors='replace').read()
    ev = [a or b for a, b in re.findall(r'CLICK (\d+)|game menu (OPEN|CLOSED)', log)]
    return [(int(os.path.basename(f)[:-4]), Image.open(f).convert('RGB')) for f in sorted(glob.glob(d + '/f/*.ppm'))], ev, d


def there(i):
    """The word MENU: bright dots in the middle of the button."""
    u = min(i.size)
    m, r = .066 * u, .056 * u
    box = i.crop((int(m - r * .75), int(m - r * .25), int(m + r * .75), int(m + r * .25))).convert('L')
    return sum(v > 200 for v in box.tobytes()) / (box.width * box.height)


def ok(what, good, got=''):
    global bad
    bad += not good
    print('ok    ' if good else 'WRONG ', what, got, flush=True)


at = lambda P, t: min(P, key=lambda p: abs(p[0] - t))[1]
with cf.ThreadPoolExecutor(2) as ex:
    J = dict(twice=ex.submit(go, 'twice', 10, ' '.join(f'{t}:{B} {t}:{B}' for t in range(2000, 9000, 700))),
             play=ex.submit(go, 'play', 8, f'2500:{B} 2600:{B} 4500:{B} 5500:700:400'), hidden=ex.submit(go, 'hidden', 11, f'2000:{B} 3000:{B} 4000:{B}', 'menubutton=0\n'),
             none=ex.submit(go, 'none', 6, f'2500:{B}', touch='0'), line=ex.submit(go, 'line', 9, script='.' * 4 + 'DDDDD..A' + W + 'D' * 7 + W * 3 + 'R' + W * 3 + '.' * 100),
             fast=ex.submit(go, 'fast', 8, f'4500:{B} 5500:{B}', 'fastspeed=1\n', pad='2000 101 1\n2100 101 0\n'),          # R2: fast forward at 3x, controller there
             original=ex.submit(go, 'original', 5, ini='aspect=1\n'), tv=ex.submit(go, 'tv', 5, size=(1920, 1080)))
    R = {k: j.result() for k, j in J.items()}
P, ev, _ = R['play']
S = [at(P, 2000), at(P, 4000), at(R['original'][0], 4000), at(R['tv'][0], 4000)]
a = [there(i) for t, i in P if 1000 < t < 7000]
ok('the button is there all the time', len(a) > 5 and min(a) > .1, f'{len(a)} pictures, {min(a or [0]):.2f}')
ok('a press opens, the same touch again nothing, a press closes, one in the picture nothing', ev == ['2500', 'OPEN', '2600', '4500', 'CLOSED', '5500'], ev)
ev = [e for e in R['twice'][1] if e in ('OPEN', 'CLOSED')]
ok('each touch sent twice in the same moment counts once, ten times over', ev == ['OPEN', 'CLOSED'] * 5, ev)
P, ev, _ = R['hidden']
S += [at(P, 1400), at(P, 2800)]
ok('hidden: not there', max([there(i) for t, i in P if 800 < t < 1900] or [1]) < .1)
ok('a tap on its place shows it and opens nothing, the next opens, the next closes', ev == ['2000', '3000', 'OPEN', '4000', 'CLOSED'], ev)
ok('after a few seconds it is gone again', there(at(P, 2600)) > .1 and there(at(P, 10200)) < .1, f'{there(at(P, 2600)):.2f} {there(at(P, 10200)):.2f}')
P, ev, _ = R['fast']
S += [at(P, 3800)]
a = [there(i) for t, i in P if 1000 < t < 7000]
ok('with a controller and at fast forward it is there too, all the time', len(a) > 5 and min(a) > .1, f'{len(a)} pictures, {min(a or [0]):.2f}')
ok('... and opens and closes the menu', ev == ['4500', 'OPEN', '5500', 'CLOSED'], ev)
P, ev, _ = R['none']
ok('no touch screen: no button, a click does nothing', ev == ['2500'] and max(there(i) for t, i in P if t > 1000) < .1, ev)
P, ev, d = R['line']
S += [at(P, 3300), at(P, 8000)]
ok('the line hides it and writes it down', 'menubutton=0' in open(d + '/menu.ini').read() and there(at(P, 8000)) < .1, f'{there(at(P, 8000)):.2f}')
s = Image.new('RGB', (4 * 646, 3 * 406), '#406080')
for k, i in enumerate(S):
    s.paste(i.resize((640, 400)), (k % 4 * 646, k // 4 * 406))
s.save(out + '/sheet.png')
print('all as wanted; look at sheet.png' if not bad else f'{bad} WRONG')
sys.exit(bool(bad))

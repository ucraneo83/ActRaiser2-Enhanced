"""A controller in the Steam Deck program, from its buttons to the game: python3 tools/test_controller.py   (WSL, about a minute, ticket)

Three parts that do not need each other run at the same time, each in its own folder: buttons, menu, stick.

A simulated controller (tools/pad_shim.c) is plugged in; the program runs at its normal speed without a window. Checked:
the 12 default buttons reach the game; Select + Start held opens the settings; the d-pad and A walk through them; a game
button can be moved to the trigger L2 (R2 is fast forward); the game then gets it from there, also after a new start; a controller that SDL counts as
the second plays, and so do two at once; the menu's dead zone for the stick counts; holding right turns a switch once;
reduced flashing and its strength are kept after a new start; a full disk leaves a settings file as it was. The same menu and
input code runs on Android and Windows; a real controller is not part of this test."""
import os
import re
import shutil
import subprocess
import sys

W = os.path.expanduser('~/ar2-recomp')
D = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('CTL_OUT', W + '/ctl')
EXE = os.environ.get('AR2_EXE', W + '/projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp')
A, B, X, Y, BACK, GUIDE, START, L3, R3, LB, RB, UP, DOWN, LEFT, RIGHT = range(15)
L2, R2, STICK, SECOND = 100, 101, 200, 1000
# the pad word at $4218 as the game keeps it at $0601: B Y Select Start Up Down Left Right A X L R, from bit 15 down
BIT = {n: 1 << 15 - i for i, n in enumerate('B Y Select Start Up Down Left Right A X L R'.split())}
BIT['A'] |= BIT['B']                                            # the game itself: A jumps like B, X strikes like Y
BIT['X'] |= BIT['Y']
DEFAULT = dict(Up=UP, Down=DOWN, Left=LEFT, Right=RIGHT, A=B, B=A, X=Y, Y=X, L=LB, R=RB, Select=BACK, Start=START)
STEP = 5
FILM = 3000                                                     # the opening film: later the game plays its demo with buttons of its own


class Script:
    def __init__(self, at):
        self.t, self.lines, self.asked = at, [], []

    def tilt(self, value, ms=500, wait=250, pad=0):
        self.lines += [(self.t, pad + STICK, value), (self.t + ms, pad + STICK, 0)]
        self.t += ms + wait

    def hold(self, what, ms, *buttons, wait=250):
        for b in buttons:
            self.lines.append((self.t, b, 1))
        if what:
            self.asked.append((what, self.t, self.t + ms))
        self.t += ms
        for b in buttons:
            self.lines.append((self.t, b, 0))
        self.t += wait


def run(name, s):
    d = f'{OUT}/{name}'
    os.makedirs(d + '/ram', exist_ok=True)
    open(d + '/pad.txt', 'w').writelines(f'{t} {b} {v}\n' for t, b, v in sorted(s.lines, key=lambda x: x[0]))
    end = s.t * 60 // 1000 + 60
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', LD_PRELOAD=OUT + '/pad_shim.so', PAD_SCRIPT=d + '/pad.txt',
               SNESRECOMP_RAM_SAVE=f'{d}/ram:' + ','.join(map(str, range(STEP, end, STEP))))
    with open(d + '/log.txt', 'w') as log:
        subprocess.run([EXE, '--rom', W + '/ActRaiser2.sfc', '--no-launcher', '--data-dir', OUT + '/data', '--exit-at-frame', str(end)],
                       env=env, stdout=log, stderr=log, timeout=s.t / 1000 + 25)
    words = []
    for f in sorted(x for x in os.listdir(d + '/ram') if x.startswith('wram')):     # numbered by the game's own frames
        if int(f[5:11]) >= 355:                                 # from 360 on the demo presses RIGHT by itself (looked at with nobody pressing anything)
            break
        m = open(f'{d}/ram/{f}', 'rb').read()
        words.append(m[0x601] | m[0x602] << 8)
    return words


def seen(words):
    """The different pad words in order, without the pauses"""
    out = []
    for w in words:
        if w and (not out or out[-1] != w):
            out.append(w)
        elif not w and out and out[-1]:
            out.append(0)
    return [w for w in out if w]


def main(part):
    global OUT
    OUT += '-' + part
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT + '/data')
    flags = subprocess.run(['sdl2-config', '--cflags'], capture_output=True, text=True, check=True).stdout.split()
    subprocess.run(['cc', '-O2', '-shared', '-fPIC', *flags, D + '/pad_shim.c', '-o', OUT + '/pad_shim.so', '-ldl'], check=True)
    # The program writes its own settings file; without a screen only the software output works.
    ini = OUT + '/data/config.ini'
    run('first', Script(0))
    text = open(ini).read()
    text, n = re.subn(r'(?m)^OutputMethod *=.*$', 'OutputMethod = SDL-Software', text)
    if not n:
        text = text.replace('[Graphics]\n', '[Graphics]\nOutputMethod = SDL-Software\n', 1)
    text = re.sub(r'(?m)^Renderer *=.*$', 'Renderer = software', text)          # written at the first start since build 17; auto would take OpenGL
    open(ini, 'w').write(text)
    ok = True

    def check(what, good, more=''):
        nonlocal ok
        ok &= bool(good)
        print('ok    ' if good else 'FAULT ', what, more, flush=True)

    if part == 'buttons':
        buttons(check)
    elif part == 'menu':
        menu(check)
    else:
        stick(check, ini)
    return 0 if ok else 1


def buttons(check):
    # The first scene lasts about four seconds and B and Start skip it: three runs.
    order, got = [], []
    for part in ('Up Down Left Right L R', 'Select X Y A B', 'Start'):
        s = Script(FILM)
        for n in part.split():
            s.hold(n, 400, DEFAULT[n])
        order += part.split()
        got += seen(run('default' + part.split()[0], s))
    check('the 12 default buttons', got == [BIT[n] for n in order], ' '.join('%04x' % w for w in got))

    s = Script(FILM)                                            # Select and Start together for a moment, eight times: that is no second
    for _ in range(8):
        s.hold('both', 250, BACK, START, wait=133)
    run('brief', s)
    log = open(OUT + '/brief/log.txt', errors='replace').read() if os.path.exists(OUT + '/brief/log.txt') else 'no log'
    check('Select + Start for a quarter of a second, eight times, opens nothing', 'menu OPEN' not in log and 'no log' not in log)

    s = Script(FILM)
    s.hold('menu', 1400, BACK, START, wait=600)
    for _ in range(MENU_ROW):
        s.hold('', 80, DOWN, wait=120)
    s.hold('', 80, A, wait=300)                                 # CONTROLS
    s.hold('', 80, DOWN, wait=120)
    s.hold('', 80, A, wait=300)                                 # the controller's buttons
    for _ in range(6):                                          # Up Down Left Right Select Start, A
        s.hold('', 80, DOWN, wait=120)
    s.hold('', 80, A, wait=500)
    s.hold('', 200, L2, wait=500)
    s.hold('', 80, START, wait=800)                             # close
    s.hold('A', 500, L2)
    s.hold('nothing', 500, B)
    got = seen(run('remap', s))
    line = [x.strip() for x in open(OUT + '/data/config.ini') if x.strip().startswith('Controls =')]
    check('remapped line saved', line and line[0].split('=')[1].split(',')[6].strip() == 'L2', line[0] if line else 'no line')
    check('A comes from L2 now, no longer from B', got[:2] == [BIT['Select'] | BIT['Start'], BIT['A']] and BIT['B'] not in got, ' '.join('%04x' % w for w in got))
    opened = [float(x) for x in re.findall(r'host \+([0-9.]+)s\] game menu OPEN', open(OUT + '/remap/log.txt', errors='replace').read())]
    check('Select + Start held opens the menu after a second', len(opened) == 1 and FILM / 1000 + .95 < opened[0] < FILM / 1000 + 1.5, str(opened))

    s = Script(FILM)
    s.hold('A', 500, L2)
    s.hold('nothing', 500, B)
    s.hold('B', 500, A)
    got = seen(run('again', s))
    check('kept after a new start', got == [BIT['A'], BIT['B']], ' '.join('%04x' % w for w in got))
    os.environ['PAD_SECOND'] = '1'
    s = Script(FILM)
    s.hold('A', 500, L2)
    s.hold('B', 500, A)
    got = seen(run('second', s))
    check('a controller that SDL counts as the second plays too', got == [BIT['A'], BIT['B']], ' '.join('%04x' % w for w in got))
    del os.environ['PAD_SECOND']

    os.environ['PAD_TWO'] = '1'
    s = Script(FILM)
    s.hold('A', 400, L2)
    s.hold('A', 400, SECOND + L2)
    s.tilt(30000, 400, pad=SECOND)
    s.hold('B', 400, SECOND + A)
    got = seen(run('two', s))
    check('two controllers, both play', got == [BIT['A'], BIT['A'], BIT['Right'], BIT['B']], ' '.join('%04x' % w for w in got))
    del os.environ['PAD_TWO']


def menu(check):
    # SAVE STATES in the menu, a slot saved, back: the press that opens the browser must not close it (up to build 12).
    # A state must be there afterwards, and the game must run on.
    def states():
        return {os.path.join(d, f) for d, _, fs in os.walk(OUT + '/data') for f in fs if f.endswith('.sav')}
    was = states()
    s = Script(FILM)
    s.hold('menu', 1400, BACK, START, wait=600)
    for _ in range(MENU_ROW + 2):
        s.hold('', 80, DOWN, wait=120)
    s.hold('', 300, A, wait=600)                                # the page, at SAVE; held a little longer
    s.hold('', 80, A, wait=600)
    s.hold('', 80, B, wait=300)                                 # to the first page, and out
    s.hold('', 80, B, wait=600)
    s.hold('Up', 400, UP)
    got = seen(run('states', s))
    check('SAVE STATES by controller: saved, back in the game', len(states() - was) == 1 and got[-1:] == [BIT['Up']],
          f'{len(states() - was)} new, ' + ' '.join('%04x' % w for w in got))

    # MENU ACCEPTS on the CONTROLS page: from then on the right button accepts and the lower one goes back, in the menu and in the
    # browser of save states; kept in menu.ini; the game's own buttons stay.
    for f in states():
        os.remove(f)
    s = Script(FILM)
    s.hold('menu', 1400, BACK, START, wait=600)
    for _ in range(MENU_ROW):
        s.hold('', 80, DOWN, wait=120)
    s.hold('', 80, A, wait=300)
    for _ in range(3):
        s.hold('', 80, DOWN, wait=120)
    s.hold('', 80, A, wait=300)                                 # now the right button accepts
    s.hold('', 80, A, wait=300)                                 # back to the first page
    for _ in range(2):
        s.hold('', 80, DOWN, wait=120)
    s.hold('', 300, B, wait=600)                                # SAVE STATES
    s.hold('', 80, B, wait=600)                                 # saved
    s.hold('', 80, A, wait=300)
    s.hold('', 80, A, wait=600)                                 # back in the game
    s.hold('Up', 400, UP)
    got = seen(run('swap', s))
    kept = 'accept=right' in open(OUT + '/data/ui.ini').read()
    check('MENU ACCEPTS swaps accept and back, kept', len(states()) == 1 and kept and got[-1:] == [BIT['Up']], f'{len(states())} state, {kept}, '
          + ' '.join('%04x' % w for w in got))
    os.remove(OUT + '/data/ui.ini')


def stick(check, ini):
    # The host writes a dead zone for each player with its other settings; the menu's own choice (40 %) must still count.
    text = open(ini).read()
    open(ini, 'w').write(text + '\n[Controller]\nDeadzoneP1 = 25\n')
    open(OUT + '/data/menu.ini', 'a').write('deadzone=40\ndzbase=25\n')
    s = Script(FILM)
    s.tilt(10000, 300, 100)                                     # 31 %; all within the opening's first scene (4 s): while it
    s.hold('Up', 200, UP, wait=100)                             # loads the next one the game looks at no buttons
    s.tilt(16000, 300, 300)                                     # 49 %
    got = seen(run('stick', s))
    check("the menu's dead zone counts", got == [BIT['Up'], BIT['Right']], ' '.join('%04x' % w for w in got))

    def flashing(name):                                         # each time it is turned on it says so in the log
        return re.findall(r'reduced flashing\] active, limit (\d+)', open(f'{OUT}/{name}/log.txt').read())
    s = Script(FILM)
    s.hold('menu', 1400, BACK, START, wait=600)
    for _ in range(2):
        s.hold('', 80, DOWN, wait=120)
    s.hold('', 80, A, wait=300)                                 # ACCESSIBILITY
    s.hold('', 1500, RIGHT, wait=300)                           # the switch, held
    before = s.t, s.lines[:]
    s.hold('', 80, START, wait=300)                             # close: the open menu holds the game
    run('switch', s)
    s.t, s.lines = before
    held = flashing('switch')
    s.hold('', 80, DOWN, wait=120)                              # the same again: off, then on with the other strength
    s.hold('', 80, RIGHT, wait=120)
    s.hold('', 80, UP, wait=120)
    s.hold('', 80, RIGHT, wait=300)
    s.hold('', 80, START, wait=300)
    run('strength', s)
    strong = flashing('strength')
    run('keep', Script(FILM))
    kept = flashing('keep')
    check('holding right turns a switch once', len(held) == 1, str(held))
    check('reduced flashing at MAXIMUM is kept after a new start', len(kept) == 1 and kept == strong[-1:] and kept[0] != held[0],
          f'{held} {strong} {kept}')

    # "<file>.new" on a full disk (/dev/full): the settings file must stay as it was.
    c = '''#include "safe_file.h"
#include <unistd.h>
int main(void) { char t[64]; FILE *f = SafeFile_Open("full.ini", "w", t, sizeof t); if (!f) return 2; fprintf(f, "new");
  if (SafeFile_Commit(f, t, "full.ini")) return 3;
  f = SafeFile_Open("full.ini", "w", t, sizeof t); fprintf(f, "after"); return SafeFile_Commit(f, t, "good.ini") ? 0 : 4; }'''
    open(OUT + '/full.c', 'w').write(c)
    subprocess.run(['cc', '-I', D + '/../port/src', 'full.c', '-o', 'full'], cwd=OUT, check=True)
    open(OUT + '/full.ini', 'w').write('old')
    os.symlink('/dev/full', OUT + '/full.ini.new')
    code = subprocess.run(['./full'], cwd=OUT, stderr=subprocess.DEVNULL).returncode
    check('a full disk leaves the settings file alone', code == 0 and open(OUT + '/full.ini').read() == 'old'
          and open(OUT + '/good.ini').read() == 'after', str(code))


MENU_ROW = int(os.environ.get('MENU_ROW', 5))                   # CONTROLS on the first page of the settings

if __name__ == '__main__':
    if len(sys.argv) > 1:
        sys.exit(main(sys.argv[1]))
    parts = [subprocess.Popen([sys.executable, __file__, p], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for p in ('buttons', 'menu', 'stick')]
    said = [p.communicate()[0] for p in parts]
    print(''.join(said), end='')
    sys.exit(any(p.returncode for p in parts))

#!/usr/bin/env python3
"""CONTINUE (keep_place.c) in the finished Linux program, through the start screen as a player uses it. WSL, no window, about 2 minutes, two at a time, ticket:
    python3 tools/test_continue.py NEW_DIR [FOLDER_OF_THE_PROGRAM]
Is the place kept on leaving and in between, does the next start go on from it, do the title and its demo leave it alone, is a place of another version refused, does a start
without the start screen go on, does the option switch it off? After Quintet Recomp's tests/continue.py (same maintainer)."""
import concurrent.futures as cf, glob, os, shutil, subprocess, sys, time
import numpy as np
from PIL import Image
A = os.path.expanduser('~/ar2-recomp/')
OUT = os.path.abspath(sys.argv[1]); PROG = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else A + 'projects/Actraiser2SNESRecomp/build-deck'
EXE = 'Actraiser2SNESRecomp'; os.makedirs(OUT); bad = 0
LOAD = '....DDDDDDD..A..DA'                                            # SETTINGS, SAVE STATES, LOAD of slot 1


def ok(what, good, got=''):
    global bad
    bad += not good
    print('ok    ' if good else 'WRONG ', what, '|', got, flush=True)


class Game:
    def __init__(self, name, start):
        self.d = d = f'{OUT}/{name}'
        os.makedirs(d + '/saves'); os.makedirs(d + '/f')
        for x in ('assets', 'mods'):
            shutil.copytree(f'{PROG}/{x}', f'{d}/{x}')
        shutil.copy(f'{PROG}/{EXE}', d); shutil.copy(A + 'ActRaiser2.sfc', d + '/ActRaiser 2 (USA).sfc')
        shutil.copy(f'{A}ref/bases/state_{start}.state', d + '/saves/save0.sav')
        open(d + '/config.ini', 'w').write('[Graphics]\nRenderer = software\nOutputMethod = SDL-Software\n'); open(d + '/menu.ini', 'w').write('aspect=1\ngodmode=1\n')

    def note(self):
        p = self.d + '/saves/continue.txt'
        return open(p).read().split() + [os.stat(p).st_mtime_ns] if os.path.exists(p) else None

    def go(self, secs, start, menu=None, kill=False):
        for f in glob.glob(self.d + '/f/*'):
            os.remove(f)
        e = dict(os.environ, HOME=self.d, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SDL_RENDER_DRIVER='software', START_SCRIPT='......' + start + '......', START_SHOTS=self.d + '/f', KEEP_EVERY='4000')
        if menu:
            e.update(QM_OPEN='30', QM_SCRIPT=menu)
        p = subprocess.Popen(['nice', '-n', '10', self.d + '/' + EXE], cwd=self.d, env=e, stdout=open(self.d + '/log', 'a'), stderr=subprocess.STDOUT)
        time.sleep(secs)
        alive = p.poll() is None
        (p.kill if kill else p.terminate)()
        p.wait(20)
        return alive

    def ram(self, which):
        return np.fromfile(f'{self.d}/saves/continue_{which}.sav', 'u1')

    def start_picture(self):
        s = sorted(glob.glob(self.d + '/f/start_*.ppm'))
        return np.asarray(Image.open(s[0]).convert('RGB')) if s else np.zeros((1, 1, 3), 'u1')


def title():
    g = Game('title', '003919')
    return [('the title and its demo, 75 s: nothing is kept', g.go(75, 'A') and g.note() is None, g.note())]


def play(name, start):
    g = Game(name, start); R = []
    say = lambda what, good, got='': R.append((f'{name}: {what}', bool(good), got))
    a = g.go(19, 'A', LOAD); n1 = g.note(); say('it runs, and the place is kept', a and n1, n1)
    if not n1:
        return R
    g.go(8, 'sDA'); P1 = g.start_picture(); Image.fromarray(P1).save(f'{OUT}/{name}_start.png'); say('PLAY: the title leaves the place alone', g.note() == n1)
    m1 = g.ram(n1[2]); g.go(14, 'A'); n2 = g.note(); m2 = g.ram(n2[2]); k = min(len(m1), len(m2)); same = float((m1[:k] == m2[:k]).mean())
    say('CONTINUE goes on from there and keeps the next one', n2 != n1 and same > .8, f'{same:.3f} of the machine alike')
    g.go(17, 'A', kill=True); n3 = g.note(); say('killed: the place of a few seconds before is there', n3 and n3 != n2, n3)
    p = g.d + '/saves/continue.txt'; t = open(p).read(); open(p, 'w').write(t.replace(n3[5], '0.0.1')); g.go(3, 's'); x = g.start_picture()
    say('another version: no line CONTINUE', x.shape != P1.shape or (x != P1).any(2).mean() > .01); Image.fromarray(x).save(f'{OUT}/{name}_other.png'); open(p, 'w').write(t)
    f = f'{g.d}/saves/continue_{n3[2]}.sav'; whole = open(f, 'rb').read(); open(f, 'wb').write(whole[:len(whole) // 2] + bytes(len(whole) - len(whole) // 2))
    say('half of the file is zeros: the program does not fall over', g.go(7, 'A')); open(f, 'wb').write(whole); open(p, 'w').write(t)
    open(g.d + '/ui.ini', 'a').write('skipstart=1\n'); n = g.note(); g.go(14, ''); n4 = g.note(); say('without the start screen he goes on by himself', n4 and n4 != n, n4)
    g.go(7, 'A', '....DDDDDDD..A..DDA..'); say('OFF: the place is gone', g.note() is None and not glob.glob(g.d + '/saves/continue_*'), 'continue=0' in open(g.d + '/menu.ini').read())
    return R


with cf.ThreadPoolExecutor(3) as ex:
    for j in [ex.submit(title), ex.submit(play, 'stage', '128417'), ex.submit(play, 'first', '003919')]:
        for r in j.result():
            ok(*r)
print('all as wanted' if not bad else f'{bad} WRONG'); sys.exit(bad > 0)

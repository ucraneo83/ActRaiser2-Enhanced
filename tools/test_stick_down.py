"""The left stick held down while the sword strikes, beside the d-pad: python3 tools/test_stick_down.py   (WSL, about 20 s, ticket)

What the game gets in every frame ($0601) must be "down" without a gap, by the stick as by the d-pad, also with a thumb that
leans to the side or trembles. Uses the simulated controller of test_controller.py."""
import math
import os
import re
import shutil
import subprocess

import test_controller as T

T.STEP, T.OUT = 1, T.W + '/stick'
shutil.rmtree(T.OUT, ignore_errors=True)
os.makedirs(T.OUT + '/data')
flags = subprocess.run(['sdl2-config', '--cflags'], capture_output=True, text=True, check=True).stdout.split()
subprocess.run(['cc', '-O2', '-shared', '-fPIC', *flags, T.D + '/pad_shim.c', '-o', T.OUT + '/pad_shim.so', '-ldl'], check=True)
ini = T.OUT + '/data/config.ini'
T.run('first', T.Script(0))
text = open(ini).read()
if re.search(r'(?m)^OutputMethod *=', text):
    text = re.sub(r'(?m)^OutputMethod *=.*$', 'OutputMethod = SDL-Software', text)
else:
    text = text.replace('[Graphics]\n', '[Graphics]\nOutputMethod = SDL-Software\n', 1)
open(ini, 'w').write(text)


def stick(angle, size=30000):                                   # degrees away from straight down, to the right
    return [(T.STICK, round(size * math.sin(math.radians(angle)))), (T.STICK + 1, round(size * math.cos(math.radians(angle))))]


def play(name, move):
    """2 s of down with a strike every 0.3 s; move(ms) gives the controller's lines, asked every 20 ms"""
    s, last = T.Script(T.FILM), None
    for ms in range(0, 2000, 20):
        now = move(ms)
        if now != last:
            s.lines += [(s.t + ms, b, v) for b, v in now]
            last = now
    for ms in range(300, 1900, 300):
        s.lines += [(s.t + ms, T.X, 1), (s.t + ms + 60, T.X, 0)]
    s.lines += [(s.t + 2000, b, 0) for b in (T.DOWN, T.STICK, T.STICK + 1)]
    s.t += 2300
    w = T.run(name, s)
    on = [i for i, x in enumerate(w) if x & T.BIT['Down']]
    part = w[on[0]:on[-1] + 1] if on else []
    side = T.BIT['Left'] | T.BIT['Right']
    print(f"{name}: {len(part)} frames, strikes {sum(1 for a, b in zip(part, part[1:]) if b & T.BIT['Y'] and not a & T.BIT['Y'])}, "
          f"without down {sum(1 for x in part if not x & T.BIT['Down'])}, with a side {sum(1 for x in part if x & side)}, "
          f"direction changed {sum(1 for a, b in zip(part, part[1:]) if (a ^ b) & (side | T.BIT['Down']))} times", flush=True)


play('d-pad', lambda ms: [(T.DOWN, 1)])
play('stick straight', lambda ms: stick(0))
play('stick leaning 20', lambda ms: stick(20))
play('stick leaning 30', lambda ms: stick(30))
play('stick trembling around 22', lambda ms: stick(22.5 + 2 * math.sin(ms / 25)))

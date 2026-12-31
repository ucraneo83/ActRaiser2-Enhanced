"""Crouch and strike, as the original game does it (Snes9x core): which picture of the hero is shown in each frame.
python3 tools/crouch_slash.py OUT_DIR [STATE]     (WSL, a few seconds, needs a ticket)

The user, 2026-12-30, on Android: "When crouch slashing after each slash the avatar stands for a frame", with the left stick only."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref import Ref  # noqa: E402

out, state = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'benefic_walk.s9x'
os.makedirs(out)
g = Ref()
word = lambda a: int.from_bytes(g.ram(a, 2), 'little')
WAYS = {'down': lambda t: ['down'],
        'down+right': lambda t: ['down', 'right'],
        'down+left': lambda t: ['down', 'left'],
        'trembling, 1 frame in 7 down+right': lambda t: ['down', 'right'] if t % 7 == 3 else ['down'],
        'trembling, 1 frame in 7 let go': lambda t: [] if t % 7 == 3 else ['down']}
for name, way in WAYS.items():
    g.load(state)
    g.run(40)
    stand = word(0x11042)
    seen, x0 = [], word(0x1030)
    for t in range(200):
        strike = t >= 40 and (t - 40) % 32 < 4
        g.run(1, *way(t), *(['y'] if strike else []))
        seen.append((word(0x11042), word(0x1030), word(0x1032), 'Y' if strike else ' '))
        if 40 <= t < 110:
            g.shot(os.path.abspath(f'{out}/{list(WAYS).index(name)}-{t:03d}.png'))
    runs = []
    for p, *_ in seen:
        if runs and runs[-1][0] == p:
            runs[-1][1] += 1
        else:
            runs.append([p, 1])
    print(f'{name}: standing picture {stand:04x}, health {word(0x91d)}, moved {word(0x1030) - x0}, buttons as the game has them {word(0x601):04x}')
    print('   ' + ' '.join(('*' if p == stand else '') + f'{p:04x}x{n}' for p, n in runs))

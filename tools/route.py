"""Button routes as text, for the repository: python3 tools/route.py export STATE FILE | import FILE NAME [EXTRA_FRAMES]     (GOD=1: with God mode)

export: the buttons since power-on of a state of tools/ref.py. import: plays the file from power-on and keeps the state as
NAME_walk.s9x, which tools/gf_compare.py NAME then plays in both programs."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref import Ref  # noqa: E402

if __name__ == '__main__':
    if sys.argv[1] == 'export':
        held = json.load(open(os.path.expanduser('~/ar2-recomp/ref/') + sys.argv[2] + '.s9x.json'))
        with open(sys.argv[3], 'w') as f:
            f.writelines(f"{n} {'+'.join(b) or '-'}\n" for b, n in held)
    else:
        steps = [x.split() for x in open(sys.argv[2])]
        g = Ref(god=os.environ.get('GOD', '0') != '0')
        g.power_on()
        for n, b in steps:
            g.run(int(n), *([] if b == '-' else b.split('+')))
        g.run(int(sys.argv[4]) if len(sys.argv) > 4 else 1)
        g.save(sys.argv[3] + '_walk.s9x')
        print('frames', g.frame, 'room', g.ram(0x51a), 'health', g.ram(0x91d), 'lives', g.ram(0x91b))

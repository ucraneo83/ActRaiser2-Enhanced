"""The whole game in one go from power-on to the end, buttons only, no state loaded:  python3 tools/whole_game.py STAGE [EXTRA_FRAMES]
(WSL, one process, about 5 minutes for all 14 stages)   STAGE: the last one of the way, pt_STAGE.s9x.json; heim = the whole game."""
import json
import os
import sys
import time

os.environ.setdefault('STEADY', '1')                        # as the ways were found
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fast import Fast, mask  # noqa: E402

name, extra = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0
way = json.load(open(os.path.expanduser(f'~/ar2-recomp/ref/pt_{name}.s9x.json')))
f, t, room, t0 = Fast(), 0, None, time.time()
f.god(os.environ.get('GOD', '1') == '1')
for b, n in way + [((), 60)] * (extra // 60):
    f.run(mask(*b), n)
    t += n
    now = f.w(0x51a)
    if now != room and now in (10, 5, 3):                   # the map, the ending, the best players
        print(f'{time.time() - t0:5.0f}s frame {t} room {now} health {f.w(0x91f)}', flush=True)
    room = now
print('frames', t, f'= {t / 60.0988 / 60:.1f} minutes of play, room', room)

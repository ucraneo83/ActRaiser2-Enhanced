"""The bosses with God mode OFF: Snes9x beside our build on the same buttons, whole work memory and pictures compared.   (WSL, ticket)
     STEADY=1 python3 tools/bosses_off.py states START ...      once: from each stage's kept state on, God mode on in both, keeps a state of both
                                                                before every fight in ~/ar2-recomp/ref/bosses (one process a stage; tools/rules_off.py)
     STEADY=1 python3 tools/bosses_off.py check [N ...]         the fights from there, God mode off
     OVER=1500: that many game frames more after the last life, with B now and then: game over, and going on.

A fight: the enemy last hit has 8 health or more ($0955; his health $0953). The buttons are those of the whole game by script, found with God mode on, so the hero is
hit and dies in many fights: that is wanted, and what is compared is the whole work memory (damage to both, death, lives, clock, magic) and the picture."""
import json
import os
import re
import sys
import time
import zlib

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref import STEADY, Ref  # noqa: E402
from rules_off import ROOM, ours, walk, word  # noqa: E402

FOE, FOE_MAX, BIG = 0x953, 0x955, 8
WHERE = 'bosses'


class Foe:
    """What happens to a big enemy's health."""
    def __init__(self, g):
        self.g, self.last, self.log = g, None, []

    def __call__(self, n):
        now = word(self.g, FOE), word(self.g, FOE_MAX)
        if now != self.last and self.last is not None and BIG <= now[1] < 200:
            self.log.append((n, word(self.g, ROOM), *now))
        new, self.last = now != self.last, now
        return new and self.log and self.log[-1][0] == n


def states(g, held, base, end):
    """Up to game frame `end` (the next stage), God mode on."""
    ring, fights, foe, tmp, at = [], [], Foe(g), f'/dev/shm/ar2b_{os.getpid()}', [0, 0]

    def each(n, f):
        room = word(g, ROOM)
        if room != at[0]:
            at[:] = room, n
        if n % 100 == 0 and room >= 20 and n - at[1] >= 60:
            g.r.save_state(tmp)
            ring.append((n, f, room, open(tmp, 'rb').read()))
            del ring[:-6]
        if foe(n):
            if fights and fights[-1]['room'] == room and n - fights[-1]['last'] < 1500:
                fights[-1]['last'] = n
                return
            here = [x for x in ring if x[2] == room]
            here = [x for x in here if x[0] <= n - 200][-1:] or here[:1]
            if not here:
                print(f'   no state before the fight at {n}, room {room}', flush=True)
                return
            m, mf, _, data = here[0]
            open(g.path(f'{WHERE}/{m}.s9x'), 'wb').write(data)
            open(g.path(f'{WHERE}/{m}.s9x.json'), 'w').write('[]')
            open(g.path(f'{WHERE}/{m}.frame'), 'w').write(str(mf))
            fights.append(dict(at=m, room=room, first=n, last=n, max=word(g, FOE_MAX)))

    w = walk(g, held, base, end - base, step=200, each=each)
    if os.path.exists(tmp):
        os.remove(tmp)
    if not fights:
        print(f'{base}: no big enemy', flush=True)
        return
    w['from'] = 'bases'
    w['end'] = min(w['end'], fights[-1]['at'] + 60)
    rc, marks, missing, bad, stack = ours(g, w, g.path(f'bosses_on/{base:06d}'), where=WHERE, god=1, save=sorted({x['at'] for x in fights}))
    for x in fights:
        x['kept'] = os.path.exists(g.path(f"{WHERE}/state_{x['at']:06d}.state"))
        json.dump(x, open(g.path(f"{WHERE}/{x['at']}.fight"), 'w'))
    print(f"{base}: {len(fights)} fights {[(x['at'], x['room'], x['max'], x['last'] - x['first'], x['kept']) for x in fights]}, God mode on: memory the same at "
          f"{marks - missing - len(bad)} of {marks}, exit {rc}" + (f', first {bad[:3]}' if bad else ''), flush=True)


def check(g, held, at, over):
    x = json.load(open(g.path(f'{WHERE}/{at}.fight')))
    foe, shown = Foe(g), {}

    def each(n, f):
        foe(n)
        d, w, h, pitch = g.r.frame
        shown[n] = zlib.compress(d, 1), w, h, pitch

    out = g.path(f'bosses_off/{at:06d}')
    w = walk(g, held, at, min(x['last'] - at + 600, 4000), where=WHERE, each=each, over=over)
    rc, marks, missing, bad, stack = ours(g, w, out, where=WHERE, pictures=30)
    host = {int(h): int(n) for h, n in (s.split() for s in open(out + '/clock.txt'))}
    os.makedirs(out + '/pairs')
    pics = []
    for p in sorted(os.listdir(out + '/cap')):
        h = int(p.split('_')[-1][:-4])
        n = host.get(h)
        if n in shown and host.get(h + 1, n) != n:                    # the picture of the refresh that ended the game frame
            d, *size = shown[n]
            g.r.frame = (zlib.decompress(d), *size)
            pw, ph, px = g.r.rgb()
            a = np.frombuffer(px, dtype='u1').reshape(ph, pw, 3)[:224]
            b = np.asarray(Image.open(f'{out}/cap/{p}').convert('RGB'))[:224]
            if a.shape == b.shape:
                pics.append((round(float((np.abs(a.astype(int) - b).max(2) > 12).mean() * 100), 1), n))
                Image.fromarray(np.hstack([a, b])).save(f'{out}/pairs/{n:06d}.png')
        os.remove(f'{out}/cap/{p}')
    foes = [e[2] for e in foe.log]
    wrong = bool(bad or rc or missing or not marks or not pics or any(v > .5 for v, _ in pics))
    print(f"{at} room {x['room']}, enemy with {x['max']}: {w['end'] - at} game frames, hero hit {w['hits']} times, {w['lost']} lives lost, enemy's health seen {foes}"
          f"{', GAME OVER at ' + str(w['over']) if w['over'] else ''}, rooms {w['seen']}; memory the same at {marks - missing - len(bad)} of {marks} (stack {stack})"
          + (f'; exit {rc}, missing {missing}, first {bad[:3]}' if wrong else '') + f'; pictures {len(pics)}, over 0.5 % different {sum(v > .5 for v, _ in pics)}, most {sorted(pics)[-3:]}', flush=True)
    return wrong


def main():
    assert STEADY, 'STEADY=1 is needed'
    what, given = sys.argv[1], [int(v) for v in sys.argv[2:]]
    g, t0 = Ref(god=what == 'states'), time.time()
    held = json.load(open(g.path('whole_walk.s9x.json')))
    os.makedirs(g.path(WHERE), exist_ok=True)
    if what == 'states':
        end = int(open(g.path('gf_whole/end.txt')).read())
        bases = sorted(int(v[:-6]) for v in os.listdir(g.path('bases')) if re.fullmatch(r'\d+\.frame', v))
        for b in given or bases:
            states(g, held, b, ([v for v in bases if v > b] + [end])[0])
        return 0
    given = given or sorted(int(v[:-6]) for v in os.listdir(g.path(WHERE)) if v.endswith('.fight'))
    if not given:
        sys.exit('no fights: nothing was compared (run it with "states" first)')
    wrong = sum([check(g, held, a, int(os.environ.get('OVER', 0))) for a in given])
    print(f'{time.time() - t0:.0f}s, {len(given)} fights,', 'the same everywhere' if not wrong else f'{wrong} NOT THE SAME')
    return bool(wrong)


if __name__ == '__main__':
    sys.exit(main())

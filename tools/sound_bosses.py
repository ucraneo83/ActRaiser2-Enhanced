"""The sound of every stage's start and every fight, in the Snes9x core and in our build, God mode off.   STEADY=1 python3 tools/sound_bosses.py [stage:N | N ...]   (WSL, ticket)

From the states of tools/rules_off.py (stage:N) and tools/bosses_off.py (N), on the same buttons. In both the same refresh follows the same, so both recordings
are laid side by side and compared in pieces of 5 seconds: loudness, how it goes up and down, and the parts of the sound (24 bands). Said: the worst pieces. Our recording
is about 3 refreshes later, so a sound right at the edge of a piece can fall into the next one: look at both files before calling it missing.
Listening is another matter: both recordings stay in ~/ar2-recomp/ref/sound/N."""
import json
import os
import re
import sys
import time
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref import STEADY, Ref  # noqa: E402
from rules_off import ours, walk  # noqa: E402
from sound_compare import cor, mono  # noqa: E402

FPS = 60.0988


def bands(x, rate):
    p, fr = np.abs(np.fft.rfft(x)) ** 2, np.fft.rfftfreq(len(x), 1 / rate)
    e = np.geomspace(60, 12000, 25)
    return np.array([10 * np.log10(p[(fr >= u) & (fr < v)].sum() / len(x) ** 2 + 1e-10) for u, v in zip(e, e[1:])])


def one(g, held, what):
    where, at = ('bases', int(what[6:])) if what.startswith('stage:') else ('bosses', int(what))
    length = 2400 if where == 'bases' else min(json.load(open(g.path(f'bosses/{at}.fight')))['last'] - at + 600, 2400)
    out = g.path(f'sound/{at:06d}')
    g.r.sound = None
    started = []

    def each(n, f):                                                  # recording from the first game frame on
        started.append(f)
    g.r.sound = bytearray()
    w = walk(g, held, at, length, where=where, step=10 ** 7, each=each)
    refreshes = started[-1] - int(open(g.path(f'{where}/{at}.frame')).read())
    rate = round(len(g.r.sound) / 4 / refreshes * FPS)
    w['ref'] = {at + 1: np.zeros(0x20000, 'u1')}                      # nothing of the memory is wanted here
    rc = ours(g, w, out, where=where, extra=('--capture-wav', out + '/ours.wav'))[0]
    with wave.open(out + '/snes9x.wav', 'wb') as v:
        v.setnchannels(2), v.setsampwidth(2), v.setframerate(rate), v.writeframes(bytes(g.r.sound))
    d = bytearray(open(out + '/ours.wav', 'rb').read())                # the build was stopped at a game frame and did not write the lengths
    d[4:8], d[40:44] = (len(d) - 8).to_bytes(4, 'little'), (len(d) - 44).to_bytes(4, 'little')
    assert d[36:40] == b'data'
    open(out + '/ours.wav', 'wb').write(d)
    (a, ra), (b, rb) = mono(out + '/snes9x.wav'), mono(out + '/ours.wav')
    n = int(min(len(a) / ra, len(b) / rb) * FPS) - 1
    loud = [np.array([np.sqrt((x[int(i * r / FPS):int((i + 1) * r / FPS)] ** 2).mean()) for i in range(n)]) for x, r in ((a, ra), (b, rb))]
    rows, db = [], lambda v: 20 * np.log10(v + 1e-5)
    for s in range(0, n - 150, 300):
        e = min(s + 300, n)
        A, B = loud[0][s:e], loud[1][s:e]
        if max(A.max(), B.max()) < .002:
            continue
        best = max((cor(A[10:-10], loud[1][s + 10 + o:e - 10 + o]), o) for o in range(-8, 9) if s + 10 + o >= 0 and e - 10 + o <= n)
        x, y = (v[int(s * r / FPS):int(e * r / FPS)] for v, r in ((a, ra), (b, rb)))
        rows.append((s, db(np.sqrt((B ** 2).mean())) - db(np.sqrt((A ** 2).mean())), best[0], best[1], np.abs(bands(x, ra) - bands(y, rb)).mean()))
    bad = [r for r in rows if abs(r[1]) > 1.5 or r[4] > 3]      # not the curve: it goes down when music and blows lie some refreshes apart
    print(f"{what}: {len(rows)} pieces, {n / FPS:.0f} s, exit {rc}; loudness off by at most {max((abs(r[1]) for r in rows), default=0):.1f} dB, curve at least "
          f"{min((r[2] for r in rows), default=0):.2f}, bands off by at most {max((r[4] for r in rows), default=0):.1f} dB"
          + (f"; TO HEAR: {[(round(s / FPS), round(d, 1), round(c, 2), o, round(q, 1)) for s, d, c, o, q in bad]}" if bad else ''), flush=True)
    return len(rows), len(bad)


def main():
    assert STEADY, 'STEADY=1 is needed'
    g, t0 = Ref(god=False), time.time()
    held = json.load(open(g.path('whole_walk.s9x.json')))
    names = lambda d, end: [v[:-len(end)] for v in sorted(os.listdir(g.path(d))) if re.fullmatch(r'\d+\.\w+', v) and v.endswith(end)]
    done = [one(g, held, v) for v in sys.argv[1:] or ['stage:' + v for v in names('bases', '.frame')] + names('bosses', '.fight')]
    print(f'{time.time() - t0:.0f}s, {sum(a for a, _ in done)} pieces, {sum(b for _, b in done)} to hear')


if __name__ == '__main__':
    main()

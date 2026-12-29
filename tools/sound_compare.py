"""Compare the sound of a route (tools/stages.py) in the Snes9x core and in our build. Run in WSL with python3:
    sound_compare.py NAME       both by host frame, so choose a route with little slowdown
Prints per 5 seconds: loudness of both (dB below full scale), how well the loudness curves agree (1 = same shape)
and how well the spectra agree. Both WAVs stay in ~/ar2-recomp/ref/snd_NAME for listening."""
import json
import os
import shutil
import subprocess
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref import ROM, Ref  # noqa: E402
from gf_compare import EXE  # noqa: E402


def mono(path):
    w = wave.open(path)
    a = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').reshape(-1, w.getnchannels()).mean(1)
    return a / 32768, w.getframerate()


def cor(a, b):
    a, b = a - a.mean(), b - b.mean()
    d = np.sqrt((a * a).sum() * (b * b).sum())
    return (a * b).sum() / d if d else float('nan')


def main():
    n = sys.argv[1]
    g = Ref()
    out = g.path('snd_' + n)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out + '/data')
    held = json.load(open(g.path(n + '_walk.s9x.json')))
    g.r.sound = bytearray()
    for b, k in held:
        g.run(k, *b)
    frames = g.frame
    rate = round(len(g.r.sound) / 4 / frames * 60.0988)
    with wave.open(out + '/snes9x.wav', 'wb') as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(rate), w.writeframes(bytes(g.r.sound))
    open(out + '/data/config.ini', 'w').write('[Graphics]\nOutputMethod = SDL-Software\n')
    r = subprocess.run(['nice', '-n', '15', EXE, '--rom', ROM, '--no-launcher', '--data-dir', out + '/data', '--config',
                        out + '/data/config.ini', '--input-script', g.path(n + '.txt'), '--capture-wav', out + '/ours.wav',
                        '--exit-at-frame', str(frames), '--unpaced'], stdout=open(out + '/run.log', 'w'),
                       stderr=subprocess.STDOUT, env=dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy'))
    (a, ra), (b, rb) = mono(out + '/snes9x.wav'), mono(out + '/ours.wav')
    print(n, 'exit', r.returncode, 'frames', frames, 'seconds', round(len(a) / ra, 1), round(len(b) / rb, 1), 'rates', ra, rb)
    f = lambda x, rt, i: x[int(i * rt / 60.0988):int((i + 1) * rt / 60.0988)]          # noqa: E731
    env = lambda x, rt: np.array([np.sqrt((f(x, rt, i) ** 2).mean()) for i in range(frames - 1)])   # noqa: E731
    ea, eb = env(a, ra), env(b, rb)

    def spec(x, rt, s, e):
        x = x[int(s * rt / 60.0988):int(e * rt / 60.0988)]
        p = np.abs(np.fft.rfft(x)) ** 2
        fr = np.fft.rfftfreq(len(x), 1 / rt)
        edges = np.geomspace(60, 12000, 25)
        return np.array([10 * np.log10(p[(fr >= u) & (fr < v)].sum() / len(x) ** 2 + 1e-12) for u, v in zip(edges, edges[1:])])
    db = lambda v: 20 * np.log10(v + 1e-6)      # noqa: E731
    for s in range(0, frames - 300, 300):
        A, B = ea[s:s + 300], eb[s:s + 300]
        best = max((cor(A[20:-20], eb[s + 20 + o:s + 280 + o]), o) for o in range(-min(20, s + 20), 21)
                   if s + 280 + o <= len(eb)) if A.max() > .001 and B.max() > .001 else (float('nan'), 0)
        sa, sb = spec(a, ra, s, s + 300), spec(b, rb, s, s + 300)
        print(f'{s / 60:5.0f} s  {db(np.sqrt((A ** 2).mean())):6.1f} {db(np.sqrt((B ** 2).mean())):6.1f} dB'
              f'  curve {best[0]:5.2f} at {best[1]:+3} frames  spectrum {cor(sa, sb):5.2f}  band difference {np.abs(sa - sb).mean():4.1f} dB')


if __name__ == '__main__':
    main()

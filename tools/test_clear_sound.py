#!/usr/bin/env python3
"""CLEARER SOUND (SETTINGS): is it only the loudspeaker's business? WSL, no window, two cores, under a minute, ticket:   python3 tools/test_clear_sound.py NEW_DIR
The same buttons from the start of Death Field with it off and on, plainly, with RUN-AHEAD, and with slowdown as on the console: work memory and timing must be the same to the byte, the
sound must differ, be as long, and about as loud. Says how much more there is in the high tones."""
import concurrent.futures as cf, glob, os, subprocess, sys, wave
import numpy as np
A = os.path.expanduser('~/ar2-recomp/'); EXE = os.environ.get('AR2_EXE', A + 'projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp')
out = os.path.abspath(sys.argv[1]); os.makedirs(out); BASE, N = 128417, 900; bad = 0


def one(a):
    kind, on = a; d = f'{out}/{kind}_{on}'; os.makedirs(d + '/our')
    open(d + '/menu.ini', 'w').write(f'aspect=1\ngodmode=1\nclearsound={on}\nslowdown={int(kind == "console")}\n')
    open(d + '/config.ini', 'w').write('[Graphics]\nRenderer = software\nOutputMethod = SDL-Software\n' + ('RunAhead = 2\n' if kind == 'ahead' else '')); open(d + '/in.txt', 'w').write('0 -\n')
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_INPUT_CLOCK='ram:30', AR2_TEST_STEADY='1', SNESRECOMP_GAME_FRAME_START=str(BASE), SNESRECOMP_INPUT_CLOCK_LOG=d + '/clock.txt',
               SNESRECOMP_RAM_SAVE=f'{d}/our:' + ','.join(map(str, range(BASE + 50, BASE + N, 50))))
    rc = subprocess.run(['nice', '-n', '19', EXE, '--rom', A + 'ActRaiser2.sfc', '--no-launcher', '--data-dir', d, '--config', d + '/config.ini', '--load-state', f'{A}ref/bases/state_{BASE}.state', '--unpaced',
                         '--input-script', d + '/in.txt', '--exit-at-frame', str(N), '--capture-wav', d + '/s.wav'], cwd=d, env=env, stdout=open(d + '/log', 'w'), stderr=subprocess.STDOUT, timeout=120).returncode
    w = wave.open(d + '/s.wav'); s = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, w.getnchannels()).astype(float)
    return rc, {os.path.basename(p): open(p, 'rb').read() for p in glob.glob(d + '/our/*')}, open(d + '/clock.txt').read(), s, w.getframerate()


def high(s, rate):
    f = np.abs(np.fft.rfft(s[:, 0])) ** 2; hz = np.fft.rfftfreq(len(s), 1 / rate)
    return f[(hz > 5000) & (hz < 12000)].sum() / f[hz > 50].sum()


kinds = ('plain', 'ahead', 'console')
with cf.ThreadPoolExecutor(2) as ex:
    R = dict(zip([(k, o) for k in kinds for o in (0, 1)], ex.map(one, [(k, o) for k in kinds for o in (0, 1)])))
for k in kinds:
    a, b = R[k, 0], R[k, 1]; n = min(len(a[3]), len(b[3])); d = np.sqrt(((a[3][:n] - b[3][:n]) ** 2).mean()); la, lb = (np.sqrt((x[3] ** 2).mean()) for x in (a, b))
    good = a[0] == b[0] == 0 and len(a[1]) > 10 and a[1] == b[1] and a[2] == b[2] and len(a[3]) == len(b[3]) and d > 20 and abs(20 * np.log10(lb / la)) < 2 and np.abs(b[3]).max() < 32767
    bad += not good
    print('ok    ' if good else 'WRONG ', f'{k}: {len(a[1])} moments of memory {"the same" if a[1] == b[1] else "DIFFER"}, timing {"the same" if a[2] == b[2] else "DIFFERS"}; loudness {20 * np.log10(lb / la):+.2f} dB, '
          f'difference {100 * d / la:.0f} % of the loudness, high tones {100 * high(a[3], a[4]):.2f} -> {100 * high(b[3], b[4]):.2f} %, loudest {int(np.abs(b[3]).max())}')
print('all as wanted' if not bad else f'{bad} WRONG'); sys.exit(bad > 0)

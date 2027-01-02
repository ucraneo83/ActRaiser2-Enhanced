#!/usr/bin/env python3
"""Asked to end from outside, as Steam does, the program must be gone within seconds: port/src/end_guard.h (the user, 2027-01-01: closing through Steam froze the Steam Deck).
     python3 tools/test_ending.py NEW_DIR [EXE]          (WSL, two processes, about 30 s, ticket)
In play, paused, with the menu open, on the start screen; with its messages going into a pipe that nobody reads any more, or that has been closed, as under Steam (what froze the Deck;
found by Quintet Enhanced Recomp and ActRaiser 1); and with the program hanging while it shows a picture or closes the sound (hang_shim.c). What is not covered: a real Deck."""
import concurrent.futures as cf, os, signal, subprocess, sys, time
A, HERE = os.path.expanduser('~/ar2-recomp'), os.path.dirname(os.path.abspath(__file__))
out = os.path.abspath(sys.argv[1]); os.makedirs(out)
EXE = sys.argv[2] if len(sys.argv) > 2 else A + '/projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp'
subprocess.run(f'gcc -O2 -shared -fPIC -w {HERE}/hang_shim.c -o {out}/hang.so $(sdl2-config --cflags) -ldl', shell=True, check=True)
GAME = ['--rom', A + '/ActRaiser2.sfc', '--no-launcher', '--load-state', A + '/ref/bases/state_003919.state']


def go(name, args, wait, most, least=0, signals=1, pipe='', **env):
    d = f'{out}/{name}'; os.makedirs(d)
    open(d + '/menu.ini', 'w').write('aspect=0\n'); open(d + '/config.ini', 'w').write('[Graphics]\nRenderer = ' + env.pop('renderer', 'auto') + '\n'); open(d + '/in.txt', 'w').write(env.pop('keys', '1 -') + '\n')
    e = dict(os.environ, HOME=d, SDL_VIDEODRIVER='offscreen', SDL_AUDIODRIVER='dummy', SNESRECOMP_HEADLESS_PRESENT='1', SNESRECOMP_INPUT_CLOCK='ram:30', SNESRECOMP_GAME_FRAME_START='3919', LD_PRELOAD=out + '/hang.so', **env)
    a = b = None
    if pipe:
        a, b = os.pipe()
    p = subprocess.Popen([EXE, '--data-dir', d, '--config', d + '/config.ini', '--input-script', d + '/in.txt'] + args, cwd=d, env=e, stdout=b if pipe else open(d + '/log', 'w'), stderr=subprocess.STDOUT)
    if pipe:                                      # read as Steam does, then no more: stop it up with our own bytes, or close it
        os.set_blocking(a, False)
        for _ in range(wait * 10):
            time.sleep(.1)
            try:
                while os.read(a, 65536): pass
            except BlockingIOError: pass
        if pipe == 'full':
            own = os.open(f'/proc/self/fd/{b}', os.O_WRONLY | os.O_NONBLOCK)
            try:
                while True: os.write(own, b'x' * 4096)
            except BlockingIOError: pass
            os.close(own)
        os.close(b)
        if pipe == 'closed': os.close(a)
        time.sleep(1)
    else:
        time.sleep(wait)
    if p.poll() is not None:
        return name, False, f'ended before it was asked, {p.returncode}'
    t = time.time()
    for _ in range(signals):
        p.send_signal(signal.SIGTERM)
    try:
        rc = p.wait(20)
    except subprocess.TimeoutExpired:
        p.kill(); p.wait(); return name, False, 'STILL THERE after 20 s'
    t = time.time() - t
    if name.endswith('after_start') and not pipe and 'start screen: play' not in open(d + '/log', errors='replace').read():
        return name, False, 'PLAY was not pressed: the case did not happen'
    return name, least <= t <= most and rc == (124 if least else 0), f'gone after {t:.1f} s, exit {rc}'


PLAY = ['--launcher', '--rom', A + '/ActRaiser2.sfc']          # the start screen first, PLAY pressed there, then asked to end in the game: two places set up the guard
bad = 0
with cf.ThreadPoolExecutor(2) as ex:
    J = [ex.submit(go, *a, **k) for a, k in ((('play', GAME, 4, 3), {}), (('paused', GAME, 4, 3), dict(keys='3950 START\n3956 -')), (('three_times', GAME, 4, 3), dict(signals=3)), (('plain_picture', GAME, 4, 3), dict(renderer='software')),
         (('menu', GAME, 5, 3), dict(QM_OPEN='60', QM_SCRIPT='.' * 400)), (('start_screen', ['--launcher'], 2, 3), {}), (('pipe_full', GAME, 4, 3), dict(pipe='full')), (('pipe_closed', GAME, 4, 3), dict(pipe='closed')), (('pipe_full_start', ['--launcher'], 2, 3), dict(pipe='full')), (('play_after_start', PLAY, 6, 3), dict(START_SCRIPT='..sA')), (('asked_thrice_after_start', PLAY, 6, 3), dict(START_SCRIPT='..sA', signals=3)), (('pipe_full_after_start', PLAY, 6, 3), dict(START_SCRIPT='..sA', pipe='full')), (('hangs_showing', GAME, 6, 7, 3), dict(HANG='swap')), (('hangs_leaving', GAME, 4, 7, 3), dict(HANG='audio')))]
    for j in J:
        name, ok, said = j.result(); bad += not ok; print('ok    ' if ok else 'WRONG ', name + ':', said, flush=True)
print('all as wanted' if not bad else f'{bad} WRONG'); sys.exit(bad > 0)

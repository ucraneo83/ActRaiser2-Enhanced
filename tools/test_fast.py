#!/usr/bin/env python3
"""Fast forward in our build.      python3 tools/test_fast.py NEW_DIR [EXE]        (WSL, about 35 s, two cores lightly, ticket)

A simulated controller (tools/pad_shim.c) presses R2 two seconds after the start, from a saved point in Death Field, in the wide picture. Checked: how fast
the game then runs, that it is the same game (work memory at the same frame), a second press, HOLD, off after a state is loaded, the sign on
the picture, the lines on the menu's pages. After Quintet Enhanced Recomp's tests/fast.py."""
import concurrent.futures as cf, os, re, shutil, subprocess, sys
from PIL import Image
W = os.path.expanduser("~/ar2-recomp"); D = os.path.dirname(os.path.abspath(__file__)); out = os.path.abspath(sys.argv[1]); os.makedirs(out); bad = 0; HZ = 60.0988
EXE = sys.argv[2] if len(sys.argv) > 2 else W + "/projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp"; STATE = W + "/ref/bases/state_128417.state"
flags = subprocess.run(["sdl2-config", "--cflags"], capture_output=True, text=True, check=True).stdout.split()
subprocess.run(["cc", "-O2", "-shared", "-fPIC", *flags, D + "/pad_shim.c", "-o", out + "/pad.so", "-ldl"], check=True)


def run(name, frames, ini="", pad="2000 101 1\n2100 101 0\n", save=None, script="", at=-1, shown=False):
    """-> (frames a second while it is on, from second 2 to the end), log"""
    d = f"{out}/{name}"; os.makedirs(d + "/saves"); open(d + "/pad.txt", "w").write(pad); open(d + "/menu.ini", "w").write("aspect=2\n" + ini)
    open(d + "/config.ini", "w").write("[Graphics]\nOutputMethod = SDL-Software\n" + ("WindowSize = 1280x800\n" if shown else "")); shutil.copy(STATE, d + "/saves/save0.sav")
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", LD_PRELOAD=out + "/pad.so", PAD_SCRIPT=d + "/pad.txt", SNESRECOMP_DUMP_DIR=d)
    if shown: env.update(SNESRECOMP_HEADLESS_PRESENT="1", AR2_TEST_HINT=d + "/shot.ppm", QM_SHARP="1")      # the whole window drawn: slow, for pictures only
    if save: env["SNESRECOMP_RAM_SAVE"] = f"{d}:{save}"
    if script: env.update(QM_OPEN=str(at), QM_SCRIPT=script)
    subprocess.run([EXE, "--rom", W + "/ActRaiser2.sfc", "--no-launcher", "--load-state", STATE, "--data-dir", d, "--config", d + "/config.ini", "--exit-at-frame", str(frames)], cwd=d, env=env,
        stdout=open(d + "/log", "w"), stderr=subprocess.STDOUT, timeout=90)
    log = "".join(open(f, errors="replace").read() for f in [d + "/log"] + [d + "/logs/" + x for x in (os.listdir(d + "/logs") if os.path.isdir(d + "/logs") else [])])
    m = re.search(r"simulations=(\d+) presentations=(\d+) seconds=([0-9.]+)", log)
    return (int(m[1]), int(m[2]), float(m[3])) if m else (0, 0, 9e9)


def check(name, ok, note=""):
    global bad; bad += not ok; print(("ok     " if ok else "WRONG  ") + name, note, flush=True)


rate = lambda r, before=2.05: (r[0] - HZ * before) / (r[2] - before) / HZ
R = {"off": run("off", 360, "", "0 0 0\n", 300)}          # one after the other: speed is measured
for k, (n, x) in enumerate((("2x", 2), ("3x", 3), ("4x", 4), ("max", 6))): R[n] = run(n, 120 + 60 * x * 3, f"fastspeed={k}\n", save=300)
R["twice"] = run("twice", 420, "", "2000 101 1\n2100 101 0\n4000 101 1\n4100 101 0\n")
R["hold"] = run("hold", 480, "fasthold=1\nfastspeed=0\n", "2000 101 1\n4000 101 0\n")
with cf.ThreadPoolExecutor(2) as ex:                       # these only for what they show
    job = {"state": ex.submit(run, "state", 420, "", "1000 101 1\n1100 101 0\n", None, "..DDDDDDDA..DA...", 130),
           "pages": ex.submit(run, "pages", 300, "", "0 0 0\n", None, "..DDDDDA..sDDDDDD..sUUUUUA..sBUA..s", 60, True),
           "sign": ex.submit(run, "sign", 420, "fastspeed=0\n", shown=True), "signmax": ex.submit(run, "signmax", 420, "fastspeed=3\n", shown=True), "signoff": ex.submit(run, "signoff", 420, "", "0 0 0\n", shown=True)}
    R.update({k: j.result() for k, j in job.items()})
check("without it", abs(R["off"][0] / R["off"][2] / HZ - 1) < .08, f"{R['off'][0] / R['off'][2]:.1f} a second")
most = rate(R["max"])                                      # what this PC can do at the moment; a speed above it cannot be reached
for n, x in (("2x", 2), ("3x", 3), ("4x", 4)): check(n, abs(rate(R[n]) - min(x, most)) < .12 * x and rate(R[n]) < 1.05 * x, f"{rate(R[n]):.2f} times, {R[n][1] / R[n][2]:.0f} pictures shown a second")
check("max", rate(R["max"]) > max(2, .9 * rate(R["4x"])), f"{rate(R['max']):.1f} times on this PC, {R['max'][1] / R['max'][2]:.0f} pictures shown a second")
ram = lambda n: open(f"{out}/{n}/wram_000300.bin", "rb").read()
for n in ("2x", "3x", "4x", "max"): check(n + ": the same game", ram(n) == ram("off"), f"{sum(a != b for a, b in zip(ram(n), ram('off')))} bytes of work memory differ after 300 frames")
t = R["twice"]; extra = t[0] - HZ * t[2]; check("a second press ends it", abs(extra - 2 * HZ) < 20, f"{extra:.0f} frames gained in two seconds at 2x, 120 wanted")
t = R["hold"]; extra = t[0] - HZ * t[2]; check("HOLD: only while held", abs(extra - 2 * HZ) < 20, f"{extra:.0f} frames gained in two seconds at 2x, 120 wanted")
t = R["state"]; check("off after a state is loaded", t[0] >= 400 and t[2] < 60 and len([1 for f in os.listdir(out + "/state") if f.endswith(".sav")] or os.path.isdir(out + "/state/saves") and os.listdir(out + "/state/saves") or []) > 0 and t[0] - HZ * t[2] < 130, f"{t[0] - HZ * t[2]:.0f} frames gained")
pics = [f"{out}/{n}/shot.ppm" for n in ("sign", "signmax", "signoff")] + [f"{out}/pages/window_{i:02d}.ppm" for i in range(4)]; have = [p for p in pics if os.path.exists(p)]
check("pictures taken", len(have) == len(pics), f"{len(have)} of {len(pics)}"); s = Image.new("RGB", (4 * 646, 2 * 406), "#406080")
for i, p in enumerate(have): s.paste(Image.open(p).convert("RGB").resize((640, 400)), (i % 4 * 646, i // 4 * 406))
s.save(out + "/sheet.png"); print("all as wanted; now look at sheet.png" if not bad else f"{bad} WRONG"); sys.exit(bad)

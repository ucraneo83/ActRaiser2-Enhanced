#!/usr/bin/env python3
"""Going on without the start screen when the ROM is kept as a zip, as the Android app does after the system has closed it (the user's play note,
2026-12-31, in ActRaiser 1, whose test this is: "archive, not a ROM").      python3 tools/test_resume_zip.py NEW_DIR [EXE]       (WSL, one core, about 15 s)

The program is started as ActRaiser2Activity.java starts it: no start screen, a kept state, the ROM known only from rom.cfg. The ROM is there
once as it is, once as a zip, once as a zip that is called .sfc (so the app keeps it), and a zip with another file must still be refused."""
import os, shutil, subprocess, sys, zipfile
W = os.path.expanduser("~/ar2-recomp"); out = os.path.abspath(sys.argv[1]); os.makedirs(out); bad = 0
EXE = sys.argv[2] if len(sys.argv) > 2 else W + "/projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp"
rom = open(W + "/ActRaiser2.sfc", "rb").read()
def zipped(path, data):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z: z.writestr("readme.txt", "x"); z.writestr("My game.sfc", data)
cases = {"plain.sfc": (lambda p: open(p, "wb").write(rom), True), "zip.zip": (lambda p: zipped(p, rom), True), "zip called.sfc": (lambda p: zipped(p, rom), True),
         "wrong.zip": (lambda p: zipped(p, bytes([rom[0] ^ 1]) + rom[1:]), False)}
for name, (make, wanted) in cases.items():
    d = out + "/" + name.replace(" ", "_").replace(".", "_"); os.makedirs(d + "/saves"); make(d + "/" + name); shutil.copy(W + "/ref/bases/state_003919.state", d + "/resume.state")
    open(d + "/rom.cfg", "w").write(d + "/" + name); open(d + "/config.ini", "w").write("[Graphics]\nOutputMethod = SDL-Software\n")
    r = subprocess.run(["nice", "-n", "19", EXE, "--no-launcher", "--resume-state", d + "/resume.state", "--data-dir", d, "--config", d + "/config.ini", "--exit-at-frame", "60", "--unpaced"], cwd=d,
        stdout=open(d + "/log.txt", "w"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=60, env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", SNESRECOMP_RAM_SAVE=d + ":30"))
    f = d + "/wram_000030.bin"; stage = os.path.exists(f) and open(f, "rb").read()[0x51A] == 20
    log = open(d + "/log.txt", errors="replace").read(); why = [l for l in log.splitlines() if "archive" in l.lower() or "Wrong" in l or "not recognized" in l][:1]
    ok = (r.returncode == 0 and stage) == wanted; bad += not ok
    print("ok    " if ok else "WRONG ", name, "| exit code", r.returncode, "| in the stage:", stage, "|", why[0][:110] if why else "")
sys.exit(bad)

# Trial bring-up — status and procedure

## Status (2026-12-28)

- **snesrecomp framework**: cloned in WSL at `~/snesrecomp` (HEAD `eab7bcb`), shared with the
  other recomp projects. Toolchain present: clang 21, cmake 4.2, ninja, node 22, python 3.14,
  Rust (`~/.cargo/bin`). SDL3 is auto-fetched by CMake.
- **ROM**: **supplied by the player (2026-12-28)** and placed at
  `roms/ActRaiser 2 (USA).sfc`. Clean retail No-Intro dump.
- **probe_rom.py**: verified working.

## ActRaiser 2 (USA) — header (CONFIRMED by probe_rom.py on the player's ROM)

```
mapping=hirom         region=USA          coprocessor=none
rom_size_kb=2048      sram_size_kb=0      reset_vector=8000   checksum_valid=True
crc32=4901f718        sha256=71bdd448a30b88725864e55594ebb67a118b1f197a3f9e5dd39dbf23399efa15
```

- **HiROM, not LoROM** — the original brief/memory said "plain LoROM"; that was wrong (same
  correction pattern as BoF2). snesrecomp supports HiROM, so the bring-up is still clean.
- **coprocessor=none** → no special chip, fully supported.
- **sram_size_kb=0** → no battery save; the game records progress with **passwords** (seen in the trial).
- **crc32 `4901f718` = the retail USA ROM** (No-Intro verified, SHA-1 `17C086F3…`, serial
  SNS-A8-USA). The brief's claim that `4901f718` is the "Godly Master" hack was a mislabel.

## Step 1 — verify the header (LIGHT, no WSL ticket needed)

```sh
cd ~/snesrecomp
python3 tools/new_project/probe_rom.py "/mnt/d/ClaudeCode/ActRaiser2-Enhanced/roms/ActRaiser 2 (USA).sfc"
```
Expect `mapping=hirom`, `coprocessor=none`, `region=USA`, `checksum_valid=True`. If `coprocessor`
is anything but `none`, stop and check support before investing.

## Trial result (2026-12-28, WSL Director ticket 2026-12-28-087): title and first stage REACHED

Linux build in WSL at `~/ar2-recomp` (project `projects/Actraiser2SNESRecomp`). No Windows build yet.

| Point | Result |
|---|---|
| Enix logo, opening demo, story text, Mode 7 title | drawn, no fault seen |
| High scores, attract-mode map | drawn |
| New game, briefing, world map, password recorder | works |
| First stage (Industen) | played by script for about 40 s: walk, jump, damage, score, timer |
| Crashes / dispatch misses / interpreter step-cap stops | 0 / 0 / 0 |
| Sound | not silent (peak -9 dB); **nobody has listened to it** |
| Compiled share of S-CPU cycles | 68 % in the opening, 56 % in the run with stage 1; the rest is interpreted |

Pictures were judged by eye on frames 1-2 s apart, **not compared with an emulator**. Not tested: real-time
speed, a real window or gamepad, bosses, any other stage.

Speed, only a hint (one core shared with other jobs, software drawing at 1080p): opening 101 fps;
stage run about 60 fps by CPU time.

## Step 2: how to build

`build_rom.sh` stops in CMake here: SDL3 wants the XTEST development package. Without installing it, let the
script fail, then finish from the generated project:

```sh
export PATH="$HOME/.cargo/bin:$PATH" CMAKE_BUILD_PARALLEL_LEVEL=1 CARGO_BUILD_JOBS=1
cd ~/snesrecomp
nice -n 19 taskset -c 7 tools/build_rom/build_rom.sh --name ActRaiser2 --work ~/ar2-recomp \
   --rom "/mnt/d/ClaudeCode/ActRaiser2-Enhanced/roms/ActRaiser 2 (USA).sfc"
P=~/ar2-recomp/projects/Actraiser2SNESRecomp
nice -n 19 cmake -S $P -B $P/build -G Ninja -DCMAKE_BUILD_TYPE=Release \
   -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DSDL_X11_XTEST=OFF
nice -n 19 cmake --build $P/build --parallel 1
```

About 9 minutes in all on one core. Needs a WSL Director ticket. Static seeding found 113 routines
(5,326 instructions, 0 jump tables); 3 were set to interpreted because their control flow depends on data.

## Step 3: scripted runs without a window

`~/ar2-recomp/run.sh NAME FRAMES EVERY SCRIPT ["--load-state FILE"]` runs with `SDL_VIDEODRIVER=dummy`,
`OutputMethod = SDL-Software`, `--unpaced`, and writes PNG frames and a WAV. PNGs are 6 MB each: delete them.
`s12.txt` with `map.sav` (state on the world map) goes from the map into Industen and plays it.
Check that the log says `script: loaded N entries`; without it the run had no input.

Map controls seen: d-pad moves the palace, R zooms out, A or B acts on the place below it. Over the town it
only gives information; **Industen is the landmark in the forest west of the town**. Outside any named place
it offers the password.

## Next

Packages follow the workspace guide `D:\ClaudeCode\WSL-DIRECTOR\BUILDS-WINDOWS-STEAMDECK.md` (Quintet Recomp's
method): Steam Deck and Windows, both built in WSL with `SNESRECOMP_INTERPRETER_ONLY=ON`, so the program holds no
code made from the ROM. The routines compiled from the ROM are then **not** in the package; they only serve local builds.

1. Interpreter-only build: our snesrecomp (`eab7bcb`) lacks the option; add it as in Quintet's `tests/rc1.sh`
   (credit Quintet Recomp). Replay the stage 1 route and compare speed and frames with the trial build.
2. Compare frames and sound with an emulator.
3. Reach the other stages by password (public guides list them per stage and difficulty).
4. Steam Deck **and** Windows packages, released together and equally important. The user play-tests on the Deck
   (real window and gamepad) and cannot test on Windows; we check what we can of the Windows build ourselves.
5. README and release notes say plainly that the user has not run the Windows build.
6. Only if the interpreter-only build is too slow: capture coverage, rebuild with `--coverage`, and settle first how
   such a build may reach the player (it is derived from the game).

## Notes carried over from the BoF2 bring-up (sibling session)

- `build_rom.sh` is the fast route to a first boot; `setup_project.sh` is the full interactive
  scaffold. A DISASSEMBLY_AUTHORITY path exists but expects an **asar** disassembly — not needed
  for a first boot (none exists for AR2 anyway); first boot uses vector-descent discovery +
  interpreter fallback.
- Run the build via the harness background Bash so WSL stays alive.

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

Linux build in WSL at `~/ar2-recomp` (project `projects/Actraiser2SNESRecomp`).

| Point | Result |
|---|---|
| Enix logo, opening demo, story text, Mode 7 title | drawn, no fault seen |
| High scores, attract-mode map | drawn |
| New game, briefing, world map, password recorder | works |
| First stage (Industen) | played by script for about 40 s: walk, jump, damage, score, timer |
| Crashes / dispatch misses / interpreter step-cap stops | 0 / 0 / 0 |
| Sound | not silent (peak -9 dB); measured by script |
| Compiled share of S-CPU cycles | 68 % in the opening, 56 % in the run with stage 1; the rest is interpreted |

Pictures were judged by eye on frames 1-2 s apart, **not compared with an emulator**. Not tested: real-time
speed, a real window or gamepad, bosses, any other stage.

Speed, only a hint (one core shared with other jobs, software drawing at 1080p): opening 101 fps;
stage run about 60 fps by CPU time. Measured again 2026-12-29 without screenshots: 110-122 fps, see below.

## Interpreter-only build (2026-12-29, ticket 2026-12-29-049): works, fast enough on this PC

The kind of program we may hand out: no code made from the ROM is linked (native dispatches 0, 99.99 % of S-CPU cycles
interpreted). Compared with the trial build on the same scripted routes, opening (1,800 frames) and map to stage 1
(4,200 frames):

| Point | Result |
|---|---|
| Pictures, every 100th frame | 60 of 60 byte-identical (54 of them different from each other) |
| Sound | both WAV files byte-identical |
| Speed, opening | 96-116 fps; trial build 135-154 (three runs each, one core, software drawing, no screenshots) |
| Speed, map and stage 1 | 91-108 fps; trial build 110-122 |
| Single frames, stage 1 (two runs) | mean 9.7-9.9 ms, 99 % under 16.3-17.3 ms, slowest 40 ms; 34 and 68 of 4,199 over the 16.64 ms of one frame |
| Slowest second | 14 ms a frame on average |
| Highest glibc asked for | 2.35, as Quintet's packages |

The PC was shared with other jobs, and the slowest places differ between the two runs, so part of the slow frames is
probably that. **Not tested:** the Steam Deck, a real window, boss fights and other stages (they may be heavier), and an
emulator comparison: identical to the trial build does not mean identical to the console.

The build commands are now in `tools/build_packages.sh`; the patches, for the pinned versions (snesrecomp `eab7bcb`,
recomp-ui `d83b79f`), are listed below.

## First packages (build 1, 2026-12-29, ticket 2026-12-29-096)

`release/` (git-ignored, on this PC only): `ActRaiser2-SteamDeck.tar.gz`, `ActRaiser2-Windows.zip`, README, TESTING.
Build 2 (2026-12-29, WSL Director ticket 2026-12-29-148): Steam Deck 7FC88F31, Windows ECAAEC73. New: God mode. Same speed as
build 1 in turn on the same PC; pictures with God mode off the same as build 1; the packed Windows program gives the
same 166 of 166 pictures as the Linux one on the Gratis route with God mode on (136 fps). Build 1:

Program CRC32: Steam Deck 13E0158E, Windows 44A0861B. New: settings menu, reduced flashing (off by default), title
screen colours in the menu and the start window.

| Check (scripted, no window) | Result |
|---|---|
| Option off, against the interpreter-only build above: opening and stage 1 | 600 of 600 pictures and both WAVs identical |
| Windows program on this Windows 11 PC, against the Linux one, same routes | 600 of 600 pictures and both WAVs identical; 139-150 fps |
| Settings menu | all pages drawn; the flashing choice is stored and active at the next start |
| Reduced flashing on, all 6,000 pictures | sound the same; Standard changes 13 pictures, Maximum 43 |
| ... what changes | the cut from map to black before the stage fades for 0.2 s; no real flashes occur on these routes |
| Start window (hidden, 1280x800) | drawn, colours readable, finds and verifies `ActRaiser 2 (USA).sfc` beside the program |
| Packages | no ROM bytes, no user name; glibc 2.35; both start after unpacking and draw the same first pictures |

**Not tested:** the Steam Deck, a real screen or gamepad, sound by ear, save states from the menu, sleep and wake,
bosses, magic, other stages, an emulator comparison. The flash filter has not met a real flash in this game yet.
With the option on, the framework shows no high-resolution Mode 7 (its default), so map and title look softer.

How to make them, in WSL (ticket needed for all but the first):

```sh
bash tools/setup_port.sh             # port/ and patches/ into the generated project
bash tools/build_packages.sh both    # 1-3 minutes each; "deck" or "win" alone also works
bash tools/test_build.sh NEW_DIR     # 2 minutes
bash tools/test_flashing.sh NEW_DIR2 NEW_DIR/menu/data     # 4 minutes
python3 tools/pack.py BUILD_NUMBER release
```

- `patches/snesrecomp-host.patch`: interpreter-only option (Quintet Recomp's method) and the menu hooks (Quintet Recomp's,
  as adapted by U.N. Squadron). `patches/recomp-ui-sdl2-build.patch`: one word; that SDL2 launcher does not compile
  without it. `patches/glibc_compat.h`: Quintet Recomp's, as extended by U.N. Squadron.
- `SDL2.dll` in the Windows package is the SDL project's own (release 2.32.10, `SDL2-2.32.10-win32-x64.zip`, SHA-256 of the DLL in `pack.py`), since build 18. The one built
  here (`~/quintet/tools/win/sdl2`) is only for linking: Windows Defender took it for a virus on 2026-12-31 (`Bearfoos.B!ml`).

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

1. ~~Interpreter-only build~~: done 2026-12-29, see above.
2. Compare frames and sound with an emulator.
3. Reach the other stages by password (public guides list them per stage and difficulty).
4. ~~Packages for Steam Deck and Windows~~: build 1 done, see above. Next: the user's play test on the Deck.
5. ~~README says that nobody has played the Windows build~~: done.
6. Only if the interpreter-only build is too slow on the Deck: capture coverage, rebuild with `--coverage`, and settle first how
   such a build may reach the player (it is derived from the game).

## Notes carried over from the BoF2 bring-up (sibling session)

- `build_rom.sh` is the fast route to a first boot; `setup_project.sh` is the full interactive
  scaffold. A DISASSEMBLY_AUTHORITY path exists but expects an **asar** disassembly — not needed
  for a first boot (none exists for AR2 anyway); first boot uses vector-descent discovery +
  interpreter fallback.
- Run the build via the harness background Bash so WSL stays alive.

# Trial bring-up — status and procedure

## Status (2026-12-28)

- **snesrecomp framework**: cloned in WSL at `~/snesrecomp` (HEAD `eab7bcb`), shared with the
  other recomp projects. Toolchain present: clang 21, cmake 4.2, ninja, node 22, python 3.14,
  Rust (`~/.cargo/bin`). SDL3 is auto-fetched by CMake.
- **ROM**: **MISSING — blocker.** No ActRaiser 2 ROM is on this machine (only ActRaiser **1**
  artifacts exist, from the Quintet work). The trial boot cannot run until the player drops
  `roms/ActRaiser 2 (USA).sfc` (see [../roms/README.md](../roms/README.md)).
- **probe_rom.py**: verified working (sanity-checked against the AR1 USA ROM →
  `lorom / coprocessor=none / 1024KB / 8KB SRAM / checksum_valid`).

## ActRaiser 2 (USA) — expected header

Expected: **LoROM, no coprocessor** (snesrecomp supports LoROM/HiROM/ExHiROM/S-DD1/SA-1, so no
chip means a clean bring-up). **Confirm on the real ROM** — the authoritative check is
probe_rom.py on the player's dump, not any external database.

## Step 1 — verify the header (LIGHT, no WSL ticket needed)

```sh
cd ~/snesrecomp
python3 tools/new_project/probe_rom.py "/mnt/d/ClaudeCode/ActRaiser2-Enhanced/roms/ActRaiser 2 (USA).sfc"
```
Expect `mapping=lorom`, `coprocessor=none`, `region=USA`, `checksum_valid=True`. If `coprocessor`
is anything but `none`, stop and check support before investing.

## Step 2 — trial build to title + first act (HEAVY — needs a WSL Director ticket)

This is a HEAVY run: request a ticket from the live **WSL Director** session
(`REQUEST ActRaiser2 | HEAVY | ~60 | snesrecomp build_rom.sh scaffold+generate+compile+boot`),
wait for `GRANTED`, and `RELEASE` when done. One heavy run machine-wide at a time; never kill
another process — queue.

Exact command to fire on GRANTED (honours a 2-job limit, niced):

```sh
export PATH="$HOME/.cargo/bin:$PATH"
export CMAKE_BUILD_PARALLEL_LEVEL=2
export CARGO_BUILD_JOBS=2
cd ~/snesrecomp
nice -n 15 tools/build_rom/build_rom.sh \
   --rom "/mnt/d/ClaudeCode/ActRaiser2-Enhanced/roms/ActRaiser 2 (USA).sfc" \
   --name ActRaiser2 --work ~/ar2-recomp
```

`build_rom.sh` scaffolds the project, seeds the compile list from the ROM (vector descent +
start-up RAM), keeps uncovered routines interpreted, runs the stack-idiom pass, and builds with
CMake/Ninja. It prints the project path and the run command at the end. The `--work` dir is not
committed (holds the ROM-derived project).

## Step 3 — boot check

Run the produced executable under WSLg, screenshot the title and the first action stage, and
compare against a reference. For a fuller bring-up later, feed a coverage capture
(`--coverage`) from an interpreter run.

## Notes carried over from the BoF2 bring-up (sibling session)

- `build_rom.sh` is the fast route to a first boot; `setup_project.sh` is the full interactive
  scaffold. A DISASSEMBLY_AUTHORITY path exists but expects an **asar** disassembly — not needed
  for a first boot (none exists for AR2 anyway); first boot uses vector-descent discovery +
  interpreter fallback.
- Run the build via the harness background Bash so WSL stays alive.

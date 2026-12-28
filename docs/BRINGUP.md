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
- **sram_size_kb=0** → AR2 has no battery save (it's action-only); save states are a QoL add.
- **crc32 `4901f718` = the retail USA ROM** (No-Intro verified, SHA-1 `17C086F3…`, serial
  SNS-A8-USA). The brief's claim that `4901f718` is the "Godly Master" hack was a mislabel.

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

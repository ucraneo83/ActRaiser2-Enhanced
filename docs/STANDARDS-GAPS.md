# ActRaiser 2 against the project standards

Brought up to date 2027-01-01 for build 19, after the final audit, against the standards for native ports (Windows, Steam Deck, Android).
"Script": tested without a person. The maintainer plays the game on a phone and a Steam Deck (earlier builds).

## Essential

| Requirement | State | What is left |
|---|---|---|
| Windows, Steam Deck and Android packages, Quintet's method | made and checked by file; Windows started on one Windows 11 PC; Android in the Android 14 emulator | each new build again |
| Default controller map, playable at once | script: all 12 buttons (`test_controller.py`) | - |
| Remapping of controller and keyboard | in the menu, kept after a new start; the touch buttons on a phone cannot be changed | - |
| Dead zone, sticks, two controllers | script; a trembling thumb no longer changes the direction | to be felt on a real stick |
| One push moves one line in the menu | script (`test_menu.sh`) | on the Deck |
| Picture's shape and even pixels, 1280x800 | script (`test_shapes.py`, `test_even.py`); full screen by itself in the Deck's Gaming Mode since build 19 | to be seen on the Deck |
| Original picture to be had | with SHAPE 4:3; HD MODE 7 (finer turning map, Windows and Deck) is off at first from v0.21.0 on, by the user's choice of 2027-01-01 | - |
| Settings and saves kept, safely written | script, also with a full disk | - |
| Save states, export and import | script; states go on the same between Linux, Windows and Android | - |
| Rewind | script since build 19 (`test_rewind.py`) | - |
| Widescreen | all stages by script, see `WIDESCREEN.md`; seen by the maintainer on a phone | on the Deck |
| Reduced flashing | off by default; whole game measured (`STAGES.md`) | no guarantee of safety |
| God mode for testing | off by default; whole game played with it by script | - |
| Fast forward, MENU on touch screens | script; see `PLAN.md` 9z, 9zc | a finger on a real Deck; the speed of a real phone |
| ROM from a zip, drawn cartridge, start screen | script (`test_rom_zip.sh`, `test_start_screen.sh`) | - |
| Text legible at 1280x800 | pictures of every page looked at | on the Deck |
| Suspend and resume | script on a PC: stopped for 20 s, goes on (`test_sleep.py`, to be read by a person) | on the Deck |
| Documentation, licence, credits | in the README and every package | - |

### God mode

`port/src/god_mode.c`, after every frame, on the game's memory; no game code is changed and nothing is written while it is
off. Hits: `$091D` (health) is set back to `$091F` (full). Instant deaths (dying flag `$0100` in the hero's state word
`$1034`, or no health while off the screen): the hero's object (slot `$1030` in `$7E`, `$7F0`, `$7F1`, `$7F2`) is
put back as it was on the last firm ground, up to eight places back if that ground does not hold. The clock may stand at
00: the game then only empties the health.

Tested: prototype in Snes9x on all 14 stages, 75 seconds each, no life lost, 12 rescues. In our build Modero (three lives
lost without it), Death Heim, Altheria, ice Palace, Gratis, Almetha, and a loaded state in Death Field: 3 lives and full
health at every sample. Off: pictures the same as build 1 (Death Heim 133 of 133, ice Palace 173 of 173). Switched on through the menu by script; the
choice is kept in `menu.ini`. Since then the whole game, bosses too, was played with it by script, and two falls in a row (`test_god_fall.py`); rewind while it is on: `test_rewind.py`.
With RUN-AHEAD on, a rescue can show for one picture as it was before the rescue; the game itself is not touched.

### Reduced flashing

Connected in build 1 as planned below. The filter is recomp-ui's `src/recomp_flash_guard.h` and `src/common/recomp_flash_guard.c` (MIT, Matthew Stanley: keep the
credit). Read, not run. By its header it limits how far the picture's average colour moves from one shown frame to the
next, tells a strobe from a scene cut, leaves calm frames unchanged and touches nothing the game can see.

- Connect it to the finished picture, each frame counted once, and reset it after a reset or a loaded state.
  Copied into `port/src` on 2026-12-29. Sources, for later updates:
  `D:\ClaudeCode\QuintetRecomp\shared\flash_flicker.h` (call `FlashFlicker_Apply()`; Quintet Enhanced Recomp, PolyForm
  Noncommercial) and, for the connection, `src/reduced_flashing.c` and `mods/preloaded/packages/unsquadron.accessibility`
  from `~/UNSquadronSNESRecomp`. Credit both. Not U.N. Squadron's `15b41bc`, `412575c` or `87b2dc3`: they faded lasting
  cuts, let slower flicker through, or took ordinary fades for flicker.
- What they measured (2026-12-29), full-screen test at 3 to 30 flashes a second: at most two large flashes in any second
  are left; before it could be ten. Single fades to black and back are untouched at Standard. Tested on its own only.
  Tests without a game: `~/uns-roms/compare/strobe.c` (WSL) and `D:\ClaudeCode\QuintetRecomp\tests\flash_unit.c`.
- Also check ordinary play with the switch **on**: fades, doors, menus and cuts must look normal (`STANDARDS.md`).
- Their two traps: the Mods state is read from the data folder (`mods/preloaded/state.toml`), not from beside the
  program; and crop black bars before measuring. If the game already has a `draw_frame` hook, call the filter from it.
- A switch in the Accessibility screen, **off by default** (user's rule, 2026-12-29); strengths Standard and Maximum.
- List the real flashes: title and demo, magic, boss hits and deaths, stage changes. The trial covered only the opening,
  the menus and part of stage 1, and nobody looked for flashes there.
- Test on those flashes with the switch off and on, from the same scripted route: brightness from frame to frame, and
  the filter's own count of limited frames. With the switch off the picture must be identical to a build without it.
- Watch for: the filter judges the average of the whole picture, so small local flashes stay. Measure which ones, and say in the README
  that the switch reduces flashing but is no guarantee. Never call it safe.
- We add no flashing of our own.

## Desirable and optional

Run-ahead, renderer choice, FPS counter, frame blend: in the menu. Colour-blind modes: not begun. Text speed: the game has little text. An easier
difficulty is an idea (`DESIGN.md`), not begun. Achievements: not planned.

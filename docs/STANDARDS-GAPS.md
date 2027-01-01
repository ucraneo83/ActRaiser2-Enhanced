# ActRaiser 2 against the project standards

Checked 2026-12-29 against `D:\ClaudeCode\WSL-DIRECTOR\STANDARDS.md`, class B (recomp, Windows + Steam Deck).
Checked again the same evening for build 2. Both packages have only been run by script, without a window, so nothing here
is met as a release yet.
"In snesrecomp" means the framework's source or documents show it; it has not been tried in ActRaiser 2.

## Essential

| Requirement | State | What is left |
|---|---|---|
| Windows and Steam Deck packages, Quintet's method | build 9 packed; both programs run by script (build 8: from the start to the title menu, 30 pictures and the sound the same); Windows and Linux give the same pictures | speed on the Deck |
| Default controller map, playable at once | in snesrecomp (`[GamepadMap]`) | try with a real gamepad; default for A/B jump, X/Y attack |
| Controller remapping | in the settings menu and the start window; tested with a simulated controller, kept after a new start | try with a real gamepad |
| Controller database, stick dead zone | dead zone in snesrecomp; the launcher (recomp-ui) reads a `gamecontrollerdb.txt` but ships none | decide whether to include one; try a real gamepad |
| Correct aspect, 1280x800 | aspect choices in snesrecomp | look at it on the Deck |
| Portable installation | config, saves and settings beside the program | - |
| Save anywhere, save states | in the settings menu; a loaded state goes on exactly as without the break in two stages (`STAGES.md`) | by script: the menu's own slots, rewind, build 1's states in later builds; the game itself only has passwords |
| Text legible at 1280x800 | not checked | look at it on the Deck |
| **Reduced flashing option** | in build 1, off by default; ordinary play on the tested routes looks normal; whole game measured 2026-12-31: one real flash, the last enemy white at each hit, 6 changes a second, with the option 1 to 4 (`STAGES.md`) | the map coming closer before a stage is not softened |
| **Testing mode with God mode** | in the settings menu (GAME OPTIONS), off by default, reachable with the pad; tested by script 2026-12-29, see below; a crash after a rescue found and corrected in build 9 (`tools/test_god_rescue.py`) | try it on the Deck; bosses |
| Documentation statement, licence | in the README | done: README, `licenses/` in the packages |
| Windows build stated as not run on real Windows hardware | done: the package README says that it was run by script on one Windows 11 PC | - |
| Suspend / resume (Deck) | by script on the PC: stopped for 20 s, then on at 60 pictures a second, sound without a hole (`tools/test_sleep.py`, 2026-12-30) | on the Deck itself |

### Android APK

New Essential (user, 2026-12-29). Built, signed and checked by file (build 9); not run on any device; see `ANDROID.md`.

### God mode

`port/src/god_mode.c`, after every frame, on the game's memory; no game code is changed and nothing is written while it is
off. Hits: `$091D` (health) is set back to `$091F` (full). Instant deaths (dying flag `$0100` in the hero's state word
`$1034`, or no health while off the screen): the hero's object (slot `$1030` in `$7E`, `$7F0`, `$7F1`, `$7F2`) is
put back as it was on the last firm ground, up to eight places back if that ground does not hold. The clock may stand at
00: the game then only empties the health.

Tested: prototype in Snes9x on all 14 stages, 75 seconds each, no life lost, 12 rescues. In our build Modero (three lives
lost without it), Death Heim, Altheria, ice Palace, Gratis, Almetha, and a loaded state in Death Field: 3 lives and full
health at every sample. Off: pictures the same as build 1 (Death Heim 133 of 133, ice Palace 173 of 173). Switched on through the menu by script; the
choice is kept in `menu.ini`. Not tested: bosses, moving platforms by eye, rewind while it is on.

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

## Desirable

Game speed, turbo and hold-instead-of-mash, colour-blind modes, GPU renderer, frame cap for the battery: none started.
Text speed: the game has little text (briefings); not looked at.

## Optional

Assist mode: this is our planned difficulty mode (`DESIGN.md`). Achievements and the like: not planned.

## Options menu

Use the shared SETTINGS layout with the added Accessibility screen, in the title screen's colours (`DESIGN.md`, 4). Quintet's menu code is PolyForm Noncommercial, as is
snesrecomp, so it can be used here with the credit to Quintet Recomp and to NineKain (Soul Blazer's `sb_menu.c`).

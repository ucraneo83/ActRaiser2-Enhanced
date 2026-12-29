# ActRaiser 2 against the project standards

Checked 2026-12-29 against `D:\ClaudeCode\WSL-DIRECTOR\STANDARDS.md`, class B (recomp, Windows + Steam Deck).
There is only a Linux trial build, run without a window, so nothing here is met as a release yet.
"In snesrecomp" means the framework's source or documents show it; it has not been tried in ActRaiser 2.

## Essential

| Requirement | State | What is left |
|---|---|---|
| Windows and Steam Deck packages, Quintet's method | interpreter-only Linux build works, fast enough on this PC | both packages; speed on the Deck |
| Default controller map, playable at once | in snesrecomp (`[GamepadMap]`) | try with a real gamepad; default for A/B jump, X/Y attack |
| Controller remapping | in snesrecomp (key and pad maps) | a screen for it in the game's menu |
| Controller database, stick dead zone | dead zone in snesrecomp; the launcher (recomp-ui) reads a `gamecontrollerdb.txt` but ships none | decide whether to include one; try a real gamepad |
| Correct aspect, 1280x800 | aspect choices in snesrecomp | look at it on the Deck |
| Portable installation | open | config and saves beside the program or in the user's folder |
| Save anywhere, save states | states written and loaded in the trial | menu; states kept across versions; the game itself only has passwords |
| Text legible at 1280x800 | not checked | look at it on the Deck |
| **Reduced flashing option** | filter ready in recomp-ui and compiled into our build, but nothing calls it | connect it, add the switch, test; see below |
| Documentation statement, licence | in the README | Quintet Recomp and recomp-ui credited in the README; licence files in the packages |
| Windows build stated as not run on real Windows hardware | in the plan | README and release notes |
| Suspend / resume (Deck) | not checked | sleep and wake while playing; sound must come back |

### Reduced flashing

The filter is recomp-ui's `src/recomp_flash_guard.h` and `src/common/recomp_flash_guard.c` (MIT, Matthew Stanley: keep the
credit). Read, not run. By its header it limits how far the picture's average colour moves from one shown frame to the
next, tells a strobe from a scene cut, leaves calm frames unchanged and touches nothing the game can see.

- Connect it to the finished picture, each frame counted once, and reset it after a reset or a loaded state.
  Take U.N. Squadron's version from `~/UNSquadronSNESRecomp`, commit `87b2dc3` or newer (look before copying):
  `src/reduced_flashing.c`, `src/flash_flicker.h` and `mods/preloaded/packages/unsquadron.accessibility`. Credit
  U.N. Squadron, and Quintet Enhanced Recomp for `flash_flicker.h` (PolyForm Noncommercial). Tested on its own, not yet in a
  build. Older commits (`15b41bc`, `412575c`) let slower flicker through, and the first also made lasting cuts fade.
- What they measured with `87b2dc3`, full-screen test at 3 to 30 flashes a second: at most one large flash a second is
  left; before it could be ten. With `15b41bc` and the switch off, their game was exactly the old build.
  Their strobe test: `~/uns-roms/compare/strobe.c` (WSL).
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

# ActRaiser 2 against the project standards

Checked 2026-12-29 against `D:\ClaudeCode\WSL-DIRECTOR\STANDARDS.md`, class B (recomp, Windows + Steam Deck).
There is only a Linux trial build, run without a window, so nothing here is met as a release yet.
"In snesrecomp" means the framework's source or documents show it; it has not been tried in ActRaiser 2.

## Essential

| Requirement | State | What is left |
|---|---|---|
| Windows and Steam Deck packages, Quintet's method | open | interpreter-only option, speed check, both packages |
| Default controller map, playable at once | in snesrecomp (`[GamepadMap]`) | try with a real gamepad; default for A/B jump, X/Y attack |
| Controller remapping | in snesrecomp (key and pad maps) | a screen for it in the game's menu |
| Controller database, stick dead zone | dead zone in snesrecomp; the launcher (recomp-ui) reads a `gamecontrollerdb.txt` but ships none | decide whether to include one; try a real gamepad |
| Correct aspect, 1280x800 | aspect choices in snesrecomp | look at it on the Deck |
| Portable installation | open | config and saves beside the program or in the user's folder |
| Save anywhere, save states | states written and loaded in the trial | menu; states kept across versions; the game itself only has passwords |
| Text legible at 1280x800 | not checked | look at it on the Deck |
| **Reduced flashing option** | **missing: no ready option found in snesrecomp** | see below |
| Documentation statement, licence | in the README | credit Quintet Recomp once its code is used |
| Windows build stated as not run on real Windows hardware | in the plan | README and release notes |
| Suspend / resume (Deck) | not checked | sleep and wake while playing; sound must come back |

### Reduced flashing

- First list the flashes: title and demo, magic, boss hits and deaths, stage changes. The trial covered only the opening,
  the menus and part of stage 1, and nobody looked for flashes there.
- Then a switch in the Accessibility screen that softens fast full-screen brightness changes in the finished picture,
  **off by default** (user's rule, 2026-12-29). A comment in snesrecomp's `mod_runtime.cpp` names a photosensitivity filter as a use for a mod, but no such
  filter was found there.
- We add no flashing of our own.
- Test: measure brightness from frame to frame on the same scripted route with the switch off and on.

## Desirable

Game speed, turbo and hold-instead-of-mash, colour-blind modes, GPU renderer, frame cap for the battery: none started.
Text speed: the game has little text (briefings); not looked at.

## Optional

Assist mode: this is our planned difficulty mode (`DESIGN.md`). Achievements and the like: not planned.

## Options menu

Use the shared SETTINGS layout with the added Accessibility screen, in the title screen's colours (`DESIGN.md`, 4). Quintet's menu code is PolyForm Noncommercial, as is
snesrecomp, so it can be used here with the credit to Quintet Recomp and to NineKain (Soul Blazer's `sb_menu.c`).

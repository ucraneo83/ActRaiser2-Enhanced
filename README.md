# ActRaiser 2 (native recompilation)

A **native Windows / Steam Deck / Android** version of *ActRaiser 2* (SNES, 1993), built by
**static recompilation** on the community **snesrecomp** framework
(github.com/mstan/snesrecomp · mirror of RetroPortingToolKit/snesrecomp).

ActRaiser 2 has **no official PC release** — *ActRaiser Renaissance* (2021) remade only the
first game — and (as of 2026-12-28) **no community recompilation or decompilation exists**.
This project is a genuine, non-redundant native route for the sequel.

> **Status: test builds (2027-01-01).** v0.21.0 for Windows, Steam Deck and Android. The ROM is taken as it is or inside a
> zip. Earlier builds have been played by the maintainer, on a phone (up to v0.18.0) and on a Steam Deck. The Windows program opens on Windows 11. All
> 14 stages and the ending have been played through by script, with God mode on, in the original 4:3, and are the same as in an
> emulator (`docs/PLAYTHROUGH.md`); what is still open is in `docs/PLAN.md`.

## AI disclosure

What this project adds was written with Claude, an AI model from Anthropic, under the maintainer's supervision.

## How it works — bring your own ROM

You supply an ActRaiser 2 (USA) ROM you legally own, and the program plays the game from it.
**We ship no game data, ever:** no ROM, no SNES graphics or audio, and no code made from the ROM.

The Windows, Steam Deck and Android packages therefore run the game's code through snesrecomp's
interpreter. Local builds made from your own ROM can also compile the game's routines to native
code; that is what the trial build does for part of the game. Such builds are not distributed.

## What it adds

All of it is our own code or shared code of our other projects, and can be switched off or left alone:

- **No slowdown**: where the console fell behind, the game stays at full speed (can be switched back).
- **CONTINUE** where you left off, **CHECK FOR UPDATE** on the start screen, clearer sound, an installer for the Steam Deck.
- **On a Steam Deck:** set the Deck's frame limit to 60 (the minimum): press the ... button, Performance.
- **Widescreen** in the stages, 16:9, with enemies awake at its sides, or the original 4:3 (`docs/WIDESCREEN.md`).
- **Save states** with pictures, rewind, export and import of them. The game itself has only passwords.
- **Fast forward** (2x, 3x, 4x or as fast as it goes) and **run-ahead** (a button shows its effect sooner).
- **Controller and keyboard**, each button and key of which can be changed; touch buttons and a MENU button on touch screens.
- **Reduced flashing**, off at first. It softens repeated flashes and is no guarantee of safety.
- **God mode** for testing and **smooth crouch slash**, both off at first.

Ideas, not begun: an optional fairer difficulty, and use of the community patch *"ActRaiser 2 (Godly Master)"* where the
player supplies it; it would never be shipped, and its author credited. What is still open is in `docs/PLAN.md`.

ActRaiser **1** is a separate project of its own. ActRaiser 2's packages are to appear on **Quintet Recomp**'s page as well;
the code stays here.

## Attribution & licence

This project is built **on top of snesrecomp**, which is licensed **PolyForm Noncommercial 1.0.0**;
this project inherits that licence. Credit: the snesrecomp framework and its authors
(RetroPortingToolKit / mstan).
The flash filter and parts of the host are **recomp-ui**'s (MIT, Matthew Stanley); the start screen is shared with **Quintet Recomp**. The build option that leaves out all code made from
the ROM is from **babel-recomp** by mrOt4 (PolyForm Noncommercial 1.0.0), through Quintet Recomp.

Not ours, and under their authors' own terms in this repository too: `patches/recomp-ui-sdl2-build.patch` changes recomp-ui and stays **MIT** like it ([text](patches/licenses/recomp-ui-MIT.txt)); `patches/snesrecomp-host.patch`, in which lines of the console core by snesrev and elzo_d stay
**MIT** ([text](patches/licenses/snesrecomp-THIRD_PARTY_ATTRIBUTION.md)); the unpacking in `port/src/rom_zip.h`, which follows puff.c by Mark Adler (**zlib** licence, in the file).
`patches/snesrecomp-host.patch`, and
`port/CMakeLists.txt`, `port/rom_identity.txt`, `port/src/main.c` and `port/src/game_rtl.c`, which grew out of snesrecomp's project scaffold, are snesrecomp's **PolyForm Noncommercial 1.0.0**.

What **this project adds** — the additions listed above and the project tooling — was built
with **Claude (Anthropic)** under the maintainer's supervision. All third-party licences and
credits are kept as they are; this project makes no claim over the original game or its data.

Full list of parts, authors and licences, including the settings menu that grew out of NineKain's work:
[docs/CREDITS.md](docs/CREDITS.md). The ROM is never included: you need your own.

# ActRaiser 2 — Enhanced (native recompilation)

A **native Windows / Steam Deck / Android** version of *ActRaiser 2* (SNES, 1993), built by
**static recompilation** on the community **snesrecomp** framework
(github.com/mstan/snesrecomp · mirror of RetroPortingToolKit/snesrecomp).

ActRaiser 2 has **no official PC release** — *ActRaiser Renaissance* (2021) remade only the
first game — and (as of 2026-12-28) **no community recompilation or decompilation exists**.
This project is a genuine, non-redundant native route for the sequel.

> **Status: test builds (2026-12-31).** Build 18 for Windows, Steam Deck and Android, with a wider view (AUTO at first; the original 4:3 can be chosen) and export and import of save states. The ROM is taken as it is or inside a
> zip. The Android app and the Steam Deck build have been played by the maintainer. The Windows program opens on Windows 11. All
> 14 stages and the ending have been played through by script, with God mode on, and are the same as in an emulator
> (`docs/PLAYTHROUGH.md`); what is still open is in `docs/PLAN.md`.

## AI disclosure

What this project adds was written with Claude, an AI model from Anthropic, under the maintainer's supervision.

## How it works — bring your own ROM

You supply an ActRaiser 2 (USA) ROM you legally own, and the program plays the game from it.
**We ship no game data, ever:** no ROM, no SNES graphics or audio, and no code made from the ROM.

The Windows, Steam Deck and Android packages therefore run the game's code through snesrecomp's
interpreter. Local builds made from your own ROM can also compile the game's routines to native
code; that is what the trial build does for part of the game. Such builds are not distributed.

## Enhanced value-add (planned — our own code)

ActRaiser 2 is infamous for brutal, arguably unfair difficulty (the US publisher is reported to
have cranked it beyond the Japanese developers' intent). The headline enhancement is therefore a
proper **optional difficulty mode** plus quality-of-life, all **our own code**:

- **Optional difficulty / balance mode** (our code) — a fair, opt-in tuning that leaves the
  original experience untouched by default.
- **QoL**: controller support, save states (snesrecomp features), configurable. Widescreen in the stages is done (`docs/WIDESCREEN.md`).
- **Optional compatibility** with the player-supplied *"ActRaiser 2 (Godly Master)"* community
  rebalance patch. Credited to its author; **player-supplied, never shipped**.
  (Note: `4901f718` is the CRC-32 of the **retail** USA ROM — No-Intro verified — not of the
  Godly Master hack, despite an earlier mislabel.)

ActRaiser **1** is a separate project of its own; nothing here concerns it.

## Attribution & licence

This project is built **on top of snesrecomp**, which is licensed **PolyForm Noncommercial 1.0.0**;
this project inherits that licence. Credit: the snesrecomp framework and its authors
(RetroPortingToolKit / mstan).
The flash filter and parts of the host are **recomp-ui**'s (MIT, Matthew Stanley); the start screen is shared with **Quintet Recomp**. The build option that leaves out all code made from
the ROM follows **Quintet Recomp**'s method.

What **this project adds** — the Enhanced difficulty/QoL layer and project tooling — was built
with **Claude (Anthropic)** under the maintainer's supervision. All third-party licences and
credits are kept as they are; this project makes no claim over the original game or its data.

Full list of parts, authors and licences, including the settings menu that grew out of NineKain's work:
[docs/CREDITS.md](docs/CREDITS.md). The ROM is never included: you need your own.

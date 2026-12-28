# ActRaiser 2 Enhanced — design notes (for LATER, after a clean boot)

Nothing here is built yet. These are the planned enhancements, all **our own code** layered on
the snesrecomp recompilation. Do not start them until the trial bring-up reaches title + first
action stage from the player's ROM.

## 1. Optional difficulty mode (the headline value-add)

ActRaiser 2's reputation is "unfairly hard" — the US release is reported to have been cranked
beyond the Japanese developers' intent (Ayano Koshiro). The Enhanced hook is a **fair, opt-in
difficulty/balance mode**:

- Default = untouched original difficulty. The mode is **off** unless the player turns it on.
- Candidate levers (to be found in the recompiled code / RAM, measured, then exposed as options):
  player HP / magic, i-frames, enemy HP & damage, knockback, checkpoint density, continues.
- Our own code and our own numbers — not a copy of any existing hack.

## 2. Optional "Godly Master" compatibility

A community rebalance, **"ActRaiser 2 (Godly Master)"**, exists as a player-supplied reference.
(The brief cited CRC-32 `4901f718` for it, but that is actually the **retail** USA ROM's CRC —
No-Intro verified; the Godly Master hack's CRC is different, to be confirmed if we add this path.)
Support applying it as a **player-supplied BPS/IPS patch** at build
time (`build_rom.sh --patch …`). Credit its author in docs. **Never ship the patch.** This is an
alternative to our own mode for players who already use it, not a dependency.

## 3. QoL / platform (snesrecomp features)

- Controller / gamepad mapping.
- Save states + (if available) rewind — AR2 is a straight action game; save-anywhere helps.
- Widescreen (snesrecomp widescreen patterns; per-game artwork work).
- Optional MSU-1 music if a player supplies a pack (player-supplied, not shipped).

## Guardrails

- Player supplies the ROM; we ship no game data; ROMs never leave the machine or go to GitHub.
- Inherit snesrecomp's PolyForm Noncommercial licence; credit snesrecomp; claim only what we add.
- ActRaiser 1 is out of scope (Renaissance + `DerrickGold/ar-recomp` already cover it).

## Watch item (surfaced to parent 2026-12-28)

`DerrickGold/ar-recomp` (a playable ActRaiser **1** recomp, v1.0.1) already has an AR2
**asset-import** feature ("play as AR2's Master in AR1 stages") and lists **"ActRaiser 2 — full
campaign planned"** on its roadmap, with `src/actraiser2/` scaffolding. No playable AR2
recompilation exists there yet, so this project is not redundant — but another active author has
AR2 in sight. Re-check before any public release.

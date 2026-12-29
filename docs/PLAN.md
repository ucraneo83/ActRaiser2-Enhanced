# Plan to "only a live playthrough is missing"

Goal relayed by the WSL Director (2026-12-29): a full playthrough by script, sprites, sound and mechanics audited,
the Essentials of `STANDARDS.md` met, a final audit closed. State then, by the Director's estimate: about 45 %.
Difficulty mode and Godly Master support (`DESIGN.md`) are extras and wait until this is done.

| # | Step | Done when | State |
|---|---|---|---|
| 1 | Reference: the same ROM in the Snes9x core, driven from Python without a window | same buttons in both, pictures compared on opening, map and stage 1 | **done 2026-12-29** for opening, map and eight stage starts, see `STAGES.md`; exact on the game's own frame count for Demon's Cave, Death Field and stage 1 up to the first heavy slowdown |
| 2 | Reach every stage by password (public guides list them) | each stage entered, walked for a minute in our build and in Snes9x; no crash, no step-cap stop; picture and speed noted | **done 2026-12-29** for a one-minute walk from each start, see `STAGES.md` |
| 3 | Speed | slowest second and share of late frames per stage; compared with stage 1 | PC done 2026-12-29, see `STAGES.md`; Steam Deck open |
| 4 | Real flashes: magic, boss hits and deaths, stage ends | listed; the option measured on each, off against on | none found on the 14 walks or in magic; bosses and stage ends open |
| 5 | Save states and rewind | save in a stage, quit, load, go on: same pictures as without the break; states of build 1 load in later builds | states exact in Death Heim (600 pictures) and Death Field (900) in a new process, 2026-12-29 (`tools/test_states.sh`); sound after loading, rewind, the menu's own save slots and later builds open |
| 6 | Sound | recordings compared with Snes9x per stage (length, loudness, missing effects); then by ear | six routes match, 2026-12-29, see `STAGES.md`; other stages, bosses and listening open |
| 7 | Whole game by script, New Game to credits | every stage beaten in our build; assists, if any, written down | open |
| 8 | Mechanics and sprites | damage, score, timer, lives and magic against Snes9x on equal input; sprites compared per stage | started: memory and pictures identical for a minute of play in Demon's Cave and in stretches of Death Field and stage 1, see `STAGES.md`; bosses, magic, other stages open |
| 9 | Essentials left; God mode done by script 2026-12-29 | only the points that need the Deck itself: real pad, legibility, sleep and wake, speed | open |
| 10 | Final audit in a fresh session | findings closed | open |

Order: 1 to 3 first, because a crash or a slow stage changes everything after it. 7 is by far the largest step.
The user's Deck notes go before all of this when they come.

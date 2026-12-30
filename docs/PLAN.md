# Plan to "only a live playthrough is missing"

Goal relayed by the WSL Director (2026-12-29): a full playthrough by script, sprites, sound and mechanics audited,
the Essentials of `STANDARDS.md` met, a final audit closed. State then, by the Director's estimate: about 45 %.
Difficulty mode and Godly Master support (`DESIGN.md`) are extras and wait until this is done.

| # | Step | Done when | State |
|---|---|---|---|
| 1 | Reference: the same ROM in the Snes9x core, driven from Python without a window | same buttons in both, pictures compared on opening, map and stage 1 | **done 2026-12-29** for opening, map and eight stage starts, see `STAGES.md`; exact on the game's own frame count for Demon's Cave, Death Field and stage 1 up to the first heavy slowdown |
| 2 | Reach every stage by password (public guides list them) | each stage entered, walked for a minute in our build and in Snes9x; no crash, no step-cap stop; picture and speed noted | **done 2026-12-29** for a one-minute walk from each start, see `STAGES.md` |
| 3 | Speed | slowest second and share of late frames per stage; compared with stage 1 | PC done 2026-12-29, see `STAGES.md`; Steam Deck open |
| 3b | Even columns: **a fault in 4:3 too** (found 2026-12-30 by calculation). Pictures are enlarged without a filter, so on a Steam Deck 213 of the 256 columns are 4 dots wide and 43 are 5 (1920 x 1080: 96 of 5, 160 of 6); scrolling can shimmer | Quintet's sharp filter (even columns, still sharp) or an equal one in every way we draw (OpenGL, SDL, Android), measured before and after | **done in build 10**: our program at 1280 x 800 against the exact enlargement, mean distance 0.68 of 255 before, 0.07 after (SDL), 0.03 (OpenGL), `tools/test_even.py`; still to be seen on the Steam Deck itself |
| 4 | Real flashes: magic, boss hits and deaths, stage ends | listed; the option measured on each, off against on | none found on the 14 walks or in magic; bosses and stage ends open |
| 5 | Save states and rewind | save in a stage, quit, load, go on: same pictures as without the break; states of build 1 load in later builds | states exact in Death Heim (600 pictures) and Death Field (900) in a new process, 2026-12-29 (`tools/test_states.sh`); sound after loading, rewind, the menu's own save slots and later builds open. For build 11: a precaution against a fault found by Demon's Crest (a loaded state keeps picture settings of the scene before it; `game_rtl.c`). Not seen here: nine places loaded one after another in both orders look the same as loaded alone, in build 10 and 11 (`tools/test_state_jumps.py`) |
| 6 | Sound | recordings compared with Snes9x per stage (length, loudness, missing effects); then by ear | six routes match, 2026-12-29, see `STAGES.md`; other stages, bosses and listening open |
| 7 | Whole game by script, New Game to credits, **God mode on** (user, 2026-12-29, relayed by the WSL Director: tests are mechanical and use the screen to catch mistakes) | every stage, boss, scene, menu and text gone through in our build and its pictures looked at; mistakes listed and closed | started: 6 of 14. Industen (2026-12-29), Benefic, Tortoise Island, Altheria, Modero and Demon's Cave (2026-12-30), the same as in Snes9x; a crash caused by our God mode found and corrected; see `PLAYTHROUGH.md` |
| 8 | Mechanics and sprites, in short separate checks with God mode **off** (damage, death, lives; off plays as before) | damage, score, timer, lives and magic against Snes9x on equal input; sprites compared per stage | started: memory and pictures identical for a minute of play in Demon's Cave and in stretches of Death Field and stage 1, see `STAGES.md`; bosses, magic, other stages open |
| 9 | Essentials left; God mode done by script 2026-12-29 | only the points that need the Deck itself: real pad, legibility, sleep and wake, speed | open |
| 9b | Android APK (Essential since 2026-12-29), see `ANDROID.md` | APK built and checked as far as possible without a phone | build 9 played by the user on a real Android device, 2026-12-30: "Excelent performance controls work". They looked for the settings menu: since build 10 every start says how to open it. Build 10 checked by file |
| 9d | ROM inside a zip on Windows and Steam Deck too (Essential since 2026-12-30: "Zip support for all recomp projects please"); Android has it since build 9 | found by its checksum, whatever it is called, in the start window, on the command line and beside the program | **done in build 10**: beside the program, chosen in the start window, on the command line; a zip without the ROM is refused with a clear message (`tools/test_start.sh`, Linux program). Windows not started here |
| 9e | Drawn SNES cartridge in the start window (user, 2026-12-30) | looked at on screen, Linux and Android | **done in build 10**: looked at on screen (Linux program, 1280 x 800, and small beside the title in a low window, as on a phone). Not yet seen on Windows or Android |
| 9f | One push in the settings menu moves one line (fault seen by the user on the Steam Deck, relayed 2026-12-30) | `tools/test_menu.sh`, then on the Deck | **in build 11**, from Quintet; still to be tried on the Deck: build 10's menu fails 7 of the test's checks, the new one none |
| 9c | Widescreen as an option (Essential where possible since 2026-12-30), see `WIDESCREEN.md` | a real wider view in the stages on Windows, Steam Deck and Android; 4:3 exactly as before | works in a test build: three stages replayed at 16:9 with the same game memory and the same middle; other stages, 16:10 and release open |
| 10 | Final audit in a fresh session | findings closed | open |

**The original 4:3 picture comes first** (user, 2026-12-30, relayed by the WSL Director: "As long as pur 4:3 traditional modes are
flawless we can move to more features"). Steps 2 to 8 prove it. Widescreen is not released before that, and new features are only
proposed as a short list then; the user chooses.
For that list: presentation is part of the mark to aim at (user, same day, about the recomp of the first game: "Presentation wise ui
and everything rlse its superb"): graphics presets, a help text for every setting (ours has one line each), button pictures, a menu
that scales with the screen.

Order: 1 to 3 first, because a crash or a slow stage changes everything after it. 7 is by far the largest step.
The user's Deck notes go before all of this when they come.

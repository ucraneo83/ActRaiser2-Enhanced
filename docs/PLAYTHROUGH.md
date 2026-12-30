# The whole game by script (step 7 of `PLAN.md`)

| Stage | Snes9x core | Our build, same buttons | Date |
|---|---|---|---|
| Industen | beaten from New Game, buttons only, God mode on | the same: all 267 compared pictures, memory and slowdown, 15,643 game frames, to the words after the stage; pictures looked at, no mistake seen | 2026-12-29 |
| Benefic | beaten, buttons only, God mode on: 20 health, 3 lives | the same from the stage's start to the words after it: every compared picture (one has 0.1 % of its dots different), memory and slowdown, to game frame 30,561; pictures looked at, no mistake seen | 2026-12-30 |
| Tortoise Island | beaten, buttons only, God mode on: 20 health, 3 lives | the same from the stage's start to the words after it, to game frame 52,133: 361 pictures compared, two differ, neither a fault (see "Two pictures" below); memory and slowdown the same; pictures looked at, no mistake seen | 2026-12-30 |
| Altheria | beaten, buttons only, God mode on: 20 health, 3 lives | the same from the stage's start to the words after it, to game frame 79,659: 398 pictures of the stage compared, two differ, only in the colour of the health beads (see "Health beads" below); memory and slowdown the same; pictures looked at, no mistake seen | 2026-12-30 |
| Modero | beaten, buttons only, God mode on: 20 health, 3 lives | the same from the stage's start to the words after it: 312 pictures compared, one differs by a single step of movement (91144; the ones before and after are the same); memory and slowdown the same; pictures looked at, no mistake seen | 2026-12-30 |
| Demon's Cave | beaten, buttons only, God mode on: 20 health, 3 lives | the same from the stage's start to the words after it, to game frame 125,410: all 343 compared pictures, memory and slowdown; pictures looked at, no mistake seen | 2026-12-30 |

The test is mechanical (user's rule): God mode on, go through everything and look at the pictures. "The same": no compared
picture (about one every 60 game frames) has a dot more than 12 of 255 apart, as in `STAGES.md`; in memory only leftovers on
the stack differ. Both programs run with `STEADY=1`, see below. An older way through Industen without God mode, from a
cloud session, does not hold in this PC's Snes9x and was replaced. Nobody has listened to the sound of these runs.

## How it works

- `tools/fastcore.c`, `tools/fast.py`: the Snes9x core without pictures and sound, about 3,000 frames a second. Build
  the first with the command in its second line.
- `tools/explore.py`: finds ways through a stage by itself, with buttons only.
- `tools/room_map.py`: the whole room from the game's memory, also where the search has not been, with objects and places reached.
- `tools/level_map.py`: a picture of a whole room out of the screens of a search. Waypoints read off it (`GUIDE`, see
  `tools/explore.py`) take the search on in minutes where it stood still before.
- `tools/playthrough.py`: plays the stages in turn and keeps `pt_STAGE.s9x` in `~/ar2-recomp/ref`. The archive of a search is
  kept in `x_STAGE.pkl` and taken up again after a stop.
- `routes/playthrough.txt`: the buttons so far, from power-on. `tools/route.py import FILE NAME` turns them back into a state,
  `tools/gf_compare.py NAME` plays them in our build.

To go on from the route on another PC: `STEADY=1 GOD=1 python3 tools/route.py import routes/playthrough.txt industen`,
copy `industen_walk.s9x*` to `pt_industen.s9x*` in `~/ar2-recomp/ref`, write `industen` into `pt_last` there, then
`LIMIT=1500 WORKERS=1 python3 tools/playthrough.py`. A search that stands still often gets on after a new start: its
archive is kept.

## Learned about the game

- `$0953` health of the enemy last hit, `$0955` its maximum (8 and more: mid-boss or boss); `$051A` = 10 on the map.
- A jump goes 48 dots high from standing, 80 after a run. The wings sink about 1:1 to the side; Up only slows them.
- The objects of a stage hang in a chain: `$087F` the first, `$087D` the last, `+$2C` the next, `+$2E` the one before; the free
  slots are a small stack at `$78`. Every step the routine at `C0:9765` follows the chain, so a circle in it ends the game.
  God mode made one until build 8, by bringing back the hero's old links (`tools/test_god_rescue.py`, `routes/god_rescue.txt`).
- The hero is in the air when bit $0200 of `$1036` is set. The camera is at `$0538` and `$053C`.
- On the map the game loads in the background, which takes as long as the sound processor needs: on the way to Benefic it
  ended one refresh sooner in Snes9x than in our build, and from then on all buttons came one step off. Neither is wrong.
  `tools/gf_compare.py` therefore puts our build's count and the game's two running counters (`$30`, `$0A8A`) right at
  every change of room (`SNESRECOMP_INPUT_SYNC`); nine pictures of the map's spin before it are a few steps apart.
- Benefic: up the ledges on the right to the high leaf, back left along the high ledges, over the vine to the upper left,
  then right along the top to a snake as mid-boss at about (900, 180) with 16 health. Second room (`$051A` = 23): the slope up to the right; the stage boss is a giant snail
  at about (1350, 150) with 20 health, whose head comes out only now and then: only then do hits count.
- Tortoise Island: right along the sea bed (`$051A` = 24), then along the big sea serpent (25), whose gems and claw count as
  "beaten" one by one. Its last phase is red: three gems on the body at about (1032, 120), (1190, 240) and (1140, 350), then
  the eye at the right end at about (1370, 200) with 20 health: strike it from above.
- Altheria (26, 51, 27, 28, 29): right along the arches, down the first shaft; in room 27 right, down, up the narrow shaft to
  the door at (750, 250), down the great shaft at x 900, then left over the long spikes to the doors at the bottom left. Three
  big fish count as "beaten". 28: ahead of the moving wall of spikes to its other end. 29, the boss: not the green head but
  the flame in the statue's chest at (256, 240), 20 health (object `$1060`). When it dies its health is full again at once and
  bit `$0100` of its flags is set. The small heads count as enemies hit, so the search needs `FOE="29:1060"`.
- Modero (30, 31, 32): right along the cliff and down it, over the pits; a giant bird at x 2780; then down the wide shaft at x 2940.
  31: a lift down past the mouths. 32: the giant brain (object `$1180`, 20 health); its eyes count as "beaten" one by one.
- Demon's Cave (33 to 37): 33: down, right, down the shaft at x 740, then out at the bottom left. 34: down, left along the bottom,
  up the left shaft. 35: webs. 36: down, right along x 600, over the top at y 640, down at x 755, right along y 940. 37: the scorpion.
  Waypoints from `tools/room_map.py` took both stages in under half an hour.
- An enemy's health is at `$7F2014` plus the address of its object.
- Two pictures of Tortoise Island that differ from Snes9x, and why:
  - 48508, the boss turned into coarse blocks: when his eye is hit, the game writes the size of the blocks (`$2106`: 2, 3,
    then 1; code at `C3:8A93`) in the middle of a picture. Down to row 68 both programs show the same 2-row blocks. Then ours
    ends the block it is in and goes on with the new size, as ares and Mesen count; Snes9x starts a new block at the write.
    It is one picture a change.
  - 51408, one row of the turning map (as 29839 after Benefic): the game changes the angle while the picture is drawn, so both
    pictures have a break there; ours is one row higher (after row 75, not 76), a matter of a few processor cycles.
- Slowdown (measured 2026-12-29): the main loop (`C0:8080`) turns the refresh interrupt off while it works and on again
  before it waits, so in slowdown too one interrupt belongs to one step, except in one small window: the wait
  (`C0:BDDC`) first reads `$4210`, and a refresh between switching the interrupt on and that read runs the interrupt but
  is then not seen, so the game waits for a second one. In the forest of Industen that happened in Snes9x at game frame
  5,211 and not in our build; which program is nearer the console there is not known. It is a matter of a few processor
  cycles, and after it the same buttons no longer fit.
- `STEADY=1` closes that window in both programs, in memory and for tests only: four NOPs in place of the first read
  (`rom_for_test()` in `tools/ref.py`, `AR2_TEST_STEADY=1` in our build). Slowdown stays. With it, a run of 14,273 game
  frames through Industen was the same in both programs in every compared picture, in memory (but for leftovers on the
  stack) and in the extra frames of slowdown. The ways of `tools/playthrough.py` are found with it.
- Snes9x's own overclock setting is no way out: with it the game hangs at the start.
- Buttons found in one version of Snes9x need not hold in another: the cloud session's route for Industen loses its way
  here near the end.
- Before Altheria the map's spin is again a few steps apart (54214 to 54694), and one row breaks differently (54034).
- Health beads, 62784 and 62876: green, two short, in Snes9x, full and blue in ours, although memory holds full health in
  both when it is next compared. Probably God mode's own doing: it fills the health up after the frame, and the request to
  draw the beads again can come too late for that hit; they are right again at the next one. Ours can show it too. To be
  looked at when the routes are done, because a change to God mode now could upset the recorded ones.
- Before Modero the map's spin is a few steps apart again (81451 to 81871). Before Demon's Cave it is not.
- In many pictures of the lift and of the last bosses the hero is missing: he blinks after a hit, and pictures 60 steps apart
  always catch the same phase. Snes9x shows the same.

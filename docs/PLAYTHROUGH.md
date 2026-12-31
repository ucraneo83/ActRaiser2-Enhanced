# The whole game by script (step 7 of `PLAN.md`)

| Stage | Snes9x core | Our build, same buttons | Date |
|---|---|---|---|
| Industen | beaten from New Game, buttons only, God mode on | the same: all 267 compared pictures, memory and slowdown, 15,643 game frames, to the words after the stage; pictures looked at, no mistake seen | 2026-12-29 |
| Benefic | beaten, buttons only, God mode on: 20 health, 3 lives | the same from the stage's start to the words after it: every compared picture (one has 0.1 % of its dots different), memory and slowdown, to game frame 30,561; pictures looked at, no mistake seen | 2026-12-30 |
| Tortoise Island | beaten, buttons only, God mode on: 20 health, 3 lives | the same from the stage's start to the words after it, to game frame 52,133: 361 pictures compared, two differ, neither a fault (see "Two pictures" below); memory and slowdown the same; pictures looked at, no mistake seen | 2026-12-30 |
| Altheria | beaten, buttons only, God mode on: 20 health, 3 lives | the same from the stage's start to the words after it, to game frame 79,659: 398 pictures of the stage compared, two differ, only in the colour of the health beads (see "Health beads" below); memory and slowdown the same; pictures looked at, no mistake seen | 2026-12-30 |
| Modero | beaten, buttons only, God mode on: 20 health, 3 lives | the same from the stage's start to the words after it: 312 pictures compared, one differs by a single step of movement (91144; the ones before and after are the same); memory and slowdown the same; pictures looked at, no mistake seen | 2026-12-30 |
| Demon's Cave | beaten, buttons only, God mode on: 20 health, 3 lives | the same from the stage's start to the words after it, to game frame 125,410: all 343 compared pictures, memory and slowdown; pictures looked at, no mistake seen | 2026-12-30 |
| Death Field | beaten, buttons only, God mode on: 20 health, 3 lives | the same from the stage's start to the words after it, to game frame 147,078: all 323 compared pictures, memory and slowdown; every third picture looked at, no mistake seen | 2026-12-31 |
| Almetha | beaten, buttons only, God mode on: 20 health, 3 lives; holds from power-on | the same: 260 pictures compared, one with 0.1 % of its dots different (mist); memory the same | 2026-12-31 |
| Palace (first visit) | beaten, buttons only, God mode on: 20 health, 3 lives; holds from power-on, 202,525 frames | the same: all 401 compared pictures; memory the same | 2026-12-31 |
| Palace (second visit) | beaten, buttons only, God mode on: 20 health, 3 lives | the same: all 191 compared pictures; memory the same | 2026-12-31 |
| Gratis | beaten, buttons only, God mode on: 20 health, 3 lives | the same: all 310 compared pictures; memory the same | 2026-12-31 |
| Stormrook | beaten, buttons only, God mode on: 20 health, 3 lives | the same: all 566 compared pictures; memory the same | 2026-12-31 |
| Tower of Souls | beaten, buttons only, God mode on: 20 health, 3 lives | the same: all 992 compared pictures; memory the same | 2026-12-31 |
| Deatheim, the ending | beaten, buttons only, God mode on: 20 health, 3 lives; ending, credits and best players seen in Snes9x | the same: all 730 compared pictures of the stage, 275 of the ending and 39 of the best players; memory the same | 2026-12-31 |

**The whole game in one go (2026-12-31).** From power-on to the best players after the credits, buttons only, no state loaded, God mode on: 397,309 game
frames, 110 minutes to the ending. Our build plays it to the end on the same buttons. 6,628 pictures compared with Snes9x: 6,564 the same; memory never
drifts (only leftovers on the stack). The other 64, all accounted for (27 looked at, the rest are of the same six flights): 52 on six flights over the world map, where after a loading one program is a step or
two ahead until the next change of room; 7 on the map with one line of the picture off, for one picture; 5 in stages (48508, 62784, 62876, 91144: one layer or the
health beads one picture earlier or later; 158838: a few dots of mist). Looked at as pictures: stages 1 to 7 as noted below, 8 to 14 and the
ending 100 pictures spread over them, no mistake seen. The first comparison seemed to drift from Almetha on; that was the Snes9x half, which was given its
buttons by game frame and lost presses while the map loads. Not covered: play with God mode off, sound by ear, play without the console's sprite limit.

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
- `tools/boss.py`: only for a boss; goes on from the states in which he has the least health.
- `tools/foes.py`: the objects of a room and their health. `tools/calm.py`: forgets the fights of a room.
- `tools/hops.py`: moving platforms one has to wait for. `tools/chain.py`: at which link a way does not hold in one go.
- `tools/whole_game.py heim`: the whole game in one go in the Snes9x core, about 5 minutes.
- `tools/graft.py`: plays the pieces of an old way through a room in a new run; 14 seconds for the third room of Almetha.
- `tools/playthrough.py`: plays the stages in turn and keeps `pt_STAGE.s9x` in `~/ar2-recomp/ref`. The archive of a search is
  kept in `x_STAGE.pkl` and taken up again after a stop.
- `routes/playthrough.txt`: the buttons of the whole game, from power-on to the ending. `tools/route.py import FILE NAME` turns them back into a state,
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
- Death Field (40, 41, 42): 40: right over the ruins, then over the sea of flames by the three things floating at x 1870, 2030 and 2200.
  41: from ship to ship, to the big one at x 2200 with an enemy of its own. 42: down the left side of the castle, over the drawbridge at
  (100, 1370), then up floor by floor to the hall at y 600 to 720 with the king in armour. On the big ship: a knight on a winged horse.
- Almetha (43 to 46): 43: right over the lava. 44: up the mountain from ledge to ledge to (950, 150). 45: the ground is on the other
  layer, `room_map.py` does not show it; up the slope to the right, then down to the exit at (1985, 1630). 46: the boss is a creature in
  whirling rings of flame (object `$1120`, 20 health, `FOE="46:1120"`); a hit counts only while bit `$0040` of its flags is off, at the middle of
  its body. The picture sinks all the time through a room 3,840 dots high. `tools/boss.py` beat it in 85 seconds, `explore.py` landed no hit in 8 minutes.
- Palace, first visit (47 to 50): 47: statues that come alive count as "beaten". 48: down the shaft at x 300, right along the bottom over the spikes,
  up the stairs to (1390, 800), left over the hall to (790, 520), up the tall room at x 700, right to the upper hall (a big enemy at about
  (1320, 170)) and out at (1520, 245). 49: over the chasm by the floating platforms to the pillar at (590, 225) and the gate at (1010, 130); two
  serpents there have 10 health each, so `FOE="49:1ff0"` (nobody). 50: the boss is object `$1060`, 20 health.
- Palace, second visit (65 to 72): 65: the hall of statues. 66: islands that repeat for ever; the game brings the hero back to the other side; the way out
  was found by itself in two minutes (`FOE="66:1ff0"`). 67: an opponent with 16 health (object `$1060`). 68: a ride on a cloud through an ice cave that
  turns around him; his numbers are his place on the plan in the video memory, he can fly through the ice, and the way out is the bright gate at
  (888, 140): right, then up. 69 to 72: the boss (object `$1060`, 20 health) flees from room to room: `tools/boss.py` with all of them in `FOE`.
- Gratis (58, 52, 57, 59): a maze of large rooms joined by gates in the shape of stone faces; walk into them. 58 to 52 to 57 (gate at (1060, 1050) of 52), up
  the long shaft at the right to the gate at (1240, 920), back in 58 up the slopes to the hall at the top left. There a guard with 16 health (object
  `$1600`: `AREA=60,290,340,520 FOE="58:1600" tools/boss.py gratis`). When he has quite vanished (about 5 seconds), crouch and jump on the
  wooden plank in the floor drops him through; left gate, along the hall at the top, right gate: room 59
  (moving spikes, pillars). 60: the wizard (object `$1090`, 20 health), beaten by `tools/boss.py` in two rounds.
- Stormrook (61, 62, 88, 63, 64): 61: the wall; at its end the snail of Benefic (object `$1540`, 16 health). 62: the castle, 2048 x 1536 dots, one way
  through it: `GUIDE="62:480,1450;620,1430;690,1370;640,1310;530,1260;570,1190;690,1130;640,1060;530,1010;450,960;300,940;140,890;160,810;160,690;160,620;
  270,610;400,600;530,550;680,540;810,550;880,700;880,1000;880,1300;900,1430;1000,1420;1060,1380"` (one line), then the werebeast of Gratis (`$1690`,
  `AREA=1030,1160,1330,1420`). 88: the same castle to the right of him, up and over the stairs with spikes, up the tower, out at the top right. 63: roofs with moving platforms.
  64: the dragon (`$10f0`, 20 health).
- Tower of Souls (73, 89, 74 to 80): it shows on the map only after a visit to Humbleton at (535, 834) (`FIRST` in `tools/stages.py`). 73: the cellar with the first
  teleporter. 89: the tower, 1536 x 2304 dots, up the wings and across the gears; near the top five ropes with cars, for which `tools/hops.py` was
  written (the pillar in the middle pushes him off the third car, a skull off the fourth). Teleporters work only on the exact dot (x 464 in the boss
  rooms). 74 to 79: six bosses, each object `$1060` with 20 health; 80: the tower's own boss (`$1090`, 20 health), about 2.5 minutes of `tools/boss.py`.
- Deatheim (81 to 87): after the Tower it lies in the middle of the ocean at (495, 610), place 14, with no sign on the map's edge. 81: the angel speaks twice; B
  turns the page. 82: `$10c0`. 83: Tanzra, `$1060`: with full health the sword sends out a flash that reaches him (`SLASH=0.6 tools/boss.py`). 84:
  `$1090`. 85: a blue spirit `$1090` and, out of him, a winged demon `$10c0`. 86: the boss of the ice palace, `$1060`; then he must wait about 7 seconds.
  87: the boss of the Tower, `$10c0`; the angel's last words; Tanzra's true form `$10f0`, 30 health. Then the ending (room 5) and the best players (3).
- Some rocks in Almetha's third room (45) crumble once he has stood on them. When a search stands still there, all its places may be from after that:
  throw out the later places of the room and go in again.
- A way must hold from power-on: after a loaded state on the map the background loading ends some refreshes off, and with it the random
  numbers. `tools/playthrough.py` therefore starts each stage from an unbroken run (one minute).
- After a change of God mode, places found before it may not hold: `tools/recheck.py STAGE` throws them out (7 minutes for 5,000 places).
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
- Before Modero the map's spin is a few steps apart again (81451 to 81871). Before Demon's Cave it is not, before Death Field again (127314 to 127794).
- In many pictures of the lift and of the last bosses the hero is missing: he blinks after a hit, and pictures 60 steps apart
  always catch the same phase. Snes9x shows the same.

# Widescreen

User's rule (2026-12-30, relayed by the WSL Director): SNES games get widescreen where possible, as in Soul Blazer,
Illusion of Gaia and Terranigma: a real wider view, not stretched, as an option, the original shape still available.

**From v0.21.0 on: two shapes, 4:3 and 16:9** (the user, 2027-01-01: "16:9 as far as widescreens support goes"; "Gives us a 4:3 targer and a 16:9 target"; of the Steam Deck: "That means 720p on
steam deck with small black bars but its ok"). AUTO takes the one that leaves less of the screen empty (border 1.54:1). This replaces 16:10 and the 21:9 of the rules below wherever they name it: what
is kept beside a phone's upright picture reaches as far as a 16:9 picture. An older setting of 16:10 becomes 16:9.

**State (2026-12-31): in build 17, an option on the WIDESCREEN page of the settings menu** (AUTO, 4:3, 16:9, 16:10). A new installation starts with
AUTO (the user, 2026-12-31: "Auto for all of them"); a chosen shape is kept. The code is `port/src/widescreen.c`.

The whole game was played at 16:9 (342 columns) from power-on to the list of the best players, by script, God mode on
(`tools/wide_whole.py`), and again at 16:10 (308
columns) after the changes below: the game's timing was the same as in the original shape in all 413,689 frames, both times. All 14 stages were
also compared from saved points, 2,400 game frames each (`tools/wide_stages.py`): timing, game memory and the middle 256
columns the same. Sheets of 4,597 pictures were made; 457 of them, from every room (the pictures with the
strongest line at the old edge, the emptiest sides, and five spread evenly), were looked at; the world map, which stays 4:3, only in part.

Seen there and put right:

| Where | What | Now |
|---|---|---|
| Death Field | dark rectangles: leftovers in the room's map of the far background | a map one screen wide repeats by itself |
| Almetha | the wide view dropped out while the ground shook | a camera left of 0 is read as such |
| Death Heim, scene texts | words appeared twice | rows with words stay in the middle, mist and water go on |
| Benefic, the pond | a piece of water missing at the sides | the same rule by map, not by content |
| The opening scene | the mist stopped at the old edges in the top 48 lines | only the map with the numbers is held back there; seen |
| Every stage, an enemy of several pieces crossing the old edge (the user, 2026-12-31: "When mobs activate on stage 1 goblins their hands flash") | hands, legs, flames gone for some pictures: the body was the game's sprite, the rest ours and always behind it | all pieces beyond the old edge are ours, in the game's order: by height, then the later object, then the first piece; build 18 |
| Last fight of the Palace (rooms 69 and 70), Death Heim (86, 87) | the Earth and the last enemy's body are one picture of 256 dots, cut off at the old edge | the original shape in these four rooms; seen |

**The ends of a room** (user, 2026-12-31: "with anchoring on the left and right side"): the view stops against the room's edge and the
whole extra width goes to the other side, so no side is black there. The numbers and words of layer 3 stay in the middle of the screen:
they are one drawn piece around the clock. Only the view slides; the game's own camera, and so the game, is the same. For tests,
`AR2_WIDE_CENTRE=1` keeps the original 256 columns in the middle. Checked in the last rooms of the Palace and in Death Heim (669 pictures,
60 at a left end, 58 at a right end): timing, memory and the shared part of the picture the same.

**Held upright, a phone always shows 4:3** (the user, 2026-12-31: it "shouldn't allow widescreen"), whatever shape is chosen: a wide picture
would only be less high there. Turned sideways, the chosen shape is back. From the build after 17. Tested on this PC with `test_shapes.py`, every shape, in play and with the menu open; not yet on Android.

What stays as it is: rooms one screen wide keep both sides black (the bosses of Industen and others). World map, title, password page and
texts keep the original shape.

Also checked on 2026-12-31:

| What | How | Result |
|---|---|---|
| all 14 stages at 16:9 with the sliding view | `wide_stages.py 2 2400` | same timing, memory and shared picture; left ends, right ends and middles looked at |
| the whole game at 16:10 | `wide_whole.py 3` | in all 4,597 pictures no empty side except in the rooms named above; about 200 looked at |
| 4:3 in build 17 against build 16 | `AR2_EXE=build16 wide_stages.py 1 1500` | every picture and the memory the same in all 14 stages |
| every choice of SHAPE on four sizes of screen, in play and with the menu open | `test_shapes.py` | the right width against height. Changed while the menu is open, the paused picture takes the shape at once; new sides stay black until the menu closes |
| reduced flashing at 16:9 | `AR2_ASPECT=2 test_flashing.sh` | the cut to black before the stage: 2 jumps of brightness without it, none with it |
| loading states of other places | `AR2_ASPECT=2 test_state_jumps.py` | every state looks the same after any other |
| speed | 5,000 pictures of Death Field on this PC | 10 % more time than 4:3 |

Proportions: the dots keep the console's shape (7:6), so 342 columns are 16:9; there are no square dots, and so no choice for them.

Seen by the maintainer on a phone (build 18: "Everything fine with goblin hands and widescreen sound"). Not yet on a real Steam Deck.

## The edges the game goes by (v0.21.0, begun 2027-01-01)

The user, 2027-01-01, for all recomps: where sprites and enemies enter, leave and act must follow the shape that is shown, switching live. Up to v0.20.0 the game went by the
original 256 columns in every shape (see "Fairness" below): enemies at the sides stood still.

| Part | How | State |
|---|---|---|
| wake, be drawn, hit and be hit, be taken away | the two comparisons of the game's loop (`80:97AC`, `80:97C1`) get the shown sides | written |
| set down beside the picture | `83:828B`, `83:8299`: camera + 272, - 16. Probably the insects that "repeat sometimes on the edges" | written |
| turn round near the edge | `83:C61E`, `83:C62C` | written |
| set down anywhere across the picture | nine places that add a number from 0 to 255 to the camera: spread over the shown width | written |
| left as it is | camera + 128 (`82:946D`, `82:9506`), + 208 (`82:A739`), + 96 to 159 (`83:CF84`, `83:CFC0`): places inside the picture | to be looked at |

**The rule (the user, 2027-01-01):** "La mecánica debe funcionar en base de 4.3, pero debe de contener la información visual de 21.9 por si se gira el teléfono"; "que se mantenga el estado de
memoria siempre en relación widescreen [...] solo la mecánica cambia si giras el teléfono, pero la información existe fuera y se debe reflejar con los cambios de teléfono."
So two pairs of edges: those of the shown picture decide who wakes, is drawn, hits and is hit; those of a 16:9 picture (21:9 at first), in every shape, decide what the game may delete or send back to its start
(one place in the loop, `80:983D`, and 65 in the scripts: 30 of them added after the turning test lost an insect of Industen by `82:EC89`; where a script only waits or does not attack outside, it stays so). Only SHAPE 4:3 ORIGINAL is as on the console throughout. An enemy that has not woken yet sleeps on beside an upright picture, and wakes
when the picture is turned or reaches it. Upright stays 4:3.

**For phones only** (the user, later the same day: "the switch aspect ratio rule just applies to Android builds [...] Only the phone can do an instant switch"): on Windows and the Steam Deck the
edges of the chosen shape count for everything, and nothing is kept beyond them. If the switching proves too fragile, phones get landscape only (their proposal).

**Refined the same day:** "tienen que existir en 21.9 como base [...] únicamente respetar lo que es visible en la pantalla [...] no deben de poder atacar si estás en 4.3, pero deben de activarse
inmediatamente en cuanto giras a 21.9 si es que estaban en pantalla." So what has been in the picture and is beside it now goes on, out to the sides of a 16:9 picture: a shot flies on, a creature walks on, as most do on the console as well; nothing hidden hits or is hit, and
what a hidden one sets down is gone at once. One mark a creature, in a byte of its record the game never names (`$7F:202E`). Fewer than 12 free places for objects: the console's rule.
Tried and taken out again: letting hidden creatures fall asleep. The 20 places where the game sends one back to its start were not reached once in 33,600 steps (`tools/turn_all.py`: 14 stages,
the picture turned every 120 steps), so it could not be tested, and was not needed.

Shown later the same day, with two shapes and 65 places in the scripts: turned and back 10 times in each of the 14 stages, 967 awake creatures, none lost (again in four stages after the change to two
shapes); turned every 120 steps before all 48 boss fights, no standstill; 2,400 steps from the start of each stage at 16:9: with `AR2_WIDE_RULES=0` the same game and middle as 4:3, with the new edges
every run ends as it should, about 620 pictures looked at. NOT done: the whole game played to the end with the new edges (enemies wake earlier, so the recorded buttons no longer fit), a real phone.

Shown on 2027-01-01 (Linux): 4:3 in all 14 stages, 1,000 steps each, byte for byte and dot for dot as v0.20.0; wide with `AR2_WIDE_RULES=0` the same game and middle as 4:3. Stage 1, 700 steps
(`tools/test_turn.py`): turned and back at once five times, 22 awake creatures, none lost; narrow for long: settled after 32 steps; the first wide picture has its sprites; with run-ahead the
same memory. The small things that fall from the trees of stage 1 (`82:E76B`: anywhere across the picture at a fixed height) vanish where they touch ground or mushrooms, also in the middle: no fault.

To show before it goes out: 4:3 byte for byte as v0.20.0; `AR2_WIDE_RULES=0` in the wide shape the same as before (drawing unchanged); no creature that appears or vanishes in full view
(`tools/side_births.py`, every stage); run-ahead and rewind the same game; no slowdown; every stage and boss played wide (the recorded whole game does not fit any more once enemies wake
earlier: the routes have to be searched or the stages played in stretches); pictures looked at; the change of shape in the middle of a stage.

## What helps

- snesrecomp's picture part can draw extra columns at both sides, and our menu already has the page (shape 4:3, 16:9,
  16:10, 21:9). Both only wait for the game's part.
- All 14 stage starts use the same picture mode (1). The main layer's tile map is 512 dots wide there.
- **The game keeps a full description of the room**, one word for layer 1 and the next for layer 2: camera `$0538` and
  `$053C`, width in dots `$0550`, columns `$055C` and rows `$0560` in blocks of 16 x 16 dots, address of the map `$0564`
  (`$7E:8000`, `$7E:C000`: one byte a block, row by row) and of the blocks `$056C` (`$7E:2000`, `$7E:2800`: four map words
  each). It gave exactly the tiles drawn in one state of each of the 14 stages (720 of 720).
- `$0588` to `$058C` and `$0590` to `$0594` only hold the camera for the moment, for instance in Industen's hut. They are not
  the room's size.
- The tile map in picture memory is not enough for the sides: it is right for the picture itself and only partly beside it.
- No window is set in any of the states read, so nothing there cuts the picture at 256 dots.

## What is hard

1. **Enemies and objects at the sides.** Solved. The game's loop (`80:9765`) marks objects outside
   the 256 dots and leaves them out; the sprite builder (`80:9ECB`) then leaves out every piece with x + 16 >= `$110`. It
   is the engine of Illusion of Gaia. Instead of widening those tests, our program makes the missing pieces itself, only
   reading the game's memory. The rule was checked against the game's own sprite table: 265 of 265 pieces in 16 states.
2. **Fairness.** Because the game goes on treating them as outside, enemies wake where they always did, and the game
   plays the same in both shapes. The price: an enemy at the side stands still until it reaches the original picture.
   (The Quintet games wake them earlier.) Nothing odd was seen in the first three stages.
3. **Far backgrounds.** Layer 2 moves line by line in most stages (a table changes `$210F`, elsewhere `$210D`) and has a map
   of its own, which repeats. In the saved states it gave the tiles drawn in 13 of 14 stages; beside the picture, picture memory
   held leftovers in Benefic and Gratis. Death Field uses only the
   left 256 dots of its map and repeats them, whatever the camera says (read from two saved states: all 32 columns and every
   row tried come from there). There the map does not fit the picture, the program falls back to picture memory, and that
   repeats the same way: the sides should be right, still to be seen.
4. **Status row** (layer 3, 256 dots wide): stays whole in the middle or goes to the edges.
5. **Boss rooms and scenes** that hold the camera: what is beside them may never have been meant to be seen. Each needs a
   look, and a fallback to the original shape where it is wrong.
6. **World map** (turning and tilted, mode 7, switched in the middle of the picture), title, password page and texts:
   the original shape first; the map perhaps later.

## Steps

1. Layer 1 from the room map, status row in the middle (done).
2. Layer 2 and its line tables (done).
3. Objects at the sides (done). Look for enemies whose tiles are not loaded before they wake (none seen).
4. Bosses, scenes, map, menus: wide or the original shape, room by room.
5. Checks: with 4:3 chosen, pictures and game memory exactly as before. Wide: game memory and the middle 256 columns the
   same as in 4:3, no garbage at the sides on the recorded routes, speed on every platform.
6. After every change that reaches a build (user, 2026-12-30: "Widescreen modes should be color sprite and background tested on
   the edges all the time"): `tools/wide_edges.py` on a wide run, and its sheet of both edges looked at, for colours (fades,
   colour effects), sprites (popping up, cut in half, at the wrong side) and background (leftovers, layers that stop short).
   The test finds lines at the old border: on the run before the mist fix it reported 91 of 215 groups of pictures, after it 6
   of 45 in Industen. Those 6 are no fault: a gap between two trunks of the far background begins at that very column.
7. Scrolling, frame by frame (user, same day: "Scrolling has issues kn this 16:10 ?square pixel mode iodate all"):
   `tools/wide_scroll.py`. In 34,992 wide frames of the first three stages, in all four directions: no dropout, no side that
   jumps, no camera jump except at the start of a room. Open: 16:10 and each pixel shape; how the finished picture is enlarged
   (step 3b of `PLAN.md`). `tools/test_wide.sh` runs three of the checks in one go; all stages: `tools/wide_stages.py`.
8. Before a release (user, 2026-12-30, after seeing faults in another recomp): the wide picture with both pixel shapes (4:3
   television and square) and with each option on and off (reduced flashing, God mode), looking at the pictures. Our menu has no
   square pixels today; the width rule in `Widescreen_PrepareFrame` stops at 342 columns, but 16:9 with square pixels needs 398.

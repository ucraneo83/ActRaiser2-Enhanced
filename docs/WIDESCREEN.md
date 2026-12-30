# Widescreen

User's rule (2026-12-30, relayed by the WSL Director): SNES games get widescreen where possible, as in Soul Blazer,
Illusion of Gaia and Terranigma: a real wider view, not stretched, as an option, the original shape still available.

**State (2026-12-30): works in a test build, not in a release yet.** Builds up to 9 show the original picture only. The code
is `port/src/widescreen.c`, behind the build option `AR2_WIDESCREEN` (off); `tools/build_packages.sh wide` makes a Linux
program with it.

Checked with `tools/wide_check.py`, which plays the recorded route once more at 16:9 (342 columns) and compares with the
run in the original shape, God mode on: Industen, Benefic and Tortoise Island up to its second room (game frame 43,000):

| Compared | Result |
|---|---|
| timing, frame by frame | the same, 46,754 frames |
| game memory, every 500 game frames | the same at all 85 places |
| middle 256 columns | the same to the dot in all 780 pictures |
| the sides, looked at on sheets of every third to ninth picture | map, far background, enemies, bosses and shots go on to the edges in the right place |

Seen and put right: the mist of layer 3 ended at the original edges. After that only Industen was looked at again, to game
frame 9,000; the water lines of Tortoise Island are the same case and are still to be seen.

Not done yet: the rest of Tortoise Island and the other stages; 16:10 on the Steam Deck; speed; the menu page; reduced
flashing in the wide shape; loading a state. A side stays black where the room ends, and the boss of Industen's room is one
screen wide, so both sides are black there. World map, title and password page keep the original shape.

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

1. Layer 1 from the room map, status row in the middle (done for three stages).
2. Layer 2 and its line tables (done for three stages).
3. Objects at the sides (written). Look for enemies whose tiles are not loaded before they wake.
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
   (step 3b of `PLAN.md`). `tools/test_wide.sh` runs all the wide checks in one go, for every build that has the wide picture.
8. Before a release (user, 2026-12-30, after seeing faults in another recomp): the wide picture with both pixel shapes (4:3
   television and square) and with each option on and off (reduced flashing, God mode), looking at the pictures. Our menu has no
   square pixels today; the width rule in `Widescreen_PrepareFrame` stops at 342 columns, but 16:9 with square pixels needs 398.

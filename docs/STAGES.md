# Every stage entered (2026-12-29, build 1, WSL Director ticket 2026-12-29-117)

`tools/stages.py` enters each stage in the Snes9x core with buttons only (title, password, world map, landing), then
walks, jumps and strikes for a minute (3,600 frames) by a fixed random pattern, and writes the buttons. The same
buttons were then played in our Steam Deck program on this PC, without a window.

All 14 ran to the end in our build: no crash, no interpreter step-cap stop, no picture fault seen on the contact sheet
(pictures every 150 to 200 frames). Eight were then compared with Snes9x dot by dot, see "Pictures".

| Stage | Place on the map (x, y) | Frames per second | Mean / 99 % / longest frame, ms | Slowest second, ms a frame |
|---|---|---|---|---|
| Industen | 700, 364 | 157 | not logged | not logged |
| Benefic | 740, 268 | 147 | 7.3 / 13.7 / 29.1 | 11.5 |
| Altheria | 540, 330 | 170 | 5.8 / 10.8 / 31.6 | 8.4 |
| Modero | 755, 554 | 170 | 5.8 / 10.7 / 16.0 | 8.3 |
| Tortoise Island | 425, 348 | 153 | 7.9 / 13.8 / 31.1 | 11.6 |
| Demon's Cave | 805, 500 | 159 | 6.2 / 11.6 / 19.3 | 8.7 |
| Death Field | 220, 308 | 155 | 6.4 / 11.3 / 20.2 | 9.0 |
| Almetha | 310, 244 | 158 | 6.3 / 11.4 / 17.3 | 8.6 |
| Palace (ice) | 105, 508 | 137, repeated 156 | 6.3 / 11.7 / 73.1 (repeat) | 9.5 (repeat) |
| Palace (second visit) | 105, 508 | 159 | 6.2 / 11.2 / 22.8 | 9.1 |
| Gratis | 300, 756 | 159 | 6.2 / 11.1 / 18.9 | 8.2 |
| Stormrook | 230, 684 | 172 | 5.7 / 10.7 / 14.1 | 8.1 |
| Tower of Souls | 530, 804 | 152 | 6.5 / 12.6 / 27.8 | 11.4 |
| Death Heim | starts by itself | 147 | 5.7 / 10.5 / 14.4 | 7.9 |

A frame has 16.6 ms. Benefic, Tortoise Island, the ice Palace and Death Heim were timed in a second run. The first run of
the ice Palace had one slow second (17.1 ms) on the world map; it did not come back in the repeat, so it was probably
another program on the PC. The Steam Deck is not measured.

What this does not show: only the first screens of each stage, few enemies, and no bosses.

## Flashes

`tools/find_flashes.py` on the same 14 walks (Snes9x pictures): the changes it reports in Altheria (up to 6 in a second)
and Tortoise Island were looked at and are scrolling past bright floors, not flashes. The others have at most 2 in a second and
were not looked at one by one. Magic cast standing, crouching, running, jumping, flying, diving and looking up in
Stormrook: no large change of the picture.

The whole game by script, from the first stage to the best players, bosses and stage ends included (2026-12-31, `tools/flashes_whole.py`: every
picture of 14 stages through the build's own filter): one real flash. **The last enemy (room 87) turns white at every hit**, a large white shape three times a
second as long as he is struck: 6 changes of brightness in a second, the most WCAG 2.3.1 allows. With the option 1 to 4 changes, at MAXIMUM 2. At fast forward (build 19) the same
hits come 8 to 9 changes a second without the option, more than WCAG allows, and at most 4 with it (`EVERY=2 FIGHT=367600 tools/flashes_whole.py`). The
other busy moments were looked at (ten sheets, the ones with most changes): the map coming closer before a stage (Stormrook: 9 changes in its last half second, not
softened by the option, because the picture as a whole stays as bright) and scrolling past bright floors and ice.

## Pictures

`tools/picture_compare.py`: a picture of our build every 60 frames, from power-on, against the best match among the Snes9x
pictures up to 12 frames before and after. "Same" means that no dot has a colour channel more than 12 of 255 apart
(the two programs turn the console's 32 shades into 256 slightly differently).

| Route | Pictures | Same | Under 1 % of dots differ |
|---|---|---|---|
| Stormrook | 171 | 122 | 129 |
| Death Heim | 133 | 129 | 132 |
| Tower of Souls | 166 | 139 | 149 |
| Almetha | 166 | 100 | 110 |
| Palace (ice) | 172 | 108 | 127 |
| Benefic | 161 | 103 | 103 |
| Demon's Cave | 162 | 106 | 107 |
| Tortoise Island | 166 | 144 | 149 |

Before play begins (logo, opening, title, password, map, landing) no picture differs by more than 1 %, except in Almetha,
where the lava cracks in the clouds glow one colour step apart just after the landing (up to 2.1 %).
In play the two games drift apart by a frame or more (they lag at different moments), and then hero, enemies or scrolling
stand elsewhere. 21 of the differing pairs were looked at: same scenery, figures and colours, no drawing fault. In Tortoise
Island and the ice Palace only the moving background layer is a step further in one of the two. Not looked at: the other
differing pairs. Not compared: Industen, Altheria, Modero, Death Field, the second Palace, Gratis.

## Exact comparison on the game's own frame count

`tools/gf_compare.py`: the buttons are tied to the game's counter at `$30` in both programs, so slowdown in one does not
shift them. Memory every 200 game frames, a picture about every 60.

| Route | Same pictures | Then |
|---|---|---|
| Demon's Cave | **all, to the end** (8,439 game frames, the last 3,600 or so of them play) | - |
| Death Field | to game frame 6,100, and again from 7,780 (after a lost life) to the end at 8,773 | apart in between |
| Industen (stage 1) | to game frame 4,976 | apart to the end at 6,751 |

While the pictures are the same, all of the work memory is the same too (hero, enemies, health, clock, score), except
for `$0148-$01CD`, old contents of the stack. So in these stretches damage, movement and enemies behave as in Snes9x.
Industen and Death Field drift apart in slowdown. In Industen the first change after the last equal check is a press of B at 4,961, one
frame before a slow one, and the jump then starts a step apart. Most likely the pad is read at another moment inside a
slow frame; this was not proven. How long the two slow down in the same scene is close, not equal (6/7, 41/44, 98/98 extra
frames per 500 while still close together).

## Sound

`tools/sound_compare.py`: Snes9x against our build on the same buttons, in pieces of five seconds, on six routes from
power-on (Stormrook, Death Heim, Tower of Souls, Demon's Cave, Almetha, ice Palace; 130 to 170 seconds each). Loudness is
mostly within 0.3 dB and at most 1.1 dB apart, the spectra agree to 0.98 or better in all but one piece (Demon's Cave
at 35 s, 0.93, a quiet passage), and the two stay within 6 frames of each other. The first sound (Enix logo) is 0.9 dB
quieter in ours on every route. Where play has drifted apart the loudness curves agree less, as effects fall at other
moments. Measured by script.

## Save states

`tools/test_states.sh`: state saved in the middle of play, loaded in a new process with the same buttons; every picture
the same as in the unbroken run: Death Heim 600 of 600, Death Field 900 of 900. Sound was not compared.

## For later tests

- Password screen: 6 letters a row (BCDFGH, JKLMNP, QRSTVW, XYZ!.), A or B enters, X or Y deletes, START ends.
- Work RAM: palace on the map `$46`/`$48` (16 bit), place below it `$0971` (0 none), stage timer `$094D` (BCD), the
  game's frame counter `$30` (16 bit; stands still while loading and in slowdown).
- Magic: hold attack about 100 frames until the figure glows, then let go.
- The password a public guide gives for Modero (Normal) is refused; its Easy one works.
- The game slows down in the crowded forest of stage 1 in Snes9x and in our build. Pads are still read in those frames,
  so the framework's `joypad` clock does not keep the two in step; `tools/gf_compare.py` needs the clock `ram:30`.

## Bosses with God mode off (2026-12-31)

`STEADY=1 python3 tools/bosses_off.py states START` keeps a state of both programs before every fight, `check` plays the fights from there with God mode
off, in Snes9x and in our build on the same buttons. All 48 stretches (every enemy with 8 health or more, all stage bosses, the six of the Tower, Death Heim):
140,675 game frames, the hero hit 460 times, 66 lives lost, 5 times game over. Memory the same at 5,572 of 5,587 places; pictures (one in 30) the same in
all 4,717 pairs (under 0.05 % of the dots off by more than the rounding of colours). That the comparison can fail was tried: against the picture before, 4,533 pairs differ.

After the last life the angel says "You have been defeated." and waits for B. Followed for 2,600 game frames in Industen, Almetha and Stormrook: map, loading and
the stage from its start with 3 lives are the same; in Almetha the turning map is a step apart while the stage loads (see `PLAYTHROUGH.md`), the stage itself is the same again.

## Sound of all stage starts and fights (2026-12-31)

`tools/sound_bosses.py`, God mode off, up to 2,400 game frames from each of the 14 stage starts and 48 fights, both programs on the same buttons: 474 pieces of 5 seconds.
In 473 the loudness is within 0.5 dB and the 24 bands of the sound within 1.4 dB on average. The one left is no missing sound: in Death Heim a sound begins 0.05 seconds later in our
recording and so falls behind the edge of the piece. Two stages (Demon's Cave, Death Field) were also recorded in one go with God mode on: both programs keep the same pace, ours mostly
up to 0.1 seconds later, now and then more, because the music starts when the loading has ended. Measured by script.

# Every stage entered (2026-12-29, build 1, WSL Director ticket 2026-12-29-117)

`tools/stages.py` enters each stage in the Snes9x core with buttons only (title, password, world map, landing), then
walks, jumps and strikes for a minute (3,600 frames) by a fixed random pattern, and writes the buttons. The same
buttons were then played in our Steam Deck program on this PC, without a window.

All 14 ran to the end in our build: no crash, no interpreter step-cap stop, no picture fault seen on the contact sheet
(pictures every 150 to 200 frames; not yet compared dot by dot).

| Stage | Place on the map (x, y) | Frames per second | Mean / 99 % / longest frame, ms | Slowest second, ms a frame |
|---|---|---|---|---|
| Industen | 700, 364 | 157 | not logged | not logged |
| Benefic | 740, 268 | 147 | not logged | not logged |
| Altheria | 540, 330 | 170 | 5.8 / 10.8 / 31.6 | 8.4 |
| Modero | 755, 554 | 170 | 5.8 / 10.7 / 16.0 | 8.3 |
| Tortoise Island | 425, 348 | 153 | not logged | not logged |
| Demon's Cave | 805, 500 | 159 | 6.2 / 11.6 / 19.3 | 8.7 |
| Death Field | 220, 308 | 155 | 6.4 / 11.3 / 20.2 | 9.0 |
| Almetha | 310, 244 | 158 | 6.3 / 11.4 / 17.3 | 8.6 |
| Palace (ice) | 105, 508 | 137 | 7.2 / 22.7 / 43.8 | 17.1, on the map |
| Palace (second visit) | 105, 508 | 159 | 6.2 / 11.2 / 22.8 | 9.1 |
| Gratis | 300, 756 | 159 | 6.2 / 11.1 / 18.9 | 8.2 |
| Stormrook | 230, 684 | 172 | 5.7 / 10.7 / 14.1 | 8.1 |
| Tower of Souls | 530, 804 | 152 | 6.5 / 12.6 / 27.8 | 11.4 |
| Death Heim | starts by itself | 147 | not logged | not logged |

A frame has 16.6 ms. The slow second of the ice Palace fell on the world map, where the other 13 runs of the same map were
fast, and that run also lost processor time: probably another program on the PC, not checked. The Steam Deck is
not measured.

What this does not show: only the first screens of each stage, few enemies, no bosses, no sound comparison.

## Flashes

`tools/find_flashes.py` on the same 14 walks (Snes9x pictures): the changes it reports in Altheria (up to 6 in a second)
and Tortoise Island were looked at and are scrolling past bright floors, not flashes. The others have at most 2 in a second and
were not looked at one by one. Magic cast standing, crouching, running, jumping, flying, diving and looking up in
Stormrook: no large change of the picture. Bosses and stage ends are not measured.

## Sound

`tools/sound_compare.py storm`: title, map and Stormrook, 170 seconds, Snes9x against our build on the same buttons.
In 32 of the 33 five-second pieces with sound the loudness is within 0.9 dB (mostly 0.1 to 0.2), the spectrum agrees to
0.99 or better, and ours is 1 to 3 frames later (once 2 earlier). The last piece agrees less (0.8 dB quieter, curve 0.34): the two runs had
probably drifted apart in play by then; not checked. Nobody has listened to it yet.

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

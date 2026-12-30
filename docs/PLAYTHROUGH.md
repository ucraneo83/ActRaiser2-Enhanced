# The whole game by script (step 7 of `PLAN.md`)

| Stage | Snes9x core | Our build, same buttons | Date |
|---|---|---|---|
| Industen | beaten, buttons only, no God mode, no life lost; ends with 1 health | beaten; apart from Snes9x in the slowdown of the forest (game frames 5,293 to about 6,100), after that every compared picture the same, to the map (12,942 game frames) | 2026-12-29 |
| Benefic | snail boss reached with 2 of 20 health, not beaten | - | 2026-12-29 |

Stage 1 was done in a cloud session. From here on the runs use God mode (user's rule), as the test is mechanical: go
through everything and look at the pictures. "The same": no compared picture (about one every 60 game frames) has a
dot more than 12 of 255 apart, as in `STAGES.md`.

## How it works

- `tools/fastcore.c`, `tools/fast.py`: the Snes9x core without pictures and sound, about 3,000 frames a second. Build
  the first with the command in its second line.
- `tools/explore.py`: finds ways through a stage by itself, with buttons only.
- `tools/playthrough.py`: plays the stages in turn and keeps `pt_STAGE.s9x` in `~/ar2-recomp/ref`. The archive of a search is
  kept in `x_STAGE.pkl` and taken up again after a stop.
- `routes/playthrough.txt`: the buttons so far, from power-on. `tools/route.py import FILE NAME` turns them back into a state,
  `tools/gf_compare.py NAME` plays them in our build.

To go on from the routes: import `playthrough.txt` as `industen1` and `to_benefic_start.txt` as `benefic0`; copy
`benefic0_walk.s9x` and its `.json` to `pt_benefic_in.*`, `industen1_walk.*` to `pt_industen.*`; write `industen` into
`pt_last`; then `LIMIT=3400 WORKERS=2 python3 tools/playthrough.py benefic`.

## Learned about the game

- `$0953` health of the enemy last hit, `$0955` its maximum (8 and more: mid-boss or boss); `$051A` = 10 on the map.
- A jump goes 48 dots high from standing, 80 after a run. The wings sink about 1:1 to the side; Up only slows them.
- Benefic: up the ledges on the right to the high leaf, back left along the high ledges, then a snake as mid-boss at
  about (900, 180) with 16 health. Second room (`$051A` = 23): the slope up to the right; the stage boss is a giant snail
  at about (1350, 150) with 20 health, whose head comes out only now and then; no hit on it has counted yet.
- Slowdown: the main loop (`C0:8080`) waits for the screen refresh by polling `$4210`, and `$30` counts refresh
  interrupts, not steps of play. If a slow step ends just at the refresh, the interrupt can run twice for one step.
  Whether it does depends on a few processor cycles, so two programs can come apart by one step there. Read from the
  code, not measured.

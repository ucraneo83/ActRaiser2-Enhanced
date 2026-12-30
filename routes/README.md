# Button routes of the scripted playthrough

One line a step: frames, then the buttons held (`-` for none), from power-on in the Snes9x core (`tools/ref.py`). They hold buttons
only, no game data. `playthrough.txt` always reaches as far as the playthrough does. To use it on another PC:

    python3 tools/route.py import routes/playthrough.txt NAME     # makes NAME_walk.s9x, for gf_compare.py NAME

Found with God mode and with one interrupt a step: set `GOD=1 STEADY=1` for both commands (`docs/PLAYTHROUGH.md`).

`god_rescue.txt` is for `tools/test_god_rescue.py`: God mode puts the hero back twice in the fight against the snail of Benefic.

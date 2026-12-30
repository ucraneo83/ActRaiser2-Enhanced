# Button routes of the scripted playthrough

One line a step: frames, then the buttons held (`-` for none), from power-on in the Snes9x core (`tools/ref.py`). They hold buttons
only, no game data. `playthrough.txt` always reaches as far as the playthrough does. To use it on another PC:

    python3 tools/route.py import routes/playthrough.txt NAME     # makes NAME_walk.s9x, for gf_compare.py NAME

`to_benefic_start.txt`: the same up to the first frame of play in Benefic (not beaten yet).

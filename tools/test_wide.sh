#!/bin/bash
# The wide picture, for every build that has it (user, 2026-12-30). Run in WSL; needs a ticket (about 2 minutes for 10,000 game frames).
#   bash test_wide.sh ROUTE LAST_GAME_FRAME SHEET.png     (first: STEADY=1 GOD=1 python3 tools/gf_compare.py ROUTE)
# 1 same game, same middle as in the original shape   2 scrolling frame by frame   3 both edges; then LOOK AT the sheet and
#   at ~/ar2-recomp/ref/wide_ROUTE/sheet_N.png: colours, sprites, background. A line at the border can be part of the drawing.
T=$(cd "$(dirname "$0")" && pwd); D=$HOME/ar2-recomp/ref/wide_$1; bad=0
cd "$T/.."
STEADY=1 python3 -u tools/wide_check.py "$1" "$2" || { echo "NOT THE SAME GAME OR MIDDLE"; bad=1; }
python3 tools/wide_scroll.py "$D" || { echo "SCROLLING: see above"; bad=1; }
python3 tools/wide_edges.py "$D" "$3" || echo "EDGES: look at the places named above"
exit $bad

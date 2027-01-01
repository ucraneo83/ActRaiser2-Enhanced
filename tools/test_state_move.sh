#!/bin/bash
# Save states between the systems: do they load elsewhere, and does the game go on the same there? WSL, half a minute, ticket.
#   1. pwsh -File tools/state_windows.ps1 ... -States LINUX.state[,ANDROID.state] -Out WIN_DIR          (the packed Windows program)
#   2. bash test_state_move.sh LINUX_PROGRAM WIN_DIR NEW_DIR
# Every state loaded on Windows is loaded on Linux too, and both play 300 pictures without a button: same memory, same pictures. The state Windows wrote on the way
# is then loaded on Linux and compared with the one Linux wrote. That both programs could be wrong in the same way is not seen: tools/bosses_off.py is for that.
L=$(realpath "$1") I=$(realpath "$2") O=$(realpath -m "$3"); mkdir "$O" || exit 1; R=$HOME/ar2-recomp/ActRaiser2.sfc BAD=0
one() { # NAME STATE
  local o=$O/$1; mkdir -p "$o/data"; printf 'aspect=1\ngodmode=0\n' > "$o/data/menu.ini"; printf '[Graphics]\nOutputMethod = SDL-Software\n' > "$o/data/config.ini"
  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy AR2_TEST_STEADY=1 SNESRECOMP_RAM_SAVE="$o:200" SNESRECOMP_STATE_SAVE="$o:250" SNESRECOMP_INPUT_CLOCK=ram:30 SNESRECOMP_GAME_FRAME_START=1 SNESRECOMP_INPUT_CLOCK_LOG="$o/clock.txt" \
    nice -n 19 "$L" --rom "$R" --no-launcher --unpaced --data-dir "$o/data" --config "$o/data/config.ini" --load-state "$2" --exit-at-frame 300 --capture-out "$o" --capture-size 256x224 --capture-every 50 > "$o/run.log" 2>&1 || echo "$1: exit $?"; }
same() { # WHAT A B
  python3 - "$@" <<'P' || BAD=1
import sys, glob, numpy as np
from PIL import Image
n, a, b = sys.argv[1:]
try: x, y = (np.fromfile(glob.glob(d + '/wram_*.bin')[0], 'u1') for d in (a, b))
except IndexError: print(n, 'NOT LOADED'); sys.exit(1)
d = np.where(x != y)[0]; d = d[(d >= 0x200) & ~((d >= 0x1f00) & (d < 0x2000))]
f, g = (sorted(glob.glob(v + '/frame_*.png')) for v in (a, b)); p = [(np.asarray(Image.open(i).convert('RGB')), np.asarray(Image.open(j).convert('RGB'))) for i, j in zip(f, g)]
wrong = sum((u != v).any() for u, v in p); ok = not len(d) and not wrong and len(p) == len(f) == len(g) > 4 and p[-1][0].max() > 60 and (p[0][0] != p[-1][0]).any()
print(n, f'the same memory and {len(p)} pictures' if ok else f'NOT THE SAME: {len(d)} bytes, {wrong} of {len(p)} pictures ({len(f)}, {len(g)})'); sys.exit(not ok)
P
}
for w in "$I"/*/in.state; do w=${w%/in.state}; n=$(basename "$w"); one "$n" "$w/in.state"; same "$n, on Linux and on Windows:" "$O/$n" "$w"
  s=$(ls "$w"/state_*.state "$O/$n"/state_*.state | wc -l); [ "$s" = 2 ] || { echo "$n: no state written"; BAD=1; continue; }
  one "$n-win" "$(ls "$w"/state_*.state)" & one "$n-own" "$(ls "$O/$n"/state_*.state)" & wait; same "$n, written again by Windows and by Linux, both on Linux:" "$O/$n-win" "$O/$n-own"; done
[ $BAD = 0 ] && echo "all as wanted"; exit $BAD

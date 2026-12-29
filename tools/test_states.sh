#!/bin/bash
# Does a save state go on exactly as the unbroken game? Run in WSL: bash test_states.sh NAME GAME_FRAME FRAMES
# Plays the route of tools/stages.py on the controller clock, saves a state after GAME_FRAME, loads it in a new
# process with the same buttons and compares every picture. Needs ~/ar2-recomp/our/NAME/clock.txt, the
# SNESRECOMP_INPUT_CLOCK_LOG of an earlier run of the same route on this build (host frame, game frame).
set -e
[ $# -eq 3 ] || { sed -n '2,5p' "$0"; exit 2; }
N=$1; AT=$2; LEN=$3; W=~/ar2-recomp; R=$W/states_$N
EXE=${AR2_EXE:-$W/projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp}
[ ! -e "$R" ] || { echo "exists: $R" >&2; exit 2; }
mkdir -p $R/{a,b}/{cap,data} $R/st
for x in a b; do printf '[Graphics]\nOutputMethod = SDL-Software\n' > $R/$x/data/config.ini; done
run() { d=$1; shift; SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy SNESRECOMP_INPUT_CLOCK=joypad SNESRECOMP_INPUT_CLOCK_LOG=$R/$d/clock.txt \
  nice -n 15 $EXE --rom $W/ActRaiser2.sfc --no-launcher --data-dir $R/$d/data --config $R/$d/data/config.ini \
  --input-script $R/script.txt --capture-out $R/$d/cap --capture-size 256x224 --capture-every 1 --unpaced "$@" > $R/$d/run.log 2>&1; }
python3 - $W/ref/$N.txt $W/our/$N/clock.txt > $R/script.txt <<'P'
import sys
c = {int(h): int(g) for h, g in (l.split() for l in open(sys.argv[2]))}
for l in open(sys.argv[1]):
    f, b = l.split()
    if int(f) + 1 in c or int(f) in c:
        print(c.get(max(int(f), 1)), b)
P
host=$(awk -v a=$((AT + 1)) '$2 == a {print $1; exit}' $W/our/$N/clock.txt)
SNESRECOMP_STATE_SAVE=$R/st:$AT run a --capture-from $host --capture-to $((host + LEN)) --exit-at-frame $((host + LEN + 5))
ls -la $R/st
SNESRECOMP_GAME_FRAME_START=$AT run b --load-state "$(ls $R/st/* | head -1)" --exit-at-frame $LEN
python3 - $R $AT <<'P'
import glob, hashlib, sys
from PIL import Image
R, at = sys.argv[1], int(sys.argv[2])
H = lambda p: hashlib.md5(Image.open(p).convert('RGB').tobytes()).hexdigest()
C = lambda d: {int(h): int(g) for h, g in (l.split() for l in open(f'{R}/{d}/clock.txt'))}
F = lambda d: [(int(p[-10:-4]), H(p)) for p in sorted(glob.glob(f'{R}/{d}/cap/*.png'))]
a, b = F('a'), F('b')
print('frames', len(a), len(b), 'game frames from', C('a').get(a[0][0]), C('b').get(b[0][0]))
hb = [h for _, h in b]
best = max(((sum(x == y for x, y in zip([h for _, h in a][s:] if s >= 0 else [h for _, h in a],
     hb if s >= 0 else hb[-s:])), s) for s in range(-120, 400)))
n = min(len(a) - max(best[1], 0), len(b) - max(-best[1], 0))
print(f'same pictures: {best[0]} of {n}, shift {best[1]}, different pictures in run: {len(set(hb))}')
P

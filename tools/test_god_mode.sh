#!/bin/bash
# God mode in our build, on routes of tools/stages.py: off must equal another build, on must lose no life. WSL:
#   bash test_god_mode.sh NEW_DIR NAME ...    (off: only the first NAME, against REF/NAME/cap of an older build,
#   pictures every 60 frames at 256x224 with IgnoreAspectRatio = 1)
set -e
R=$1; shift; W=~/ar2-recomp; REF=${REF:-$W/our}
EXE=${AR2_EXE:-$W/projects/Actraiser2SNESRecomp/build-deck/Actraiser2SNESRecomp}
[ -n "$1" ] && [ ! -e "$R" ] || { sed -n '2,5p' "$0"; exit 2; }
run() { # NAME on|off
  d=$R/$1_$2; mkdir -p $d/cap $d/data $d/ram; echo aspect=1 > $d/data/menu.ini; [ $2 = off ] || echo godmode=1 >> $d/data/menu.ini
  printf '[Graphics]\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n' > $d/data/config.ini
  end=$(( $(tail -1 $W/ref/$1.txt | cut -d' ' -f1) + 60 ))
  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy SNESRECOMP_RAM_SAVE=$d/ram:$(seq -s, 100 100 $end) \
    nice -n 15 $EXE --rom $W/ActRaiser2.sfc --no-launcher --data-dir $d/data --config $d/data/config.ini --input-script $W/ref/$1.txt \
    --capture-out $d/cap --capture-size 256x224 --capture-every 60 --exit-at-frame $end --unpaced > $d/run.log 2>&1; }
for n in "$@"; do
  run $n on
  python3 - $R/${n}_on/ram $n <<'P'
import glob, sys
r = [open(p, 'rb').read() for p in sorted(glob.glob(sys.argv[1] + '/wram_*.bin'))]
r = [m for m in r if m[0x91f] == 20 and m[0x649] == 0x30 and m[0x64a] == 0x10 and m[0x94d] != 0]
print(sys.argv[2], 'on: samples', len(r), 'lives', sorted({m[0x91b] for m in r}), 'health', sorted({m[0x91d] for m in r}))
P
done
n=$1; [ -d "$REF/$n/cap" ] || exit 0
run $n off
s=0; t=0; for f in $R/${n}_off/cap/*.png; do t=$((t+1)); cmp -s $f $REF/$n/cap/$(basename $f) && s=$((s+1)) || true; done
echo "$n off: $s of $t pictures the same as the reference"

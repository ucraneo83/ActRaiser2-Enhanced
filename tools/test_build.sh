#!/bin/bash
# Checks of a new Linux build without a window. Run in WSL; needs a ticket (about 10 minutes, one core).
#   bash test_build.sh OUT_DIR(new)
# 1 option off: pictures and sound identical to the earlier interpreter-only build (build-int), opening and stage 1
# 2 the settings menu by script: pages drawn, the flashing option switched on there, kept for the next start
# 3 option on, same routes: which pictures differ from "off", and by how much
set -eo pipefail
T=$(cd "$(dirname "$0")" && pwd); A=$HOME/ar2-recomp; P=$A/projects/Actraiser2SNESRecomp; O=$(realpath -m "$1")
[ ! -e "$O" ] || { echo "exists: $O"; exit 2; }; mkdir -p "$O"
N=$P/build-deck/Actraiser2SNESRecomp; R=$A/ActRaiser2.sfc
C="--capture-size 256x224"
run() { bash "$T/recomp_run.sh" "$@"; }
run "$P/build-int/Actraiser2SNESRecomp" $R $O/old_open 1800 10 - $C
run $N $R $O/new_open 1800 10 - $C
run "$P/build-int/Actraiser2SNESRecomp" $R $O/old_stage 4200 10 $A/s12.txt --load-state $A/map.sav $C
run $N $R $O/new_stage 4200 10 $A/s12.txt --load-state $A/map.sav $C
mkdir -p $O/menu_pics
# Down: ACCESSIBILITY. Picture before, switch on, picture after, strength, back; then the other pages.
export SNESRECOMP_DUMP_DIR=$O/menu_pics
QM_OPEN=300 QM_SCRIPT='.s.D.D.s.A.s.A.s.D.A.s.B.U.U.A.s.B.D.D.D.D.A.s.A.s.B.D.A.s.B.B.s.' run $N $R $O/menu 600 300 - $C
unset SNESRECOMP_DUMP_DIR
find $O/menu/data -type f | head -20; grep -h "reduced flashing" $O/menu/run.log || true
S=$(find $O/menu/data -name state.toml); [ -n "$S" ] && cat "$S"
echo "$S" > $O/state_path

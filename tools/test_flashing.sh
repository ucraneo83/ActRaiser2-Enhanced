#!/bin/bash
# The flashing option on the scripted routes, every picture kept: off against on. Run in WSL; needs a ticket.
#   bash test_flashing.sh OUT_DIR(new) DATA_DIR      DATA_DIR: settings of a run in which the option was switched on
set -eo pipefail
T=$(cd "$(dirname "$0")" && pwd); A=$HOME/ar2-recomp; P=$A/projects/Actraiser2SNESRecomp; O=$(realpath -m "$1"); S=$2
[ ! -e "$O" ] || { echo "exists: $O"; exit 2; }; mkdir -p "$O"
N=${AR2_EXE:-$P/build-deck/Actraiser2SNESRecomp}; R=$A/ActRaiser2.sfc
case ${AR2_ASPECT:-} in 2) Z=342x224;; 3) Z=308x224;; *) Z=256x224;; esac          # AR2_ASPECT and AR2_EXE: the same in the wide picture
one() { # NAME FRAMES SCRIPT options
  local n=$1 f=$2 s=$3; shift 3
  bash "$T/recomp_run.sh" $N $R $O/${n}_off $f 1 $s --capture-size $Z "$@"
  for k in standard maximum; do
    mkdir -p $O/set_$k; cp -r "$S"/mods $O/set_$k/; sed -i "s/^strength = .*/strength = \"$k\"/" $O/set_$k/mods/preloaded/state.toml
    DATA_FROM=$O/set_$k bash "$T/recomp_run.sh" $N $R $O/${n}_$k $f 1 $s --capture-size $Z "$@"
    grep -h "^\[reduced flashing\]" $O/${n}_$k/run.log
    cmp $O/${n}_off/sound.wav $O/${n}_$k/sound.wav && echo "sound the same"
    python3 "$T/compare_frames.py" $O/${n}_off/cap $O/${n}_$k/cap 12
    rm -r $O/${n}_$k/cap/
  done; }
one open 1800 -
one stage 4200 $A/s12.txt --load-state $A/map.sav

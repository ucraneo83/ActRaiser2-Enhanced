#!/bin/bash
# The start window with a finished Linux package, on this PC's screen but hidden: the cartridge, and the ROM out of a zip.
# WSL with a display; needs a ticket (about 2 minutes).   bash test_start.sh STEAMDECK.tar.gz ROM.sfc OUT_DIR(new)
# a  a zip in its place beside the program, found by itself   b  a zip with other files, chosen in the start window
# c  a zip on the command line                                d  a zip without the ROM: the start window says no
# In a and c the game must run 900 frames and show the same picture as with the bare ROM; the picture options switch the start
# window off, so b plays from it with the game's memory saved instead. LOOK AT the pictures *.png of the start window.
set -e
A=$(realpath "$1"); R=$(realpath "$2"); O=$(realpath -m "$3"); [ ! -e "$O" ] || { echo "exists: $O"; exit 2; }
T=$(cd "$(dirname "$0")" && pwd); mkdir -p "$O/z/in/folder"; cd "$O/z"; python3 -I "$T/rom_test_files.py" "$R"; cd "$O"
bad=0
run() { # NAME WHERE_THE_ZIP_GOES(or -) SCRIPT(or -) ARGS...
  n=$1; put=$2; s=$3; shift 3
  mkdir "$n"; tar -xzf "$A" -C "$n" --strip-components=1
  [ "$put" = - ] || cp "$O/z/zip.zip" "$n/$put"
  printf '[Graphics]\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n' > "$n/config.ini"
  [ "$s" = - ] || export LNG_TEST_HIDDEN=1 LNG_SCRIPT="$s"
  (cd "$n" && SDL_AUDIODRIVER=dummy timeout 100 nice -n 15 ./Actraiser2SNESRecomp "$@" > "../$n.log" 2>&1) && c=0 || c=$?
  unset LNG_SCRIPT LNG_TEST_HIDDEN; echo "$n: exit $c, $(ls "$n/cap" 2>/dev/null | wc -l) pictures of the game"; }
P="--capture-out cap --capture-size 256x224 --capture-every 300 --exit-at-frame 901 --unpaced"
run bare - - --rom "$R" --no-launcher $P
run a "ActRaiser 2 (USA).zip" - $P
run w - "size:1280x800;wait:40;shot:$O/w.png;quit" --launcher || true
run x "ActRaiser 2 (USA).zip" "size:1280x800;wait:40;shot:$O/x.png;view:settings;wait:20;shot:$O/x2.png;quit" --launcher || true
for y in "bare0 $R" "b $O/z/zip others first.zip"; do
  export SNESRECOMP_INPUT_CLOCK=ram:30 SNESRECOMP_EXIT_AFTER_GAME_FRAME=600 SNESRECOMP_RAM_SAVE="$O/${y%% *}_ram:500"; mkdir "$O/${y%% *}_ram"
  run "${y%% *}" - "size:1280x800;wait:20;rom:${y#* };wait:30;shot:$O/${y%% *}.png;play" --launcher
  unset SNESRECOMP_INPUT_CLOCK SNESRECOMP_EXIT_AFTER_GAME_FRAME SNESRECOMP_RAM_SAVE
done
run c - - --rom "$O/z/zip others first.zip" --no-launcher $P
run e - "size:920x430;wait:30;shot:$O/e.png;quit" --launcher
run d - "size:854x480;wait:20;rom:$O/z/zip without.zip;wait:30;shot:$O/d.png;quit" --launcher
for n in a c; do cmp -s "bare/cap/$(ls bare/cap | tail -1)" "$n/cap/$(ls bare/cap | tail -1)" && echo "$n: same picture as with the bare ROM" || { echo "$n: NOT THE SAME"; bad=1; }; done
cmp -s bare0_ram/wram_000500.bin b_ram/wram_000500.bin && echo "b: played from the start window, same memory as with the bare ROM" || { echo "b: NOT THE SAME"; bad=1; }
[ ! -d d/cap ] || [ -z "$(ls d/cap)" ] || { echo "d: the game started without its ROM"; bad=1; }
exit $bad

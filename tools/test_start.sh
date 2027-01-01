#!/bin/bash
# The start screen in a finished Linux package, without a screen, and the ROM out of a zip into the game. WSL; needs a ticket
# (about 2 minutes).   bash test_start.sh STEAMDECK.tar.gz ROM.sfc OUT_DIR(new)
# bare  the ROM on the command line             a  a zip in its place beside the program, found by itself, PLAY
# b     a zip with other files, chosen in the list, PLAY; the next start skips the start screen and finds the same zip
# c     a zip on the command line               d  a zip without the ROM: refused, the game does not start
# e     SPRITE LIMIT is REMOVED on a new installation and after an update; chosen in the menu, ORIGINAL is kept for the next start
# In a, b and c the game must show the same picture after 900 frames as with the bare ROM. test_start_screen.sh looks at the screen itself.
set -e
A=$(realpath "$1"); R=$(realpath "$2"); O=$(realpath -m "$3"); [ ! -e "$O" ] || { echo "exists: $O"; exit 2; }
T=$(cd "$(dirname "$0")" && pwd); mkdir -p "$O/z/in/folder" "$O/good" "$O/without"; cd "$O/z"; python3 -I "$T/rom_test_files.py" "$R"
cp "zip others first.zip" ../good/; cp "zip without.zip" ../without/; cd "$O"; bad=0
new() { mkdir "$1"; tar -xzf "$A" -C "$1" --strip-components=1; printf '[Graphics]\nOutputMethod = SDL-Software\nIgnoreAspectRatio = 1\n' > "$1/config.ini"; [ -z "$2" ] || cp "$O/z/zip.zip" "$1/$2"; }
run() { # FOLDER NAME HOME SCRIPT ARGS...      an empty SCRIPT: nobody presses anything
  n=$1 m=$2 h=$3 s=$4; shift 4
  (cd "$n" && env SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy SDL_RENDER_DRIVER=software HOME="$h" START_SCRIPT="$s" START_SHOTS="$O/$n" SNESRECOMP_SCREENSHOT="$O/$m.ppm" \
    SNESRECOMP_SCREENSHOT_FRAME=640 timeout 100 nice -n 15 ./Actraiser2SNESRecomp "$@" --exit-at-frame 641 > "../$m.log" 2>&1) && c=0 || c=$?
  echo "$m: exit $c, $(grep -oh 'start screen: .*' "$m.log" "$n"/logs/*.log 2>/dev/null | tail -1)"; }
new bare; run bare bare "$O" "" --no-launcher --rom "$R" & new a "ActRaiser 2 (USA).zip"; run a a "$O" "..wA" & wait
new b; run b b "$O/good" "..AAwDDDDDAUUUUUA" & new c; run c c "$O" "" --no-launcher --rom "$O/z/zip others first.zip" & wait
run b b2 "$O" ".." & new d; run d d "$O/without" "..AAw" & wait
new e; rm e/config.ini; mkdir e/shots
e() { (cd e && env SNESRECOMP_HEADLESS_PRESENT=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy SDL_RENDER_DRIVER=software SNESRECOMP_DUMP_DIR="$O/e/shots" QM_OPEN=60 QM_SCRIPT="$2" \
  timeout 60 nice -n 15 ./Actraiser2SNESRecomp --no-launcher --rom "$R" --exit-at-frame 200 >> ../e.log 2>&1) || true; mv e/shots/menu_00.ppm e_$1.ppm; }
e new ..A.s..; e chosen ..ADDDDDAUUUUU.s..; e again ..A.s..; printf 'nospritelimit=0\n' > e/menu.ini; sed -i 's/^NoSpriteLimits = .*/NoSpriteLimits = 0/' e/config.ini; e old ..A.s..
cmp -s e_new.ppm e_old.ppm && cmp -s e_chosen.ppm e_again.ppm && ! cmp -s e_new.ppm e_chosen.ppm && echo "e: REMOVED at first, also with build 15's files; ORIGINAL is kept: look at e_new.ppm, e_again.ppm" || { echo "e: WRONG"; bad=1; }
for n in a b b2 c; do cmp -s bare.ppm $n.ppm && echo "$n: same picture as with the bare ROM" || { echo "$n: NOT THE SAME"; bad=1; }; done
grep -qh "start screen: skipped" b2.log b/logs/*.log || { echo "b2: the start screen was not skipped"; bad=1; }
[ ! -e d.ppm ] || { echo "d: the game started without its ROM"; bad=1; }
exit $bad

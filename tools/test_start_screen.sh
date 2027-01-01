#!/bin/bash
# The start screen without the game: finding the ROM, choosing it from the list, a wrong file, PLAY, EXIT GAME, skipping, touch; and
# pictures of it in every shape of screen, to be looked at. WSL, about 20 s on one core, no ticket:   bash test_start_screen.sh ROM.sfc OUT_DIR(new)
set -e
D=$(cd "$(dirname "$0")/.." && pwd); P=${PROJECT:-$HOME/ar2-recomp/projects/Actraiser2SNESRecomp}; R=$(realpath "$1"); O=$(realpath -m "$2"); mkdir "$O"
X=$P/snesrecomp/runner/src; N=$(grep -oE 'ROM_ZIP_WANTED_[A-Z]+=[0-9A-Fa-fxu]+' "$D/port/CMakeLists.txt" | sed 's/^/-D/')
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
gcc -O2 -w -fsanitize=address,undefined $N -DSDL_MAIN_HANDLED -DSNESRECOMP_SDL3=0 -I"$D/port/src" -I"$X" -I"$X/desktop" $(sdl2-config --cflags) \
  "$D/port/src/start_screen.c" "$D/port/src/save_files.c" "$D/port/src/update.c" "$X/snes_overlay_draw.c" "$D/tools/start_unit.c" -o "$T/x" $(sdl2-config --libs)
mkdir -p "$T/h/roms/folder" "$T/z/in/folder"; (cd "$T/z"; python3 -I "$D/tools/rom_test_files.py" "$R"); cp "$T/z/zip others first.zip" "$T/h/roms/b good.zip"; cp "$T/z/changed.sfc" "$T/h/roms/a wrong.sfc"; cp "$T/z/read me.txt" "$T/h/roms/" 2>/dev/null || true
export SDL_VIDEODRIVER=dummy SDL_RENDER_DRIVER=software HOME=$T/h ASAN_OPTIONS=detect_leaks=0; cd "$T"; bad=0
t() { # NAME WANTED(result|ROM|skipped next time) SCRIPT [KNOWN]
  export START_SCRIPT=$3 START_SHOTS=$O/$1; mkdir -p "$O/$1"; timeout 40 ./x ${4:+"$4"} > "$1.out" 2>"$O/$1/log.txt"; got=$(tail -1 "$1.out")
  [ "$got" = "$2" ] && echo "$1: ok" || { echo "$1: WRONG: $got, wanted $2"; tail -5 "$O/$1/log.txt"; bad=1; }; }
K=z/zip.zip; H=$T/h/roms/b\ good.zip
t found "1|$K|0" '..sA' "$K"
t none "0||0" '..sUAs'                                   # nothing chosen: PLAY only leads to CHOOSE ROM
t wrong "0||0" '..s' z/changed.sfc
t choose "1|$H|0" '..AsAsDAsAsDDAsA'                      # a folder, the wrong ROM, then the zip with it
# A memory card, as on a Steam Deck (the user, 2027-01-01): a second program that looks into a pretend list of mounts and takes folders under $T/run/media for cards. After
# Quintet Enhanced Recomp's drives.py. From the list: OTHER DRIVES, the card by its name (with spaces), down to the ROM, PLAY; UP ONE FOLDER; the whole computer and back out.
CARD="$T/run/media/deck/My SD Card"; mkdir -p "$CARD/Emulation/roms/snes" "$T/src"; cp "$R" "$CARD/Emulation/roms/snes/ar2.sfc"
printf 'tmpfs /run/media/none tmpfs rw 0 0\n/dev/mmcblk0p1 %s ext4 rw 0 0\n' "$T/run/media/deck/My\\040SD\\040Card" > "$T/mounts"
[ "$(grep -c 'strncmp(path, "/run/media/", 11)' "$D/port/src/start_screen.c")$(grep -c '"/proc/mounts"' "$D/port/src/start_screen.c")" = 11 ] || { echo "drives: WRONG: the source has changed"; bad=1; }
sed "s#strncmp(path, \"/run/media/\", 11)#strncmp(path, \"$T/run/media/\", $((${#T} + 11)))#; s#\"/proc/mounts\"#\"$T/mounts\"#" "$D/port/src/start_screen.c" > "$T/src/start_screen.c"
gcc -O2 -w -fsanitize=address,undefined $N -DSDL_MAIN_HANDLED -DSNESRECOMP_SDL3=0 -I"$D/port/src" -I"$X" -I"$X/desktop" $(sdl2-config --cflags) \
  "$T/src/start_screen.c" "$D/port/src/save_files.c" "$D/port/src/update.c" "$X/snes_overlay_draw.c" "$D/tools/start_unit.c" -o "$T/y" $(sdl2-config --libs)
mv x x0; mv y x
t card "1|$CARD/Emulation/roms/snes/ar2.sfc|0" '..A.sUUAsDsAsAsAsAsA.sA'
t card_up "0||0" '..A.AsUAs..'
t card_whole "0||0" '..A.UUADDAsUAsBB..'
t card_again "1|$CARD/Emulation/roms/snes/ar2.sfc|0" '.sA' "$CARD/Emulation/roms/snes/ar2.sfc"
mv x y; mv x0 x
t exit "0||0" '..BsA' "$K"
t lines "1|$K|0" '..DsDsDsDsDsUDA' "$K"                    # five lines; after the last comes the first
t skip "1|$K|1" '..DDDDAsUUUUA' "$K"
t skip_off "1|$K|0" '..DDDDAsUUUUA' "$K"
START_GOON=1 t goon "1|$K|0" '..sA' "$K"; grep -q "continue 1" goon.out || { echo "goon: WRONG: CONTINUE was not taken"; bad=1; }
START_GOON=1 START_DECK=1 t goon_play "1|$K|0" '..DsA' "$K"; grep -q "continue 0" goon_play.out || { echo "goon_play: WRONG: PLAY went on from the place"; bad=1; }
export START_TOUCH=1                                      # as on a phone: taps on the lines, as big as a finger
START_SIZE=2340x1080 t sideways "1|$K|0" '..sT1800,0160' "$K"
START_SIZE=2340x1080 t sideways_beside "0||0" '..T0500,0160s' "$K"
START_SIZE=1080x2340 t upright "0||0" '..s' "$K"
START_SIZE=1600x2560 t tablet_upright "0||0" '..s' "$K"
START_SIZE=2560x1600 t tablet_sideways "0||0" '..s' "$K"
unset START_TOUCH
for z in 1280x800 1920x1080 640x480 800x1280; do START_SIZE=$z t "$z" "0||0" '..s' "$K"; done
cd "$O"; rm -f */log.txt; python3 -I - <<'PY'
import glob
from PIL import Image, ImageDraw
f = sorted(glob.glob('*/start_*.ppm')); im = [Image.open(x).convert('RGB') for x in f]; x = y = high = 0; at = []
for i in im:
    if x + i.width > 1900: x, y, high = 0, y + high + 16, 0
    at.append((x, y)); x += i.width + 8; high = max(high, i.height)
s = Image.new('RGB', (1900, y + high + 16), '#406080'); d = ImageDraw.Draw(s)
for i, n, (x, y) in zip(im, f, at): s.paste(i, (x, y + 12)); d.text((x, y), n[:-4], 'white')
s.save('sheet.png'); print(len(f), 'pictures: look at sheet.png')
PY
exit $bad

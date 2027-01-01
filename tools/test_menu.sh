#!/bin/bash
# The settings menu without a game (WSL, a few seconds, no ticket): one push moves one line, however it arrives; switches, scales,
# which button accepts, and saving on a full disk. Everything else of the host does nothing here.   bash test_menu.sh [quintet_menu.c]
set -e
D=$(cd "$(dirname "$0")/.." && pwd); P=${PROJECT:-$HOME/ar2-recomp/projects/Actraiser2SNESRecomp}; M=$(realpath "${1:-$D/port/src/quintet_menu.c}")
I=$(dirname "$(find "$P" -name recomp_input.h -not -path "*/build*" | head -1)"); R=$P/snesrecomp/runner/src
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
O=(-O1 -w -DSDL_MAIN_HANDLED -DSNESRECOMP_SDL3=0 -DSNESRECOMP_INTERPRETER_ONLY=1 "-DQUINTET_MENU=\"$M\"" -I"$D/port/src" -I"$R" -I"$R/desktop"
   -I"$R/snes" -I"$I" -I"$P/snesrecomp/third_party" $(sdl2-config --cflags))
n=0; for f in "$D/tools/menu_unit.c" "$R/desktop/config.c" "$R/util.c" "$R/keybinds.c" "$R/snes_overlay_draw.c"; do
  gcc "${O[@]}" -c "$f" -o "$W/$((n += 1)).o"; done
gcc "$W"/*.o -o "$W/x" $(sdl2-config --libs) -lm 2>&1 | grep -oE "undefined reference to \`[A-Za-z_0-9]+" | sed 's/.*`//' | sort -u \
  | awk '{print "long " $1 "(void){return 0;}"}' > "$W/rest.c" || true
gcc -w -c "$W/rest.c" -o "$W/rest.o"; gcc "$W"/*.o -o "$W/x" $(sdl2-config --libs) -lm; cd "$W"; ./x 2>/dev/null

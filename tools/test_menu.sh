#!/bin/bash
# The settings menu without a game (WSL, a few seconds, no ticket): one push moves one line, however it arrives; switches, scales,
# and saving on a full disk. The test is Quintet Enhanced Recomp's tests/menu_unit.c, taken from that project's folder beside this
# one, with our menu and our framework version.   bash test_menu.sh [quintet_menu.c]
set -e
D=$(cd "$(dirname "$0")/.." && pwd); Q=${QUINTET:-$D/../QuintetRecomp}; P=${PROJECT:-$HOME/ar2-recomp/projects/Actraiser2SNESRecomp}
I=$(dirname "$(find "$P" -name recomp_input.h -not -path "*/build*" | head -1)")
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
# Our framework calls its settings file config.c. The menu leaves out rows a game has not (here: ACCESSIBILITY), so rows are looked up.
sed "s#desktop/mmx_config.c#desktop/config.c#; s# -I\$r/snes # -I\$r/snes -I$I #" "$Q/tests/menu_unit.sh" > "$W/menu_unit.sh"
# Our menu.ini has fewer lines than the 40 bytes the test asks for.
# Quintet's rows run slower since 2026-12-30; ours stay as the user liked them on Android ("very vry good"): up to 5 in 0.7 s.
sed -E 's/M\.sel\[SCR_MAIN\] <= 3/M.sel[SCR_MAIN] <= 5/; s/before\[i\] > 40/before[i] > 20/; s/M\.sel\[SCR_MAIN\] = (MAIN_[A-Z]+)/M.sel[SCR_MAIN] = RowOf(\1)/g; s/^static uint32_t t_now;/static int RowOf(int id) { for (int r = 0; r < MainCount(); r++) if (MainId(r) == id) return r; return 0; }\n&/' \
  "$Q/tests/menu_unit.c" > "$W/menu_unit.c"
bash "$W/menu_unit.sh" "$P" "${1:-$D/port/src/quintet_menu.c}"

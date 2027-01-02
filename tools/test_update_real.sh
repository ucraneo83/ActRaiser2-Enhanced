#!/bin/bash
# CHECK FOR UPDATE against the real GitHub: the finished Deck program, its number made an older one in place, fetches the latest release and goes on as it.   WSL, no window, half a minute, internet:
#   bash tools/test_update_real.sh ActRaiser2-SteamDeck.tar.gz ROM.sfc NEW_DIR     (the package must be the one that is published)
set -e; A=$(realpath "$1"); R=$(realpath "$2"); mkdir "$3"; O=$(realpath "$3"); tar xzf "$A" -C "$O"; D=$O/ActRaiser2-SteamDeck; E=Actraiser2SNESRecomp; cp "$R" "$D/ActRaiser 2 (USA).sfc"; mkdir -p "$D/saves" "$O/shots"; echo mine > "$D/saves/mine.sav"; echo fps=1 > "$D/menu.ini"
was=$(sha256sum < "$D/$E"); echo old > "$D/README.txt"
python3 - "$D/$E" "$D/install/game.conf" <<'P'
import re, sys
v = re.search(r'VERSION=v(\S+)', open(sys.argv[2]).read())[1].encode(); d = open(sys.argv[1], 'rb').read(); new = b'0.0.' + b'1' * (len(v) - 4); assert d.count(b'\0' + v + b'\0') == 1
open(sys.argv[1], 'wb').write(d.replace(b'\0' + v + b'\0', b'\0' + new + b'\0')); print('number in the program:', v.decode(), '->', new.decode())
P
[ "$(sha256sum < "$D/$E")" != "$was" ]; w=................; ( cd "$D" && HOME=$O SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy SDL_RENDER_DRIVER=software START_SCRIPT="..sDDDA$w${w}sA$w$w$w$w${w}sA$w" START_SHOTS=$O/shots timeout 90 "./$E" > "$O/log" 2>&1 ) || true
[ "$(sha256sum < "$D/$E")" = "$was" ] && echo "ok   the program is the published one, to the byte" || { echo "WRONG: not updated"; bad=1; }
[ "$(cat "$D/saves/mine.sav")" = mine ] && [ "$(wc -c < "$D/README.txt")" -gt 1000 ] && cmp -s "$R" "$D/ActRaiser 2 (USA).sfc" && grep -q fps=1 "$D/menu.ini" && echo "ok   save, settings and ROM stay, README is new" || { echo "WRONG: files"; bad=1; }
exit ${bad:-0}

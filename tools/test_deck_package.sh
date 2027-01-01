#!/bin/bash
# After ActRaiser 1's. The finished Steam Deck package through its installer, as on the maintainer's Deck: an older version unpacked by hand, used, and known to Steam.
#   bash tools/test_deck_package.sh NEW.tar.gz OLD.tar.gz ROM      (WSL; pretend home, kdialog and Steam; a few seconds)
set -u; set -- "$(realpath "$1")" "$(realpath "$2")" "$(realpath "$3")"; T=$(mktemp -d); trap 'rm -rf "${T:?}"' EXIT; export HOME="$T/home" LOG="$T/log" STEAM_WAIT=1; B="$T/bin"; mkdir -p "$HOME/Downloads" "$B"; bad=0
E=Actraiser2SNESRecomp; O="$HOME/ActRaiser2-SteamDeck"; D="$HOME/Games/ActRaiser2"; V="$HOME/.local/share/Steam/userdata/123/config"; mkdir -p "$V"
printf '#!/bin/sh\necho "$3: $4" >> "$LOG"\n' > "$B/kdialog"
printf '#!/bin/sh\necho "steam: $1" >> "$LOG"; printf "\\001exe\\000%%s\\000" "$(sed -n "s/^Exec=//p" "$1")" >> "%s/shortcuts.vdf"\n' "$V" > "$B/steamos-add-to-steam"
printf '#!/bin/sh\ncase "$*" in *steam*) exit 0;; esac; exit 1\n' > "$B/pgrep"; chmod +x "$B"/*; P="$B:$PATH"
ok() { if eval "$2"; then echo "ok   $1"; else echo "BAD  $1"; bad=$((bad+1)); fi; }
play() { ( cd "$1" && SDL_VIDEODRIVER=dummy SDL_RENDER_DRIVER=software SDL_AUDIODRIVER=dummy timeout 6 "./$E" --no-launcher "${@:3}" > "$T/$2.txt" 2>&1 ); }
tar xzf "$2" -C "$HOME"; cp "$3" "$O/actraiser2.sfc"; play "$O" old --rom "$O/actraiser2.sfc"; mkdir -p "$O/saves"; [ -s "$O/saves/save0.sav" ] || echo mine > "$O/saves/save0.sav"
was=$(cksum < "$O/saves/save0.sav"); printf '\001exe\000"%s/%s"\000' "$O" "$E" > "$V/shortcuts.vdf"
echo "what playing leaves beside the program:"; ( cd "$O" && tar tzf "$2" | sed 's|^[^/]*/||' | sort > "$T/a"; find . -type f | sed 's|^\./||' | sort | grep -vxFf "$T/a" | tr '\n' ' '; echo )
tar xzf "$1" -C "$HOME/Downloads"; N="$HOME/Downloads/ActRaiser2-SteamDeck"; run() { ( cd / && PATH="$P" sh "$N/install/install.sh" ); }
run; cat "$LOG"
ok "installed, icon and menu entry there" '[ -x "$D/$E" ] && head -c4 "$D/install/icon.png" | grep -q PNG && grep -qxF "Exec=\"$D/$E\"" "$HOME/.local/share/applications/ActRaiser2.desktop"'
ok "saves, settings and ROM came from the copy unpacked by hand" '[ "$(cksum < "$D/saves/save0.sav")" = "$was" ] && [ -f "$D/actraiser2.sfc" ] && for f in "$O"/*.ini; do [ ! -f "$f" ] || [ -f "$D/$(basename "$f")" ] || exit 1; done'
ok "the old copy is untouched" '[ "$(cksum < "$O/saves/save0.sav")" = "$was" ] && [ -x "$O/$E" ]'
ok "added to Steam once" '[ "$(grep -c "^steam:" "$LOG")" = 1 ]'
echo "remembered ROM: $(cat "$D/rom.cfg")"      # before the installed game has run for the first time
mv "$O" "$T/gone"; S="$T/shots"; mkdir "$S"
( cd "$D" && SDL_VIDEODRIVER=dummy SDL_RENDER_DRIVER=software SDL_AUDIODRIVER=dummy START_SIZE=1280x800 START_SHOTS="$S" START_SCRIPT=".s" timeout 6 "./$E" > "$T/alone.txt" 2>&1 )
ok "the remembered ROM is the one in the installed game" '[ "$(cat "$D/rom.cfg")" = "$D/actraiser2.sfc" ]'
ok "old copy thrown away: the start screen is there" '[ -n "$(ls "$S")" ]'; [ -z "${SHOT:-}" ] || python3 -c "from PIL import Image; import sys; Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2])" "$(ls "$S"/*.ppm | tail -1)" "$SHOT"
play "$D" new --rom "$D/actraiser2.sfc"; ok "the installed game starts" '! grep -qi "error while loading\|cannot open\|not a rom" "$T/new.txt"'; tail -2 "$T/new.txt" | cut -c1-150
echo changed > "$D/saves/save0.sav"; : > "$LOG"; run; ok "the same again: saves stay, no second entry" '[ "$(cat "$D/saves/save0.sav")" = changed ] && ! grep -q "^steam:" "$LOG"'
echo "faults: $bad"; [ $bad = 0 ]

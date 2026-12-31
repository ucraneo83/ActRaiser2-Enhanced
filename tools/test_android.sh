#!/bin/bash
# Start the app in the shared Android emulator and take pictures: start screen with the file chooser, game upright, game sideways, every page. Needs a ticket and 4 GB
# of free memory on Windows; one emulator at a time. WSL:  bash test_android.sh X86_64.apk ROM.sfc NEW_DIR      (SHORT=1: only the start and the shorter screens)
set -eo pipefail
APK=$1 ROM=$2 OUT=$3; T=$(cd "$(dirname "$0")" && pwd); I=app.actraiser2.enhanced
pgrep qemu-system > /dev/null && { echo "somebody's emulator is running: not touched"; exit 1; }
mkdir "$OUT"; source "$HOME/android/env.sh"
bash "$T/emulator.sh" start
[ "$(adb -s emulator-5580 emu avd name | head -1 | tr -d '\r')" = ar2 ] || { echo "not our emulator"; exit 1; }
trap 'bash "$T/emulator.sh" stop || true' EXIT
a() { adb -s emulator-5580 "$@"; }
alive() { P=$(a shell pidof $I | tr -d '\r' || true); [ -n "$P" ] && echo "$1: running" || { echo "$1: CLOSED"; a logcat -d -b crash | tail -25; exit 1; }; }
turn() { a shell settings put system accelerometer_rotation 0; a shell settings put system user_rotation "$1"; sleep 6; }
# A finger that stays for .6 s: the app looks four times a second whether the menu is open.
touch() { a shell input swipe "$1" "$2" "$(($1 + 3))" "$2" 600; sleep 3; }
closed() { cmp -s "$OUT/$1.png" "$OUT/$2.png" && { echo "NOT AS WANTED: MENU did not close the menu ($2)"; BAD=1; } || true; }
# This emulator's Android (aosp_atd) does not draw what an app draws itself, only the game's own surface: our buttons worked but were
# not to be seen. The switch is read when an app starts.
sleep 8; a wait-for-device; a shell setprop debug.hwui.drawing_enabled 1; echo "app views are drawn: $(a shell getprop debug.hwui.drawing_enabled | tr -d '\r')"
a uninstall $I > /dev/null 2>&1 || true; a install "$APK" | tail -1; a logcat -c -b all || true
# This Android has no file chooser: a small app of Quintet's tests answers with the file named in its next.txt.
FAKE=${FAKE:-$HOME/quintet/android/fake/fake.apk}; a uninstall t.fake > /dev/null 2>&1 || true; a install "$FAKE" | tail -1; Q=/sdcard/Android/data/t.fake/files
Z=$(mktemp -d); trap 'rm -rf "$Z"; bash "$T/emulator.sh" stop || true' EXIT; mkdir -p "$Z/in/folder"; (cd "$Z"; python3 -I "$T/rom_test_files.py" "$(realpath "$ROM")")
U=$(a shell stat -c %u /data/data/t.fake | tr -d '\r'); a shell mkdir -p $Q; for f in "changed.sfc" "zip others first.zip"; do a push "$Z/$f" "$Q/$f" | tail -1; done
next() { printf '%s\n' "$1" > "$Z/next.txt"; a push "$Z/next.txt" $Q/next.txt > /dev/null; a shell chown -R $U /data/media/0/Android/data/t.fake; a shell chmod -R a+rX /data/media/0/Android/data/t.fake; }
shot() { bash "$T/emulator.sh" shot "$OUT/$1.png"; }
a shell am start -W -n $I/.ActRaiser2Activity | grep -i "status\|TotalTime"; sleep 12; alive "start screen"; turn 1; shot 1-start
# 2340 x 1080 sideways: the lines are 154 dots apart at the right (start_screen.c, Side). CHOOSE ROM: nothing, a wrong file, the zip.
line() { a shell input tap 1742 $((154 * $1 + 154)); sleep "${2:-5}"; }
next -; line 1; shot 1-nothing-chosen; next "changed.sfc"; line 1; shot 1-wrong-file; next "zip others first.zip"; line 1; shot 2-with-game; alive "after choosing"
cmp -s "$OUT/1-start.png" "$OUT/1-wrong-file.png" && { echo "NOT AS WANTED: the wrong file is not named"; BAD=1; } || true
turn 0; shot 2-with-game-upright; turn 1
F=/data/data/$I/files; echo "the ROM kept by the app: $(a shell ls -l $F/roms | tail -1 | tr -d '\r')"
[ -z "$(a shell ls $F/picked.tmp 2>/dev/null)" ] || { echo "NOT AS WANTED: picked.tmp is left behind"; BAD=1; }
a shell am force-stop $I; a shell am start -W -n $I/.ActRaiser2Activity > /dev/null; sleep 10; shot 2-next-start; alive "next start"
line 0 1; for n in 01 02 03 04 05 06 07 08 09 10 11 12 13 14; do shot "2-hint-$n"; sleep 1; done          # the emulator is slow: one of them has the hint
cmp -s "$OUT/2-hint-14.png" "$OUT/2-next-start.png" && { echo "NOT AS WANTED: still in the start screen"; exit 1; }
alive "after PLAY"
if [ -z "$SHORT" ]; then
# Several pictures each way: the opening is dark between its scenes. The places are PadLayout's for 1080 x 2340 and 2340 x 1080.
turn 0; for n in a b c; do shot "3-upright-$n"; sleep 4; done; alive upright
touch 540 1237; shot 3-upright-menu; touch 540 1237; shot 3-upright-menu-closed; closed 3-upright-menu 3-upright-menu-closed; alive "menu upright"
turn 1; for n in a b c d e f; do shot "4-sideways-$n"; sleep 3; done; alive sideways
# Every page by touch; with the menu open the buttons stay where they are: MENU 71 71, A 2243 724, B 2115 852, down 225 860.
tap() { a shell input swipe "$1" "$2" "$1" "$2" 120; sleep .7; }
A() { tap 2243 724; }; B() { tap 2115 852; }; D() { tap 225 860; }
touch 71 71; shot 6-settings; A; shot 6-picture; B; D; A; shot 6-widescreen; B; D; A; shot 6-accessibility; B; D; D; A; shot 6-controls; D; A; shot 6-controller; B; B
D; A; shot 6-gameoptions; B; D; A; shot 6-savestates; A; sleep 1; shot 6-savestates2; B; alive "all pages"
# The same with a finger on the lines: PICTURE (its dot 60, 37), START SCREEN (dot 230, 127) twice, BACK (60, 142).
dot() { a shell input tap $((450 + $1 * 5625 / 1000)) $(($2 * 4821 / 1000)); sleep 1; }
dot 60 37; shot 7-tap-picture; dot 230 127; shot 7-tap-skipped; dot 230 127; dot 60 142; shot 7-tap-back
for n in picture skipped; do cmp -s "$OUT/7-tap-$n.png" "$OUT/7-tap-back.png" && { echo "NOT AS WANTED: a tap did nothing ($n)"; BAD=1; } || true; done
touch 71 71; shot 4-sideways-menu-closed; closed 6-settings 4-sideways-menu-closed; touch 2069 228; sleep 3; shot 5-after-start; alive "START by touch"
else turn 1; fi
# In the opening, from the state kept above in slot 1. Every SHAPE (UI Master, 2026-12-31), chosen by touch at the right of the page's line (its dot 232, 40), each with the menu open and in play, sideways and upright; 4:3 last (again),
# and so for what follows (a new installation starts with AUTO). To be measured in the pictures: 4:3 = 1.33, 16:9 = 1.78, 16:10 = 1.6; AUTO as the screen, 16:9 at most and 4:3 at least.
if [ -z "$SHORT" ]; then
turn 1; touch 71 71; for n in 1 2 3 4 5 6; do D; done; A; D; shot a-load-page; A; sleep 2; shot a-auto-first-sideways; alive "slot 1 loaded"; turn 0; shot a-auto-first-upright      # what everybody sees first
for s in 4x3 16x9 16x10 auto 4x3; do
  turn 1; touch 71 71; D; A; dot 232 40; shot "a-$s-sideways-menu"; touch 71 71; shot "a-$s-sideways"
  turn 0; shot "a-$s-upright"; touch 540 1237; shot "a-$s-upright-menu"; touch 540 1237; alive "shape $s"
done; turn 1; fi
# Shorter screens: the menu is drawn at 2/3 of the picture's height, in its middle, between the buttons; every word must still be readable. MENU: .066 of
# the height. A finger there on PICTURE (its dot 60, 37) and on that page on the line BACK (dot 150, 142: on a tablet its word lies under the cross). Up to build 16's first run the test touched the place in a menu
# of full size, where nothing is now, and did not notice.
for size in 1080x1920 1536x2048; do
  a shell wm size $size; sleep 7; H=${size%x*}; W=${size#*x}; m=$((H * 66 / 1000)); shot "8-$size-game"; touch $m $m; shot "8-$size-menu"
  small() { a shell input tap $((W / 2 + ($1 - 128) * H * 4 / 3 / 256 * 2 / 3)) $((H / 2 + ($2 - 112) * H / 224 * 2 / 3)); sleep 1; }
  small 60 37; shot "8-$size-picture"; small 150 142; shot "8-$size-back"
  cmp -s "$OUT/8-$size-menu.png" "$OUT/8-$size-picture.png" && { echo "NOT AS WANTED: a tap did nothing ($size)"; BAD=1; } || true
  cmp -s "$OUT/8-$size-picture.png" "$OUT/8-$size-back.png" && { echo "NOT AS WANTED: BACK did nothing ($size)"; BAD=1; } || true
  touch $m $m; alive "$size"
done
a shell wm size reset; sleep 5
a shell am start -a android.settings.APPLICATION_DETAILS_SETTINGS -d package:$I > /dev/null; sleep 5; shot 9-icon; a shell am start -n $I/.ActRaiser2Activity > /dev/null; sleep 4; alive "back in the app"
a logcat -d -s SDL:* AndroidRuntime:E DEBUG:F ActRaiser2:* > "$OUT/log.txt" || true; [ -z "$BAD" ] || exit 1
echo "look at the pictures in $OUT"

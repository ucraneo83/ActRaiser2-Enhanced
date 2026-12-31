#!/bin/bash
# Start the app in the shared Android emulator and take pictures: start window, game upright, game sideways. Needs a ticket and 4 GB
# of free memory on Windows; one emulator at a time. WSL:  bash test_android.sh X86_64.apk ROM.sfc NEW_DIR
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
a shell am start -W -n $I/.ActRaiser2Activity | grep -i "status\|TotalTime"; sleep 20; alive "start window"
bash "$T/emulator.sh" shot "$OUT/1-start.png"
a shell am force-stop $I
F=/data/data/$I/files; U=$(a shell stat -c %u $F | tr -d '\r')
a shell mkdir -p $F/roms; a push "$ROM" "$F/roms/ActRaiser 2 (USA).sfc" | tail -1; printf "%s" "$F/roms/ActRaiser 2 (USA).sfc" > "$OUT/rom.cfg"; a push "$OUT/rom.cfg" $F/rom.cfg | tail -1    # as the file picker leaves it
a shell chown -R "$U:$U" $F/roms $F/rom.cfg; a shell restorecon -R $F/roms $F/rom.cfg
a shell am start -W -n $I/.ActRaiser2Activity > /dev/null; sleep 15; alive "start window with the game"
bash "$T/emulator.sh" shot "$OUT/2-with-game.png"
# PLAY at the lower right (2340 x 1080 sideways): a finger that stays a moment, as a player's does; then other ways.
play() { bash "$T/emulator.sh" shot "$OUT/now.png"; ! cmp -s "$OUT/now.png" "$OUT/2-with-game.png"; }
for how in "swipe 2107 970 2109 971 250" "swipe 2107 970 2109 971 600" "tap 2107 970" "keyevent --longpress KEYCODE_ENTER" "keyevent KEYCODE_BUTTON_START"; do
  a shell input $how; sleep 6; play && { echo "PLAY by: $how"; break; }
done
play || { echo "NOT AS WANTED: still in the start window"; exit 1; }
rm "$OUT/now.png"; sleep 15; alive "after PLAY"
shot() { bash "$T/emulator.sh" shot "$OUT/$1.png"; }
# Several pictures each way: the opening is dark between its scenes. The places are PadLayout's for 1080 x 2340 and 2340 x 1080.
turn 0; for n in a b c; do shot "3-upright-$n"; sleep 4; done; alive upright
touch 540 1237; shot 3-upright-menu; touch 540 1237; shot 3-upright-menu-closed; closed 3-upright-menu 3-upright-menu-closed; alive "menu upright"
turn 1; for n in a b; do shot "4-sideways-$n"; sleep 3; done; alive sideways
# Every page by touch. With the menu open the buttons lie elsewhere (PadLayout, menu): MENU 225 108, A 2115 540, B 2115 770, down 225 839.
tap() { a shell input swipe "$1" "$2" "$1" "$2" 120; sleep .7; }
A() { tap 2115 540; }; B() { tap 2115 770; }; D() { tap 225 839; }
touch 108 65; shot 6-settings; A; shot 6-picture; B; D; A; shot 6-accessibility; B; D; D; A; shot 6-controls; D; A; shot 6-controller; B; B
D; A; shot 6-gameoptions; B; D; A; shot 6-savestates; A; sleep 1; shot 6-savestates2; B; alive "all pages"
touch 225 108; shot 4-sideways-menu-closed; closed 6-settings 4-sideways-menu-closed; touch 1670 1004; sleep 3; shot 5-after-start; alive "START by touch"
a logcat -d -s SDL:* AndroidRuntime:E DEBUG:F ActRaiser2:* > "$OUT/log.txt" || true; [ -z "$BAD" ] || exit 1
echo "look at the pictures in $OUT"

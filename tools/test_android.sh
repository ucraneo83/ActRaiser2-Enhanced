#!/bin/bash
# Start the app in the shared Android emulator and take pictures: start screen with the file chooser, game upright, game sideways, every page. Needs a ticket and 4 GB
# of free memory on Windows; one emulator at a time. WSL:  bash test_android.sh X86_64.apk ROM.sfc NEW_DIR      (SHORT=1: without the pages and shapes; PART=menu: also without the saves;
# PART=states: only the start screen, the game and the SAVE STATES messages on a filled slot, sideways and upright, about 4 minutes)
set -eo pipefail
APK=$1 ROM=$2 OUT=$3; [ -z "$PART" ] || SHORT=1; T=$(cd "$(dirname "$0")" && pwd); I=app.actraiser2.enhanced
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
# What a picture shows, so that a step that did nothing is noticed:  see PICTURE menu|play shown|hidden|either     menu: the line chosen in the settings is there, in its own colour;
# shown: the word MENU at the top left. (Build 19's first run: a tap came too late, and every later picture showed something else than its name.)
see() { python3 - "$OUT/$1.png" "$2" "$3" <<'P' || { echo "NOT AS WANTED: $1 should show: $2, MENU $3"; BAD=1; }
import sys; import numpy as np; from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(int); x, y = (71, 71) if a.shape[1] > a.shape[0] else (81, 76)
menu = (np.abs(a - (66, 0, 132)).max(2) < 12).sum() > 5000; word = (a[y - 12:y + 12, x - 32:x + 32].min(2) > 150).sum() > 60
sys.exit(int(bool(menu) != (sys.argv[2] == 'menu') or (sys.argv[3] != 'either' and bool(word) != (sys.argv[3] == 'shown'))))
P
}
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
# 2340 x 1080 sideways: the lines are 140 dots apart at the right (start_screen.c, Side). CHOOSE ROM: nothing, a wrong file, the zip.
line() { a shell input tap 1742 $((140 * $1 + 146)); sleep "${2:-5}"; }
next -; line 1; shot 1-nothing-chosen; next "changed.sfc"; line 1; shot 1-wrong-file; next "zip others first.zip"; line 1; shot 2-with-game; alive "after choosing"
cmp -s "$OUT/1-start.png" "$OUT/1-wrong-file.png" && { echo "NOT AS WANTED: the wrong file is not named"; BAD=1; } || true
turn 0; shot 2-with-game-upright; turn 1
F=/data/data/$I/files; echo "the ROM kept by the app: $(a shell ls -l $F/roms | tail -1 | tr -d '\r')"
[ -z "$(a shell ls $F/picked.tmp 2>/dev/null)" ] || { echo "NOT AS WANTED: picked.tmp is left behind"; BAD=1; }
a shell am force-stop $I; a shell am start -W -n $I/.ActRaiser2Activity > /dev/null; sleep 10; shot 2-next-start; alive "next start"
line 0 1; for n in 01 02 03 04 05 06 07 08 09 10 11 12 13 14; do shot "2-hint-$n"; sleep 1; done          # the emulator is slow: one of them has the hint
cmp -s "$OUT/2-hint-14.png" "$OUT/2-next-start.png" && { echo "NOT AS WANTED: still in the start screen"; exit 1; }
alive "after PLAY"
# A, B and down of the cross sideways; a dot of the menu's 256 x 224.
tap() { a shell input swipe "$1" "$2" "$1" "$2" 120; sleep .7; }
A() { tap 2243 724; }; B() { tap 2115 852; }; D() { tap 225 860; }
dot() { a shell input tap $((450 + $1 * 5625 / 1000)) $(($2 * 4821 / 1000)); sleep 1; }
if [ "$PART" = states ]; then
turn 1; sleep 20; shot s1-game; touch 71 71; shot s2-settings; for n in 1 2 3 4 5 6 7; do D; done; A; shot s3-savestates; A; sleep 1; shot s4-saved; A; shot s5-confirm; A; sleep 1; shot s6-replaced; alive "save states"
turn 0; shot s7-upright-menu; touch 81 76; shot s8-upright-game; alive upright; a logcat -d -b crash | tail -5; [ -z "$BAD" ] || exit 1; echo "PART=states: done, look at the pictures"; exit 0
fi
if [ -z "$SHORT" ]; then
# Several pictures each way: the opening is dark between its scenes. Upright MENU is at the top left, above the picture, since build 19. The places are PadLayout's for 1080 x 2340 and 2340 x 1080.
turn 0; for n in a b c; do shot "3-upright-$n"; sleep 4; done; alive upright
touch 81 76; shot 3-upright-menu; touch 81 76; shot 3-upright-menu-closed; closed 3-upright-menu 3-upright-menu-closed; alive "menu upright"
turn 1; for n in a b c d e f; do shot "4-sideways-$n"; sleep 3; done; alive sideways
# Every page by touch; with the menu open the buttons stay where they are: MENU 71 71, A 2243 724, B 2115 852, down 225 860.
touch 71 71; shot 6-settings; A; shot 6-picture; B; D; A; shot 6-widescreen; B; D; A; shot 6-accessibility; B; D; D; D; A; shot 6-controls; D; A; shot 6-controller; B; B
D; A; shot 6-gameoptions; B; D; A; shot 6-savestates; A; sleep 1; shot 6-savestates2; B; alive "all pages"
# The same with a finger on the lines: PICTURE (its dot 60, 37), START SCREEN (dot 230, 135) twice, BACK (60, 149).
dot 60 37; shot 7-tap-picture; dot 230 135; shot 7-tap-skipped; dot 230 135; dot 60 149; shot 7-tap-back
for n in picture skipped; do cmp -s "$OUT/7-tap-$n.png" "$OUT/7-tap-back.png" && { echo "NOT AS WANTED: a tap did nothing ($n)"; BAD=1; } || true; done
touch 71 71; shot 4-sideways-menu-closed; closed 6-settings 4-sideways-menu-closed; touch 2069 228; sleep 3; shot 5-after-start; alive "START by touch"
else turn 1; fi
# In the opening, from the state kept above in slot 1. Every SHAPE (UI Master, 2026-12-31), chosen by touch at the right of the page's line (its dot 232, 40), each with the menu open and in play, sideways and upright; 4:3 last (again),
# and so for what follows (a new installation starts with AUTO). To be measured in the pictures: 4:3 = 1.33, 16:9 = 1.78; AUTO the one of the two that fills more of the screen.
if [ -z "$SHORT" ]; then
turn 1; touch 71 71; for n in 1 2 3 4 5 6 7; do D; done; A; D; shot a-load-page; A; sleep 2; shot a-auto-first-sideways; alive "slot 1 loaded"; turn 0; shot a-auto-first-upright      # what everybody sees first
for s in 4x3 16x9 auto 4x3; do
  turn 1; touch 71 71; D; A; dot 232 40; shot "a-$s-sideways-menu"; touch 71 71; shot "a-$s-sideways"
  turn 0; shot "a-$s-upright"; touch 81 76; shot "a-$s-upright-menu"; touch 81 76; alive "shape $s"
done; turn 1; fi
if [ -z "$PART" ]; then
# EXPORT / IMPORT SAVES of the start screen, with the file chooser above: the state of slot 1 goes out into a zip, one from a PC (STATE=...: a file of our PC build, the
# start of Death Field by default) comes in as slot 2 and is loaded in the game. saves.zip stays in NEW_DIR, to be loaded on a PC (tools/test_state_move.sh).
STATE=${STATE:-$HOME/ar2-recomp/ref/bases/state_128417.state}; (cd "$Z"; cp "$STATE" ActRaiser2_slot2.state; python3 -c "import zipfile; zipfile.ZipFile('from pc.zip', 'w', 8).write('ActRaiser2_slot2.state')")
a push "$Z/from pc.zip" "$Q/from pc.zip" | tail -1
a shell am force-stop $I; a shell am start -W -n $I/.ActRaiser2Activity > /dev/null; sleep 10
at() { a shell input tap 1170 "$1"; sleep "${2:-4}"; }          # the lines of these pages stand 120 dots apart
[ -n "$(a shell ls $F/saves/save0.sav 2>/dev/null)" ] || { echo "no state in slot 1 yet: put there"; a push "$STATE" $F/saves/save0.sav | tail -1; a shell chown -R "$(a shell stat -c %u $F | tr -d '\r')" $F/saves; }
line 2; shot b-saves-page; next -; at 308; shot b-export-called-off; next "!"; at 308; shot b-export-failed; at 362; next x; at 308 6; shot b-exported; at 362
E="$(a shell ls $Q | tr -d '\r' | grep '^ActRaiser2_saves_' | tail -1)"; [ -n "$E" ] && a pull "$Q/$E" "$OUT/saves.zip" | tail -1 && python3 -m zipfile -l "$OUT/saves.zip" || { echo "NOT AS WANTED: nothing exported"; BAD=1; }
[ -z "$(a shell ls $F/export.tmp 2>/dev/null)" ] || { echo "NOT AS WANTED: export.tmp is left behind"; BAD=1; }
next "from pc.zip"; at 549 6; shot b-imported; at 362; shot b-saves-page-after; at 670; a shell ls -l $F/saves | tr -d '\r'
a shell cat $F/saves/save1.sav | cmp - "$STATE" && echo "the state from the PC is there, byte for byte" || { echo "NOT AS WANTED: the state from the PC"; BAD=1; }
turn 0; shot b-start-upright; turn 1; line 0 25; alive "playing again"
touch 71 71; for n in 1 2 3 4 5 6 7; do D; done; A; tap 225 604; tap 353 732; sleep 1; shot b-load-slot2; D; D; A; sleep 2; shot b-loaded-slot2; alive "the state from the PC"; turn 0; shot b-loaded-upright; turn 1
fi
# The phone is turned in play, in the stage loaded above, with AUTO (the user, 2027-01-01: what is beside the upright picture lives on, and is there at once in the wide one): SHAPE to AUTO by a
# finger, wide, upright, straight back, and ten turns in a row; pictures of each. The rules themselves: tools/test_turn.py, tools/turn_all.py.
if [ -z "$PART" ]; then
touch 71 71; D; A; for n in 1 2 3 4; do dot 232 40; done; shot t-shape-auto; touch 71 71; sleep 1; shot t-1-wide; turn 0; shot t-2-upright; turn 1; shot t-3-wide-again; alive "turned and back"
for n in 1 2 3 4 5; do turn 0; turn 1; done; shot t-4-after-ten-turns; alive "ten turns"; touch 71 71; D; A; dot 232 40; shot t-shape-4x3; touch 71 71
fi
# Fast forward's button (build 19), across from MENU: a touch switches it on, the sign stands at the bottom left, another switches it off. Then MENU hidden (CONTROLS, its line at dot
# 232, 110): gone, back by a tap in the corner, the next one opens the menu; the phone's Back opens it too.
tap 2258 71; sleep 2; shot f-fast-on; tap 2258 71; sleep 2; shot f-fast-off; alive "fast forward"
back() { a shell input keyevent 4; sleep "${1:-1}"; }
touch 71 71; for n in 1 2 3 4 5; do D; done; A; shot f-controls; see f-controls menu shown; dot 232 110; shot f-menu-hidden-line; see f-menu-hidden-line menu hidden; back; back 3; shot f-hidden; see f-hidden play hidden
touch 71 71; shot f-tapped-back; see f-tapped-back play shown; sleep 6; shot f-hidden-again; see f-hidden-again play hidden
# Shown for four seconds: the two taps in one go, this emulator is slow.
a shell "input swipe 71 71 74 71 600; sleep 1; input swipe 71 71 74 71 600"; sleep 3; shot f-opens-again; see f-opens-again menu either; back 6; shot f-closed-again; see f-closed-again play hidden
back 2; shot f-by-back; see f-by-back menu hidden; for n in 1 2 3 4 5; do D; done; A; dot 232 110; shot f-shown-line; see f-shown-line menu shown; back; back 2; shot f-shown; see f-shown play shown; alive "MENU hidden and shown"
turn 0; shot f-upright; see f-upright play shown; turn 1
# Put aside and closed by Android meanwhile, then opened again: it must go on in the game, without the start screen, with the ROM kept as a zip as here (the user's play note
# on ActRaiser 1, 2026-12-31: "archive, not a ROM"; builds 1 to 17 of this game had it too). After the ActRaiser 1 port.
shot r-before; a shell input keyevent 3; sleep 6; a shell am kill $I; sleep 2; [ -z "$(a shell pidof $I | tr -d '\r')" ] && echo "closed in the background" || { echo "NOT AS WANTED: it could not be closed in the background"; BAD=1; }
# grep -c reads to the end: with pipefail, grep -q can fail although the word is there (v0.21.0's first run said "no kept state", and the game went on all the same).
a shell ls $F | tr -d '\r' | grep -c background.state > /dev/null || { echo "NOT AS WANTED: no kept state"; BAD=1; }
a shell am start -W -n $I/.ActRaiser2Activity > /dev/null; sleep 10; shot r-after; alive "opened again"
cmp -s "$OUT/r-after.png" "$OUT/2-next-start.png" && { echo "NOT AS WANTED: it is in the start screen"; BAD=1; } || true
a shell ls $F | tr -d '\r' | grep -c background.state > /dev/null && { echo "NOT AS WANTED: the kept state was not used"; BAD=1; } || true
# A controller, made by Android's own "uinput" program: of the touch buttons only MENU stays (the user missed it in ActRaiser 1, 2026-12-31), and Select + Start held opens the menu.
if [ -n "$(a shell which uinput | tr -d '\r')" ]; then
  abs='{"code":%s,"info":{"value":0,"minimum":-32768,"maximum":32767,"fuzz":0,"flat":0,"resolution":0}}'
  { printf '{"id":1,"command":"register","name":"Test Pad","vid":1118,"pid":654,"bus":"usb","configuration":[{"type":100,"data":[1,3]},{"type":101,"data":[304,305,307,308,310,311,314,315,316,317,318]},{"type":103,"data":[0,1,3,4]}],"abs_info":['"$abs,$abs,$abs,$abs"']}\n' 0 1 3 4
    sleep 14; printf '{"id":1,"command":"inject","events":[1,314,1,1,315,1,0,0,0]}\n'; sleep 9; printf '{"id":1,"command":"inject","events":[1,314,0,1,315,0,0,0,0]}\n'; sleep 90; } | a shell uinput - > "$OUT/uinput.txt" 2>&1 &
  PAD=$!; sleep 6; a shell dumpsys input | grep -m1 "Test Pad" || { echo "NOT TESTED: no pretend controller"; BAD=1; }
  shot c-pad-sideways; sleep 17; shot c-pad-menu-by-select-start;          # the game counts 60 pictures for the hold: seconds in the slow emulator
   touch 71 71; shot c-pad-closed-by-touch; see c-pad-sideways play shown; see c-pad-menu-by-select-start menu shown; see c-pad-closed-by-touch play shown; touch 71 71; shot c-pad-menu-by-touch; see c-pad-menu-by-touch menu shown; dot 60 37; shot c-pad-tapped-line; touch 71 71; turn 0; shot c-pad-upright; see c-pad-upright play shown; turn 1
  closed c-pad-menu-by-select-start c-pad-closed-by-touch; cmp -s "$OUT/c-pad-menu-by-touch.png" "$OUT/c-pad-tapped-line.png" && { echo "NOT AS WANTED: with a controller a tapped line does nothing"; BAD=1; } || true
  kill $PAD 2>/dev/null || true; a shell pkill -f uinput || true; sleep 5; shot c-pad-gone; alive "controller in and out"
else echo "NOT TESTED: this Android has no uinput program"; BAD=1; fi
# Shorter screens: the menu is drawn at 2/3 of the picture's height, in its middle, between the buttons; every word must still be readable. MENU: .066 of
# the height. A finger there on PICTURE (its dot 60, 34; tapped a little higher, as the menu is not exactly 2/3 on every screen) and on that page on the line BACK (dot 150, 149: on a tablet its word lies under the cross). Up to build 16's first run the test touched the place in a menu
# of full size, where nothing is now, and did not notice.
for size in 1080x1920 1536x2048; do
  a shell wm size $size; sleep 7; H=${size%x*}; W=${size#*x}; m=$((H * 66 / 1000)); shot "8-$size-game"; touch $m $m; shot "8-$size-menu"
  small() { a shell input tap $((W / 2 + ($1 - 128) * H * 4 / 3 / 256 * 2 / 3)) $((H / 2 + ($2 - 112) * H / 224 * 2 / 3)); sleep 1; }
  small 60 30; shot "8-$size-picture"; small 150 149; shot "8-$size-back"
  cmp -s "$OUT/8-$size-menu.png" "$OUT/8-$size-picture.png" && { echo "NOT AS WANTED: a tap did nothing ($size)"; BAD=1; } || true
  cmp -s "$OUT/8-$size-picture.png" "$OUT/8-$size-back.png" && { echo "NOT AS WANTED: BACK did nothing ($size)"; BAD=1; } || true
  touch $m $m; alive "$size"
done
a shell wm size reset; sleep 5
# CONTINUE: played for minutes by now, in a stage. Ended hard, started again: the start screen offers it as its first line, and it goes on in the stage, not at the title. Then CHECK FOR UPDATE
# (the fifth line now, 130 dots apart): it asks the real GitHub, or says that there is no connection; nothing is fetched.
a shell cat $F/saves/continue.txt | tr -d '\r' || { echo "NOT AS WANTED: no place was kept"; BAD=1; }
a shell am force-stop $I; a shell am start -W -n $I/.ActRaiser2Activity > /dev/null; sleep 10; shot g-start-with-continue
a shell input tap 1742 $((130 * 4 + 146)); sleep 8; shot g-update; a shell input keyevent 4; sleep 3; shot g-back
a shell input tap 1742 146; sleep 15; shot g-continued; alive "CONTINUE"; see g-continued play shown
cmp -s "$OUT/g-start-with-continue.png" "$OUT/g-update.png" && { echo "NOT AS WANTED: no update page"; BAD=1; } || true
a shell am start -a android.settings.APPLICATION_DETAILS_SETTINGS -d package:$I > /dev/null; sleep 5; shot 9-icon; a shell am start -n $I/.ActRaiser2Activity > /dev/null; sleep 4; alive "back in the app"
a logcat -d -s SDL:* AndroidRuntime:E DEBUG:F ActRaiser2:* > "$OUT/log.txt" || true; [ -z "$BAD" ] || exit 1
echo "look at the pictures in $OUT"

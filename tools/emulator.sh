#!/bin/bash
# The shared Android emulator (Android 14, x86_64) without a window. Run in WSL; needs a ticket; one at a time.
#   bash emulator.sh start | stop | shot OUT.png | tap X Y
# Its memory: EMU_MB, 1536 at first (2048 took Windows down to 0.76 GB free on 2026-12-31). The virtual phone lives in ~/ar2-recomp/android/avd. "adb root" works on it, a real phone does not allow that.
set -eo pipefail
source "$HOME/android/env.sh"
export ANDROID_AVD_HOME=$HOME/ar2-recomp/android/avd; mkdir -p "$ANDROID_AVD_HOME"
S="-s emulator-5580"
case $1 in
start)
  [ -d "$ANDROID_AVD_HOME/ar2.avd" ] || echo no | "$ANDROID_HOME/cmdline-tools/latest/bin/avdmanager" create avd -n ar2 \
    -k "system-images;android-34;aosp_atd;x86_64" -d pixel_5
  nohup nice -n 15 "$ANDROID_HOME/emulator/emulator" -avd ar2 -port 5580 -no-window -no-audio -no-boot-anim -no-snapshot \
    -no-metrics -gpu swiftshader_indirect -memory "${EMU_MB:-1536}" -cores 2 > "$HOME/ar2-recomp/logs/emulator.log" 2>&1 &
  echo $! > "$HOME/ar2-recomp/android/emulator.pid"
  for _ in $(seq 90); do
    [ "$(timeout 5 adb $S shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && { adb $S root; echo up; exit 0; }
    kill -0 "$(cat "$HOME/ar2-recomp/android/emulator.pid")" || { tail "$HOME/ar2-recomp/logs/emulator.log"; exit 1; }
    sleep 2
  done
  echo "not up after 3 minutes"; exit 1 ;;
stop) adb $S emu kill ;;
shot) adb $S exec-out screencap -p > "$2" ;;
tap) adb $S shell input tap "$2" "$3" ;;
*) sed -n 2,5p "$0"; exit 2 ;;
esac

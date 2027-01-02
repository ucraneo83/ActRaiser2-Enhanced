#!/bin/bash
# Build the Android app, without the ROM and without any code made from it. Run in WSL; needs a ticket.
#   bash build_android.sh BUILD_NUMBER [arm64-v8a|x86_64 ...]     (default: arm64-v8a)
# Run setup_port.sh first. The APK is left in ~/ar2-recomp/android/ActRaiser2-Android.apk
set -eo pipefail
N=$1; shift; ABIS=${*:-arm64-v8a}; [ "$N" -gt 0 ]
D=$(cd "$(dirname "$0")/.." && pwd); P=${PROJECT:-$HOME/ar2-recomp/projects/Actraiser2SNESRecomp}
grep -q "AR2_BUILD \"$N\"" "$D/port/src/build_number.h" || { echo "port/src/build_number.h has another number"; exit 1; }
V=$(sed -n 's/.*AR2_PATCH "\([0-9]*\)".*/\1/p' "$D/port/src/build_number.h"); [ -n "$V" ]
W=$HOME/ar2-recomp/android; L=$HOME/ar2-recomp/logs; SDL=$W/SDL2; J=$W/app/app/src/main
source "$HOME/android/env.sh"
NDK=$ANDROID_HOME/ndk/27.3.13750724; BIN=$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin
mkdir -p "$W" "$L"
[ -d "$SDL" ] || cp -r "$HOME/android/src/SDL2-2.32.10" "$SDL"          # the shared copy is not touched
M="-ffile-prefix-map=$HOME=."
rm -rf "$W/app"; cp -r "$D/port/android" "$W/app"
for A in $ABIS; do
  B=$W/build-$A
  nice -n 15 cmake -S "$P" -B "$B" -G Ninja -DCMAKE_BUILD_TYPE=Release -DSNESRECOMP_BUILD_PROFILE=release -DCMAKE_TOOLCHAIN_FILE="$NDK/build/cmake/android.toolchain.cmake" \
    -DANDROID_ABI="$A" -DANDROID_PLATFORM=android-28 -DANDROID_STL=c++_static -DANDROID_SUPPORT_FLEXIBLE_PAGE_SIZES=ON \
    -DAR2_SDL2_SOURCE="$SDL" -DSNESRECOMP_SDL_BACKEND=SDL2 -DRECOMP_UI_SDL3=OFF -DSNESRECOMP_SDL3_FETCH=OFF \
    -DSNESRECOMP_INTERPRETER_ONLY=ON "-DCMAKE_C_FLAGS=$M" "-DCMAKE_CXX_FLAGS=$M" > "$L/cfg-$A.log" 2>&1 \
    || { tail -30 "$L/cfg-$A.log"; exit 1; }
  nice -n 15 ninja -C "$B" -j${JOBS:-2} Actraiser2SNESRecomp > "$L/bld-$A.log" 2>&1 \
    || { grep -m20 -A3 -E "error:|undefined symbol|FAILED" "$L/bld-$A.log"; exit 1; }
  mkdir -p "$J/jniLibs/$A"
  "$BIN/llvm-strip" --strip-unneeded -o "$J/jniLibs/$A/libmain.so" "$(find "$B" -name libmain.so -type f | head -1)"
  "$BIN/llvm-nm" -D --defined-only "$J/jniLibs/$A/libmain.so" | grep " T SDL_main$" > /dev/null || { echo "no SDL_main"; exit 1; }
done
# The same launcher files and accessibility package as the Steam Deck build.
C=$J/assets/content; mkdir -p "$C" "$J/java/org/libsdl"
cp -r "$P/build-deck/assets" "$P/build-deck/mods" "$C/"
find "$C" \( -name state.toml -o -name .gitkeep \) -delete
python3 -B "$D/tools/licences.py" "$P" "$SDL/LICENSE.txt" "$C/licenses"
cp -r "$SDL/android-project/app/src/main/java/org/libsdl/app" "$J/java/org/libsdl/"
cd "$W/app"
nice -n 15 gradle --offline --no-daemon --max-workers=${WORKERS:-2} --console=plain -Pbuild="$N" -Ppatch="$V" assembleRelease > "$L/apk.log" 2>&1 \
  || { grep -m30 -E "error|warning: \[|wrong|FAILED|Could not" -A4 "$L/apk.log"; exit 1; }
O=$W/ActRaiser2-Android.apk; rm -f "$O"
# The user's own signing key: kept outside the repository, used only through this script.
sh "$HOME/android/keys/sign.sh" app/build/outputs/apk/release/app-release-unsigned.apk "$O"
"$ANDROID_HOME/build-tools/34.0.0/apksigner" verify --min-sdk-version 28 "$O"; ls -l "$O"
T=$("$ANDROID_HOME/build-tools/34.0.0/aapt" dump badging "$O" | sed -n "s/^targetSdkVersion:'\([0-9]*\)'.*/\1/p"); echo "made for Android API $T"
[ "${T:-0}" -ge 34 ] || { echo "phones block an app made for an older Android"; exit 1; }
cd "$D/tools"; nice -n 15 python3 -B check_apk.py "$O"
# The two files that are handed out; an APK for the emulator only is not.
[[ " $ABIS " == *" arm64-v8a "* ]] || exit 0
R=${RELEASE:-$D/release}; mkdir -p "$R"; cp "$O" "$R/ActRaiser2-Android.apk"
sed -e "s/@VERSION@/v0.$N.$V/g; s/@DATE@/$(date +%F)/; s/@APK@/$(python3 -c "import sys,zlib; print('%08X' % zlib.crc32(open(sys.argv[1],'rb').read()))" "$O")/" \
  -e 's/$/\r/' "$D/docs/ANDROID-README.txt" > "$R/ActRaiser2-Android-README.txt"

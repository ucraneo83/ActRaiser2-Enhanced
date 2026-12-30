#!/bin/bash
# The Android app's search for the ROM (RomFile.java), run on a PC with your own ROM. WSL, a few seconds:
#   bash test_rom_file.sh ROM.sfc [YOUR_ZIP]
set -e
D=$(cd "$(dirname "$0")/.." && pwd); R=$(realpath "$1"); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
source "$HOME/android/env.sh"
javac -d "$T/c" "$D"/port/android/app/src/main/java/app/actraiser2/enhanced/RomFile.java "$D/tools/RomFileTest.java"
cd "$T"; mkdir -p in/folder
python3 -I "$D/tools/rom_test_files.py" "$R"
java -cp c app.actraiser2.enhanced.RomFileTest "$R" yes plain.sfc yes "any name.bin" yes header.smc no changed.sfc no short.sfc \
  no empty.sfc no broken.zip yes zip.zip yes "zip others first.zip" yes "zip stored.zip" no "zip without.zip" no "zip in zip.zip" ${2:+yes "$2"}

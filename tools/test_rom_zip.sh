#!/bin/bash
# The ROM inside a zip on Windows and the Steam Deck (port/src/rom_zip.h), with your own ROM. WSL, a few seconds, no ticket:
#   bash test_rom_zip.sh ROM.sfc [YOUR_ZIP]
set -e
D=$(cd "$(dirname "$0")/.." && pwd); R=$(realpath "$1"); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
N=$(grep -oE 'ROM_ZIP_WANTED_[A-Z]+=[0-9A-Fa-fxu]+' "$D/port/CMakeLists.txt" | sed 's/^/-D/')
gcc -O2 -Wall -Wextra -fsanitize=address,undefined $N -I"$D/port/src" "$D/tools/rom_zip_test.c" -o "$T/t"
cd "$T"; mkdir -p in/folder; python3 -I "$D/tools/rom_test_files.py" "$R"
./t "$R" yes plain.sfc yes "any name.bin" yes header.smc no changed.sfc no short.sfc no empty.sfc no broken.zip yes zip.zip \
  yes "zip others first.zip" yes "zip stored.zip" no "zip without.zip" no "zip in zip.zip" ${2:+yes "$2"}

#!/bin/bash
# Build the Steam Deck (Linux) and Windows programs without any code made from the ROM. Run in WSL; needs a ticket.
#   bash build_packages.sh deck|win|both|wide      (wide: the Linux program with the unfinished wide picture, in build-wide)
set -eo pipefail
P=${PROJECT:-$HOME/ar2-recomp/projects/Actraiser2SNESRecomp}; W=$HOME/quintet/tools/win; L=$HOME/ar2-recomp/logs
M="-ffile-prefix-map=$HOME=."                        # no folder names of this PC in the program
O="-G Ninja -DCMAKE_BUILD_TYPE=Release -DSNESRECOMP_SDL_BACKEND=SDL2 -DRECOMP_UI_SDL3=OFF -DSNESRECOMP_SDL3_FETCH=OFF
   -DSNESRECOMP_INTERPRETER_ONLY=ON"
cd "$P"; mkdir -p "$L"
D=build-deck; [ "$1" != wide ] || { D=build-wide; O="$O -DAR2_WIDESCREEN=ON"; }
if [ "$1" != win ]; then
  F="-include $P/patches/glibc_compat.h $M"
  nice -n 15 cmake -S . -B $D $O -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ "-DCMAKE_C_FLAGS=$F" \
    "-DCMAKE_CXX_FLAGS=$F" -DCMAKE_EXE_LINKER_FLAGS=-static-libgcc > "$L/cfg-deck.log" 2>&1
  nice -n 15 ninja -C $D -j2 > "$L/bld-deck.log" 2>&1; echo "$D built"
fi
if [ "$1" = win ] || [ "$1" = both ]; then
  # The framework looks for missing DLLs with a PowerShell script; there is none in WSL. pack.py checks them instead.
  nice -n 15 cmake -S . -B build-win $O -DCMAKE_TOOLCHAIN_FILE=$W/toolchain.cmake -DCMAKE_PREFIX_PATH=$W/sdl2 "-DCMAKE_C_FLAGS=$M" \
    "-DCMAKE_CXX_FLAGS=$M" -DCMAKE_EXE_LINKER_FLAGS=-static -D_SNESRECOMP_POWERSHELL=/usr/bin/true > "$L/cfg-win.log" 2>&1
  nice -n 15 ninja -C build-win -j2 > "$L/bld-win.log" 2>&1; echo "windows built"
fi

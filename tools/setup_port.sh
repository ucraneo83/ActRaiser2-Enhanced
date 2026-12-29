#!/bin/bash
# Put this repository's part (port/, patches/) into the snesrecomp project folder. Run in WSL.
#   bash setup_port.sh [PROJECT_DIR]
# The project itself comes from snesrecomp's scaffolder with your own ROM: see docs/BRINGUP.md.
set -e
D=$(cd "$(dirname "$0")/.." && pwd); P=${1:-$HOME/ar2-recomp/projects/Actraiser2SNESRecomp}
cp -r "$D"/port/. "$P"/; mkdir -p "$P/patches"; cp "$D"/patches/glibc_compat.h "$P/patches/"
one() { # REPOSITORY PATCH
  if git -C "$P/$1" apply --reverse --check "$2" 2>/dev/null; then echo "$1: patch already in"
  else git -C "$P/$1" apply "$2"; echo "$1: patched"; fi; }
one snesrecomp "$D/patches/snesrecomp-host.patch"
one recomp-ui "$D/patches/recomp-ui-sdl2-build.patch"

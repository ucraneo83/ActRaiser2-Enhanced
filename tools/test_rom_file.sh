#!/bin/bash
# The Android app's search for the ROM (RomFile.java), run on a PC with your own ROM. WSL, a few seconds:
#   bash test_rom_file.sh ROM.sfc [YOUR_ZIP]
set -e
D=$(cd "$(dirname "$0")/.." && pwd); R=$(realpath "$1"); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
source "$HOME/android/env.sh"
javac -d "$T/c" "$D"/port/android/app/src/main/java/app/actraiser2/enhanced/RomFile.java "$D/tools/RomFileTest.java"
cd "$T"; mkdir -p in/folder
python3 - "$R" <<'P'
import sys, zipfile
rom = open(sys.argv[1], 'rb').read()
w = lambda n, b: open(n, 'wb').write(b)
w('plain.sfc', rom); w('any name.bin', rom); w('header.smc', bytes(512) + rom); w('changed.sfc', rom[:-1] + bytes([rom[-1] ^ 1]))
w('short.sfc', rom[:-1000]); w('empty.sfc', b''); w('broken.zip', b'PK\x03\x04' + rom[:5000])
def z(name, files, how=zipfile.ZIP_DEFLATED):
    with zipfile.ZipFile(name, 'w', how) as f:
        for n, b in files: f.writestr(n, b)
z('zip.zip', [('ActRaiser 2 (USA).sfc', rom)])
z('zip others first.zip', [('read me.txt', b'x'), ('big.bin', bytes(9 << 20)), ('changed.sfc', rom[:-1] + b'\0'), ('a/b/Ünïcode.smc', bytes(512) + rom)])
z('zip stored.zip', [('x.sfc', rom)], zipfile.ZIP_STORED)
z('zip without.zip', [('read me.txt', b'x')])
z('zip in zip.zip', [('inner.zip', open('zip.zip', 'rb').read())])
P
java -cp c app.actraiser2.enhanced.RomFileTest "$R" yes plain.sfc yes "any name.bin" yes header.smc no changed.sfc no short.sfc \
  no empty.sfc no broken.zip yes zip.zip yes "zip others first.zip" yes "zip stored.zip" no "zip without.zip" no "zip in zip.zip" ${2:+yes "$2"}

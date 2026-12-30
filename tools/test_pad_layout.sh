#!/bin/bash
# The Android app's buttons on the screen, checked on a PC for many screen sizes, upright and sideways. WSL, a few seconds, no ticket.
#   bash test_pad_layout.sh [WIDTHxHEIGHT OUT.png ...]      LOOK AT the pictures.
set -e
D=$(cd "$(dirname "$0")/.." && pwd); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
source "$HOME/android/env.sh"
javac -d "$T" "$D"/port/android/app/src/main/java/app/actraiser2/enhanced/PadLayout.java "$D/tools/PadLayoutTest.java"
java -Djava.awt.headless=true -cp "$T" app.actraiser2.enhanced.PadLayoutTest "$@"

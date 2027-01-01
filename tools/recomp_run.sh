#!/usr/bin/env bash
# Run a snesrecomp build without a window: scripted input, PNG frames, WAV sound, log.
#   recomp_run.sh EXE ROM OUT_DIR FRAMES EVERY [SCRIPT] [extra host options, e.g. --load-state FILE]
# SCRIPT uses snesrecomp's --script grammar (wait N / press start 6 / savestate 1 ...); "-" for none.
# OUT_DIR must not exist yet. PNGs are about 6 MB each: delete them afterwards.
# Longer runs need a WSL Director ticket.
set -euo pipefail
[ $# -ge 5 ] || { sed -n '2,6p' "$0"; exit 2; }
exe=$(realpath "$1"); rom=$(realpath "$2"); out=$(realpath -m "$3"); frames=$4 every=$5
shift 5
input=()
if [ $# -gt 0 ]; then
    [ "$1" = "-" ] || input=(--script "$(realpath "$1")")
    shift
fi
[ ! -e "$out" ] || { echo "already exists: $out" >&2; exit 2; }
mkdir -p "$out/cap" "$out/data"
[ -z "${DATA_FROM:-}" ] || cp -r "$DATA_FROM"/. "$out/data/"          # settings of an earlier run
printf '[Graphics]\nOutputMethod = SDL-Software\n' > "$out/data/config.ini"
[ -z "${AR2_ASPECT:-}" ] || printf 'IgnoreAspectRatio = 1\nWidescreen = 1\n' >> "$out/data/config.ini"      # 2 = 16:9, 3 = 16:10, in a build with the wide picture
[ -e "$out/data/menu.ini" ] || printf 'limitsprites=1\nslowdown=1\n' > "$out/data/menu.ini"          # as on the console, for comparisons with Snes9x
grep -q ^aspect= "$out/data/menu.ini" || echo "aspect=${AR2_ASPECT:-1}" >> "$out/data/menu.ini"      # 1 = 4:3
rc=0
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy nice -n 19 "$exe" --rom "$rom" --no-launcher \
    --data-dir "$out/data" --config "$out/data/config.ini" --capture-out "$out/cap" --capture-every "$every" \
    --capture-wav "$out/sound.wav" --exit-at-frame "$frames" --unpaced "${input[@]}" "$@" > "$out/run.log" 2>&1 || rc=$?
if [ ${#input[@]} -gt 0 ] && ! grep -q '^script: loaded' "$out/run.log"; then
    echo "WARNING: the input script was not loaded" >&2
    [ $rc -ne 0 ] || rc=3
fi
echo "exit $rc, $(ls "$out/cap" | wc -l) frames in $out/cap, log $out/run.log"
exit $rc

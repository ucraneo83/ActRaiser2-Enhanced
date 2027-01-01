"""Scrolling in a wide run, frame by frame, from its log: python3 tools/wide_scroll.py DIR   (WSL, no emulator, 2 s)

DIR is a run of tools/wide_check.py. Reports: places where the wide picture drops out for some frames inside a stage, sides
that change without the camera having moved that much, and steps of the shown camera that are not those of the game's camera."""
import os
import re
import sys

L = []
for i, t in enumerate(x for x in open(os.path.expanduser(sys.argv[1]) + '/run.log', errors='replace') if x.startswith('[wide]')):
    m = re.match(r'\[wide\] on=(\d)(\d) cam=(-?\d+),(-?\d+) \(memory (\d+),(\d+)\) width (\d+) sides (\d+)\+(\d+) of (\d+)', t)
    if m:
        L.append((i, *map(int, m.groups())))
moved = {'right': 0, 'left': 0, 'down': 0, 'up': 0}
jumps, sides, drops, apart, second = [], [], [], 0, 0
for a, b in zip(L, L[1:]):
    if a[1] and b[1] and a[7] == b[7]:
        dx, dy = b[3] - a[3], b[4] - a[4]
        moved['right'] += dx > 0
        moved['left'] += dx < 0
        moved['down'] += dy > 0
        moved['up'] += dy < 0
        if abs(dx) > 8 or abs(dy) > 12:
            jumps.append((b[0], dx, dy))
        if abs(b[8] - a[8]) > abs(dx) or abs(b[9] - a[9]) > abs(dx):
            sides.append((b[0], a[8:10], b[8:10], dx))
        second += b[2] != a[2]
on = [x for x in L if x[1]]
apart = sum(abs(x[3] - x[5]) > 8 or abs(x[4] - x[6]) > 12 for x in on)
i = 0
while i < len(L):
    if not L[i][1]:
        k = i
        while k < len(L) and not L[k][1]:
            k += 1
        if i and k < len(L) and L[i - 1][7] == L[k][7] and k - i < 120:
            drops.append((L[i][0], k - i, L[i][3:7]))
        i = k
    i += 1
print(len(L), 'frames,', len(on), 'wide; frames that scroll', moved)
print('camera jumps', len(jumps), jumps[:8])
print('sides that change more than the camera moved', len(sides), sides[:8])
print('dropouts of the wide picture inside a room', len(drops), drops[:8])
print('layer 2 switches between its map and picture memory', second)
print('shown camera more than 8 (12) dots from the game\'s', apart)
sys.exit(bool(sides or drops or second or jumps or not on))

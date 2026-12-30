"""The whole room the game has in memory, also where nobody has been: python3 tools/room_map.py STAGE OUT.png [ROOM_NUMBER_FROM_0]
(WSL, ~5 s, no emulator)

Reads the last place of that part in the archive x_STAGE.pkl (tools/playthrough.py). Layer 1 only, in grey; circles are the
places the search has reached, squares the game's objects. Numbers at the edges are the game's own dots, as GUIDE wants
them. The picture comes from the game: never commit it."""
import os
import pickle
import sys
import zlib

import numpy as np
from PIL import Image, ImageDraw


def blocks(b):
    b = b[b.index(b'#!s9xsnp'):]
    i, o = b.index(b'\n') + 1, {}
    while i + 11 <= len(b) and b[i + 4:i + 10].isdigit():
        n = int(b[i + 4:i + 10])
        o[b[i:i + 3].decode()] = b[i + 11:i + 11 + n]
        i += 11 + n
    return o


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.setrecursionlimit(100000)
    arch, rooms = pickle.load(open(os.path.expanduser(f'~/ar2-recomp/ref/x_{sys.argv[1]}.pkl'), 'rb'))
    q = list(rooms)[int(sys.argv[3]) if len(sys.argv) > 3 else -1]
    keys = [k for k in arch if k[:3] == q]
    s = blocks(zlib.decompress(arch[keys[-1]][4]))
    ram, vram, regs = s['RAM'], np.frombuffer(s['VRA'], np.uint8), s['FIL']
    w = lambda a: ram[a] | ram[a + 1] << 8
    cols, rows, base = w(0x58c) >> 4, (w(0x594) + 224) >> 4, (regs[0x210b] & 15) << 13
    im = np.zeros((rows * 16, cols * 16), np.uint8)
    for by in range(rows):
        for bx in range(cols):
            e = 0x2000 + ram[0x8000 + by * cols + bx] * 8
            for i in range(4):
                v = w(e + i * 2)
                t = (base // 32 + (v & 0x3ff)) & 0x7ff
                a = vram[t * 32:t * 32 + 32]
                if len(a) < 32:
                    continue
                b = np.unpackbits(a[[[y * 2, y * 2 + 1, y * 2 + 16, y * 2 + 17] for y in range(8)]][..., None], axis=2)
                c = b[:, 0] + 2 * b[:, 1] + 4 * b[:, 2] + 8 * b[:, 3]
                c = c[:, ::-1] if v & 0x4000 else c
                c = c[::-1] if v & 0x8000 else c
                y, x = by * 16 + (i >> 1) * 8, bx * 16 + (i & 1) * 8
                im[y:y + 8, x:x + 8] = c * 15
    m = Image.new('RGB', (cols * 16 + 40, rows * 16 + 16))
    m.paste(Image.fromarray(im).convert('RGB'), (40, 16))
    d = ImageDraw.Draw(m)
    for x in range(0, cols * 16, 128):
        d.text((40 + x, 2), str(x), fill='yellow')
        d.line((40 + x, 14, 40 + x, m.height), fill=(90, 90, 0))
    for y in range(0, rows * 16, 64):
        d.text((2, 16 + y), str(y), fill='yellow')
        d.line((36, 16 + y, m.width, 16 + y), fill=(90, 90, 0))
    for k in keys:
        g = 24 if k[3] == -99 else 48                        # as in explore.cell
        x, y = 40 + k[4] * g, 16 + k[5] * g
        d.ellipse((x - 3, y - 3, x + 3, y + 3), outline='lime')
    o, n = w(0x87f), 0
    while o and n < 256:
        x, y = 40 + w(o), 16 + w(o + 2)
        d.rectangle((x - 5, y - 5, x + 5, y + 5), outline='red' if o != w(0x649) else 'cyan')
        o, n = w(o + 0x2c), n + 1
    m.save(sys.argv[2])
    print('parts', list(rooms), 'this one', q, 'room', cols * 16, 'x', rows * 16, 'places', len(keys), 'objects', n)


if __name__ == '__main__':
    main()

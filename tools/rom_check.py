"""Look for pieces of the ROM in files that are to be handed out."""
import os

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def counting(c):
    """Evenly rising bytes or 16-bit words: found in any program."""
    v = [list(c)] + [[int.from_bytes(c[i:i + 2], e) for i in range(o, 31, 2)] for o in (0, 1) for e in ('big', 'little')]
    return any(len({(y - x) % (256 if k == 0 else 65536) for x, y in zip(w, w[1:])}) == 1 for k, w in enumerate(v))


ROM = D + '/roms/ActRaiser 2 (USA).sfc'
if not os.path.exists(ROM):                    # a second working copy has no roms folder
    ROM = os.path.expanduser('~/ar2-recomp/ActRaiser2.sfc')
rom = open(ROM, 'rb').read()
chunks = {rom[i:i + 32] for i in range(0, len(rom) - 31, 32)}
chunks = {c for c in chunks if len(set(c)) > 12 and not counting(c)}


def rom_bytes(data):
    return [data[i:i + 32] for i in range(len(data) - 31) if data[i:i + 32] in chunks]


assert rom_bytes(b'xyz' + rom[0x8000:0x10000]), 'the ROM check finds nothing even in the ROM'

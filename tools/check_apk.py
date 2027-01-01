"""Check a finished APK: python3 tools/check_apk.py FILE.apk   (WSL, about 20 s)
No ROM, save or piece of the ROM; nothing of this user's name; the files the program needs are there."""
import os, sys, zipfile, zlib
import licences
from rom_check import chunks, rom_bytes

path = sys.argv[1]
user = os.environ['USER'].lower().encode()
with zipfile.ZipFile(path) as z:
    assert z.testzip() is None
    names = z.namelist()
    for n in names:
        data = z.read(n)
        assert not n.lower().endswith(('.sfc', '.smc', '.srm', '.sav', '.cfg', '.state')), n
        # The certificate is the user's own; it is reported, not refused.
        if user in data.lower().replace(b'ucraneo83/actraiser2', b''):          # the public address of CHECK FOR UPDATE
            assert n.startswith('META-INF/'), f'user name in {n}'
            print('user name in the signature file', n)
        hit = rom_bytes(data)
        assert not hit, (n, len(hit), hit[0].hex())
assert user not in open(path, 'rb').read().lower().replace(b'ucraneo83/actraiser2', b''), 'user name in the signature block'
abis = sorted({n.split('/')[1] for n in names if n.startswith('lib/')})
for need in ['classes.dex', 'assets/content/assets/fonts/LatoLatin-Regular.ttf', 'assets/content/assets/img/pad.tga',
             'assets/content/mods/preloaded/packages/actraiser2.accessibility/1.0.0/manifest.toml',
             *('assets/content/licenses/' + n for n in licences.NAMES)] + [f'lib/{a}/libmain.so' for a in abis]:
    assert need in names, need + ' is missing'
assert abis
# The library's pictures with the console maker's marks must not be handed out.
assert not [n for n in names if n.endswith('brand_mark.tga')], 'brand_mark.tga'
OURS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'port', 'assets')
for f in ('brand_game.tga', 'pad.tga'):
    assert zipfile.ZipFile(path).read('assets/content/assets/img/' + f) == open(f'{OURS}/{f}', 'rb').read(), f + ' is not ours'
print(f'APK checks passed: {len(names)} files, {" ".join(abis)}, {len(chunks)} pieces of the ROM looked for,',
      os.path.getsize(path), 'bytes, CRC32 %08X' % zlib.crc32(open(path, 'rb').read()))

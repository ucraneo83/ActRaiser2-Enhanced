"""Pack build-deck and build-win of the project into the two release archives. Run in WSL:
     python3 tools/pack.py BUILD_NUMBER OUT_DIR
Method of Quintet Recomp's tests/pack.py and U.N. Squadron's tools/pack.py. It stops when a package holds a ROM,
a save, bytes of the ROM or this user's name, or when the Linux program asks for more than glibc 2.35."""
import datetime, os, re, shutil, subprocess, sys, tarfile, zipfile, zlib

H = os.path.expanduser('~')
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.environ.get('PROJECT', H + '/ar2-recomp/projects/Actraiser2SNESRecomp')
SDL2 = H + '/quintet/tools/win/sdl2'
T = H + '/ar2-recomp/pkg'
NAME, EXE = 'ActRaiser2', 'Actraiser2SNESRecomp'
WINDOWS = {x + '.dll' for x in '''advapi32 bcrypt comctl32 comdlg32 d2d1 dbghelp dwmapi dwrite gdi32 imm32 iphlpapi kernel32 msvcrt
    ole32 oleaut32 opengl32 rpcrt4 setupapi shell32 shlwapi user32 uuid version winhttp winmm ws2_32'''.split()} | {'sdl2.dll'}
number, OUT = sys.argv[1], os.path.abspath(sys.argv[2])
crc = lambda p: '%08X' % zlib.crc32(open(p, 'rb').read())


def counting(c):
    """Evenly rising bytes or 16-bit words: found in any program."""
    v = [list(c)] + [[int.from_bytes(c[i:i + 2], e) for i in range(o, 31, 2)] for o in (0, 1) for e in ('big', 'little')]
    return any(len({(y - x) % (256 if k == 0 else 65536) for x, y in zip(w, w[1:])}) == 1 for k, w in enumerate(v))


rom = open(D + '/roms/ActRaiser 2 (USA).sfc', 'rb').read()
chunks = {rom[i:i + 32] for i in range(0, len(rom) - 31, 32)}
chunks = {c for c in chunks if len(set(c)) > 12 and not counting(c)}


def rom_bytes(data):
    return [data[i:i + 32] for i in range(len(data) - 31) if data[i:i + 32] in chunks]


assert rom_bytes(b'xyz' + rom[0x8000:0x10000]), 'the ROM check finds nothing even in the ROM'

shutil.rmtree(T, ignore_errors=True)
os.makedirs(T)
os.makedirs(OUT, exist_ok=True)
progs = {}
for plat, build, exe in (('Windows', 'build-win', EXE + '.exe'), ('SteamDeck', 'build-deck', EXE)):
    d = f'{T}/{NAME}-{plat}'
    os.makedirs(d + '/licenses')
    for y in ('assets', 'mods'):
        shutil.copytree(f'{S}/{build}/{y}', f'{d}/{y}', ignore=shutil.ignore_patterns('state.toml', '.gitkeep'))
    q = f'{d}/{exe}'
    shutil.copy(f'{S}/{build}/{exe}', q)
    if plat == 'SteamDeck':
        subprocess.run(['strip', q], check=True)
        os.chmod(q, 0o755)
        asked = subprocess.run(['objdump', '-T', q], check=True, capture_output=True, text=True).stdout
        top = max(tuple(map(int, v.split('.'))) for v in re.findall(r'GLIBC_([0-9.]+)', asked))
        assert top <= (2, 35), f'asks for glibc {top}'
        print('highest glibc:', top)
    else:
        subprocess.run([H + '/quintet/tools/win/llvm-mingw/bin/llvm-strip', q], check=True)
        # This SDL2.dll was built here and names source folders of this PC in its messages: same length, no name.
        dll, home = open(SDL2 + '/bin/SDL2.dll', 'rb').read(), (H + '/').encode()
        open(d + '/SDL2.dll', 'wb').write(dll.replace(home, b'/' + b'-' * (len(home) - 2) + b'/'))
        for f in (q, d + '/SDL2.dll'):
            text = subprocess.run([H + '/quintet/tools/win/llvm-mingw/bin/llvm-objdump', '-p', f], check=True,
                                  capture_output=True, text=True).stdout
            need = {x.lower() for x in re.findall(r'DLL Name: (\S+)', text)}
            extra = {x for x in need if x not in WINDOWS and not x.startswith('api-ms-win-crt-')}
            assert need and not extra, f'{f} needs {extra}'
    for a, t in ((S + '/LICENSE', 'LICENSE.txt'), (S + '/snesrecomp/LICENSE', 'LICENSE-snesrecomp.txt'),
                 (S + '/snesrecomp/THIRD_PARTY_ATTRIBUTION.md', 'THIRD_PARTY_ATTRIBUTION.txt'),
                 (S + '/recomp-ui/LICENSE', 'LICENSE-recomp-ui.txt'), (D + '/docs/CREDITS.md', 'CREDITS.txt'),
                 (SDL2 + '/share/licenses/SDL2/LICENSE.txt', 'LICENSE-SDL2.txt')):
        shutil.copy(a, f'{d}/licenses/{t}')
    progs[plat] = crc(q)

readme = open(D + '/docs/PACKAGE-README.txt', encoding='ascii').read()
for k, v in (('@BUILD@', number), ('@DATE@', datetime.date.today().isoformat()), ('@WIN@', progs['Windows']),
             ('@DECK@', progs['SteamDeck'])):
    assert k in readme, k
    readme = readme.replace(k, v)
open(f'{OUT}/{NAME}-README.txt', 'w', newline='').write(readme.replace('\n', '\r\n'))
shutil.copy(D + '/docs/TESTING.md', f'{OUT}/{NAME}-TESTING.md')

user = os.environ['USER'].lower().encode()
for plat in progs:
    d = f'{T}/{NAME}-{plat}'
    shutil.copy(f'{OUT}/{NAME}-README.txt', d + '/README.txt')
    for r, _, fs in os.walk(d):
        for f in fs:
            p = os.path.join(r, f)
            data = open(p, 'rb').read()
            assert not f.lower().endswith(('.sfc', '.smc', '.srm', '.sav', '.cfg', '.ini.bak')), p
            assert user not in data.lower(), f'user name in {p}'
            hit = rom_bytes(data)
            assert not hit, (p, len(hit), hit[0].hex())


def anonymous(t):
    t.uid = t.gid = 0
    t.uname = t.gname = ''
    return t


os.chdir(T)
deck, win = f'{OUT}/{NAME}-SteamDeck.tar.gz', f'{OUT}/{NAME}-Windows.zip'
with tarfile.open(deck, 'w:gz') as t:
    t.add(NAME + '-SteamDeck', filter=anonymous)
if os.path.exists(win):
    os.remove(win)
subprocess.run(['zip', '-qr', win, NAME + '-Windows'], check=True)

with tarfile.open(deck) as t:
    m = t.getmember(f'{NAME}-SteamDeck/{EXE}')
    assert m.mode & 0o111 and '%08X' % zlib.crc32(t.extractfile(m).read()) == progs['SteamDeck']
    n1 = len(t.getnames())
with zipfile.ZipFile(win) as z:
    assert z.testzip() is None and '%08X' % zlib.crc32(z.read(f'{NAME}-Windows/{EXE}.exe')) == progs['Windows']
    n2 = len(z.namelist())
print(f'package checks passed; {len(chunks)} pieces of the ROM looked for; {n1} and {n2} entries')
for f in sorted(os.listdir(OUT)):
    print(f, os.path.getsize(f'{OUT}/{f}'), crc(f'{OUT}/{f}'))

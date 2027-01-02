"""Pack build-deck and build-win of the project into the two release archives. Run in WSL:
     python3 tools/pack.py BUILD_NUMBER OUT_DIR
Method of Quintet Recomp's tests/pack.py and U.N. Squadron's tools/pack.py. It stops when a package holds a ROM,
a save, bytes of the ROM or this user's name, or when the Linux program asks for more than glibc 2.35."""
import datetime, hashlib, os, re, shutil, subprocess, sys, tarfile, zipfile, zlib
import licences
from rom_check import chunks, rom_bytes

H = os.path.expanduser('~')
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.environ.get('PROJECT', H + '/ar2-recomp/projects/Actraiser2SNESRecomp')
SDL2 = H + '/quintet/tools/win/sdl2'          # for its licence text
DLL, DLL_SHA256 = H + '/ar2-recomp/sdl2-official/SDL2.dll', 'b37740a72a7a9706216df9f0134894bb7a850b356fd149398c67d874cbcfacb4'
T = H + '/ar2-recomp/pkg'
NAME, EXE = 'ActRaiser2', 'Actraiser2SNESRecomp'
WINDOWS = {x + '.dll' for x in '''advapi32 bcrypt comctl32 comdlg32 d2d1 dbghelp dwmapi dwrite gdi32 imm32 iphlpapi kernel32 msvcrt
    ole32 oleaut32 opengl32 rpcrt4 setupapi shell32 shlwapi user32 uuid version winhttp winmm ws2_32'''.split()} | {'sdl2.dll'}
if not __debug__:
    sys.exit('not with -O: every check here is an assert')
number, OUT = sys.argv[1], os.path.abspath(sys.argv[2])
assert f'AR2_BUILD "{number}"' in open(D + '/port/src/build_number.h').read(), 'port/src/build_number.h has another number'
VERSION = f'v0.{number}.' + re.search(r'AR2_PATCH "(\d+)"', open(D + '/port/src/build_number.h').read())[1]          # the user's rule of 2027-01-01: one form, everywhere
crc = lambda p: '%08X' % zlib.crc32(open(p, 'rb').read())

shutil.rmtree(T, ignore_errors=True)
os.makedirs(T)
os.makedirs(OUT, exist_ok=True)
progs = {}
for plat, build, exe in (('Windows', 'build-win', EXE + '.exe'), ('SteamDeck', 'build-deck', EXE)):
    d = f'{T}/{NAME}-{plat}'
    os.makedirs(d)
    for y in ('assets', 'mods'):
        shutil.copytree(f'{S}/{build}/{y}', f'{d}/{y}', ignore=shutil.ignore_patterns('state.toml', '.gitkeep'))
    # The library's pictures with the console maker's marks must not be handed out; ours are drawn by make_mark.py.
    for f in ('brand_game.tga', 'pad.tga'):
        assert crc(f'{d}/assets/img/{f}') == crc(f'{D}/port/assets/{f}'), f + ' is not ours'
    assert not os.path.exists(d + '/assets/img/brand_mark.tga'), 'brand_mark.tga'
    q = f'{d}/{exe}'
    shutil.copy(f'{S}/{build}/{exe}', q)
    if plat == 'SteamDeck':
        subprocess.run(['strip', q], check=True)
        os.chmod(q, 0o755)
        asked = subprocess.run(['objdump', '-T', q], check=True, capture_output=True, text=True).stdout
        top = max(tuple(map(int, v.split('.'))) for v in re.findall(r'GLIBC_([0-9.]+)', asked))
        assert top <= (2, 35), f'asks for glibc {top}'
        print('highest glibc:', top)
        # The installer (Quintet Recomp's): a folder with the script, the game's names and the cartridge as its icon, and the file to open.
        os.makedirs(d + '/install')
        shutil.copy(D + '/steamdeck/install.sh', d + '/install/')
        start = d + '/Install on Steam Deck.desktop'
        shutil.copy(D + '/steamdeck/Install on Steam Deck.desktop', start)
        for f in (start, d + '/install/install.sh'):
            assert b'\r' not in open(f, 'rb').read(), f
            os.chmod(f, 0o755)
        open(d + '/install/game.conf', 'w', newline='').write(f"TITLE='ActRaiser 2'\nNAME={NAME}\nEXE={EXE}\nVERSION={VERSION}\nOLDEXE=\n")
        subprocess.run(['python3', D + '/tools/cart_icon.py', d + '/install/icon.png', '420084', 'AD0000'], check=True)
    else:
        subprocess.run([H + '/quintet/tools/win/llvm-mingw/bin/llvm-strip', q], check=True)
        # The SDL project's own library (release 2.32.10, SDL2-2.32.10-win32-x64.zip from github.com/libsdl-org/SDL), not the one built here for linking: Windows
        # Defender took that one for a virus on 2026-12-31 (Bearfoos.B!ml, an automatic guess).
        assert hashlib.sha256(open(DLL, 'rb').read()).hexdigest() == DLL_SHA256, 'another SDL2.dll'
        shutil.copy(DLL, d + '/SDL2.dll')
        given = set(re.findall(r'(?m)^\s+\d+\s+0x[0-9a-f]+\s+(\w+)', subprocess.run([H + '/quintet/tools/win/llvm-mingw/bin/llvm-objdump', '-p', DLL], check=True, capture_output=True, text=True).stdout))
        wants = subprocess.run([H + '/quintet/tools/win/llvm-mingw/bin/llvm-objdump', '-p', q], check=True, capture_output=True, text=True).stdout.lower().split('dll name: sdl2.dll')[1].split('dll name:')[0]
        wants = {x for x in re.findall(r'\bsdl_\w+', wants)}
        assert wants and wants <= {x.lower() for x in given}, ('SDL2.dll lacks', wants - {x.lower() for x in given})
        print(len(wants), 'functions of SDL2.dll asked for, all there')
        for f in (q, d + '/SDL2.dll'):
            text = subprocess.run([H + '/quintet/tools/win/llvm-mingw/bin/llvm-objdump', '-p', f], check=True,
                                  capture_output=True, text=True).stdout
            need = {x.lower() for x in re.findall(r'DLL Name: (\S+)', text)}
            extra = {x for x in need if x not in WINDOWS and not x.startswith('api-ms-win-crt-')}
            assert need and not extra, f'{f} needs {extra}'
    licences.copy(S, SDL2 + '/share/licenses/SDL2/LICENSE.txt', d + '/licenses')
    assert open(d + '/licenses/CREDITS.txt', encoding='utf-8').read() == open(D + '/docs/CREDITS.md', encoding='utf-8').read(), 'CREDITS.txt is not the one in docs'
    rules = open(f'{S}/{build}/build.ninja').read()
    assert 'SNESRECOMP_BUILD_PROFILE:STRING=release' in open(f'{S}/{build}/CMakeCache.txt').read() and ' -O3 ' in rules and ' -O1 ' not in rules and ' -O0 ' not in rules, f'{build} is not built with full optimisation'
    data = open(q, 'rb').read()
    assert f'{VERSION}\0'.encode() in data, f'{q} is another build'
    assert f'\0{VERSION[1:]}\0'.encode() in data, f'{q} lacks its number alone: CHECK FOR UPDATE of an older version would refuse it'
    assert plat != 'Windows' or VERSION.encode('utf-16-le') in data, 'the version is not in the details of the program file'
    progs[plat] = crc(q)

readme = open(D + '/docs/PACKAGE-README.txt', encoding='ascii').read()
for k, v in (('@VERSION@', VERSION), ('@DATE@', datetime.date.today().isoformat()), ('@WIN@', progs['Windows']),
             ('@DECK@', progs['SteamDeck'])):
    assert k in readme, k
    readme = readme.replace(k, v)
open(f'{OUT}/{NAME}-README.txt', 'w', newline='').write(readme.replace('\n', '\r\n'))
shutil.copy(D + '/docs/TESTING.md', f'{OUT}/{NAME}-TESTING.md')

user, pc = os.environ['USER'].lower().encode(), os.uname().nodename.lower().encode()
for plat in progs:
    d = f'{T}/{NAME}-{plat}'
    shutil.copy(f'{OUT}/{NAME}-README.txt', d + '/README.txt')
    for r, _, fs in os.walk(d):
        for f in fs:
            p = os.path.join(r, f)
            data = open(p, 'rb').read()
            assert not f.lower().endswith(('.sfc', '.smc', '.srm', '.sav', '.cfg', '.ini.bak')), p
            plain = data.lower().replace(b'ucraneo83/actraiser2', b'')          # the public address CHECK FOR UPDATE asks; nothing else with that name
            assert user not in plain and pc not in plain, f'the name of the user or of this PC in {p}'
            hit = rom_bytes(data)
            assert not hit, (p, len(hit), hit[0].hex())


def anonymous(t):
    t.uid = t.gid = 0
    t.uname = t.gname = ''
    return t


os.chdir(T)
deck, win = f'{OUT}/{NAME}-SteamDeck.tar.gz', f'{OUT}/{NAME}-Windows.zip'          # the same names in every version (the user's rule)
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

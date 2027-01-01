"""EXPORT / IMPORT SAVES (port/src/save_files.c and the pages of start_screen.c), with real save states, without the game and without a window. WSL, no ticket, ~30 s:
     python3 tools/test_saves.py NEW_OUT_DIR
First the module alone: names in the zip, back again, files of other games, damaged ones, a full or closed folder. Then the pages, worked by START_SCRIPT, with a sheet of
pictures to look at. After Quintet Enhanced Recomp's tests/save_files.py and save_pages.py; same maintainer. Android's own file chooser: tools/test_android.sh."""
import glob
import io
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zipfile

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, A = HERE + '/port/src', os.path.expanduser('~/ar2-recomp')
P = os.environ.get('PROJECT', A + '/projects/Actraiser2SNESRecomp')
OUT = os.path.abspath(sys.argv[1])
os.makedirs(OUT)
W = tempfile.mkdtemp(prefix='ar2saves')
ROM = re.findall(r'ROM_ZIP_WANTED_\w+=[0-9A-Fa-fxu]+', open(HERE + '/port/CMakeLists.txt').read())
DEF = ' '.join('-D' + x for x in ROM)
CRC = re.search(r'CRC=0x([0-9A-Fa-f]+)', DEF)[1]
N, bad = 'ActRaiser2', 0
S = [open(f'{A}/ref/bases/state_{n}.state', 'rb').read() for n in ('128417', '018219', '055316')]
random.seed(3)
TH = struct.pack('<3I', 0x42485453, 128, 112) + b''.join(bytes((random.randrange(256), random.randrange(256), random.randrange(256), 255)) for _ in range(128 * 112))


def ok(what, got, want=True):
    global bad
    good = want(got) if callable(want) else got == want
    bad += not good
    print('ok  ' if good else 'BAD ', what, '' if good else f'-> {got!r}' + ('' if callable(want) else f' (wanted {want!r})'), flush=True)


# ---- the module ----
open(W + '/m.c', 'w').write(r'''#include "save_files.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int c,char**v){ uint32_t crc=strtoul(v[2],0,16);
 if(v[1][0]=='l'){ SaveFile f[kSaveMax]; int n=SaveFiles_List(crc,f); for(int i=0;i<n;i++)printf("%d ",f[i].slot); char z[200]; SaveFiles_ZipName(crc,z,200); printf("| %s\n",z); }
 if(v[1][0]=='e'){ SaveFile f[kSaveMax]; unsigned char w[kSaveMax]={0}; int n=SaveFiles_List(crc,f); for(int i=0;i<n;i++)for(int k=4;k<c;k++)if(atoi(v[k])==f[i].slot)w[i]=1; const char*e=SaveFiles_Export(crc,"test",f,c>4?w:0,n,v[3]); puts(e?e:"ok"); }
 if(v[1][0]=='i'){ SaveBag b; const char*e=SaveFiles_Open(crc,v[3],v[4],&b); if(e){printf("%s",e);if(b.refused)printf(" (%d %s)",b.refused,b.refused_name);puts("");SaveFiles_Free(&b);return 0;}
  for(int i=0;i<b.n;i++){ SaveFile*f=&b.f[i]; int s=f->slot; if(v[1][1]=='p'&&s==kSaveUnknown)f->slot=SaveFiles_FreeSlot(&b); const char*w=f->slot!=kSaveUnknown&&SaveFiles_There(f->slot,0)?SaveFiles_Same(f)?"=":"!":""; printf("%d%s%s%s%s%s%s ",s,f->pic?"p":"",f->ask&1?"u":"",f->ask&2?"s":"",f->ask&4?"g":"",w,v[1][1]=='p'?SaveFiles_Put(f,1)?"+":"-":""); }
  if(b.refused)printf("refused %d %s: %s",b.refused,b.refused_name,b.why);
  puts("|"); SaveFiles_Free(&b); }
 return 0; }''')
subprocess.run(f'gcc -std=c11 -D_GNU_SOURCE -g -fsanitize=address,undefined -Wall {DEF} -I{SRC} {W}/m.c {SRC}/save_files.c -o {W}/m', shell=True, check=True)


def run(at, *a):
    os.makedirs(f'{W}/{at}', exist_ok=True)
    p = subprocess.run([W + '/m', *map(str, a)], cwd=f'{W}/{at}', capture_output=True, text=True, errors='replace', timeout=60)
    return p.stdout.strip() + (' CRASH ' + p.stderr[:900] if p.returncode or p.stderr else '')


def put(at, name, d, t=1766000000):
    os.makedirs(f'{W}/{at}/saves', exist_ok=True)
    open(f'{W}/{at}/saves/{name}', 'wb').write(d)
    os.utime(f'{W}/{at}/saves/{name}', (t, t))


def get(at, name):
    p = f'{W}/{at}/saves/{name}'
    return open(p, 'rb').read() if os.path.exists(p) else None


def clear(at):
    shutil.rmtree(f'{W}/{at}/saves', ignore_errors=True)


def mk(name, files):
    with zipfile.ZipFile(f'{W}/{name}', 'w', zipfile.ZIP_DEFLATED) as z:
        for n, d in files:
            z.writestr(n, d)
    return f'{W}/{name}'


def give(name, d, mode='i'):
    open(W + '/x.bin', 'wb').write(d)
    return run('b', mode, CRC, W + '/x.bin', name)


put('a', 'save0.sav', S[0]), put('a', 'save0.sav.thumb', TH), put('a', 'save7.sav', S[1], 1766100000), put('a', 'save.srm', bytes(8192))
ok('list and the name of the zip', run('a', 'l', CRC), lambda s: re.match(r'0 7 \| ActRaiser2_saves_20\d\d-\d\d-\d\d_\d{4}\.zip$', s) is not None)
ok('export all', run('a', 'e', CRC, W + '/all.zip'), 'ok')
z = zipfile.ZipFile(W + '/all.zip')
ok('names in it, no battery memory', (z.testzip(), z.namelist()), (None, [N + '_slot1.state', N + '_slot1.png', N + '_slot8.state', 'about.txt']))
ok('the text speaks of no .srm', b'.srm' not in z.read('about.txt'))
p = Image.open(io.BytesIO(z.read(N + '_slot1.png')))
ok('the picture is the same', (p.size, p.convert('RGB').tobytes() == b''.join(bytes((TH[12 + k * 4 + 2], TH[12 + k * 4 + 1], TH[12 + k * 4])) for k in range(128 * 112))), ((128, 112), True))
ok('time kept', z.getinfo(N + '_slot8.state').date_time[:5], tuple(time.localtime(1766100000)[:5]))
ok('export one', (run('a', 'e', CRC, W + '/some.zip', 7), zipfile.ZipFile(W + '/some.zip').namelist()), ('ok', [N + '_slot8.state', 'about.txt']))
ok('export nothing', (run('a', 'e', CRC, W + '/none.zip', 5), os.path.exists(W + '/none.zip')), ('NOTHING IS CHOSEN', False))
ok('export to nowhere', run('a', 'e', CRC, W + '/no/such.zip'), 'THE FILE COULD NOT BE WRITTEN')
ok('our zip back, nothing to ask', run('b', 'ip', CRC, W + '/all.zip', ''), '0p+ 7+ |')
ok('bytes and pictures the same', [get('a', n) == get('b', n) for n in ('save0.sav', 'save0.sav.thumb', 'save7.sav')], [True] * 3)
ok('again: the same', run('b', 'i', CRC, W + '/all.zip', ''), '0p= 7= |')
put('b', 'save0.sav', S[2])
ok('another is there', run('b', 'ip', CRC, W + '/all.zip', ''), '0p!+ 7=+ |')
ok('the old one is kept', get('b', 'save0.sav.before') == S[2] and get('b', 'save0.sav') == S[0])
clear('b')
ok('ActRaiser2_slot3.state', give(N + '_slot3.state', S[0]), '2 |')
ok('capitals', give('ACTRAISER2_SLOT3.STATE', S[0]), '2 |')
ok('as a browser names it', give(N + '_slot4 (2).state', S[0]), '3 |')
ok('without a slot', give('ActRaiser 2 boss.state', S[0]), '99s |')
ok('the program\'s own name', give('save3.sav', S[0]), '3g |')
ok('a name that says nothing', give('boss.sav', S[0]), '99sg |')
for o, t in (('SoulBlazer', 'SOUL BLAZER'), ('IllusionOfGaia', 'ILLUSION OF GAIA'), ('Terranigma', 'TERRANIGMA'), ('ActRaiser', 'ACTRAISER')):
    ok('named after ' + o, give(o + '_slot1.state', S[0]), f'THE NAME SAYS {t} (1 {o}_slot1.state)')
ok('a battery memory', give(N + '.srm', bytes(range(256)) * 32), f'THIS GAME HAS PASSWORDS, NO SAVES (1 {N}.srm)')
for v in (19, 21):
    d = bytearray(S[0])
    d[0x34] = v
    ok(f'a state of version {v}', give('save1.sav', bytes(d)), 'A STATE OF ANOTHER GAME OR VERSION (1 save1.sav)')
ok('a state cut short', give('save1.sav', S[0][:400000]), 'A STATE OF ANOTHER GAME OR VERSION (1 save1.sav)')
ok('an empty file', give('save1.sav', b''), 'THE FILE COULD NOT BE READ')
ok('a zip without saves', run('b', 'i', CRC, mk('no.zip', [('a.txt', b'x')]), ''), 'NO SAVES IN THIS FILE')
ok('names that climb out', (run('b', 'ip', CRC, mk('evil.zip', [('../../save1.sav', S[0]), ('/etc/save2.sav', S[1])]), ''), sorted(os.listdir(W + '/b/saves'))), ('1g+ 2g+ |', ['save1.sav', 'save2.sav']))
ok('all twelve slots', run('b', 'i', CRC, mk('many.zip', [(f'{N}_slot{i}.state', S[i % 3]) for i in range(1, 13)]), '').count(' '), 12)
base, wrong, C = open(mk('small.zip', [('a.txt', b'x' * 50), (N + '_slot1.state', S[0]), ('about.txt', b'x' * 50)]), 'rb').read(), 0, 0
for k in range(200):                                       # damaged zips: refused, or the right state, never a crash
    b = bytearray(base)
    if k % 4 == 0:
        b = b[:random.randrange(len(b))]
    else:
        for _ in range(1 + k % 5):
            i = random.randrange(600)
            b[i if k % 2 else len(b) - 1 - i] = random.randrange(256)
    open(W + '/d.zip', 'wb').write(b)
    clear('b')
    C += 'CRASH' in run('b', 'ip', CRC, W + '/d.zip', 'd.zip')
    v = get('b', 'save0.sav')
    wrong += v is not None and v != S[0]
ok('200 damaged zips: crashes, wrong states', (C, wrong), (0, 0))
clear('b'), put('b', 'save5.sav', S[1])
open(W + '/x.sav', 'wb').write(S[0])
os.chmod(W + '/b/saves', 0o500)
ok('a folder that cannot be written', run('b', 'ip', CRC, W + '/x.sav', 'save3.sav'), '3g- |')
os.chmod(W + '/b/saves', 0o700)

# ---- the pages ----
X, d, pics = P + '/snesrecomp/runner/src', W + '/page', []
flags = subprocess.run('sdl2-config --cflags --libs', shell=True, capture_output=True, text=True).stdout.split('\n')
subprocess.run(f'gcc -O2 -w -fsanitize=address,undefined {DEF} -DSDL_MAIN_HANDLED -DSNESRECOMP_SDL3=0 -I{SRC} -I{X} -I{X}/desktop {flags[0]} {SRC}/start_screen.c {SRC}/save_files.c '
               f'{X}/snes_overlay_draw.c {HERE}/tools/start_unit.c -o {W}/x {flags[1]}', shell=True, check=True)
for s in ('saves', 'home/Downloads', 'f'):
    os.makedirs(f'{d}/{s}')


def go(name, script, size='1280x800', touch=False):
    for f in glob.glob(d + '/f/*'):
        os.remove(f)
    env = dict(os.environ, HOME=d + '/home', SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SDL_RENDER_DRIVER='software', ASAN_OPTIONS='detect_leaks=0', START_SCRIPT=script, START_SHOTS=d + '/f',
               START_SIZE=size, **({'START_TOUCH': '1'} if touch else {}))
    p = subprocess.run([W + '/x', A + '/ActRaiser2.sfc'], cwd=d, env=env, capture_output=True, text=True, timeout=60)
    if p.returncode or 'ERROR' in p.stderr or 'runtime error' in p.stderr:
        ok(name + ': ends well', p.stderr[-900:], '')
    shots = sorted(glob.glob(d + '/f/window_*.ppm'))
    pics.extend((f'{name} {k + 1}', Image.open(f).convert('RGB')) for k, f in enumerate(shots))
    return len(shots)


def only(name, files=None, data=None):                     # the one file in the folder Downloads
    for f in glob.glob(d + '/home/Downloads/*'):
        os.remove(f)
    if files is not None:
        with zipfile.ZipFile(f'{d}/home/Downloads/{name}', 'w') as q:
            for a, b in files:
                q.writestr(a, b)
    elif data is not None:
        open(f'{d}/home/Downloads/{name}', 'wb').write(data)


def empty():
    shutil.rmtree(d + '/saves')
    os.makedirs(d + '/saves')


zips = lambda: sorted(glob.glob(d + '/home/Downloads/*.zip'))
rd = lambda n: get('page', n)
have = lambda: sorted(os.listdir(d + '/saves'))
I, J = '.....DD.A..DD.A....A......', '.....DD.A..A....A......'          # to the first file of the list; J: nothing saved here, so the page opens on IMPORT
ok('pages without saves', go('no saves', '.....w.DD.w.A..w.'), 3)
put('page', 'save0.sav', S[0]), put('page', 'save0.sav.thumb', TH), put('page', 'save4.sav', S[1], 1766100000)
go('export all', '.....DD.A..w.A.....w.')
ok('export everything', [zipfile.ZipFile(x).namelist() for x in zips()], [[N + '_slot1.state', N + '_slot1.png', N + '_slot5.state', 'about.txt']])
whole = open(zips()[0], 'rb').read()
go('and again', '.....DD.A...A.....')
ok('two exports in one minute both stay', len(zips()), 2)
only('x')
go('export some', '.....DD.A..D.A..w..D.A..w.D.A.....w.')
ok('export only state 5', [zipfile.ZipFile(x).namelist() for x in zips()], [[N + '_slot5.state', 'about.txt']])
only('mine.zip', data=whole)
put('page', 'save0.sav', S[2], 1766200000)
go('keep mine', I + 'w.A......w.')
ok('keep mine keeps', (rd('save0.sav') == S[2], glob.glob(d + '/saves/*.before')), (True, []))
go('to a free slot', I + 'U.w.A......w.')
ok('to a free slot, mine stays', (rd('save1.sav') == S[0], rd('save0.sav') == S[2], have()), (True, True, have()))
for f in glob.glob(d + '/saves/save1.*'):
    os.remove(f)
go('replace', I + 'UU.w.A......w.')
ok('replace, the old one is kept', (rd('save0.sav') == S[0], rd('save0.sav.before') == S[2]), (True, True))
empty(), only(N + '.srm', data=bytes(8192))
go('a battery memory', J + 'w.')
ok('a battery memory is refused', have(), [])
empty(), only('boss.sav', data=S[0]), put('page', 'save0.sav', S[2])
go('which game, which slot', I + 'w.U.A.....w.D.w.A.....w.')
ok('asked for the game, then for the slot', (rd('save2.sav') == S[0], rd('save0.sav') == S[2]), (True, True))
empty()
go('not of this game', J + 'w.A.....w.')
ok('not of this game: nothing taken', have(), [])
for i in range(12):
    put('page', f'save{i}.sav', S[1], 1766000000 + i * 86400)
only('mine.zip', data=whole)
for size, n in (('2340x1080', 'sideways'), ('1080x2340', 'upright')):
    go(n, '..w..DD.A..w.D.A..w.B..DD.A..w.A......w.', size, True)
only('boss.sav', data=S[0])
go('sideways slot', I + 'w.U.A.....w.', '2340x1080', True)

s = 620
small = [(t, i.resize((int(i.width * s / max(i.size)), int(i.height * s / max(i.size))))) for t, i in pics]
wide, tall = [x for x in small if x[1].width > x[1].height], [x for x in small if x[1].width <= x[1].height]
rh, rows = 402, -(-len(wide) // 4)
sheet = Image.new('RGB', (4 * (s + 6), rows * rh + (s + 20 if tall else 0)), (90, 0, 90))
pen = ImageDraw.Draw(sheet)
for k, (t, i) in enumerate(wide):
    pen.text((k % 4 * (s + 6), k // 4 * rh), t, fill='yellow')
    sheet.paste(i, (k % 4 * (s + 6), k // 4 * rh + 12))
for k, (t, i) in enumerate(tall):
    pen.text((k * (i.width + 6), rows * rh), t, fill='yellow')
    sheet.paste(i, (k * (i.width + 6), rows * rh + 12))
sheet.save(OUT + '/saves.png')
shutil.rmtree(W)
print('all as wanted' if not bad else f'{bad} NOT AS WANTED', OUT + '/saves.png')
sys.exit(bool(bad))

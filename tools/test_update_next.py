#!/usr/bin/env python3
"""Will the version people have take the one about to be published? The PUBLISHED old Deck program, as handed out, is offered the new package and the real release text by a pretend
GitHub, takes them on its start screen and goes on as the new program; save, settings and ROM stay.   WSL, no window, about 15 s, ticket:
    python3 tools/test_update_next.py OLD.tar.gz NEW.tar.gz RELEASE-TEXT.md ROM.sfc NEW_DIR        pictures of the pages: NEW_DIR/shots"""
import hashlib, io, json, os, re, shutil, subprocess, sys, tarfile, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
old, new, text, rom, out = map(os.path.abspath, sys.argv[1:6]); E = 'Actraiser2SNESRecomp'; n = 'ActRaiser2-SteamDeck'; os.makedirs(out + '/shots')
tarfile.open(old).extractall(out, filter='data'); d = f'{out}/{n}'; p = open(new, 'rb').read(); t = tarfile.open(fileobj=io.BytesIO(p)); want = t.extractfile(f'{n}/{E}').read()
tag = re.search(r'^VERSION=(v\S+)', t.extractfile(f'{n}/install/game.conf').read().decode(), re.M)[1]; was = re.search(r'^VERSION=(v\S+)', open(d + '/install/game.conf').read(), re.M)[1]
J = json.dumps({'tag_name': tag, 'prerelease': False, 'draft': False, 'body': open(text, encoding='utf-8').read(), 'assets': [
    {'name': n + '.tar.gz', 'size': len(p), 'digest': 'sha256:' + hashlib.sha256(p).hexdigest(), 'browser_download_url': f'https://github.com/ucraneo83/ActRaiser2/releases/download/{tag}/{n}.tar.gz'}]}).encode(); seen = []


class S(BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        seen.append(s.path); x = J if s.path.startswith('/repos/') else p if s.path.endswith(f'/{tag}/{n}.tar.gz') else None
        s.send_response(200 if x else 404); s.send_header('Content-Length', str(len(x or b''))); s.end_headers(); s.wfile.write(x or b'')


v = ThreadingHTTPServer(('127.0.0.1', 0), S); threading.Thread(target=v.serve_forever, daemon=True).start()
shutil.copy(rom, d + '/ActRaiser 2 (USA).sfc'); os.makedirs(d + '/saves', exist_ok=True); open(d + '/saves/mine.sav', 'w').write('mine'); open(d + '/menu.ini', 'w').write('fps=1\n'); w = '.' * 16
subprocess.run(['./' + E], cwd=d, stdout=open(out + '/log', 'w'), stderr=subprocess.STDOUT, timeout=100, env=dict(os.environ, HOME=out, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SDL_RENDER_DRIVER='software',
               START_SCRIPT='..sDDDA' + w * 2 + 'sA' + w * 5 + 'sA' + w, START_SHOTS=out + '/shots', UPDATE_TEST_SERVER=f'http://127.0.0.1:{v.server_port}'))
bad = 0
for what, ok in ((f'{was} has become {tag}, to the byte', open(f'{d}/{E}', 'rb').read() == want and was != tag), ('save, settings and ROM stay', open(d + '/saves/mine.sav').read() == 'mine' and 'fps=1' in open(d + '/menu.ini').read()
                 and open(d + '/ActRaiser 2 (USA).sfc', 'rb').read() == open(rom, 'rb').read()), ('the README is the new one', tag in open(d + '/README.txt', encoding='utf-8').read()), ('asked for: ' + ', '.join(seen), len(seen) >= 2)):
    print('ok   ' if ok else 'WRONG', what); bad += not ok
sys.exit(bad > 0)

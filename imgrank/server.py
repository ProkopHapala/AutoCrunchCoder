"""Local web server of imgrank: JSON API over Ranker + one HTML page. Listens only on this computer."""
import base64, fcntl, io, json, os, shutil, subprocess, threading, time, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse
from PIL import Image
from .features import load_image
from .ranker import EXT

HTML = Path(__file__).with_name('index.html')

RECENT = Path(os.environ.get('XDG_CACHE_HOME') or Path.home()/'.cache')/'imgrank'/'folders'   # opened folders, the last one is first

def recent(): return [p for p in RECENT.read_text().splitlines() if os.path.isdir(p)] if RECENT.exists() else []

def remember(root): L = [str(root)] + [p for p in recent() if p != str(root)]; RECENT.parent.mkdir(parents=True, exist_ok=True); RECENT.write_text('\n'.join(L[:12]) + '\n')

def lock(root):
    """Two programs must not write to one log. Returns an open file which holds the lock, or None if the folder is used by another imgrank"""
    d = Path(root)/'.imgrank'; d.mkdir(exist_ok=True); f = open(d/'lock', 'w')
    try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); return f
    except BlockingIOError: f.close(); return None

def has_images(p):
    for d, D, F in os.walk(p):
        D[:] = [x for x in D if x[0] != '.']   # hidden folders are not searched
        if any(f[0] != '.' and os.path.splitext(f)[1].lower() in EXT for f in F): return True
    return False

def check_folder(path, now):
    """Can we switch from the folder `now` to this one?"""
    p = Path(path).expanduser()
    if not p.is_absolute() or not p.is_dir(): raise ValueError(f"folder does not exist: {path}")
    p = p.resolve()
    if p == now: return p
    if not has_images(p): raise ValueError(f"no images in {p}")
    f = lock(p)
    if f is None: raise ValueError(f"{p} is already open in another imgrank")
    f.close(); return p

def make_server(R, crits, port, can_open=False):
    """After serve_forever() ends, `next` of the returned server is the folder to be opened, or None to quit"""
    html = HTML.read_bytes(); started = time.time()   # the page always fits to the running version
    thumbs = R.dir/'thumbs'; thumbs.mkdir(exist_ok=True)

    def jpeg(k, size):
        f = thumbs/f'{k}.jpg'
        if size == 512 and f.exists(): return f.read_bytes()
        im = load_image(R.root/R.index[k]['path']); im.thumbnail((size, size), Image.LANCZOS); b = io.BytesIO(); im.save(b, 'JPEG', quality=90); b = b.getvalue()
        if size == 512: t = thumbs/f'{k}.{id(b)}.tmp'; t.write_bytes(b); t.replace(f)
        return b

    def info(): return dict(root=str(R.root), criteria=crits, search=bool(R.model), load=R.load, started=repr(started), can_open=can_open, bank=R.bank and R.info(), outdated=any(f.stat().st_mtime > started for f in HTML.parent.iterdir() if f.suffix in ('.py', '.html')))

    def end(folder): S.next = folder; threading.Timer(0.2, S.shutdown).start(); return {}   # the answer is sent first

    def post(path, q):
        if q.get('crit', crits[0]) not in crits: raise ValueError(f"unknown criterion: {q['crit']}")
        for t in q.get('sel', ()):
            if t not in R.has: raise ValueError(f"unknown tag: {t}")
        if R.bank:
            r = R.api(path, q)
            if r is not None: return r
        if path == '/api/quit': return end(None)
        if path in ('/api/open', '/api/browse', '/api/folders') and not can_open: raise ValueError("this imgrank cannot change the folder")
        if path == '/api/folders': return [p for p in recent() if p != str(R.root)]
        if path == '/api/open':  return end(check_folder(q['folder'], R.root))
        if path == '/api/browse':
            if not shutil.which('zenity'): raise ValueError("the program zenity is not installed, write the path instead")
            return dict(folder=subprocess.run(['zenity', '--file-selection', '--directory', '--title=Folder with images to rank', f'--filename={R.root.parent}/'], capture_output=True, text=True).stdout.strip())
        if path == '/api/tags': return R.tag_list(q['sel'])
        if path == '/api/feed':
            if not 2 <= q['nrank'] <= 7 or len(q['need']) != q['nrank']: raise ValueError("wrong number of ranks")
            return R.feed(q['sel'], q['crit'], q['nrank'], q['have'], q['need'], q.get('page', False), q.get('only'))
        if path == '/api/move':  R.move(q['img'], q['frm'], q['to'], q['nrank'], q['sel'], q['crit'], q['screen']); return {}
        if path == '/api/seen':  R.seen(q['imgs'], q['pairs'], q['crit'], q['sel'], q['nrank']); return {}
        if path == '/api/confirm': R.confirm(q['imgs'], q['crit'], q['sel'], q['nrank'], q.get('check')); return {}
        if path == '/api/strains': return R.strains(q['sel'], q['crit'], q['nrank'])
        if path == '/api/aspect':  crits.append(R.add_aspect(q['name'], crits)); return dict(name=crits[-1])
        if path == '/api/strain':  return [dict(id=k, strain=s, expect=r) for k, s, r in R.strain(q['sel'], q['crit'], q['nrank'])]
        if path == '/api/untag': R.untag(q['img'], q['tag']); return {}
        if path == '/api/hide':  R.hide(q['img']); return {}
        if path == '/api/saved':   return dict(saved=R.saved_list(q['crit']), tastes=[dict(name=k, n=t['n'], weight=t['weight']) for k, t in R.tastes.get(R._file_name(q['crit']), {}).items()])
        if path == '/api/import':  return R.import_taste(base64.b64decode(q['data'], validate=True), q['name'], q['crit'])
        if path == '/api/weight':  R.weight_taste(q['name'], q['crit'], q['weight']); return {}
        if path == '/api/forget':  R.remove_taste(q['name'], q['crit']); return {}
        if path == '/api/placed':  return dict(n=len(R.placed(q['sel'], q['crit'], q['nrank'], True)), total=int(R.select(q['sel']).sum()))
        if path == '/api/save':    return dict(n=R.save(q['name'], q['sel'], q['crit'], q['nrank']))
        if path == '/api/unsave':  R.unsave(q['name'], q['crit']); return {}
        if path == '/api/restore': return R.restore(q['name'], q['crit'])
        if path == '/api/undo':  return R.undo(q['crit'])
        if path == '/api/category':   R.add_category(q['tag'], q['on']); return {}
        if path == '/api/categories': R.set_categories(q['text']); return {}
        raise FileNotFoundError(path)

    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(self, *a): pass
        def handle(self):
            try: super().handle()
            except ConnectionError: pass   # the browser tab was closed

        def send(self, code, body, ctype='application/json', cache='no-store', file=None):
            if ctype == 'application/json': body = json.dumps(body).encode()
            self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control', cache)
            if file: self.send_header('Content-Disposition', f"attachment; filename*=UTF-8''{quote(file)}")
            self.end_headers(); self.wfile.write(body)

        def run(self, fun):
            # other web pages open in the browser must not reach this server: Host blocks DNS rebinding, JSON content type (see do_POST) blocks cross-site forms
            if self.headers.get('Host', '').rsplit(':', 1)[0] not in ('localhost', '127.0.0.1'): self.close_connection = True; return self.send(403, dict(error='only localhost'))
            try: r = fun()
            except (BrokenPipeError, ConnectionResetError): return   # the browser gave up on an image
            except Exception as e: traceback.print_exc(); return self.send(400, dict(error=f'{type(e).__name__}: {e}'))
            if r is not None: self.send(200, r)

        def do_GET(self): self.run(self.get)
        def get(self):
            u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
            if u.path == '/':              return self.send(200, html, 'text/html; charset=utf-8')
            if u.path.startswith('/img/') and u.path[5:] not in R.index: return self.send(404, dict(error='unknown image'))   # e.g. from an old tab
            if R.bank and u.path.startswith('/ref/'): return self.send(200, R.reference(u.path[5:]), 'image/png', 'max-age=31536000, immutable')
            if R.bank and u.path.startswith('/img/'): return self.send(200, (R.root/R.index[u.path[5:]]['path']).read_bytes(), 'image/png', 'max-age=31536000, immutable')   # original pixels
            if R.bank and u.path == '/judgements': return self.send(200, json.dumps(R.judgements(q.get('molecule')), indent=1).encode(), 'application/octet-stream', file=f"judgements{'_' + q['molecule'] if 'molecule' in q else ''}_{time.strftime('%Y-%m-%d_%H%M')}.json")
            if u.path.startswith('/img/'): return self.send(200, jpeg(u.path[5:], 2560 if 'big' in q else 512), 'image/jpeg', 'max-age=31536000, immutable')
            if u.path == '/api/info':      return info()
            if u.path == '/taste':
                if q['crit'] not in crits: raise ValueError(f"unknown criterion: {q['crit']}")
                return self.send(200, R.export_taste(q['crit']), 'application/octet-stream', file=f"{R._file_name(q['crit'])}_{R.root.name}_{time.strftime('%Y-%m-%d')}.npz")
            self.send(404, dict(error='not found'))

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
            if self.headers.get('Content-Type') != 'application/json': return self.send(415, dict(error='JSON only'))
            if self.headers.get('X-Imgrank') != repr(started): return self.send(409, dict(error=f'this tab is old, imgrank was restarted and has now open {R.root}. Reload the tab', stale=True))   # its decisions belong to another folder
            self.run(lambda: post(self.path, json.loads(body)))

    S = ThreadingHTTPServer(('127.0.0.1', port), Handler); S.next = None; return S

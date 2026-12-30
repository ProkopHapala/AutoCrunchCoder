"""Local web server of imgrank: JSON API over Ranker + one HTML page. Listens only on this computer."""
import base64, io, json, time, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse
from PIL import Image
from .features import load_image

HTML = Path(__file__).with_name('index.html')

def make_server(R, crits, port):
    thumbs = R.dir/'thumbs'; thumbs.mkdir(exist_ok=True)

    def jpeg(k, size):
        f = thumbs/f'{k}.jpg'
        if size == 512 and f.exists(): return f.read_bytes()
        im = load_image(R.root/R.index[k]['path']); im.thumbnail((size, size), Image.LANCZOS); b = io.BytesIO(); im.save(b, 'JPEG', quality=90); b = b.getvalue()
        if size == 512: t = thumbs/f'{k}.{id(b)}.tmp'; t.write_bytes(b); t.replace(f)
        return b

    def info(): return dict(root=str(R.root), criteria=crits, search=bool(R.model), load=R.load)

    def post(path, q):
        if q.get('crit', crits[0]) not in crits: raise ValueError(f"unknown criterion: {q['crit']}")
        for t in q.get('sel', ()):
            if t not in R.has: raise ValueError(f"unknown tag: {t}")
        if path == '/api/tags': return R.tag_list(q['sel'])
        if path == '/api/feed':
            if not 2 <= q['nrank'] <= 7 or len(q['need']) != q['nrank']: raise ValueError("wrong number of ranks")
            return R.feed(q['sel'], q['crit'], q['nrank'], q['have'], q['need'])
        if path == '/api/move':  R.move(q['img'], q['frm'], q['to'], q['nrank'], q['sel'], q['crit'], q['screen']); return {}
        if path == '/api/seen':  R.seen(q['imgs'], q['pairs'], q['crit'], q['sel'], q['nrank']); return {}
        if path == '/api/untag': R.untag(q['img'], q['tag']); return {}
        if path == '/api/hide':  R.hide(q['img']); return {}
        if path == '/api/saved':   return dict(saved=R.saved_list(q['crit']), tastes=[dict(name=k, n=t['n']) for k, t in R.tastes.get(R._file_name(q['crit']), {}).items()])
        if path == '/api/import':  return R.import_taste(base64.b64decode(q['data'], validate=True), q['name'], q['crit'])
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
            except ConnectionResetError: pass   # the browser tab was closed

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
            if u.path == '/':              return self.send(200, HTML.read_bytes(), 'text/html; charset=utf-8')
            if u.path.startswith('/img/'): return self.send(200, jpeg(u.path[5:], 1600 if 'big' in q else 512), 'image/jpeg', 'max-age=31536000, immutable')
            if u.path == '/api/info':      return info()
            if u.path == '/taste':
                if q['crit'] not in crits: raise ValueError(f"unknown criterion: {q['crit']}")
                return self.send(200, R.export_taste(q['crit']), 'application/octet-stream', file=f"taste_{R.root.name}_{time.strftime('%Y-%m-%d')}.npz")
            self.send(404, dict(error='not found'))

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
            if self.headers.get('Content-Type') != 'application/json': return self.send(415, dict(error='JSON only'))
            self.run(lambda: post(self.path, json.loads(body)))

    return ThreadingHTTPServer(('127.0.0.1', port), Handler)

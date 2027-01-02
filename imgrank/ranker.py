"""
Image collection + tags + log of the user's decisions + feed of images to show.

Everything is in <root>/.imgrank/ (images themselves are never touched):
    log.jsonl      every decision, append-only; this is the only file which cannot be regenerated
    index.json     image id -> path. The id is a hash of the content, so renaming or moving images does not lose the ranking
    categories.txt user's own list of tags, same format as the built-in dictionary tags.txt
    tastes/        tastes imported from other collections
    vec_*.npz      image vectors        thumbs/  previews
"""
import csv, hashlib, io, json, os, re, threading, time, traceback, uuid, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from . import taste

EXT   = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif', '.tif', '.tiff'}
VOCAB = Path(__file__).with_name('tags.txt')
N_LAST = 200   # share of corrected images is measured on this many last images

NOCAT = '(no category)'
TASTE_FORMAT = 1
N_POINTS = 32   # of the local taste in an exported file

def read_vocab(txt):
    """[(group, tag, description)] from lines "group: tag, tag = description"; the group can be omitted"""
    T = {}
    for l in txt.splitlines():
        if not l.strip() or l.lstrip()[0] == '#': continue
        g, r = l.split(':', 1) if ':' in l else ('', l)
        for q in r.split(','):
            t, _, d = (x.strip() for x in q.partition('='))
            if t: T.setdefault(t, (g.strip(), t, d or t))
    return list(T.values())

def has_tag(C):
    """Which images (rows) have which tag (columns), from cosines between vectors. Generic words have lower cosines than specific ones, therefore also comparison to the average of the collection"""
    s = C.std(0); Z = (C - C.mean(0))/np.where(s > 0, s, 1); return (C >= .14) | (C >= .10) & (Z >= 1.5) | (C >= .07) & (Z >= 2.2)

def aspect(path):
    """width/height, from the file header only"""
    try:
        with Image.open(path) as im: w, h = im.size; return round(h/w if im.getexif().get(0x0112, 1) > 4 else w/h, 3)
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError): return 1.0   # unreadable files are reported when their vectors are computed

def zscore(a): s = a.std(); return (a - a.mean())/s if s > 0 else np.zeros(len(a))

class Ranker:
    bank = None   # manifest in the reference mode, see bank.py

    def __init__(self, root, model='small', prior=None, features=None, seed=None, background=False):
        """With background=True returns at once and images are added in batches as they are processed; see self.load"""
        self.root = Path(root).resolve(); self.dir = self.root/'.imgrank'; self.lock = threading.RLock(); self.text_lock = threading.Lock(); self.rng = np.random.default_rng(seed)
        if not self.root.is_dir(): raise NotADirectoryError(self.root)
        self.dir.mkdir(exist_ok=True); self.model = None; self.last_f = {}; self.tastes = {}; self.posts = {}; self.fits = {}; self.prior_kind = 'none'; self.stop = False; self.thread = None
        self.ids = []; self.row = {}; self.index = {}; self.X = np.zeros((0, 1)); self.priors = {}; self._read_log(); files = self._files()
        self.load = dict(done=0, total=len(files), bad=0, running=True, error=None)
        if features: self._load_external(features, files); self._read_tastes(); return
        from . import features as F
        self.model = F.MODELS.get(model, model); prior = prior or ('silva' if self.model == F.BIG else 'words')
        if prior == 'silva' and self.model != F.BIG: raise ValueError(f"SILVA works only with --model big ({F.BIG})")
        self.prior_kind = prior; self._read_tastes()
        if background: self._add([], None, {}); self.thread = threading.Thread(target=self._process_safe, args=(files, prior), daemon=True); self.thread.start()
        else:
            self._process(files, prior)
            if not self.ids: raise ValueError("none of the images could be read")

    # ---- images and vectors

    def _paths(self): return sorted(self.root.rglob('*'))

    def _files(self):
        """[(relative path, size, mtime, id, aspect)]; id is None for files which are new or changed since the last time. Nothing is read yet, so this is fast"""
        f = self.dir/'index.json'; old = {v['path']: (k, v) for k, v in json.loads(f.read_text()).items()} if f.exists() else {}; L = []
        for p in self._paths():
            rel = p.relative_to(self.root)
            if p.suffix.lower() not in EXT or any(s.startswith('.') for s in rel.parts) or not p.is_file(): continue
            st = p.stat(); k, v = old.get(str(rel), (None, {})); same = v.get('size') == st.st_size and v.get('mtime') == st.st_mtime and 'ar' in v; L.append((str(rel), st.st_size, st.st_mtime, k if same else None, v.get('ar') if same else None))
        if not L: raise FileNotFoundError(f"no images in {self.root}")
        return L

    def _identify(self, files):
        """{id: index entry} of files, without duplicates"""
        D = {}
        for rel, size, mtime, k, ar in files:
            if k is None: p = self.root/rel; k = hashlib.sha1(p.read_bytes()).hexdigest()[:16]; ar = aspect(p)
            dup = self.index.get(k) or D.get(k)
            if dup: print(f"imgrank: duplicate, skipped: {rel} == {dup['path']}")
            else: D[k] = dict(path=rel, size=size, mtime=mtime, ar=ar)
        return D

    @staticmethod
    def _write(f, txt): t = f.with_suffix('.tmp'); t.write_text(txt); os.replace(t, f)

    def _add(self, D, X, priors):
        """Append images D = {id: index entry} with vectors X. Existing images keep their row numbers"""
        with self.lock:
            if len(D): self.X = np.concatenate([self.X, X]) if self.ids else np.asarray(X); self.priors = {k: np.concatenate([self.priors[k], p]) if self.ids else np.asarray(p, float) for k, p in priors.items()}; self.index.update(D); self.ids += list(D)
            self.row = {k: i for i, k in enumerate(self.ids)}; self.last_f = {c: np.concatenate([f, np.zeros(len(self.ids) - len(f))]) for c, f in self.last_f.items()}; self.posts = {}
            self.Xn = self.X/np.linalg.norm(self.X, axis=1, keepdims=True); self.mu = self.Xn.mean(0) if self.ids else 0.; X = self.Xn - self.mu; s = np.sqrt((X**2).sum(1).mean()) if self.ids else 0; self.s = s if s > 0 else 1.; self.Xc = X/self.s
            self.z = {k: zscore(p) for k, p in self.priors.items()}; self._replay(); self._tags()

    def _process_safe(self, files, prior):
        try: self._process(files, prior)
        except Exception as e: traceback.print_exc(); self.load.update(error=f"{type(e).__name__}: {e}", running=False)   # shown also on the page

    def _process(self, files, prior):
        """Compute vectors of new images and add everything. Random order, so that already the first images represent the whole collection"""
        from . import features as F
        fv = self.dir/f"vec_{self.model.replace('/', '_')}.npz"; vec = {}; bads = []; words = [F.GOOD, F.BAD, *(d for _, _, d in read_vocab(VOCAB.read_text()))]
        if fv.exists(): d = np.load(fv); vec = dict(zip(d['ids'].tolist(), d['X']))
        def save():
            t = fv.with_suffix('.tmp.npz'); np.savez(t, ids=np.array(list(vec)), X=np.array(list(vec.values()))); os.replace(t, fv)
            wait = {k: dict(path=p, size=s, mtime=m, ar=a) for p, s, m, k, a in files if k}; self._write(self.dir/'index.json', json.dumps({**wait, **self.index}, indent=0))
        def first_guess(X): return {} if prior == 'none' else {'': W.submit(F.silva_scores, X).result() if prior == 'silva' else X @ self._text([F.GOOD, F.BAD]) @ [1, -1]/np.linalg.norm(X, axis=1)}
        with F.worker() as W, ThreadPoolExecutor(1) as T:   # the process starts only when something is submitted
            text = T.submit(self._text, words); have = [q for q in files if q[3] in vec]; todo = [q for q in files if q[3] not in vec]
            if have: D = self._identify(have); X = np.array([vec[k] for k in D]); g = first_guess(X); text.result(); self._add(D, X, g); self.load['done'] += len(have)
            if todo: print(f"imgrank: processing {len(todo)} new images ({len(have)} are cached)", flush=True)
            np.random.default_rng(0).shuffle(todo); n0 = len(todo); t0 = t_save = time.time(); n = 16
            while todo and not self.stop:
                part, todo = todo[:n], todo[n:]; D = self._identify(part); new = {str(self.root/v['path']): k for k, v in D.items() if k not in vec}; t1 = time.time()
                if new:
                    good, X, bad = W.submit(F.encode_images, list(new), self.model).result(); bads += bad
                    if X is not None: vec.update(zip([new[p] for p in good], X))
                    for p, e in bad: print(f"imgrank: UNREADABLE, left out: {p}  ({e})")
                    n = int(np.clip(4*len(new)/(time.time() - t1), 16, 200))   # batch of about 4 s
                D = {k: v for k, v in D.items() if k in vec}
                if D: X = np.array([vec[k] for k in D]); g = first_guess(X); text.result(); self._add(D, X, g)
                self.load.update(done=self.load['done'] + len(part), bad=len(bads)); print(f"imgrank: {n0-len(todo)}/{n0}  {(n0-len(todo))/(time.time()-t0):.1f} images/s", flush=True)
                if time.time() - t_save > 20: save(); t_save = time.time()
            text.result(); save()
        self.load.update(running=False, error=None if self.ids else "none of the images could be read")

    @staticmethod
    def _run(fun, *args):
        from .features import worker
        with worker() as W: return W.submit(fun, *args).result()

    def _text(self, words):
        """Unit vectors of texts (columns). Cached for all collections together in ~/.cache/imgrank, because the dictionary is always the same"""
        from . import features as F
        with self.text_lock:
            f = Path(os.environ.get('XDG_CACHE_HOME') or Path.home()/'.cache')/'imgrank'/f"text_{self.model.replace('/', '_')}.npz"; f.parent.mkdir(parents=True, exist_ok=True); V = {}
            if f.exists(): d = np.load(f); V = dict(zip(d['words'].tolist(), d['v']))
            new = [w for w in dict.fromkeys(words) if w not in V]
            if new: V.update(zip(new, self._run(F.encode_text, new, self.model).T)); t = f.with_suffix('.tmp.npz'); np.savez(t, words=np.array(list(V)), v=np.array(list(V.values()))); os.replace(t, f)
            return np.array([V[w] for w in words]).T

    def _load_external(self, path, files):
        """npz from your own network: names (paths relative to root), X (n,d), optional first guess: prior (n) or prior_<criterion> (n)"""
        d = np.load(path); I = self._identify(files); where = {v['path']: k for k, v in I.items()}; names = d['names'].tolist()
        miss = [n for n in names if n not in where]
        if miss: raise KeyError(f"{len(miss)} names in {path} are not images in {self.root}, e.g. {miss[:3]}")
        if len(names) < len(I): print(f"imgrank: WARNING {len(I)-len(names)} images have no vector in {path}, left out")
        X = d['X'].astype(float)
        if X.shape[0] != len(names) or not np.isfinite(X).all(): raise ValueError(f"X in {path} has shape {X.shape} for {len(names)} names, or contains NaN/Inf")
        self._write(self.dir/'index.json', json.dumps(I, indent=0)); self.prior_kind = 'external' if any(k.startswith('prior') for k in d.files) else 'none'; self._add({where[n]: I[where[n]] for n in names}, X, {k[5:].lstrip('_'): d[k] for k in d.files if k.startswith('prior')}); self.load.update(done=len(files), running=False)

    # ---- tags

    def _tags(self):
        """self.tags: {tag: (group, bool array over images)}, from folders + built-in dictionary + user's categories; self.mine = names of the categories"""
        T = {}; n = len(self.ids); f = self.dir/'categories.txt'; self.cat_txt = f.read_text() if f.exists() else ''; mine = read_vocab(self.cat_txt)
        for i, k in enumerate(self.ids):
            for d in Path(self.index[k]['path']).parts[:-1]: T.setdefault(d, ('folder', np.zeros(n, bool)))[1][i] = True
        if self.model:
            V = {t: (g, d) for g, t, d in read_vocab(VOCAB.read_text())}; V.update({t: (V[t][0] if t in V else g, d if d != t or t not in V else V[t][1]) for g, t, d in mine})   # own description has priority
            M = has_tag(self.Xn @ self._text([d for _, d in V.values()])).T if n else np.zeros((len(V), 0), bool)
            for (t, (g, _)), m in zip(V.items(), M): T[t] = (g, m | T[t][1]) if t in T else (g, m)
        elif [t for _, t, _ in mine if t not in T]: raise ValueError("without SigLIP vectors (--features) only folder names can be used as categories")
        self.tags = T; self.mine = {t: g for g, t, _ in mine}; self._fix_tags()

    def _fix_tags(self):
        self.has = {t: m.copy() for t, (g, m) in self.tags.items()}
        for e in self.live:
            if e['type'] == 'tag' and e['tag'] in self.has:
                for k in e['imgs']:
                    if k in self.row: self.has[e['tag']][self.row[k]] = e['on']
        if self.mine: self.has[NOCAT] = ~np.any([self.has[t] for t in self.mine], axis=0)

    def set_categories(self, txt):
        """Replace the user's list of categories and tag all images by it"""
        with self.lock:
            if NOCAT in [t for _, t, _ in read_vocab(txt)]: raise ValueError(f"{NOCAT} is a reserved name")
            f = self.dir/'categories.txt'; old = self.cat_txt; self._write(f, txt)
            try: self._tags()
            except Exception: self._write(f, old); self.cat_txt = old; raise

    def add_category(self, t, on=True):
        """Add one tag to the categories, or remove it"""
        t = t.strip()
        if not t or set(t) & set(',:=#\n'): raise ValueError("a category must be a few words without , : = #")
        with self.lock:
            if on and t not in self.mine: self.set_categories((self.cat_txt.rstrip('\n') + '\n' + t + '\n').lstrip('\n'))
            if not on: self.set_categories(''.join((g + ': ' if g else '') + ', '.join(n if n == d else f'{n} = {d}' for _, n, d in q) + '\n' for l in self.cat_txt.splitlines() for g, q in [(l.split(':')[0].strip() if ':' in l else '', [x for x in read_vocab(l) if x[1] != t])] if q))

    def select(self, sel):
        """bool array: images which have all the tags"""
        m = self.visible.copy()
        for t in sel: m &= self.has[t]
        return m

    def tag_list(self, sel):
        """Tags with numbers of images within the selection, most frequent first"""
        with self.lock:
            m = self.select(sel); L = [dict(tag=t, group=self.tags[t][0] if t in self.tags else '', mine=t in self.mine or t == NOCAT, n=int((h & m).sum())) for t, h in self.has.items()]
            return dict(n=int(m.sum()), categories=self.cat_txt, tags=sorted([q for q in L if q['n'] or q['mine']], key=lambda q: -q['n']))

    # ---- log

    def _read_log(self):
        f = self.dir/'log.jsonl'; self.events = [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []; self._replay()

    def _replay(self):
        undone = {e['act'] for e in self.events if e['type'] == 'undo'}; self.live = [e for e in self.events if e['type'] != 'undo' and e['id'] not in undone]
        self.visible = np.ones(len(self.ids), bool)
        for e in self.live:
            if e['type'] == 'hide' and e['img'] in self.row: self.visible[self.row[e['img']]] = False

    def log(self, type, **e):
        e = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'), id=uuid.uuid4().hex[:12], type=type, **e)
        with open(self.dir/'log.jsonl', 'a') as f: l = json.dumps(e, ensure_ascii=False); f.write(l + '\n'); f.flush(); os.fsync(f.fileno())
        self.events.append(json.loads(l)); self._replay()
        if type in ('move', 'seen', 'confirm', 'stars', 'save', 'restore'): self.posts.pop(e['criterion'], None)
        if type in ('undo', 'unsave'): self.posts = {}
        if type in ('tag', 'undo'): self._fix_tags()

    def _known(self, ks):
        bad = [k for k in ks if k not in self.row]
        if bad: raise KeyError(f"unknown images {bad[:3]}")

    def move(self, img, frm, to, nrank, sel, crit, screen):
        """The user put the image to rank `to` (1 = worst). screen[r] = other images visible in rank r+1 at that moment, i.e. what the decision was based on"""
        if not (1 <= to <= nrank and len(screen) == nrank): raise ValueError("wrong rank")
        self._known([img, *(k for r in screen for k in r)])
        with self.lock: self.log('move', criterion=crit, img=img, frm=frm, to=to, of=nrank, sel=sorted(sel), screen=screen)

    def seen(self, imgs, pairs, crit, sel, nrank):
        """Images {id: rank} which the user looked at and left where they were; pairs = [(better, worse)] of neighbours from adjacent ranks"""
        self._known([*imgs, *(k for p in pairs for k in p)])
        with self.lock: self.log('seen', criterion=crit, imgs=list(imgs), ranks=list(imgs.values()), of=nrank, sel=sorted(sel), pairs=pairs)

    def confirm(self, imgs, crit, sel, nrank, check=False):
        """The user agrees with a whole page: images {id: rank}, including those moved on it. check: page of suspicious images, where the user insists on the ranks"""
        self._known(imgs)
        if not imgs or not all(r in range(1, nrank+1) for r in imgs.values()): raise ValueError("wrong rank")
        with self.lock: self.log('confirm', criterion=crit, imgs=list(imgs), ranks=list(imgs.values()), of=nrank, sel=sorted(sel), check=bool(check))

    def untag(self, img, tag):
        self._known([img])
        if tag not in self.tags: raise ValueError(f"{tag} cannot be removed from an image")
        with self.lock: self.log('tag', tag=tag, imgs=[img], on=False)

    def hide(self, img):
        self._known([img])
        with self.lock: self.log('hide', img=img)

    def undo(self, crit):
        """Take back the last move, removed tag, hidden image, or saving/deleting/restoring of a ranking"""
        with self.lock:
            es = [e for e in self.live if e['type'] in ('tag', 'hide') or e['type'] in ('move', 'confirm', 'save', 'unsave', 'restore') and e['criterion'] == crit]
            if not es: raise ValueError("nothing to undo")
            self.log('undo', act=es[-1]['id']); return es[-1]

    # ---- saved rankings

    def placed(self, sel, crit, nrank, seen):
        """{image: rank} as the user left it in this selection: moves and restored/saved rankings in the order in which they happened; with seen=True also images which were looked at and not moved"""
        s = sorted(sel); D = {}; pos = {}
        for e in self.live:
            if e.get('criterion') != crit or e['type'] not in ('move', 'seen', 'confirm', 'save', 'restore') or 'of' in e and (e['of'], e['sel']) != (nrank, s): continue
            if e['type'] == 'move': pos.update({k: r for r, row in enumerate(e['screen'], 1) for k in row}); pos[e['img']] = D[e['img']] = e['to']
            elif e['type'] in ('save', 'restore'): D.update(e['ranks'])
            elif e['type'] == 'confirm': D.update(zip(e['imgs'], e['ranks']))
            elif seen and 'ranks' in e: D.update(zip(e['imgs'], e['ranks']))
            elif seen:   # log of the first version did not contain ranks of seen images; take them from the screens at the time of moves, and from neighbours (better = worse + 1)
                for _ in range(nrank):
                    for a, b in e['pairs']:
                        if b in pos: pos.setdefault(a, min(nrank, pos[b] + 1))
                        if a in pos: pos.setdefault(b, max(1, pos[a] - 1))
                D.update({k: pos[k] for k in e['imgs'] if k in pos})
        return {k: r for k, r in D.items() if k in self.row and self.visible[self.row[k]] and all(self.has[t][self.row[k]] for t in sel)}

    def save(self, name, sel, crit, nrank):
        """Remember the current ranking of all images judged in the selection. The model is then fitted to it, whatever happens later. The same name replaces the older one"""
        name = name.strip()
        if not name: raise ValueError("the ranking needs a name")
        with self.lock:
            D = self.placed(sel, crit, nrank, True)
            if len(set(D.values())) < 2: raise ValueError("nothing to save yet: judge images in at least two ranks")
            self.log('save', criterion=crit, name=name, sel=sorted(sel), of=nrank, ranks=D); return len(D)

    def saved(self, crit):
        """{name: save event}"""
        S = {}
        for e in self.live:
            if e['type'] == 'save' and e['criterion'] == crit: S[e['name']] = e
            if e['type'] == 'unsave' and e['criterion'] == crit: S.pop(e['name'], None)
        return S

    def unsave(self, name, crit):
        with self.lock:
            if name not in self.saved(crit): raise ValueError(f"there is no saved ranking '{name}'")
            self.log('unsave', criterion=crit, name=name)

    def restore(self, name, crit):
        """Put images back to the ranks of the saved ranking; it replaces later moves in that selection. Returns the selection and number of ranks"""
        with self.lock:
            if name not in self.saved(crit): raise ValueError(f"there is no saved ranking '{name}'")
            e = self.saved(crit)[name]; miss = [t for t in e['sel'] if t not in self.has]
            if miss: raise ValueError(f"tag {miss[0]} of this ranking does not exist any more; add it to your categories")
            self.log('restore', criterion=crit, name=name, sel=e['sel'], of=e['of'], ranks=e['ranks']); return dict(sel=e['sel'], nrank=e['of'])

    def saved_list(self, crit):
        """Saved rankings and how well the model alone reproduces them: share of pairs of images from different ranks in the same order"""
        with self.lock:
            m = self.predict(crit)[0]; L = []
            for name, e in self.saved(crit).items():
                ks = [k for k in e['ranks'] if k in self.row]; r = np.array([e['ranks'][k] for k in ks]); f = m[[self.row[k] for k in ks]]; up = r[:, None] > r[None, :]
                L.append(dict(name=name, sel=e['sel'], of=e['of'], n=len(ks), time=e['time'], fit=float((f[:, None] > f[None, :])[up].mean()) if up.any() else None))
            return L

    # ---- transfer of the learned taste to other collections

    def _prior(self, crit): return self.priors.get(crit, self.priors.get(''))

    def _guess(self, crit):
        """First guess as a compiled taste: weighted average of the imported ones, or the standardized general first guess"""
        T = [t for t in self.tastes.get(self._file_name(crit), {}).values() if t['weight'] > 0]; d = self.X.shape[1]; p = self._prior(crit)
        if T:   # a taste learned from more images has larger scores, therefore all are scaled to the same (average) spread in this collection. The score is linear in w,b,a
            c = np.array([t['weight'] for t in T]); c /= c.sum(); s = np.array([taste.evaluate(t, self.Xn, p).std() for t in T]) if self.ids else np.ones(len(T)); c = np.where(s > 0, c*(c @ s)/np.where(s > 0, s, 1), c)
            return dict(w=sum(q*t['w'] for q, t in zip(c, T)), b=sum(q*t['b'] for q, t in zip(c, T)), C=np.concatenate([t['C'] for t in T]), a=np.concatenate([q*t['a'] for q, t in zip(c, T)]), g=np.concatenate([t['g'] for t in T]), n=sum(t['n'] for t in T))
        return dict(w=np.zeros(d), b=1/p.std() if p is not None and p.std() > 0 else 0., C=np.zeros((0, d)), a=np.zeros(0), g=np.zeros(0), n=0)

    def export_taste(self, crit):
        """The learned taste as bytes of .npz: a formula for the score of any image, see taste.evaluate(). It contains also the imported tastes, but no images, names or comparisons"""
        with self.lock:
            self.predict(crit); G = self._guess(crit); post = self.fits.get(crit)
            if post is None and not G['n']: raise ValueError("nothing was learned yet")
            if post is not None:
                b, w, C, a = taste.compress(post, N_POINTS)   # valid for centered and scaled vectors; convert to the original ones
                G = dict(w=b*G['w'] + w/self.s, b=b*G['b'], C=np.concatenate([G['C'], C*self.s + self.mu]), a=np.concatenate([b*G['a'], a]), g=np.concatenate([G['g'], np.full(len(a), 0.5/taste.L2_LOC/self.s**2)]), n=G['n'] + len(post['f']))
            f = io.BytesIO(); np.savez_compressed(f, format=TASTE_FORMAT, model=self.model or 'external', prior_kind=self.prior_kind if G['b'] else 'none', criterion=crit, **{k: np.float32(v) if k != 'n' else v for k, v in G.items()}); return f.getvalue()

    def _parse_taste(self, data, crit):
        """Check a taste file, which may come from anybody (no pickle, limited size), and that it fits to this collection"""
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as Z:
                if sum(i.file_size for i in Z.infolist()) > 1 << 26: raise ValueError("too large")
            d = {k: v for k, v in np.load(io.BytesIO(data), allow_pickle=False).items()}
            if int(d['format']) != TASTE_FORMAT: raise ValueError(f"unknown version {d['format']}")
            t = {k: d[k].astype(float) for k in ('w', 'b', 'C', 'a', 'g')}; t['n'] = int(d['n']); t['weight'] = 1.; nw, K = t['w'].size, t['a'].size
            if t['w'].shape != (nw,) or not nw or t['b'].shape != () or t['C'].shape != (K, nw) or t['a'].shape != (K,) or t['g'].shape != (K,): raise ValueError("inconsistent content")
            if not all((np.abs(t[k]) < 1e6).all() for k in 'wbCag') or not (t['g'] > 0).all() or t['n'] < 1: raise ValueError("invalid values")   # NaN also fails
        except (ValueError, KeyError, TypeError, OSError, EOFError, zipfile.BadZipFile) as e: raise ValueError(f"not a valid taste file ({e})") from e
        model, kind = str(d['model']), str(d['prior_kind']); t['b'] = float(t['b'])
        if model != (self.model or 'external'): raise ValueError(f"this taste was learned with the model {model}, but this collection uses {self.model or 'external vectors (--features)'}; start imgrank with the same --model")
        if self.ids and nw != self.X.shape[1]: raise ValueError(f"vectors have {nw} components, but in this collection {self.X.shape[1]}")
        if t['b'] and (kind != self.prior_kind or self.ids and self._prior(crit) is None): raise ValueError(f"this taste was learned with the first guess '{kind}', but this collection uses '{self.prior_kind}'; start imgrank with --prior {kind}")
        return t

    @staticmethod
    def _file_name(s): return re.sub(r'[^\w +-]', '_', s).strip()[:80] or 'taste'

    def _read_tastes(self):
        for f in sorted((self.dir/'tastes').glob('*/*.npz')):
            try: self.tastes.setdefault(f.parent.name, {})[f.stem] = self._parse_taste(f.read_bytes(), f.parent.name)
            except ValueError as e: print(f"imgrank: WARNING imported taste '{f.stem}' is not used: {e}")
        f = self.dir/'tastes'/'weights.json'
        for c, W in (json.loads(f.read_text()) if f.exists() else {}).items():
            for k, w in W.items():
                if k in self.tastes.get(c, {}): self.tastes[c][k]['weight'] = w

    def import_taste(self, data, name, crit):
        """Use a taste exported elsewhere as the first guess. It is copied to this collection; the same name replaces the older one"""
        with self.lock:
            t = self._parse_taste(data, crit); name = self._file_name(name); d = self.dir/'tastes'/self._file_name(crit); d.mkdir(parents=True, exist_ok=True); g = d/f'{name}.tmp'; g.write_bytes(data); os.replace(g, d/f'{name}.npz')
            T = self.tastes.setdefault(self._file_name(crit), {}); t['weight'] = T[name]['weight'] if name in T else 1.; T[name] = t; self.posts = {}; return dict(name=name, n=t['n'])

    def weight_taste(self, name, crit, w):
        """Relative weight of an imported taste in their average, 0 = not used"""
        with self.lock:
            T = self.tastes.get(self._file_name(crit), {})
            if name not in T: raise ValueError(f"there is no imported taste '{name}'")
            if not 0 <= w <= 1: raise ValueError(f"weight must be between 0 and 1, not {w}")
            T[name]['weight'] = float(w); self._write(self.dir/'tastes'/'weights.json', json.dumps({c: {k: t['weight'] for k, t in T.items()} for c, T in self.tastes.items()}, indent=1)); self.posts = {}

    def remove_taste(self, name, crit):
        with self.lock:
            if name not in self.tastes.get(self._file_name(crit), {}): raise ValueError(f"there is no imported taste '{name}'")
            c = self._file_name(crit); (self.dir/'tastes'/c/f'{name}.npz').unlink(); del self.tastes[c][name]; self.posts = {}

    # ---- model

    def pairs(self, crit):
        """All comparisons as (better, worse, weight). Only the last decision about an image counts, but saved rankings count always"""
        es = [e for e in self.live if e.get('criterion') == crit]; last = {e['img']: i for i, e in enumerate(es) if e['type'] == 'move'}; P = []; stars = {}
        for i, e in enumerate(es):
            if e['type'] == 'restore':   # cancels older moves of its images in the same selection
                for k in e['ranks']:
                    if k in last and last[k] < i and es[last[k]]['sel'] == e['sel']: last[k] = i
        for i, e in enumerate(es):
            if e['type'] == 'move' and last[e['img']] == i:
                for r, row in enumerate(e['screen'], 1):
                    if r != e['to']: P += [(e['img'], k, min(1, 4/len(row))) if r < e['to'] else (k, e['img'], min(1, 4/len(row))) for k in row if last.get(k, -1) < i and k != e['img']]   # k moved later: its place in this screen is obsolete
            if e['type'] == 'seen': P += [(a, b, taste.W_AGREE) for a, b in e['pairs'] if a not in last and b not in last]
            if e['type'] == 'stars': stars.update(e['stars'])
            if e['type'] == 'confirm':   # a page: all its images in different ranks are compared
                D = {}; [D.setdefault(r, []).append(k) for k, r in zip(e['imgs'], e['ranks']) if last.get(k, -1) < i]
                P += [(a, b, w) for r in D for q in D if r > q for w in [min(1, 8/(len(D[r]) + len(D[q])))] for a in D[r] for b in D[q]]
        for D, w, n in [(stars, 0.3, 8), *((e['ranks'], 1.0, 12) for e in self.saved(crit).values())]:
            rng = np.random.default_rng(0); ks = [k for k in D if k in self.row]
            for a in ks: P += [(a, b, w) if D[a] > D[b] else (b, a, w) for b in rng.choice(ks, min(n, len(ks)), replace=False).tolist() if D[a] != D[b]]   # few random partners are enough
        return [p for p in P if p[0] in self.row and p[1] in self.row]

    def items(self, crit, ix=slice(None)):
        """(vectors, first guess) as used by the model. Imported tastes replace the general first guess"""
        z = self.z.get(crit, self.z.get(''))
        if any(t['weight'] > 0 for t in self.tastes.get(self._file_name(crit), {}).values()): z = taste.evaluate(self._guess(crit), self.Xn, self._prior(crit)); z = z - z.mean()
        return self.Xc[ix], (np.zeros(len(self.ids)) if z is None else z)[ix]

    def predict(self, crit):
        """Mean and std of the score of all images"""
        if not self.ids: return np.zeros(0), np.zeros(0)
        if crit not in self.posts:
            P = self.pairs(crit); post = None; own = np.full(len(self.ids), -1); A = self.items(crit)
            if P:
                i, j = np.array([(self.row[a], self.row[b]) for a, b, _ in P]).T; ix, q = np.unique(np.concatenate([i, j]), return_inverse=True); own[ix] = np.arange(len(ix))
                f0 = self.last_f[crit][ix] if crit in self.last_f else None; post = taste.fit((A[0][ix], A[1][ix]), q[:len(i)], q[len(i):], np.array([w for *_, w in P]), tol=1e-4, f0=f0)
            m, s = taste.predict(post, A, own); self.posts[crit] = (m, s); self.fits[crit] = post; self.last_f[crit] = m
        return self.posts[crit]

    def ranks(self, sel, crit, nrank):
        """(indexes of selected images, rank 1..nrank of each, which of them were placed by the user). Boundaries of ranks follow the decisions of the user in the same selection, see taste.cuts(); images which the user moved, confirmed or saved there keep their rank"""
        ix = np.flatnonzero(self.select(sel)); f = self.predict(crit)[0]; m = f[ix]; pin = self.placed(sel, crit, nrank, False)
        r = np.searchsorted(taste.cuts(m, f[[self.row[k] for k in pin]], np.array(list(pin.values()), int), nrank), m) + 1 if len(ix) else np.zeros(0, int)
        user = np.array([self.ids[i] in pin for i in ix], bool); r[user] = [pin[self.ids[i]] for i in ix[user]]
        return ix, r, user

    def aspects(self, names=()):
        """Things which are ranked independently in this folder: `names` + those added on the page + those used in the log"""
        f = self.dir/'aspects.txt'; return list(dict.fromkeys([*names, *(f.read_text().splitlines() if f.exists() else []), *(e['criterion'] for e in self.live if e.get('criterion'))]))

    def add_aspect(self, name, known):
        name = ' '.join(name.split())
        if not name or len(name) > 40: raise ValueError("the name of an aspect must have 1 to 40 characters")
        if self._file_name(name).lower() in [self._file_name(c).lower() for c in known]: raise ValueError(f"aspect '{name}' already exists")
        with self.lock, open(self.dir/'aspects.txt', 'a') as f: f.write(name + '\n')
        return name

    def strains(self, sel, crit, nrank, nfold=5):
        """{image: (strain, rank by the model)} of images placed or confirmed in this selection. The score of each is predicted from decisions about other images only; strain = expected share of its comparisons which are then the other way round"""
        with self.lock:
            P = self.pairs(crit); X, z = self.items(crit); D = self.placed(sel, crit, nrank, False); row = dict(self.row); ids = list(self.ids); ix = np.flatnonzero(self.select(sel))
        if not P: raise ValueError("nothing was judged yet")
        i, j = np.array([(row[a], row[b]) for a, b, _ in P]).T; w = np.array([c for *_, c in P]); J = np.unique(np.concatenate([i, j]))
        if len(J) < 30 or len(D) < 10: raise ValueError("judge more images first, there is nothing to compare with")
        kd = np.array([row[k] for k in D]); rd = np.array(list(D.values())); fold = np.full(len(ids), -1); fold[J] = np.random.default_rng(0).permutation(len(J)) % nfold; bad = np.zeros(len(ids)); tot = np.zeros(len(ids)); expect = np.zeros(len(ids), int)
        for q in range(nfold):
            s = (fold[i] != q) & (fold[j] != q); u, v = np.unique(np.concatenate([i[s], j[s]]), return_inverse=True)
            m, _ = taste.predict(taste.fit((X[u], z[u]), v[:s.sum()], v[s.sum():], w[s], tol=1e-3), (X, z), np.full(len(ids), -1), std=False); p = w/(1 + np.exp(m[i] - m[j]))
            for a in (i, j): c = (fold[a] == q); bad += np.bincount(a[c], p[c], len(ids)); tot += np.bincount(a[c], w[c], len(ids))
            c = np.flatnonzero(fold == q); o = fold[kd] != q; expect[c] = np.searchsorted(taste.cuts(m[ix], m[kd[o]], rd[o], nrank), m[c]) + 1
        return {k: (float(bad[row[k]]/tot[row[k]]), int(expect[row[k]])) for k in D if tot[row[k]] > 0}

    def strain(self, sel, crit, nrank, top=24):
        """The images which contradict the rest of the ranking most: [(image, strain, rank by the model)], without those on which the user has already insisted"""
        with self.lock:
            D = self.placed(sel, crit, nrank, False); t = {}
            for e in self.live:
                if e.get('criterion') == crit and e['type'] == 'move': t[e['img']] = False
                if e.get('criterion') == crit and e['type'] == 'confirm' and e.get('check'): t.update(dict.fromkeys(e['imgs'], True))
        return sorted([(k, s, r) for k, (s, r) in self.strains(sel, crit, nrank).items() if s > .5 and r != D.get(k) and not t.get(k)], key=lambda q: -q[1])[:top]

    def feed(self, sel, crit, nrank, have, need, page=False, only=None):
        """Next need[r] images of each rank r+1 which are not in `have`. Not yet judged ones first, preferably those about which the model is uncertain.
        page: only images which were not placed or confirmed in this selection yet. only: just these images"""
        with self.lock:
            ix, r, user = self.ranks(sel, crit, nrank); have = set(have); std = self.predict(crit)[1][ix]; judged = self.judged(crit)
            old = np.array([self.ids[i] in judged for i in ix], bool); pri = np.argsort(np.argsort(std))/max(1, len(ix)) + self.rng.random(len(ix)); rows = []; left = []
            new = np.array([self.ids[i] not in have for i in ix], bool); done = self.placed(sel, crit, nrank, False); ndone = len(done)
            if only is not None: o = set(only); new &= np.array([self.ids[i] in o for i in ix], bool)
            elif page: new &= ~user
            for q in range(1, nrank+1):
                c = np.flatnonzero((r == q) & new); c = c[np.lexsort((-pri[c], old[c]))]; left.append(max(0, len(c) - need[q-1]))
                rows.append([dict(id=self.ids[ix[k]], ar=self.index[self.ids[ix[k]]]['ar'], user=bool(user[k]), path=self.index[self.ids[ix[k]]]['path']) for k in c[:need[q-1]]])
            return dict(rows=rows, left=left, stats=dict(n=len(ix), judged=int(old.sum()), done=ndone, **self.progress(crit)))

    # ---- results

    def judged(self, crit):
        """{image: whether the user corrected it when judging it for the first time}"""
        J = {}
        for e in self.live:
            if e.get('criterion') == crit:
                if e['type'] == 'move': J.setdefault(e['img'], True)
                if e['type'] in ('seen', 'confirm'): [J.setdefault(k, False) for k in e['imgs']]
        return J

    def progress(self, crit):
        """Share of corrected images among the first and the last N_LAST judged ones; it should decrease as the model learns"""
        J = list(self.judged(crit).values()); return dict(n_last=min(len(J), N_LAST), corrected=float(np.mean(J[-N_LAST:])) if J else None, corrected_first=float(np.mean(J[:N_LAST])) if len(J) >= 2*N_LAST else None)

    def decisions(self, crit):
        """{image: (rank, number of ranks, kind)} = last decision; kind: moved by the user, confirmed with a page, or only seen and left"""
        D = {}
        for e in self.live:
            if e.get('criterion') != crit: continue
            if e['type'] == 'move': D[e['img']] = (e['to'], e['of'], 'moved')
            if e['type'] == 'confirm': D.update({k: (r, e['of'], 'moved' if D.get(k) == (r, e['of'], 'moved') else 'confirmed') for k, r in zip(e['imgs'], e['ranks'])})
            if e['type'] == 'seen' and 'ranks' in e: [D.setdefault(k, (r, e['of'], 'seen')) for k, r in zip(e['imgs'], e['ranks'])]
        return D

    def export(self, file, crits, sel=()):
        """Ranking within the selection. user_rank = last rank given or confirmed by the user, e.g. 4/5; kind see decisions()"""
        with self.lock, open(file, 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['criterion', 'path', 'score', 'std', 'percentile', 'user_rank', 'judged', 'tags', 'kind']); ix = np.flatnonzero(self.select(sel))
            for c in crits:
                m, s = self.predict(c); J = self.judged(c); K = self.decisions(c); U = {k: f'{r}/{n}' for k, (r, n, q) in K.items() if q != 'seen'}
                for q, i in enumerate(ix[np.argsort(-m[ix])]): k = self.ids[i]; w.writerow([c, self.index[k]['path'], round(float(m[i]), 3), round(float(s[i]), 3), round(100*(1 - q/max(1, len(ix)-1)), 1), U.get(k, ''), int(k in J), '; '.join(t for t in self.has if self.has[t][i]), K[k][2] if k in K else ''])

    def import_stars(self, file, crit):
        """Star ratings from .csv (path,stars) or .json ({path: stars}). Paths relative to root, or absolute. Returns (number of images, Spearman correlation of the stars with the first guess)"""
        from scipy.stats import spearmanr
        if str(file).endswith('.json'): d = json.loads(Path(file).read_text())
        else:
            with open(file, newline='') as f: d = {r['path']: r['stars'] for r in csv.DictReader(f)}
        if not isinstance(d, dict): raise ValueError(f"{file}: expected {{path: stars}}, got {type(d).__name__}")
        where = {v['path']: k for k, v in self.index.items()}; d = {(os.path.relpath(p, self.root) if os.path.isabs(p) else os.path.normpath(p)): float(s) for p, s in d.items()}
        miss = [p for p in d if p not in where]; stars = {where[p]: s for p, s in d.items() if p in where}
        if miss: print(f"imgrank: WARNING {len(miss)} of {len(d)} rated files are not in {self.root} or are skipped duplicates, e.g. {miss[:3]}")
        if not stars: raise ValueError(f"none of the files in {file} was found in {self.root}")
        with self.lock: self.log('stars', criterion=crit, stars=stars)
        ks = [k for k in stars if k in self.row]; a, b = np.array([stars[k] for k in ks]), self.items(crit, [self.row[k] for k in ks])[1]
        return len(ks), float(spearmanr(a, b)[0]) if len(ks) > 2 and a.std() > 0 and b.std() > 0 else None

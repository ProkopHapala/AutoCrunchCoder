"""
Reference mode of imgrank: how similar are simulated AFM images (candidates) to a measured one (reference)?

It is used when the folder holds manifest.json with "contract": "afm_rank_bank/1". The contract is written by invPPAFM, which makes the
bank and reads the judgements back ("afm_rank_judgements/1"). Differences from the gallery:
    - one group (reference + its candidates) is shown at a time; references are not part of the collection
    - a rank is an absolute class, not an equal part of the selection. Ranks of the contract: 1 = best; inside imgrank (log, pairs) n = best
    - vectors are those of pairs (reference, candidate) from features.npz, so what is learned in one group is used in the next one
    - comparisons are made only inside a group
"""
import hashlib, io, json, time
from pathlib import Path
import numpy as np
from . import taste
from .ranker import Ranker

BANK, JUDGEMENTS, TOOL = 'afm_rank_bank/1', 'afm_rank_judgements/1', 'imgrank 1'

def read_manifest(root):
    """The manifest if the folder is a bank, otherwise None"""
    f = Path(root)/'manifest.json'
    if not f.is_file(): return None
    try: M = json.loads(f.read_text())
    except ValueError: return None   # manifest of something else
    c = M.get('contract') if isinstance(M, dict) else None
    if not str(c).startswith('afm_rank_bank/'): return None
    if c != BANK: raise ValueError(f"{f} has contract {c}, this imgrank understands only {BANK}")
    return M

class Bank(Ranker):
    def __init__(self, root, features=None, seed=None):
        root = Path(root).resolve(); self.bank = M = read_manifest(root)
        if M is None: raise ValueError(f"{root} is not a bank ({BANK})")
        self.crit = M['criterion']; self.names = [r['name'] for r in sorted(M['ranks'], key=lambda r: r['rank'])]; self.n = len(self.names); self.cands = [c for g in M['groups'] for c in g['candidates']]
        if [r['rank'] for r in sorted(M['ranks'], key=lambda r: r['rank'])] != list(range(1, self.n+1)) or not 3 <= self.n <= 5: raise ValueError("manifest: ranks must be 1..n, n = 3 to 5")
        for p in [c['path'] for c in self.cands] + [g['reference'] for g in M['groups']]:
            if not (root/p).resolve().is_relative_to(root): raise ValueError(f"manifest: {p} is outside of the bank")
        for g in M['groups']:
            if hashlib.sha1((root/g['reference']).read_bytes()).hexdigest()[:16] != g['reference_sha1'][:16]: raise ValueError(f"{g['reference']} differs from its sha1 in the manifest")
        self.cand = {c['sha1'][:16]: c for c in self.cands}; self.group = {c['sha1'][:16]: g['id'] for g in M['groups'] for c in g['candidates']}; self.ready = False
        if len(self.cand) < len(self.cands): raise ValueError("manifest: two candidates have the same sha1, they could not be told apart")
        super().__init__(root, features=features or root/'features.npz', seed=seed)
        where = {v['path']: k for k, v in self.index.items()}; bad = [c['path'] for c in self.cands if where.get(c['path']) != c['sha1'][:16]]
        if bad: raise ValueError(f"{len(bad)} candidates differ from their sha1 in the manifest, or have no vector in features.npz, e.g. {bad[:3]}")
        S = self.state(); self.order = sorted(M['groups'], key=lambda g: (all(c['sha1'][:16] in S for c in g['candidates']), g['priority']))   # unfinished groups first; does not change while the program runs
        self.ready = True

    def _paths(self): return [self.root/c['path'] for c in self.cands]

    def _tags(self):
        super()._tags(); self.tags = {t: v for t, v in self.tags.items() if t in set(self.group.values())}   # folders of groups
        for g in self.bank['groups']: self.tags.setdefault(g['molecule'], ('molecule', np.zeros(len(self.ids), bool)))[1][[self.row[c['sha1'][:16]] for c in g['candidates'] if c['sha1'][:16] in self.row]] = True
        self._fix_tags()

    # ---- judgements

    def state(self):
        """{image: judgement as in the contract, without the identification} = last state of each judged candidate"""
        S = {}; placed = lambda k: k in S and S[k]['kind'] == 'placed'
        for e in self.live:
            if e.get('criterion') != self.crit: continue
            if e['type'] == 'move': S[e['img']] = dict(rank=self.n + 1 - e['to'], kind='placed', flag=None, t=e['t'], seconds=e['seconds'])
            if e['type'] == 'flag': S[e['img']] = dict(rank=None, kind='placed', flag='unusable', t=e['t'], seconds=e['seconds'])
            if e['type'] in ('seen', 'confirm'): S.update({k: dict(rank=self.n + 1 - r, kind='seen' if e['type'] == 'seen' else 'placed', flag=None, t=e['t'], seconds=e['seconds']) for k, r in zip(e['imgs'], e['ranks']) if not placed(k)})
            if e['type'] == 'import': S.update({k: j for k, j in e['judgements'].items() if k not in S or j['t'] >= S[k]['t']})
        return S

    def judgements(self, molecule=None):
        """Section 3 of the contract; for one molecule the same file with fewer entries, it can be imported as well"""
        if molecule and molecule not in [g['molecule'] for g in self.bank['groups']]: raise ValueError(f"unknown molecule: {molecule}")
        S = self.state(); J = [dict(candidate=c['id'], sha1=c['sha1'], group=g['id'], **S[c['sha1'][:16]]) for g in self.bank['groups'] if molecule in (None, g['molecule']) for c in g['candidates'] if c['sha1'][:16] in S]
        return dict(contract=JUDGEMENTS, bank=BANK, bank_created=self.bank['created'], tool=TOOL, rater='USER', judgements=J)

    def _write_judgements(self): self._write(self.dir/'judgements.json', json.dumps(self.judgements(), indent=1))

    def log(self, type, **e):
        super().log(type, **e); self.posts = {}; self._write_judgements()

    def import_judgements(self, file):
        """Continue work started elsewhere, e.g. in rank_app.py. The later judgement of each candidate counts"""
        J = json.loads(Path(file).read_text()); D = {}; ids = {c['id']: c['sha1'] for c in self.cands}
        if J.get('contract') != JUDGEMENTS or J.get('bank') != BANK: raise ValueError(f"expected contract {JUDGEMENTS} of {BANK}, got {J.get('contract')} of {J.get('bank')}")
        if J['bank_created'] != self.bank['created']: raise ValueError(f"these judgements belong to another bank, created {J['bank_created']}, this one {self.bank['created']}")
        for j in J['judgements']:
            if ids.get(j['candidate']) != j['sha1']: raise ValueError(f"{j['candidate']} is not in this bank, or its image is different")
            if j['kind'] not in ('placed', 'seen') or not (j.get('flag') == 'unusable' and j['rank'] is None or j.get('flag') is None and j['rank'] in range(1, self.n+1)): raise ValueError(f"wrong judgement: {j}")
            D[j['sha1'][:16]] = dict(rank=j['rank'], kind=j['kind'], flag=j.get('flag'), t=j['t'], seconds=j.get('seconds'))
        with self.lock: self.log('import', criterion=self.crit, judgements=D)
        return len(D)

    # ---- actions from the page. Here ranks are those of imgrank (n = best)

    def _one_group(self, ks, sel):
        self._known(ks)
        if len(sel) != 1 or any(self.group[k] != sel[0] for k in ks): raise ValueError("images are not from one group")

    def undo(self, crit):
        with self.lock:
            es = [e for e in self.live if e['type'] in ('move', 'flag', 'confirm')]
            if not es: raise ValueError("nothing to undo")
            self.log('undo', act=es[-1]['id']); return es[-1]

    def confirm_seen(self):
        """Turn all `seen` images to decisions of the user, each group is one event. For groups finished before the key Enter existed"""
        with self.lock:
            G = {}
            for k, j in self.state().items():
                if j['kind'] == 'seen' and k in self.row: G.setdefault(self.group[k], {})[k] = self.n + 1 - j['rank']
            for g, D in G.items(): self.log('confirm', criterion=self.crit, sel=[g], t=time.time(), seconds=None, imgs=list(D), ranks=list(D.values()), of=self.n, pairs=[])
            return sum(map(len, G.values())), len(G)

    def about(self, img):
        """Simulator and its settings, only after the judgement so that they cannot influence it. Scores are never shown"""
        self._known([img]); c = self.cand[img]
        if self.state().get(img, {}).get('kind') != 'placed': raise ValueError("settings are shown only after you place the image")
        return dict(simulator=c['simulator'], params=c['params'])

    def api(self, path, q):
        """Requests which work differently than in the gallery; None = use the common ones"""
        if path == '/api/feed': return self.feed(q['sel'], q['crit'], q['nrank'])
        if path == '/api/about': return self.about(q['img'])
        if path not in ('/api/move', '/api/seen', '/api/confirm', '/api/flag'): return None
        e = dict(criterion=self.crit, sel=q['sel'], t=time.time(), seconds=round(float(q['seconds']), 1)); ranks = range(1, self.n+1)
        with self.lock:
            if path == '/api/move':
                self._one_group([q['img'], *(k for r in q['screen'] for k in r)], q['sel'])
                if q['to'] not in ranks or len(q['screen']) != self.n: raise ValueError("wrong rank")
                self.log('move', img=q['img'], frm=q['frm'], to=q['to'], of=self.n, screen=q['screen'], **e)
            if path in ('/api/seen', '/api/confirm'):   # confirm = the user says that the whole group is right, so these are decisions as good as moves
                self._one_group(q['imgs'], q['sel'])
                if not set(q['imgs'].values()) <= set(ranks): raise ValueError("wrong rank")
                self.log(path[5:], imgs=list(q['imgs']), ranks=list(q['imgs'].values()), of=self.n, pairs=[], **e)
            if path == '/api/flag': self._one_group([q['img']], q['sel']); self.log('flag', img=q['img'], **e)
        return {}

    # ---- model

    def pairs(self, crit):
        """Comparisons inside groups: all pairs of judged candidates with different ranks, and those placed against the not yet judged ones which were in other rows at that moment"""
        S = {k: j for k, j in self.state().items() if k in self.row}; G = {}; P = []
        for k, j in S.items():
            if j['rank']: G.setdefault(self.group[k], {}).setdefault(j['rank'], []).append(k)
        for D in G.values():
            for r in D:
                for q in D:
                    if r < q: w = min(1, 8/(len(D[r]) + len(D[q]))); P += [(a, b, w*(1 if S[a]['kind'] == S[b]['kind'] == 'placed' else taste.W_AGREE)) for a in D[r] for b in D[q]]
        last = {e['img']: e for e in self.live if e['type'] in ('move', 'flag')}
        for k, e in last.items():
            if e['type'] == 'move' and S[k]['rank'] == self.n + 1 - e['to']:
                for r, row in enumerate(e['screen'], 1):
                    if r != e['to']: P += [(k, x, min(1, 4/len(row))) if r < e['to'] else (x, k, min(1, 4/len(row))) for x in row if x not in S and x != k]
        return P

    def _thresholds(self, S, m):
        """Boundaries of the score between the classes, or None before the first judgement"""
        J = [(self.row[k], self.n + 1 - j['rank'], 1 if j['kind'] == 'placed' else taste.W_AGREE) for k, j in S.items() if j['rank']]
        if not J: return None
        i, c, w = (np.array(x) for x in zip(*J)); return taste.thresholds(m[i], c, w, self.n, m.mean())

    def export_taste(self, crit):
        """Learned model as in the gallery (formula for any pair of images, see taste.evaluate()) + `bias` and `thresholds`, which turn the score to classes, + scores of all candidates in the bank"""
        with self.lock:
            d = dict(np.load(io.BytesIO(super().export_taste(crit)))); m, s = self.predict(crit); t = {k: d[k].astype(float) for k in ('w', 'b', 'C', 'a', 'g')}; f = taste.evaluate(t, self.Xn, self._prior(crit))
            bias = float((m - f).mean()); out = io.BytesIO(); np.savez_compressed(out, **d, bias=bias, thresholds=self._thresholds(self.state(), m), names=np.array([self.index[k]['path'] for k in self.ids]), score=np.float32(m), std=np.float32(s), bank_created=self.bank['created']); return out.getvalue()

    def rows(self, group):
        """(indexes of candidates, rank n..1 of each, judgements). Not placed ones are put by the model: its score against thresholds between classes, fitted to judgements in all groups"""
        ix = np.flatnonzero(self.has[group]); S = self.state(); m = self.predict(self.crit)[0]; b = self._thresholds(S, m); r = np.full(len(ix), (self.n + 1)//2)
        if b is not None: r = 1 + (m[ix][:, None] > b).sum(1)
        for q, i in enumerate(ix):
            j = S.get(self.ids[i])
            if j and j['kind'] == 'placed' and j['rank']: r[q] = self.n + 1 - j['rank']
        return ix, r, S

    def feed(self, sel, crit, nrank, have=(), need=()):
        """All candidates of the group, in each rank sorted by the model. Nothing about scores, settings or origin is sent to the page"""
        with self.lock:
            if len(sel) != 1 or sel[0] not in self.group.values(): raise ValueError("select one group")
            if nrank != self.n: raise ValueError("wrong number of ranks")
            ix, r, S = self.rows(sel[0]); m = self.predict(self.crit)[0]; get = lambda i: S.get(self.ids[i], {})
            rows = [[dict(id=self.ids[i], ar=self.index[self.ids[i]]['ar'], path=self.index[self.ids[i]]['path'], user=get(i).get('kind') == 'placed', flag=bool(get(i).get('flag'))) for i in sorted(ix[r == q], key=lambda i: -m[i])] for q in range(1, self.n+1)]
            return dict(rows=rows, left=[0]*self.n, stats=dict(n=len(ix), judged=0), learned=any(j['kind'] == 'placed' and j['rank'] for j in S.values()), groups=self.groups(S))

    def groups(self, S=None):
        S = self.state() if S is None else S
        return [dict(id=g['id'], molecule=g['molecule'], ref=f"/ref/{g['id']}?{g['reference_sha1']}", n=len(g['candidates']), placed=sum(S.get(c['sha1'][:16], {}).get('kind') == 'placed' for c in g['candidates']), done=all(c['sha1'][:16] in S for c in g['candidates'])) for g in self.order]

    def info(self): return dict(ranks=self.names, groups=self.groups())
    def reference(self, group): return next(self.root/g['reference'] for g in self.bank['groups'] if g['id'] == group).read_bytes()

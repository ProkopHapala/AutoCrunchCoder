"""imgrank without neural networks: math against finite differences, and a simulated user with a hidden taste. Run: python3 -m pytest tests/test_imgrank.py -s"""
import io, json, sys, time
from pathlib import Path
import numpy as np, pytest
from PIL import Image
sys.path.insert(0, str(Path(__file__).parents[1]))
from imgrank import taste
from imgrank.ranker import NOCAT, VOCAB, Ranker, read_vocab

def problem(n=40, d=12, npair=150, seed=0):
    r = np.random.default_rng(seed); A = (r.normal(size=(n, d))/d**.5, r.normal(size=n)); i = r.integers(0, n, npair); j = (i + r.integers(1, n, npair)) % n
    return A, i, j, r.random(npair)

def test_loglik_derivatives():
    A, i, j, w = problem(); f = np.random.default_rng(1).normal(size=40); E, g, W = taste.loglik(f, i, j, w); h = 1e-5; I = np.eye(40)*h
    gn = np.array([(taste.loglik(f+e, i, j, w)[0] - taste.loglik(f-e, i, j, w)[0])/(2*h) for e in I]); Wn = -np.array([(taste.loglik(f+e, i, j, w)[1] - taste.loglik(f-e, i, j, w)[1])/(2*h) for e in I])
    print("max err gradient", abs(g-gn).max(), " Hessian", abs(W-Wn).max()); assert abs(g-gn).max() < 1e-7 and abs(W-Wn).max() < 1e-7

def test_posterior_against_direct_formula():
    """Same problem solved directly with K^-1 instead of the Cholesky form: stationarity and covariance, for judged and new images; also restart from an initial guess"""
    A, i, j, w = problem(); n = 40; r = np.random.default_rng(2); B = (r.normal(size=(7, 12))/12**.5, r.normal(size=7))
    P = taste.fit(A, i, j, w); K = taste.kernel(A, A) + taste.S_IMG*np.eye(n); _, g, W = taste.loglik(P['f'], i, j, w)
    assert np.allclose(g, np.linalg.solve(K, P['f'] - taste.B_MEAN*A[1]), atol=1e-6) and np.allclose(taste.fit(A, i, j, w, f0=r.normal(size=n))['f'], P['f'])
    C = np.linalg.inv(np.linalg.inv(K) + W); m, s = taste.predict(P, A, np.arange(n)); assert np.allclose(m, P['f']) and np.allclose(s**2, np.diag(C))
    Q = taste.kernel(A, B); Ki = np.linalg.inv(K); m, s = taste.predict(P, B, np.full(7, -1)); v = np.diag(taste.kernel(B, B)) + taste.S_IMG - np.einsum('ab,ac,cb->b', Q, Ki - Ki @ C @ Ki, Q)
    assert np.allclose(m, taste.B_MEAN*B[1] + Q.T @ Ki @ (P['f'] - taste.B_MEAN*A[1])) and np.allclose(s**2, v)

def collection(tmp, n=200, groups=('dragon', 'princess'), d=40, seed=0, prior_corr=0.4):
    """Tiny images with random vectors clustered by folder; hidden taste = common part + part of the group + part not explained by the vector"""
    r = np.random.default_rng(seed); names = []; X = []; T = {}; w0 = r.normal(size=d)
    for t in groups:
        (tmp/t).mkdir(parents=True); w = w0 + 0.7*r.normal(size=d); c = 0.7*r.normal(size=d)
        for k in range(n):
            f = f'{t}/{k:04d}.png'; Image.fromarray(r.integers(0, 255, (8, 8 + 4*(k % 3), 3), np.uint8)).save(tmp/f); x = r.normal(size=d); names.append(f); X.append(x + c + 5*np.eye(d)[0]); T[f] = 2.0*x @ w/np.linalg.norm(w) + 0.5*r.normal()
    T_ = np.array([T[f] for f in names]); prior = prior_corr*T_/T_.std() + (1-prior_corr**2)**.5*r.normal(size=len(T_))
    np.savez(tmp/'vec.npz', names=np.array(names), X=np.array(X), prior=prior); return T

def simulate(R, T, sel, nscreen, rng, nrank=4, ncol=8, crit='taste', slack=0.3):
    """User who scrolls through the feed and moves images which are clearly in a wrong rank (true quantile, noisy judgement)"""
    truth = lambda k: T[R.index[k]['path']]; q = np.quantile([truth(R.ids[i]) for i in np.flatnonzero(R.select(sel))], np.arange(1, nrank)/nrank); have = []; nmove = 0
    for _ in range(nscreen):
        rows = [[c['id'] for c in r] for r in R.feed(sel, crit, nrank, have, [ncol]*nrank)['rows']]; have += sum(rows, [])
        for r in range(nrank):
            for k in list(rows[r]):
                f = truth(k) + rng.normal()*0.4; lo, hi = (q[r-1] if r else -9), (q[r] if r < nrank-1 else 9)
                if lo - slack <= f <= hi + slack: continue
                to = int(np.searchsorted(q, f)); rows[r].remove(k); R.move(k, r+1, to+1, nrank, sel, crit, rows); rows[to].append(k); nmove += 1
        moved = {e['img'] for e in R.live if e['type'] == 'move'}; still = [[k for k in r if k not in moved] for r in rows]
        R.seen({k: r for r, q in enumerate(still, 1) for k in q}, [[b, a] for lo, hi in zip(still, still[1:]) for a, b in zip(lo, hi)], crit, sel, nrank)
    return nmove

def accuracy(R, T, sel, crit='taste', new=False):
    J = R.judged(crit) if new else {}; ix = [i for i in np.flatnonzero(R.select(sel)) if R.ids[i] not in J]; m = R.predict(crit)[0][ix]; t = np.array([T[R.index[R.ids[i]]['path']] for i in ix]); i, j = np.triu_indices(len(ix), 1)
    return ((m[i] > m[j]) == (t[i] > t[j])).mean()

def test_learning(tmp_path):
    T = collection(tmp_path, 300); R = Ranker(tmp_path, features=tmp_path/'vec.npz', seed=0); rng = np.random.default_rng(0); out = [(0, 0, accuracy(R, T, ['dragon']), accuracy(R, T, ['princess']))]
    for k in range(3): n = simulate(R, T, ['dragon'], 2, rng); out.append((2*(k+1), n, accuracy(R, T, ['dragon'], new=True), accuracy(R, T, ['princess'])))
    print("screens of dragons, moves in the last 2 screens (64 images) | true accuracy on pairs of images not judged yet: dragon, princess"); [print(f"{a:5d} {n:5d}   {b:.3f}  {c:.3f}") for a, n, b, c in out]
    assert out[-1][2] > out[0][2] + 0.12 and out[-1][3] > out[0][3] + 0.03 and out[-1][1] < out[1][1]   # learns, partly transfers to other images, and there is less and less to correct
    m = R.predict('taste')[0]; assert np.allclose(m, Ranker(tmp_path, features=tmp_path/'vec.npz').predict('taste')[0], atol=1e-3)   # same after restart

def test_feed_ranks(tmp_path, monkeypatch):
    monkeypatch.setitem(taste.SHARES, 4, (.25,)*4); collection(tmp_path, 40); R = Ranker(tmp_path, features=tmp_path/'vec.npz', seed=1); a = R.feed(['dragon'], 'taste', 4, [], [6]*4); ids = [[c['id'] for c in r] for r in a['rows']]; m = R.predict('taste')[0]; f = lambda k: m[R.row[k]]
    assert a['left'] == [4]*4 and all(max(map(f, x)) <= min(map(f, y)) for x, y in zip(ids, ids[1:])) and {c['ar'] for r in a['rows'] for c in r} == {1.0, 1.5, 2.0}
    b = R.feed(['dragon'], 'taste', 4, sum(ids, []), [6]*4); assert not {c['id'] for r in b['rows'] for c in r} & set(sum(ids, [])) and b['left'] == [0]*4 and sum(map(len, b['rows'])) == 16
    k = ids[0].pop(); R.move(k, 1, 4, 4, ['dragon'], 'taste', ids); assert k in {c['id'] for c in R.feed(['dragon'], 'taste', 4, [], [40]*4)['rows'][3] if c['user']}; assert R.predict('taste')[0][R.row[k]] > m[R.row[k]] + .5
    assert not any(c['user'] for r in R.feed([], 'taste', 4, [], [40]*4)['rows'] for c in r)   # in another selection the model decides
    P = {(x, y) for x, y, _ in R.pairs('taste')}; assert P == {(k, y) for r in ids[:3] for y in r}
    j = ids[1].pop(); R.move(j, 2, 1, 4, ['dragon'], 'taste', [ids[0], ids[1], ids[2], ids[3] + [k]]); P = {(x, y) for x, y, _ in R.pairs('taste')}; assert (k, j) in P and len([1 for x, y in P if j in (x, y)]) == len(ids[1] + ids[2] + ids[3]) + 1
    R.seen(dict.fromkeys(ids[2], 3), [[ids[3][0], ids[2][0]], [k, ids[2][0]]], 'taste', ['dragon'], 4); assert (ids[3][0], ids[2][0], taste.W_AGREE) in R.pairs('taste') and R.feed(['dragon'], 'taste', 4, [], [1]*4)['stats']['judged'] == 8

def test_undo_hide_tags_rename(tmp_path):
    collection(tmp_path, 40); R = Ranker(tmp_path, features=tmp_path/'vec.npz', seed=1); m0 = R.predict('taste')[0]; ids = [[c['id'] for c in r] for r in R.feed(['dragon'], 'taste', 3, [], [5]*3)['rows']]; k = ids[0].pop()
    R.move(k, 1, 3, 3, ['dragon'], 'taste', ids); assert abs(R.predict('taste')[0] - m0).max() > .3; assert R.undo('taste')['img'] == k and np.allclose(R.predict('taste')[0], m0, atol=1e-3)
    n = lambda *s: R.tag_list(s)['n']; assert n('dragon') == 40 and n('dragon', 'princess') == 0; R.untag(k, 'dragon'); assert n('dragon') == 39 and n() == 80; R.hide(k); assert n() == 79; R.undo('taste'); R.undo('taste'); assert n('dragon') == 40
    with pytest.raises(ValueError): R.undo('taste')
    with pytest.raises(KeyError): R.move('nonsense', 1, 3, 3, [], 'taste', ids)
    R.move(k, 1, 3, 3, ['dragon'], 'taste', ids); (tmp_path/'dragon').rename(tmp_path/'wyvern'); d = dict(np.load(tmp_path/'vec.npz')); d['names'] = np.array([s.replace('dragon', 'wyvern') for s in d['names'].tolist()]); np.savez(tmp_path/'vec.npz', **d)
    Q = Ranker(tmp_path, features=tmp_path/'vec.npz'); assert len(Q.pairs('taste')) == len(R.pairs('taste')) > 0 and 'wyvern' in Q.tags

def test_criteria_stars_export(tmp_path):
    T = collection(tmp_path, 30, groups=('afm',)); d = dict(np.load(tmp_path/'vec.npz')); d['prior_correct'] = -d.pop('prior'); np.savez(tmp_path/'vec.npz', **d); R = Ranker(tmp_path, features=tmp_path/'vec.npz', seed=0)
    assert not R.items('realistic')[1].any() and R.items('correct')[1].any(); simulate(R, T, [], 1, np.random.default_rng(0), 3, 5, 'realistic'); assert not R.pairs('correct') and R.pairs('realistic')
    q = np.argsort(np.argsort(list(T.values())))*5//30 + 1; (tmp_path/'s.json').write_text(json.dumps({f: int(s) for f, s in zip(T, q)})); (tmp_path/'s.csv').write_text('path,stars\n' + ''.join(f'{tmp_path/f},{s}\n' for f, s in zip(T, q)))
    a0 = accuracy(R, T, [], 'correct'); n, r = R.import_stars(tmp_path/'s.csv', 'correct'); a1 = accuracy(R, T, [], 'correct'); print("stars: spearman", r, " accuracy", a0, '->', a1); assert n == 30 and r < 0 and a1 > 0.8
    R.import_stars(tmp_path/'s.json', 'correct'); R.export(tmp_path/'out.csv', ['realistic', 'correct'], ['afm']); L = (tmp_path/'out.csv').read_text().splitlines(); assert len(L) == 61 and any('/3,' in l for l in L)

def test_saved_ranking(tmp_path):
    """A saved ranking survives a contradictory re-ranking: the model still fits it, and it can be restored"""
    T = collection(tmp_path, 100); R = Ranker(tmp_path, features=tmp_path/'vec.npz', seed=0); sel = ['dragon']; simulate(R, T, sel, 2, np.random.default_rng(0)); D = R.placed(sel, 'taste', 4, True); assert len(D) > 40
    fit = lambda: R.saved_list('taste')[0]['fit']; now = lambda: {c['id']: i for i, r in enumerate(R.feed(sel, 'taste', 4, [], [200]*4)['rows'], 1) for c in r if c['user']}
    assert R.save('first', sel, 'taste', 4) == len(D); f0 = fit(); assert now() == D and f0 > .9   # also images which were only looked at stay in their ranks
    simulate(R, {k: -v for k, v in T.items()}, sel, 3, np.random.default_rng(1)); f1 = fit(); assert now() != D and R.saved('taste')['first']['ranks'] == D   # later the user changes everything to the opposite
    es = R.events; R.log('unsave', criterion='taste', name='first'); m = R.predict('taste')[0]; ks = list(D); r = np.array([D[k] for k in ks]); f = m[[R.row[k] for k in ks]]; up = r[:, None] > r; f2 = (f[:, None] > f)[up].mean(); R.undo('taste')
    print(f"model agrees with the saved ranking: after saving {f0:.2f}, after opposite re-ranking {f1:.2f}, the same if it was not saved {f2:.2f}"); assert f1 > f2 + .15
    assert R.restore('first', 'taste') == dict(sel=sel, nrank=4) and {k: now()[k] for k in D} == D and fit() > f1; k = next(k for k in D if D[k] == 1); R.move(k, 1, 4, 4, sel, 'taste', [[], [], [], []]); assert now()[k] == 4 and R.placed(sel, 'taste', 3, True) == {}
    Q = Ranker(tmp_path, features=tmp_path/'vec.npz'); assert Q.saved('taste')['first']['ranks'] == D and np.allclose(Q.predict('taste')[0], R.predict('taste')[0], atol=1e-3)
    R.save('first', sel, 'taste', 4); assert len(R.saved('taste')) == 1 and R.saved('taste')['first']['ranks'][k] == 4; R.unsave('first', 'taste'); assert not R.saved_list('taste')
    with pytest.raises(ValueError): R.restore('first', 'taste')
    with pytest.raises(ValueError): R.save('x', ['princess'], 'taste', 4)

def test_transfer_of_taste(tmp_path):
    """Taste learned in one folder ranks another folder with completely different images"""
    T = collection(tmp_path/'all', 150, groups=('a', 'b')); d = np.load(tmp_path/'all'/'vec.npz'); N = d['names']; U = {}
    for g in 'ab':   # split to two independent folders
        r = tmp_path/g; r.mkdir(); s = np.array([n[0] == g for n in N]); (tmp_path/'all'/g).rename(r/'x'); names = [f'x/{n[2:]}' for n in N[s]]; np.savez(r/'vec.npz', names=np.array(names), X=d['X'][s], prior=d['prior'][s]); U[g] = {f'x/{k[2:]}': v for k, v in T.items() if k[0] == g}
    A = Ranker(tmp_path/'a', features=tmp_path/'a'/'vec.npz', seed=0); B = Ranker(tmp_path/'b', features=tmp_path/'b'/'vec.npz', seed=0)
    with pytest.raises(ValueError): A.export_taste('taste')
    simulate(A, U['a'], [], 5, np.random.default_rng(0)); m0 = B.predict('taste')[0].copy(); a0 = accuracy(B, U['b'], []); data = A.export_taste('taste'); from_file = dict(np.load(io.BytesIO(data))); assert set(from_file) == {'format', 'model', 'prior_kind', 'criterion', 'w', 'b', 'C', 'a', 'g', 'n'} and len(from_file['C']) == 32   # no images, names or comparisons
    c = np.corrcoef(taste.evaluate(A._parse_taste(data, 'taste'), A.Xn, A._prior('taste')), A.predict('taste')[0])[0, 1]; print(f"compiled and full taste: correlation {c:.3f}"); assert c > .95
    t = B.import_taste(data, '../../from a.x', 'taste'); assert t['name'] == '______from a_x' and [p.name for p in (tmp_path/'b'/'.imgrank'/'tastes'/'taste').iterdir()] == ['______from a_x.npz']; a1 = accuracy(B, U['b'], []); print(f"folder never ranked: accuracy {a0:.3f} -> {a1:.3f} with imported taste ({len(data)/1e3:.0f} kB, {t['n']} images)"); assert a1 > a0 + .05
    assert not B.judged('taste') and len(B.predict('taste')[0]) == 150 and B.feed([], 'taste', 4, [], [200]*4)['stats']['n'] == 150   # images of the other folder are not shown
    C = Ranker(tmp_path/'b', features=tmp_path/'b'/'vec.npz'); assert np.allclose(C.predict('taste')[0], B.predict('taste')[0], atol=2e-3)   # used also after restart
    simulate(B, U['b'], [], 3, np.random.default_rng(1)); a2 = accuracy(B, U['b'], [], new=True); print(f"and after own ranking {a2:.3f}"); assert a2 > a1 and np.load(io.BytesIO(B.export_taste('taste')))['n'] > t['n']
    c = np.corrcoef(taste.evaluate(B._parse_taste(B.export_taste('taste'), 'taste'), B.Xn, B._prior('taste')), B.predict('taste')[0])[0, 1]; print(f"exported again: correlation {c:.3f}"); assert c > .95   # contains both
    E = Ranker(tmp_path/'b', features=tmp_path/'b'/'vec.npz'); E.remove_taste(t['name'], 'taste'); assert not E.tastes['taste']; [E.log('undo', act=e['id']) for e in E.live]; assert np.allclose(E.predict('taste')[0], m0, atol=1e-6)
    p = dict(np.load(io.BytesIO(data)))
    for bad in (dict(w=p['w']*np.nan), dict(w=p['w'][:5], C=p['C'][:, :5]), dict(C=p['C'][1:]), dict(model='other'), dict(prior_kind='silva'), dict(a=np.array([{}]*len(p['a']), object)), dict(g=-p['g'])):
        f = io.BytesIO(); np.savez(f, **{**p, **bad})
        with pytest.raises(ValueError): E.import_taste(f.getvalue(), 'bad', 'taste')
    with pytest.raises(ValueError): E.import_taste(b'hello', 'bad', 'taste')
    assert not E.tastes['taste']

def test_mixture_of_tastes(tmp_path):
    """Weighted average of two imported tastes, independent of how large their scores are"""
    collection(tmp_path, 100, groups=('a',)); R = Ranker(tmp_path, features=tmp_path/'vec.npz'); d = R.X.shape[1]; rng = np.random.default_rng(0); w1, w2 = rng.normal(size=(2, d)); z0 = R.items('taste')[1].copy()
    def file(w): f = io.BytesIO(); np.savez(f, format=1, model='external', prior_kind='none', criterion='taste', w=w, b=0., C=rng.normal(size=(3, d)), a=np.zeros(3), g=np.ones(3), n=10); return f.getvalue()
    s1, s2 = ((v - v.mean())/v.std() for v in (R.Xn @ w1, R.Xn @ w2)); cor = lambda R, v: np.corrcoef(R.items('taste')[1], v)[0, 1]
    R.import_taste(file(w1), 'A', 'taste'); assert np.allclose(R.items('taste')[1], R.Xn @ w1 - (R.Xn @ w1).mean(), atol=1e-4); R.import_taste(file(100*w2), 'B', 'taste'); assert cor(R, s1 + s2) > .9999   # B does not win by its size
    R.weight_taste('B', 'taste', .25); assert cor(R, s1 + .25*s2) > .9999; R = Ranker(tmp_path, features=tmp_path/'vec.npz'); assert cor(R, s1 + .25*s2) > .9999   # remembered
    R.weight_taste('A', 'taste', 0); assert cor(R, s2) > .9999; R.weight_taste('B', 'taste', 0); assert np.allclose(R.items('taste')[1], z0)   # nothing is used: general first guess
    for w in (-1, 2, float('nan')):
        with pytest.raises(ValueError): R.weight_taste('A', 'taste', w)

def rank_pages(tmp, seed):
    """User who confirms 20 pages, and makes one mistake by two ranks on each second page. Returns the ranker, images done, and wrong ones"""
    T = collection(tmp, 150, prior_corr=.6, seed=seed); R = Ranker(tmp, features=tmp/'vec.npz', seed=seed); q = np.quantile(list(T.values()), [.25, .5, .75]); true = lambda k: int(np.searchsorted(q, T[R.index[k]['path']])) + 1; rng = np.random.default_rng(seed); seen = set(); wrong = set()
    with pytest.raises(ValueError, match='nothing'): R.strain([], 'taste', 4)
    for p in range(20):
        F = R.feed([], 'taste', 4, [], [3]*4, page=True); I = {c['id']: r for r, row in enumerate(F['rows'], 1) for c in row}; assert I and not seen & set(I) and F['stats']['done'] == len(seen); D = {k: true(k) for k in I}
        if p % 2: k = rng.choice(list(D)); D[k] = (D[k] + 1) % 4 + 1; wrong.add(k)   # two ranks away
        for k in [k for k in I if D[k] != I[k]]: R.move(k, I[k], D[k], 4, [], 'taste', [[j for j in I if I[j] == r and j != k] for r in range(1, 5)]); I[k] = D[k]
        R.confirm(D, 'taste', [], 4); seen |= set(D); assert all(R.placed([], 'taste', 4, False)[k] == r for k, r in D.items())
    return R, seen, wrong

def test_strain(tmp_path):
    hit = []
    for s in range(6): R, seen, wrong = rank_pages(tmp_path/str(s), s); hit.append(sum(k in wrong for k, *_ in R.strain([], 'taste', 4)[:10]))
    print(f'planted mistakes among the first 10 by strain: {hit}, random choice gives 0.4'); assert np.mean(hit) >= 2

def test_pages(tmp_path):
    """Confirmed pages are put aside and exported apart from moved images"""
    R, seen, wrong = rank_pages(tmp_path, 0)
    K = R.decisions('taste'); m = {e['img'] for e in R.live if e['type'] == 'move'}; assert set(K) == seen and {k for k in K if K[k][2] == 'moved'} == m and {K[k][2] for k in seen - m} == {'confirmed'}
    R.export(tmp_path/'o.csv', ['taste']); import csv; C = list(csv.DictReader(open(tmp_path/'o.csv'))); assert sum(c['kind'] == 'confirmed' for c in C) == len(seen - m) and sum(c['kind'] == '' for c in C) == 300 - len(seen)
    L = R.strain([], 'taste', 4); assert L
    R.confirm({k: K[k][0] for k, *_ in L}, 'taste', [], 4, check=True); assert not {k for k, *_ in L} & {k for k, *_ in R.strain([], 'taste', 4)}   # the user insists on them
    assert R.undo('taste')['type'] == 'confirm'; n = len(R.placed([], 'taste', 4, False)); R.undo('taste'); assert len(R.placed([], 'taste', 4, False)) < n
    with pytest.raises(ValueError): R.confirm({next(iter(seen)): 5}, 'taste', [], 4)
    for c in (False, True): assert set(Ranker(tmp_path, features=tmp_path/'vec.npz').placed([], 'taste', 4, c)) == set(R.placed([], 'taste', 4, c))   # all is in the log

def test_many_judged(monkeypatch):
    """Approximation used for many judged images agrees with the exact solution and with its own compressed formula"""
    r = np.random.default_rng(0); X = r.normal(size=(900, 30))/30**.5; z = r.normal(size=900); t = 3*X[:, 0]*5 + np.sin(6*X[:, 1]) + z; n = 600; i = r.integers(0, n, 9000); j = (i + r.integers(1, n, 9000)) % n; s = t[i] > t[j]; i, j = np.where(s, i, j), np.where(s, j, i); w = np.ones(9000); A = (X[:n], z[:n]); B = (X[n:], z[n:]); own = np.full(300, -1)
    monkeypatch.setattr(taste, 'N_EXACT', 10**9); a = taste.predict(taste.fit(A, i, j, w, tol=1e-4), B, own)[0]; monkeypatch.setattr(taste, 'N_EXACT', 100); P = taste.fit(A, i, j, w, tol=1e-4); b = taste.predict(P, B, own)[0]; c = [np.corrcoef(a, b)[0, 1], np.corrcoef(a, t[n:])[0, 1], np.corrcoef(b, t[n:])[0, 1]]; print('exact-approx, exact-truth, approx-truth', c); assert c[0] > .98 and c[2] > c[1] - .02
    B_, W, C, al = taste.compress(P, 32); f = B_*B[1] + B[0] @ W + np.exp(-.5/taste.L2_LOC*((B[0][:, None] - C)**2).sum(2)) @ al; print('compressed', np.corrcoef(f, b)[0, 1]); assert np.corrcoef(f, b)[0, 1] > .97

def test_sizes_of_ranks(tmp_path):
    """Few best and worst at the beginning; then the sizes follow the user, whatever they are"""
    T = collection(tmp_path, 400, prior_corr=.6); R = Ranker(tmp_path, features=tmp_path/'vec.npz', seed=0); size = lambda: np.bincount(R.ranks([], 'taste', 4)[1], minlength=5)[1:]/800; assert np.allclose(size(), taste.SHARES[4], atol=.01)
    share = [.3, .5, .15, .05]; q = np.quantile(list(T.values()), np.cumsum(share)[:-1])
    for p in range(15): I = [c['id'] for row in R.feed([], 'taste', 4, [], [5]*4, page=True)['rows'] for c in row]; R.confirm({k: int(np.searchsorted(q, T[R.index[k]['path']])) + 1 for k in I}, 'taste', [], 4)
    print('wanted', share, 'found', size()); assert np.abs(size() - share).max() < .1 and size()[3] < .12
    m = np.arange(100.); b = taste.cuts(m, np.zeros(0), np.zeros(0, int), 5); assert (np.diff(b) > 0).all() and len(b) == 4 and np.isfinite(taste.cuts(np.zeros(1), np.zeros(0), np.zeros(0, int), 3)).all()

def test_old_log_without_ranks(tmp_path):
    collection(tmp_path, 40); R = Ranker(tmp_path, features=tmp_path/'vec.npz', seed=0); ids = [[c['id'] for c in r] for r in R.feed([], 'taste', 3, [], [4]*3)['rows']]; more = [c['id'] for c in R.feed([], 'taste', 3, sum(ids, []), [1]*3)['rows'][2]]; k = ids[0].pop(); R.move(k, 1, 3, 3, [], 'taste', ids)
    R.log('seen', criterion='taste', imgs=ids[1] + more, pairs=[[more[0], ids[1][0]]]); assert R.placed([], 'taste', 3, True) == {k: 3, **dict.fromkeys(ids[1], 2), more[0]: 3}

def fake_networks(monkeypatch, tmp, wait=None):
    """Instead of the vision model: vector from the image itself; words are random vectors"""
    import concurrent.futures as cf, zlib; from imgrank import features as F
    class W:
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def submit(self, fun, *a): f = cf.Future(); f.set_result(fun(*a)); return f
    def enc(paths, model):
        if wait: wait.acquire()
        ok = [p for p in paths if Path(p).stat().st_size > 20]; return ok, np.array([np.random.default_rng(Path(p).stat().st_size*1000 + zlib.crc32(Path(p).read_bytes())).normal(size=32) for p in ok], np.float32) if ok else None, [(p, 'broken') for p in paths if p not in ok]
    monkeypatch.setenv('XDG_CACHE_HOME', str(tmp/'.cache'))   # do not put fake vectors to the real cache
    monkeypatch.setattr(F, 'worker', W); monkeypatch.setattr(F, 'encode_images', enc); monkeypatch.setattr(F, 'encode_text', lambda ws, m: np.array([np.random.default_rng(zlib.crc32(w.encode())).normal(size=32)/32**.5 for w in ws]).T)

def test_background(tmp_path, monkeypatch):
    """Ranking works while images are being added, and the result is the same as if all were processed before"""
    import threading; collection(tmp_path, 60); (tmp_path/'dragon'/'bad.png').write_bytes(b'x'); (tmp_path/'copy.png').write_bytes((tmp_path/'dragon'/'0000.png').read_bytes()); gate = threading.Semaphore(0); fake_networks(monkeypatch, tmp_path, gate)
    R = Ranker(tmp_path, seed=0, background=True); assert R.load['total'] == 122 and R.load['running'] and R.feed([], 'taste', 4, [], [5]*4)['stats']['n'] == 0 and R.tag_list([])['n'] == 0   # returns before anything is processed
    def until(f):
        t = time.time()
        while not f(): assert time.time() - t < 20 and not R.load['error'], R.load; time.sleep(.01)
    gate.release(); until(lambda: R.load['done'] == 16); assert {'dragon', 'princess'} <= {q['tag'] for q in R.tag_list([])['tags']}   # the first batch comes from all folders
    ids = [[c['id'] for c in r] for r in R.feed([], 'taste', 4, [], [3]*4)['rows']]; k = ids[0].pop(); R.move(k, 1, 4, 4, [], 'taste', ids); f = R.predict('taste')[0]; row = R.row[k]
    gate.release(100); until(lambda: not R.load['running']); assert R.load['done'] == 122 and R.load['bad'] == 1 and len(R.ids) == 120 and R.row[k] == row; m = dict(zip(R.ids, R.predict('taste')[0])); assert len(m) == 120
    Q = Ranker(tmp_path); q = dict(zip(Q.ids, Q.predict('taste')[0])); assert set(q) == set(m) and max(abs(q[a] - m[a]) for a in m) < 1e-3; assert {t: h.sum() for t, h in Q.has.items()} == {t: h.sum() for t, h in R.has.items()}

def test_interrupted(tmp_path, monkeypatch):
    import threading; collection(tmp_path, 40); gate = threading.Semaphore(1); fake_networks(monkeypatch, tmp_path, gate); R = Ranker(tmp_path, background=True); R.stop = True; R.thread.join(20); n = len(R.ids); assert 0 <= n <= 16 and not R.thread.is_alive()
    gate.release(100); Q = Ranker(tmp_path); assert len(Q.ids) == 80 and Q.load['done'] == 80 and Q.ids[:n] and set(Q.ids[:n]) == set(R.ids) if n else True

def test_categories(tmp_path):
    collection(tmp_path, 20); R = Ranker(tmp_path, features=tmp_path/'vec.npz'); n = lambda: {q['tag']: q['n'] for q in R.tag_list([])['tags'] if q['mine']}
    assert n() == {}; R.add_category('dragon'); assert n() == {'dragon': 20, NOCAT: 20}; R.add_category('princess'); assert n()[NOCAT] == 0 and Ranker(tmp_path, features=tmp_path/'vec.npz').mine == R.mine
    R.add_category('dragon', False); assert n() == {'princess': 20, NOCAT: 20}
    with pytest.raises(ValueError): R.add_category('unicorn')   # external vectors cannot be searched by words; the list must stay as it was
    assert n() == {'princess': 20, NOCAT: 20} and R.cat_txt == 'princess\n'
    assert read_vocab('# x\nmachine: spacecraft = spaceship, tank\ndragon, tank') == [('machine', 'spacecraft', 'spaceship'), ('machine', 'tank', 'tank'), ('', 'dragon', 'dragon')]

def test_vocabulary(): T = read_vocab(VOCAB.read_text()); print(len(T), 'tags'); assert len({t for _, t, _ in T}) == len(T) and ('machine', 'spacecraft', 'spaceship') in T

def test_refit_time():
    for n in (500, 1500):
        A, i, j, w = problem(n, 768, 8*n); t0 = time.time(); f = taste.fit(A, i, j, w)['f']; t1 = time.time(); taste.fit(A, i, j, w, tol=1e-4, f0=f + 1e-2*A[1]); print(f"{n} judged images, {8*n} pairs: first fit {t1-t0:.2f} s, refit {time.time()-t1:.2f} s")

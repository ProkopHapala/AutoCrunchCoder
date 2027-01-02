"""Reference mode of imgrank (contract afm_rank_bank/1, afm_rank_judgements/1) on a bank made here. Run: python3 -m pytest tests/test_imgrank_bank.py -s"""
import hashlib, json, subprocess, sys, threading, time
from pathlib import Path
import numpy as np, pytest
from PIL import Image
sys.path.insert(0, str(Path(__file__).parents[1]))
from imgrank import taste
from imgrank.bank import Bank, read_manifest

SECRET = ('scores', 'critic', 'simulator', 'Morse', 'FDBM', 'source', 'loop_eye', 'repeat', 'params', 'stretch')

def make_bank(root, mols=('pentacene', 'pentacene', 'PTCDI'), ncand=12, d=16, seed=0, npx=96):
    """Molecule = rings; a candidate is the more blurred and distorted the worse it is. Returns {candidate id: true quality}. The features contain the quality in a direction common to all groups"""
    r = np.random.default_rng(seed); y, x = np.mgrid[:npx, :npx]/npx - .5; w = r.normal(size=d); w /= np.linalg.norm(w); G = []; names = []; X = []; prior = []; Q = {}
    def picture(f, bad, nring):
        xx = x*(1 + .25*bad) + .05*bad*np.sin(9*y); I = sum(np.exp(-((np.hypot(xx - (i - (nring-1)/2)*.15, y) - .08)/(.012 + .03*bad))**2) for i in range(nring)) + .03*r.normal(size=x.shape); I = ((I - I.min())/np.ptp(I)*255).astype(np.uint8); Image.fromarray(I).save(f); return I
    sha = lambda f: hashlib.sha1(f.read_bytes()).hexdigest()[:16]
    for n, m in enumerate(mols):
        g = f'{m}__1907.0{n}_S9_{n:02d}'; D = root/'bank'/g; D.mkdir(parents=True); picture(D/'reference.png', 0, 3 + len(m) % 3); C = []
        for c in range(ncand):
            f = D/f'c{c:02d}.png'; cid = f'{g}/{f.stem}'; rep = f'{g}/c00' if c == ncand-1 else None
            if rep: I = I0.copy(); I[0, 0] ^= 1; Image.fromarray(I).save(f); Q[cid] = Q[rep]   # the same image with one invisible bit changed
            else: Q[cid] = r.uniform(0, 1); I = picture(f, 1 - Q[cid], 3 + len(m) % 3)
            if c == 0: I0 = I
            names.append(f'bank/{g}/{f.name}'); X.append(6*(Q[cid] - .5)*w + .5*r.normal(size=d)); prior.append(Q[cid] + .5*r.normal())
            C.append(dict(id=cid, path=names[-1], sha1=sha(f), simulator=['Morse', 'FDBM'][c % 2], source='repeat' if rep else 'random', repeat_of=rep, params=dict(h=4.02, stretch=1.08), scores=dict(critic=-.3, bonds=-.6, slopes=.8, visible_bonds=.8)))
        G.append(dict(id=g, molecule=m, paper='1907.0', reference=f'bank/{g}/reference.png', reference_sha1=sha(D/'reference.png'), A_per_px=.1, priority=len(mols) - n, candidates=C))
    ranks = [dict(rank=i, name=s) for i, s in enumerate(('exceptionally similar', 'similar', 'OK', 'bad', 'exceptionally bad'), 1)]
    (root/'manifest.json').write_text(json.dumps(dict(contract='afm_rank_bank/1', created='2027-01-02T16:30:00+01:00', criterion='similar', ranks=ranks, groups=G, unknown_key=1))); np.savez(root/'features.npz', names=np.array(names), X=np.array(X), prior_similar=np.array(prior)); return Q

def validate(J, root):
    """Section 3 of the contract"""
    M = json.loads((root/'manifest.json').read_text()); C = {c['id']: (c['sha1'], g['id']) for g in M['groups'] for c in g['candidates']}
    assert set(J) == {'contract', 'bank', 'bank_created', 'tool', 'rater', 'judgements'} and (J['contract'], J['bank'], J['bank_created'], J['rater']) == ('afm_rank_judgements/1', 'afm_rank_bank/1', M['created'], 'USER') and J['tool'].startswith('imgrank ')
    for j in J['judgements']:
        assert set(j) == {'candidate', 'sha1', 'group', 'rank', 'kind', 'flag', 't', 'seconds'} and C[j['candidate']] == (j['sha1'], j['group']) and j['kind'] in ('placed', 'seen') and isinstance(j['t'], float)
        assert j['rank'] is None and j['flag'] == 'unusable' or j['rank'] in (1, 2, 3, 4, 5) and j['flag'] is None
    ids = [j['candidate'] for j in J['judgements']]; assert len(ids) == len(set(ids)); return {j['candidate']: j for j in J['judgements']}

def rows(R, g): return [[c['id'] for c in r] for r in R.feed([g], 'similar', 5)['rows']]   # worst first
def act(R, kind, g, **e): return R.api('/api/' + kind, dict(sel=[g], crit='similar', nrank=5, seconds=2., **e))
def place(R, k, rank):
    """rank as in the contract, 1 = best"""
    g = R.group[k]; A = rows(R, g); act(R, 'move', g, img=k, frm=next(i + 1 for i, r in enumerate(A) if k in r), to=6 - rank, screen=[[x for x in r if x != k] for r in A])
def where(R, g): return {k: 5 - i for i, r in enumerate(rows(R, g)) for k in r}

def test_bank(tmp_path):
    make_bank(tmp_path); R = Bank(tmp_path); g0, g1, g2 = [g['id'] for g in R.order]; assert g0.startswith('PTCDI') and len(R.ids) == 36 and not any('reference' in v['path'] for v in R.index.values())   # order by priority; references are not in the collection
    assert set(R.has) == {g0, g1, g2, 'pentacene', 'PTCDI'} and R.has['pentacene'].sum() == 24 and R.has[g0].sum() == 12 and set(where(R, g0).values()) == {3}   # nothing known: all in the middle
    a, b, c, d = rows(R, g0)[2][:4]; place(R, a, 1); place(R, b, 5); place(R, c, 2); act(R, 'flag', g0, img=d); W = where(R, g0); assert (W[a], W[b], W[c]) == (1, 5, 2)
    P = R.pairs('similar'); assert {(a, b), (a, c), (c, b)} <= {p[:2] for p in P} and all(R.group[x] == R.group[y] for x, y, _ in P) and d not in {k for p in P for k in p[:2]}
    left = [k for k in R.ids if R.group[k] == g0 and k not in (a, b, c, d)]; act(R, 'seen', g0, imgs={k: 6 - W[k] for k in left[:3]}); place(R, rows(R, g1)[2][0], 4) if rows(R, g1)[2] else None; assert (where(R, g0)[a], where(R, g0)[b]) == (1, 5)   # stays after work in another group
    J = validate(json.loads((tmp_path/'.imgrank'/'judgements.json').read_text()), tmp_path); cid = lambda k: R.cand[k]['id']; assert J[cid(a)]['rank'] == 1 and J[cid(d)]['flag'] == 'unusable' and [J[cid(k)]['kind'] for k in left[:3]] == ['seen']*3 and cid(left[4]) not in J
    page = json.dumps([R.feed([g0], 'similar', 5), R.info()]); assert not any(s in page for s in SECRET)
    assert R.about(a)['params']['h'] == 4.02
    with pytest.raises(ValueError): R.about(left[4])
    with pytest.raises(ValueError): act(R, 'move', g1, img=a, frm=1, to=2, screen=[[]]*5)   # other group
    R.undo('similar'); R.undo('similar'); assert d not in R.state() and R.state()[a]['rank'] == 1   # seen is not undone, moves and flags are
    Q = Bank(tmp_path); assert Q.state() == R.state() and where(Q, g0)[a] == 1   # after restart

def test_import_other_tool(tmp_path):
    (tmp_path/'A').mkdir(); (tmp_path/'B').mkdir(); make_bank(tmp_path/'A'); make_bank(tmp_path/'B'); A, B = Bank(tmp_path/'A'), Bank(tmp_path/'B'); g = A.order[0]['id']; k, q, z = rows(A, g)[2][:3]; place(A, k, 1); place(A, q, 4); act(A, 'flag', g, img=z); f = tmp_path/'j.json'
    place(B, k, 5); f.write_text(json.dumps(A.judgements())); old = A.state()[k]['t'] < B.state()[k]['t']; assert old and B.import_judgements(f) == 3; assert B.state()[k]['rank'] == 5 and B.state()[q]['rank'] == 4 and B.state()[z]['flag'] == 'unusable' and where(B, g)[q] == 4; validate(B.judgements(), tmp_path/'B')   # the later judgement counts
    J = A.judgements()
    for bad in (dict(contract='x'), dict(bank_created='2026'), dict(judgements=[{**J['judgements'][0], 'sha1': '0'*16}]), dict(judgements=[{**J['judgements'][0], 'rank': 7}])):
        f.write_text(json.dumps({**J, **bad}))
        with pytest.raises(ValueError): B.import_judgements(f)
    run = lambda *a: subprocess.run([sys.executable, '-m', 'imgrank', *map(str, a)], cwd=Path(__file__).parents[1], capture_output=True, text=True); f.write_text(json.dumps(J)); o = tmp_path/'out.json'; (tmp_path/'C').mkdir(); make_bank(tmp_path/'C')
    r = run(tmp_path/'C', '--import-judgements', f, '--export-judgements', o); assert r.returncode == 0, r.stderr; assert json.loads(o.read_text())['judgements'] == J['judgements']; r = run(tmp_path/'C', '--export-judgements', o, '--tag', 'pentacene'); assert r.returncode == 0 and not json.loads(o.read_text())['judgements']; r = run(tmp_path/'A'/'bank', '--export-judgements', o); assert r.returncode == 2 and 'not a bank' in r.stderr

def test_confirm(tmp_path):
    """What the user left in place and confirmed is a full decision"""
    make_bank(tmp_path); R = Bank(tmp_path); g, h = [q['id'] for q in R.order[:2]]; A = rows(R, g)[2]; place(R, A[0], 1); W = where(R, g); D = {k: 6 - r for k, r in W.items() if k != A[0]}; act(R, 'confirm', g, imgs=D); S = R.state(); assert all(S[k]['kind'] == 'placed' and S[k]['rank'] == W[k] for k in W); validate(R.judgements(), tmp_path); assert where(R, g) == W
    assert max(w for *_, w in R.pairs('similar')) > .5; e = R.undo('similar'); assert e['type'] == 'confirm' and list(R.state()) == [A[0]]   # one undo for the whole group
    act(R, 'seen', g, imgs=D); act(R, 'seen', h, imgs={k: 3 for k in rows(R, h)[2][:4]}); n = sum(j['kind'] == 'seen' for j in R.state().values()); old = {k: j['rank'] for k, j in R.state().items()}; assert R.confirm_seen() == (n, 2) and {k: j['rank'] for k, j in R.state().items()} == old and {j['kind'] for j in R.state().values()} == {'placed'} and R.confirm_seen() == (0, 0)

def test_broken_bank(tmp_path):
    make_bank(tmp_path); M = json.loads((tmp_path/'manifest.json').read_text()); f = tmp_path/M['groups'][0]['candidates'][1]['path']; old = f.read_bytes(); Image.fromarray(np.zeros((9, 9), np.uint8)).save(f)
    with pytest.raises(ValueError, match='differ'): Bank(tmp_path)
    f.write_bytes(old); Bank(tmp_path); M['contract'] = 'afm_rank_bank/2'; (tmp_path/'manifest.json').write_text(json.dumps(M))
    with pytest.raises(ValueError, match='understands only'): read_manifest(tmp_path)
    (tmp_path/'manifest.json').write_text('{"name": "web app"}'); assert read_manifest(tmp_path) is None and read_manifest(tmp_path/'bank') is None   # ordinary folder

def test_learning_across_groups(tmp_path):
    """Simulated user with absolute classes ranks one group after another: fewer and fewer images are in a wrong class when a group is opened"""
    Q = make_bank(tmp_path, mols=['m%d' % (i % 4) for i in range(12)], ncand=14); R = Bank(tmp_path, seed=0); true = lambda k: 5 - int(np.clip(Q[R.cand[k]['id']]*5, 0, 4)); E = []
    for g in [g['id'] for g in R.order]:
        W = where(R, g); E.append(np.mean([abs(W[k] - true(k)) for k in W]))
        while bad := [k for k, r in where(R, g).items() if r != true(k)]: place(R, bad[0], true(bad[0]))   # images not placed can change the row after each move
        W = where(R, g); act(R, 'seen', g, imgs={k: 6 - r for k, r in W.items() if k not in R.state()}); assert all(R.state()[k]['rank'] == true(k) for k in W)
    print('mean error of the class when a group is opened:', np.round(E, 2)); assert E[0] > .8 and np.mean(E[-4:]) < .55*E[0]; t = time.time(); R.posts = {}; rows(R, g); print(f'{len(R.ids)} images, {len(R.pairs("similar"))} pairs: {time.time()-t:.2f} s')
    rep = [(c['id'], c['repeat_of']) for c in R.cands if c['repeat_of']]; J = validate(R.judgements(), tmp_path); assert len(rep) == 12 and all(J[a]['rank'] == J[b]['rank'] for a, b in rep)   # both copies are kept and judged separately

def test_export_model(tmp_path):
    """The exported formula gives the scores and classes without imgrank"""
    Q = make_bank(tmp_path, ncand=14); R = Bank(tmp_path, seed=0)
    with pytest.raises(ValueError): R.export_taste('similar')
    for k in R.ids[:28]: place(R, k, 5 - int(np.clip(Q[R.cand[k]['id']]*5, 0, 4)))
    f = tmp_path/'m.npz'; f.write_bytes(R.export_taste('similar')); d = np.load(f); F = np.load(tmp_path/'features.npz'); assert d['names'].tolist() == F['names'].tolist()
    x = F['X']/np.linalg.norm(F['X'], axis=1, keepdims=True); s = x @ d['w'] + d['b']*F['prior_similar'] + np.exp(-d['g']*((x[:, None] - d['C'])**2).sum(2)) @ d['a'] + d['bias']; c = np.corrcoef(s, d['score'])[0, 1]; rank = 5 - (s[:, None] > d['thresholds']).sum(1); q = np.array([Q[n[5:-4]] for n in F['names']]); true = 5 - np.clip((q*5).astype(int), 0, 4); print('formula against scores', c, 'mean error of class', np.abs(rank - true).mean()); assert c > .97 and np.abs(rank - true).mean() < .7

def test_thresholds():
    r = np.random.default_rng(0); m = r.normal(0, 3, 400); b = np.array([-4., -1, 0, 3]); c = 1 + (m[:, None] + r.logistic(size=(400, 1)) > b).sum(1); t = taste.thresholds(m, c, np.ones(400), 5, 0.); print(t); assert np.abs(t - b).max() < .8 and (np.diff(t) > 0).all()

def test_command_line(tmp_path):
    """The whole program recognizes the bank, and the same page can switch to an ordinary folder and back"""
    import os, socket, urllib.request; A, B = tmp_path/'bank1', tmp_path/'gallery'; A.mkdir(); B.mkdir(); make_bank(A); Image.fromarray(np.random.default_rng(0).integers(0, 255, (64, 64, 3), np.uint8)).save(B/'a.png')
    with socket.socket() as s: s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]
    env = dict(os.environ, XDG_CACHE_HOME=str(tmp_path/'cache'), HF_HOME=os.environ.get('HF_HOME', str(Path.home()/'.cache'/'huggingface'))); P = subprocess.Popen([sys.executable, '-m', 'imgrank', str(A), '--port', str(port)], cwd=Path(__file__).parents[1], env=env)
    def call(path, body=None, head={}): return json.loads(urllib.request.urlopen(urllib.request.Request(f'http://localhost:{port}{path}', body and json.dumps(body).encode(), {'Content-Type': 'application/json', **head})).read())
    def info(root):
        t = time.time()
        while time.time() - t < 30:
            try:
                d = call('/api/info')
                if d['root'] == str(root): return d
            except OSError: pass
            time.sleep(.2)
        raise TimeoutError(root)
    try:
        d = info(A); assert d['criteria'] == ['similar'] and len(d['bank']['groups']) == 3; call('/api/open', dict(folder=str(B)), {'X-Imgrank': d['started']}); d = info(B); assert d['bank'] is None and d['criteria'] == ['taste']
        call('/api/open', dict(folder=str(A)), {'X-Imgrank': d['started']}); d = info(A); assert d['bank']; call('/api/quit', dict(x=1), {'X-Imgrank': d['started']}); assert P.wait(20) == 0
    finally: P.kill()

def test_page(tmp_path):
    from playwright.sync_api import sync_playwright; from imgrank.server import make_server
    make_bank(tmp_path); R = Bank(tmp_path, seed=0); S = make_server(R, [R.crit], 0, can_open=True); threading.Thread(target=S.serve_forever, daemon=True).start(); errs = []; got = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True); g = b.new_page(viewport=dict(width=1700, height=950)); g.set_default_timeout(8000); g.on('pageerror', lambda e: errs.append(str(e))); g.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        g.on('response', lambda r: got.append(r.text()) if '/api/' in r.url and 'about' not in r.url else None)
        idle = lambda: (g.wait_for_timeout(600), g.wait_for_function('()=>!loading'), g.evaluate('()=>queue')); g.goto(f'http://localhost:{S.server_port}'); g.wait_for_selector('.card'); idle(); g0, g1 = R.order[0]['id'], R.order[1]['id']
        assert 'group 1 of 3, placed 0 of 12' in g.inner_text('#stats') and [x.split('\n') for x in g.locator('#labels div').all_inner_texts()][0] == ['1', 'exceptionally similar'] and not g.is_visible('#saveB') and 'PTCDI' in g.inner_text('#tags')
        box = lambda s: g.locator(s).first.bounding_box(); a, c = box('.refc'), box('.card'); assert abs(a['width'] - c['width']) < 1.5 and abs(a['height'] - c['height']) < 1.5 and g.evaluate("()=>document.querySelector('.refc img').naturalWidth") == 96   # the same size on screen
        hover = lambda k: (lambda q: g.mouse.move(q['x'] + q['width']/2, q['y'] + q['height']/2))(box(f'[data-k="{k}"]')); k, q, z, w = [c for c in rows(R, g0)[2]][:4]
        hover(k); g.keyboard.press('1'); idle(); hover(q); g.keyboard.press('5'); idle(); hover(z); g.keyboard.press('x'); idle(); assert R.state()[k]['rank'] == 1 and R.state()[q]['rank'] == 5 and R.state()[z]['flag'] == 'unusable' and 'placed 3 of 12' in g.inner_text('#stats'); assert g.evaluate(f"()=>rankOf(card('{k}'))") == 5
        n = g.evaluate(f"()=>{{select(card('{w}'));return R+1-rankOf(cur)}}"); g.keyboard.press(str(n)); idle(); assert R.state()[w] == {**R.state()[w], 'rank': n, 'kind': 'placed'}   # the key of its own row confirms it
        g.keyboard.press(' '); g.wait_for_timeout(200); assert g.locator('#big figure:visible').count() == 2; A, B = (g.locator('#big img').nth(i).bounding_box() for i in (0, 1)); assert A['width'] == B['width'] > 400; g.screenshot(path=str(tmp_path/'pair.png'))
        g.keyboard.press('Tab'); x = g.locator('#big figcaption:visible').all_inner_texts(); p0 = g.locator('#big img:visible').bounding_box(); g.keyboard.press('Tab'); y = g.locator('#big figcaption:visible').all_inner_texts(); assert x == ['reference'] and y == ['candidate'] and g.locator('#big img:visible').bounding_box() == p0; g.keyboard.press('Escape'); assert not g.is_visible('#big')   # blinks in place
        g.keyboard.press('i'); g.wait_for_timeout(300); assert 'stretch = 1.08' in g.inner_text('#about') and 'critic' not in g.inner_text('#about'); g.evaluate("()=>select([...feed.querySelectorAll('.card')].find(c=>!c.matches('.user')))"); g.wait_for_timeout(200); assert 'after you place' in g.inner_text('#about'); g.screenshot(path=str(tmp_path/'page.png')); g.keyboard.press('i')
        g.mouse.move(850, 5); g.wait_for_timeout(1700); g.keyboard.press('n'); idle(); assert 'group 2 of 3' in g.inner_text('#stats'); J = validate(R.judgements(), tmp_path); assert {j['group'] for j in J.values()} == {g0} and sum(j['kind'] == 'seen' for j in J.values()) >= 5 and all(j['seconds'] > 1 for j in J.values() if j['kind'] == 'seen')
        g.keyboard.press('PageDown'); idle(); assert len(R.judgements()['judgements']) == len(J)   # skipped quickly: nothing was seen
        g.keyboard.press('u'); idle(); assert 'group 1 of 3' in g.inner_text('#stats') and w not in {k for k, j in R.state().items() if j['kind'] == 'placed'}   # goes back to the group of the undone action
        g.locator('#tags .t', has_text='pentacene').first.click(); idle(); assert 'group 1 of 2 of pentacene' in g.inner_text('#stats')
        g.evaluate('()=>{mol=null}'); g.locator('#tags .t', has_text='1907.02').click(); idle(); n = len(R.live); g.set_viewport_size(dict(width=800, height=950)); g.evaluate("()=>document.querySelectorAll('.card').forEach(c=>c.dwell=inView(c)?1:0)"); hid = g.evaluate("()=>[...feed.querySelectorAll('.card:not(.user)')].filter(c=>!inView(c)).length"); assert hid
        g.keyboard.press('Enter'); g.wait_for_timeout(200); assert 'not visible yet' in g.inner_text('#msg') and 'confirm' not in [e['type'] for e in R.live[n:]]; g.set_viewport_size(dict(width=3200, height=950)); idle(); g.wait_for_timeout(600); g.keyboard.press('Enter'); idle(); assert R.live[-1]['type'] == 'confirm' and 'group 2 of 3' in g.inner_text('#stats') and all(R.state()[q]['kind'] == 'placed' for q in R.ids if R.group[q] == g0)
        g.keyboard.press('u'); idle(); assert 'group 1 of 3' in g.inner_text('#stats') and R.live[-1]['type'] != 'confirm'; g.keyboard.press('Enter'); idle()
        with g.expect_download() as d: g.click('#expJ')
        d.value.save_as(tmp_path/'o.json'); assert json.loads((tmp_path/'o.json').read_text()) == R.judgements() == json.loads((tmp_path/'.imgrank'/'judgements.json').read_text()); 
        with g.expect_download() as d: g.click('[aria-label="Export judgements of PTCDI"]')
        d.value.save_as(tmp_path/'m.json'); J = json.loads((tmp_path/'m.json').read_text()); assert d.value.suggested_filename.startswith('judgements_PTCDI_') and validate(J, tmp_path) and {j['group'] for j in J['judgements']} == {g0} and J == R.judgements('PTCDI') and not R.judgements('pentacene')['judgements']
        g.wait_for_timeout(200); b.close()
    S.shutdown(); assert not errs, errs; assert got and not any(s in t for t in got for s in SECRET)

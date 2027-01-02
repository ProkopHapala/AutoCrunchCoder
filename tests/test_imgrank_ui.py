"""imgrank page in a real (headless) Chrome: mouse, keyboard, tags, undo, security. Run: python3 -m pytest tests/test_imgrank_ui.py -s"""
import json, sys, threading, time, urllib.error, urllib.request
from pathlib import Path
import numpy as np, pytest
sys.path[:0] = [str(Path(__file__).parents[1]), str(Path(__file__).parent)]
from test_imgrank import collection
from imgrank.ranker import NOCAT, Ranker
from imgrank.server import make_server
from playwright.sync_api import sync_playwright

@pytest.fixture
def site(tmp_path):
    collection(tmp_path, 100); R = Ranker(tmp_path, features=tmp_path/'vec.npz', seed=0); S = make_server(R, ['taste', 'finish'], 0); threading.Thread(target=S.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True); g = b.new_page(viewport=dict(width=1500, height=850)); errs = []; g.set_default_timeout(8000)
        g.on('pageerror', lambda e: errs.append(str(e))); g.on('console', lambda m: errs.append(m.text) if m.type == 'error' and '409' not in m.text else None); g.goto(f'http://localhost:{S.server_port}'); g.wait_for_selector('.card'); idle(g); yield R, g, f'http://localhost:{S.server_port}'; b.close()
    S.shutdown(); assert not errs, errs

def idle(g): g.wait_for_timeout(500); g.wait_for_function("()=>!loading"); g.evaluate("()=>queue")   # 400 ms delay of refresh + requests
def rows(g): return g.evaluate("()=>strips().map(s=>[...s.children].map(c=>c.dataset.k))")   # worst first
def center(g, k): b = g.locator(f'[data-k="{k}"]').bounding_box(); return b['x'] + b['width']/2, b['y'] + b['height']/2
def rank(g, k): return next(i + 1 for i, r in enumerate(rows(g)) if k in r)
def visible(g): return g.evaluate("()=>strips().map(s=>[...s.children].filter(inView).map(c=>c.dataset.k))")
def shot(name): return Path(__import__('tempfile').gettempdir())/f'imgrank_{name}.png'
def moves(R): return [e for e in R.live if e['type'] == 'move']

def test_move_undo(site):
    R, g, _ = site; a = visible(g); assert len(a) == 4 and all(len(r) >= 3 for r in a); m = R.predict('taste')[0]; assert max(m[R.row[k]] for k in a[0]) < min(m[R.row[k]] for k in a[3])
    k = a[1][2]; g.mouse.move(*center(g, k)); g.keyboard.press('ArrowUp'); assert rank(g, k) == 3; g.keyboard.press('ArrowUp'); assert rank(g, k) == 4; idle(g)   # stays selected, although it moved from under the mouse
    e = moves(R); assert [(q['img'], q['frm'], q['to']) for q in e] == [(k, 2, 3), (k, 3, 4)] and set(a[0]) <= set(e[1]['screen'][0]) and k not in sum(e[1]['screen'], [])
    j = a[3][1]; x, y = center(g, j); _, y1 = center(g, a[0][1]); g.mouse.move(x, y); g.mouse.down(); g.mouse.move(x + 5, y + 60, steps=4); g.mouse.move(x, y1, steps=8); g.mouse.up(); assert rank(g, j) == 1   # drag from the best to the worst
    i = a[2][0]; g.mouse.move(*center(g, i)); g.keyboard.press('1'); assert rank(g, i) == 1; idle(g); assert len(moves(R)) == 4 and len(R.pairs("taste")) > 20
    g.keyboard.press('u'); idle(g); assert rank(g, i) == 3 and len(moves(R)) == 3; ids = sum(rows(g), []); assert len(ids) == len(set(ids))

def test_scroll_agreement_to_the_end(site):
    R, g, _ = site; a = visible(g); g.mouse.move(700, 300); g.wait_for_timeout(1700); pics = lambda: g.evaluate("()=>feed.querySelectorAll('.card img[src]').length"); assert len(sum(rows(g), [])) == 200 and 20 < pics() < 120 and not R.judged('taste')   # all images have a place, few are loaded
    g.mouse.wheel(0, 1300); idle(g); g.wait_for_timeout(700); J = R.judged('taste'); assert J and set(J) <= set(sum(a, [])) and not any(J.values())   # what was looked at and scrolled away
    P = R.pairs('taste'); m = {k: i for i, r in enumerate(rows(g)) for k in r}; assert P and all(m[b] == m[w] + 1 and q == 0.2 for b, w, q in P); assert 'judged' in g.inner_text('#stats')
    x = g.evaluate("()=>feed.scrollLeft"); g.mouse.move(900, 300); g.mouse.down(); g.mouse.move(600, 310, steps=6); g.mouse.up(); assert g.evaluate("()=>feed.scrollLeft") > x + 250 and not moves(R)   # horizontal drag only scrolls
    g.keyboard.press('End'); g.wait_for_timeout(600); assert g.evaluate("()=>feed.scrollLeft+feed.clientWidth>=feed.scrollWidth-2&&[...feed.querySelectorAll('.card')].filter(inView).every(c=>c.firstChild.naturalWidth>0)") and pics() < 120; last = visible(g)
    g.keyboard.press('Home'); g.wait_for_timeout(600); k = visible(g)[0][0]; g.mouse.move(*center(g, k)); g.keyboard.press('4'); idle(g); assert rank(g, k) == 4 and len(moves(R)) == 1   # the rest is sorted again
    g.click('#last'); g.wait_for_timeout(1700); assert sum(map(len, visible(g))) > 5; ids = sum(rows(g), []); assert len(ids) == len(set(ids)) == 200; n = len(R.judged('taste')); g.wait_for_timeout(300); g.click('#again'); idle(g); assert len(R.judged('taste')) > n and g.evaluate("()=>feed.scrollLeft") == 0

def test_zoom_on_hover(site):
    R, g, _ = site; a = visible(g); shown = lambda: g.evaluate("()=>$('peek').hidden?null:$('peek').firstChild.src.match(/img.(\\w+)/)[1]"); g.mouse.move(*center(g, a[1][1])); g.wait_for_timeout(400); assert shown() is None
    g.keyboard.press('z'); g.wait_for_timeout(400); assert g.is_checked('#hover') and shown() == a[1][1]; b = g.evaluate("()=>{const m=$('peek').firstChild,b=m.getBoundingClientRect();return [b.width,b.height,m.naturalWidth,m.naturalHeight]}"); assert b[:2] == b[2:]   # small image: original size
    g.mouse.move(*center(g, a[2][0])); g.wait_for_timeout(400); assert shown() == a[2][0]; g.keyboard.press('ArrowUp'); assert rank(g, a[2][0]) == 4 and shown() == a[2][0]; idle(g)   # mouse and keys work through it
    g.evaluate("()=>{$('peek').firstChild.style.cssText='width:5000px;height:4000px'}"); b = g.evaluate("()=>{const b=$('peek').firstChild.getBoundingClientRect();return [b.width,b.height]}"); assert b[0] <= 1500 and b[1] <= 850
    k = a[3][0]; x, y = center(g, k); g.mouse.move(x, y); g.wait_for_timeout(300); g.mouse.down(); g.mouse.move(x, y + 60, steps=4); assert shown() is None; g.mouse.up(); g.mouse.move(700, 5); g.wait_for_timeout(300); assert shown() is None
    g.reload(); g.wait_for_selector('.card'); idle(g); assert g.is_checked('#hover')

def test_tags(site):
    R, g, _ = site; tag = lambda t: g.locator('.tag .t', has_text=t); g.click('#tabAuto'); g.wait_for_timeout(1600); tag('dragon').click(); idle(g); assert not R.judged('taste'); assert set(sum(rows(g), [])) <= {k for k in R.ids if R.index[k]['path'].startswith('dragon')} and 'of 100' in g.inner_text('#stats')
    k = visible(g)[0][0]; g.mouse.move(*center(g, k)); g.keyboard.press('x'); idle(g); assert k not in sum(rows(g), []) and not R.has['dragon'][R.row[k]] and '99' in tag('dragon').inner_text(); g.keyboard.press('u'); idle(g); assert R.has['dragon'][R.row[k]]
    g.click('#picked button'); idle(g); g.locator('.tag', has_text='dragon').locator('.star').click(); idle(g); g.click('#tabMine'); assert list(R.mine) == ['dragon'] and '100' in tag(NOCAT).inner_text(); tag(NOCAT).click(); idle(g); assert {R.index[k]['path'][:8] for k in sum(rows(g), [])} == {'princess'}
    g.click('text=Edit list…'); assert g.input_value('#cats') == 'dragon\n'; g.fill('#cats', 'people: princess'); g.click('#dlg .main'); idle(g); assert list(R.mine) == ['princess'] and g.locator('#picked button').count() == 0
    g.select_option('#nrank', '5'); idle(g); assert len(rows(g)) == 5 and all(rows(g)); g.mouse.move(*center(g, visible(g)[2][1])); g.keyboard.press(' '); assert g.is_visible('#big'); g.keyboard.press(' '); assert not g.is_visible('#big')
    g.keyboard.press('x'); idle(g); assert R.visible.sum() == 199

def test_save_restore(site):
    R, g, _ = site; g.locator('.tag .t', has_text='dragon').click(); idle(g); a = visible(g); k = a[0][0]; g.mouse.move(*center(g, k)); g.keyboard.press('4'); g.wait_for_timeout(1700); g.click('#saveB'); g.wait_for_selector('#dlgS[open]'); assert g.input_value('#saveN') == 'dragon' and 'of 100' in g.inner_text('#saveT')
    g.fill('#saveN', 'my dragons'); g.keyboard.press('Enter'); idle(g); D = R.saved('taste')['my dragons']['ranks']; now = visible(g); assert D[k] == 4 and all(D[q] == i for i, r in enumerate(now, 1) for q in r) and 'Saved' in g.inner_text('#msg')
    j = now[3][1]; g.mouse.move(*center(g, j)); g.keyboard.press('1'); idle(g); g.click('#picked button'); idle(g); g.select_option('#nrank', '3'); idle(g)
    g.click('#tabSaved'); assert 'model agrees' in g.inner_text('#tags'); g.locator('.tag .t', has_text='my dragons').click(); g.wait_for_function("()=>sel.length===1"); idle(g); assert len(rows(g)) == 4 and g.input_value('#nrank') == '4'; m = {q: i for i, r in enumerate(rows(g), 1) for q in r}; assert all(D[q] == m[q] for q in D if q in m) and R.placed(['dragon'], 'taste', 4, False)[j] == D[j]
    g.locator('.tag .star').click(); idle(g); assert not R.saved('taste') and 'Nothing yet' in g.inner_text('#tags'); g.keyboard.press('u'); idle(g); assert R.saved('taste') and g.locator('.tag .t', has_text='my dragons').count() == 1

def test_export_import_taste(site, tmp_path_factory):
    R, g, _ = site; a = visible(g); g.mouse.move(*center(g, a[0][0])); g.keyboard.press('4'); idle(g); g.click('#tabSaved')
    with g.expect_download() as d: g.click('text=Export taste')
    f = tmp_path_factory.mktemp('t')/d.value.suggested_filename; d.value.save_as(f); assert f.name.startswith('taste_') and f.read_bytes() == R.export_taste('taste')
    g.set_input_files('#tfile', f); g.wait_for_function("()=>$('msg').textContent.startsWith('Imported')"); idle(g); assert list(R.tastes['taste']) == [f.stem.replace('.', '_')] and g.locator('#tags .name').count() == 1
    assert R.root.name in g.inner_text('#root') and g.title().startswith(R.root.name) and str(R.root) in g.get_attribute('#root', 'title')   # which folder is opened
    g.locator('#tags .mix input').fill('0.4'); g.wait_for_timeout(200); idle(g); assert next(iter(R.tastes['taste'].values()))['weight'] == .4 and g.inner_text('#tags .mix span') == '100 %'
    g.on('dialog', lambda q: q.accept()); g.locator('#tags .star').first.click(); idle(g); g.wait_for_timeout(300); assert not R.tastes['taste'] and g.locator('#tags .name').count() == 0

def test_pages(site):
    """Confirm pages one after another, skip, take back, continue after reload of the page, check of contradictions"""
    R, g, url = site; shown = lambda: set(sum(rows(g), [])); conf = lambda: [e for e in R.live if e['type'] == 'confirm']; g.check('#pages'); idle(g); a = shown(); assert 8 < len(a) < 80 and a == set(sum(visible(g), [])) and '200 to go' in g.inner_text('#stats')   # all the page is on the screen
    k = rows(g)[1][1]; g.mouse.move(*center(g, k)); g.keyboard.press('4'); idle(g); assert shown() == a and rank(g, k) == 4   # nothing else has moved
    g.screenshot(path=shot('page')); D = {q: i for i, r in enumerate(rows(g), 1) for q in r}; g.keyboard.press('Enter'); idle(g); e = conf()[0]; assert dict(zip(e['imgs'], e['ranks'])) == D and len(moves(R)) == 1; b = shown(); assert b and not a & b and f'{200-len(a)} to go' in g.inner_text('#stats')
    g.keyboard.press('n'); idle(g); c = shown(); assert c and not c & (a | b) and len(conf()) == 1; g.keyboard.press('Enter'); idle(g); assert len(conf()) == 2
    g.keyboard.press('u'); idle(g); assert shown() == c and len(conf()) == 1; g.keyboard.press('Enter'); idle(g); g.reload(); g.wait_for_selector('.card'); idle(g); assert g.is_checked('#pages') and not shown() & (a | c)
    for _ in range(30):
        if not shown(): break
        g.keyboard.press('Enter'); idle(g)
    assert 'are done' in g.inner_text('#msg') and len(R.placed([], 'taste', 4, False)) == 200
    k = next(q for q, r in R.placed([], 'taste', 4, False).items() if r == 1); R.move(k, 1, 4, 4, [], 'taste', [[q for q, r in R.placed([], 'taste', 4, False).items() if r == i and q != k][:8] for i in (1, 2, 3, 4)]); g.click('#chkB'); g.wait_for_function("()=>!$('chkB').disabled", timeout=30000); idle(g); g.screenshot(path=shot('check')); assert k in shown() and g.locator(f'[data-k="{k}"] .hint').inner_text().startswith('model: ')
    g.keyboard.press('Enter'); idle(g); assert conf()[-1]['check']; g.uncheck('#pages'); idle(g); assert len(shown()) == 200 and not g.is_visible('#okP')

def test_aspects_and_strain_bars(site):
    """A new aspect starts from nothing and does not touch the old one; bars show strain of decided images"""
    R, g, url = site; bars = lambda: g.evaluate("()=>Object.fromEntries([...feed.querySelectorAll('.card')].filter(c=>c.querySelector('.bar')).map(c=>[c.dataset.k,parseFloat(c.querySelector('.bar i').style.height)]))")
    rng = np.random.default_rng(0); ks = rng.choice(R.ids, 120, replace=False).tolist(); s = R.X[[R.row[k] for k in ks]][:, 1]; r = np.argsort(np.argsort(s))*4//120 + 1; D = dict(zip(ks, r.tolist())); bad = ks[int(np.argmin(s))]; D[bad] = 4; [R.confirm({k: D[k] for k in ks[i:i+20]}, 'taste', [], 4) for i in range(0, 120, 20)]
    g.reload(); g.wait_for_selector('.card'); idle(g); assert not bars(); g.click('#barB'); g.wait_for_function("()=>feed.querySelector('.bar')", timeout=20000); b = bars(); assert set(b) <= set(ks) and len(b) > 100 and b[bad] > 80 and np.median(list(b.values())) < 50; g.screenshot(path=shot('bars')); g.evaluate("k=>{ feed.scrollLeft=L(card(k))-300 }", bad); g.wait_for_timeout(400); g.screenshot(path=shot('bars2'))
    n = len(R.live); g.once('dialog', lambda d: d.accept(' color  theory ')); g.select_option('#crit', label='+ new aspect…'); idle(g); g.wait_for_timeout(300); assert g.evaluate("()=>crit()") == 'color theory' and not R.placed([], 'color theory', 4, True) and not bars()
    k = visible(g)[0][0]; g.mouse.move(*center(g, k)); g.keyboard.press('4'); idle(g); assert moves(R)[-1]['criterion'] == 'color theory' and R.placed([], 'taste', 4, False) == D and len(R.placed([], 'color theory', 4, False)) == 1
    g.once('dialog', lambda d: d.dismiss()); g.select_option('#crit', label='+ new aspect…'); g.wait_for_timeout(300); assert g.evaluate("()=>crit()") == 'color theory'   # cancelled
    g.reload(); g.wait_for_selector('.card'); idle(g); assert g.evaluate("()=>crit()") == 'color theory' and Ranker(R.root, features=R.root/'vec.npz').aspects(['taste']) == ['taste', 'color theory']
    with pytest.raises(ValueError, match='exists'): R.add_aspect('Color Theory', ['taste', 'color theory'])
    g.select_option('#crit', label='taste'); idle(g); assert rank(g, bad) == 4

def test_old_tab(site):
    """Tab opened before the program switched to another folder: nothing it sends is accepted, and it says so"""
    R, g, _ = site; a = visible(g); n = len(R.live); g.evaluate("()=>{info.started='123'}"); g.mouse.move(*center(g, a[1][1])); g.evaluate("()=>{const e=console.error;console.error=()=>{}}"); g.keyboard.press('ArrowUp'); g.wait_for_selector('#ended'); assert str(R.root) in g.inner_text('#ended') and len(R.live) == n and not moves(R)
    g.keyboard.press('1'); g.wait_for_timeout(300); assert len(R.live) == n; g.click('#ended button'); g.wait_for_selector('.card'); idle(g); assert not g.query_selector('#ended'); g.evaluate("()=>{info.started='123';document.dispatchEvent(new Event('visibilitychange',{bubbles:true}))}"); g.wait_for_selector('#ended')

def test_other_sites_are_refused(site):
    R, g, url = site
    def code(path, headers, data=None):
        try: return urllib.request.urlopen(urllib.request.Request(url + path, data, headers)).status
        except urllib.error.HTTPError as e: return e.code
    assert code('/api/info', {}) == 200 and code('/api/info', {'Host': 'evil.example'}) == 403 and code('/api/hide', {'Content-Type': 'text/plain'}, json.dumps(dict(img=R.ids[0])).encode()) == 415 and R.visible.all()

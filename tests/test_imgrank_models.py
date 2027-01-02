"""imgrank with the real SigLIP2 small (1.5 GB) and big + SILVA (4.5 GB download at first use): own fast code against the reference one. Run: python3 -m pytest tests/test_imgrank_models.py -s"""
import sys, time
from pathlib import Path
import numpy as np, pytest
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parents[1]))
from imgrank import features as F

def pictures(tmp):
    r = np.random.default_rng(0); fs = []
    for name, col in (('red circle', 'red'), ('blue square', 'blue')):
        im = Image.new('RGB', (700, 500), 'white'); D = ImageDraw.Draw(im); (D.ellipse if 'circle' in name else D.rectangle)((200, 100, 500, 400), fill=col); fs.append(tmp/f'{name}.png'); im.save(fs[-1])
    fs.append(tmp/'noise.png'); Image.fromarray(r.integers(0, 255, (900, 600, 3), np.uint8)).save(fs[-1]); return [str(f) for f in fs]

@pytest.mark.parametrize('model,dim', [(F.SMALL, 768), (F.BIG, 1152)])
def test_pixels_vectors_text(tmp_path, model, dim):
    import torch
    from transformers import SiglipImageProcessor
    fs = pictures(tmp_path); (tmp_path/'bad.png').write_bytes(b'not an image'); t0 = time.time(); good, X, bad = F.encode_images(fs + [str(tmp_path/'bad.png')], model); print(f"model loading + {len(fs)} images {time.time()-t0:.1f} s")
    assert good == fs and len(bad) == 1 and X.shape == (3, dim)
    enc = F._enc; ims = [F.load_image(f) for f in fs]; ref = SiglipImageProcessor.from_pretrained(model)(images=ims, return_tensors='np')['pixel_values']; mine = np.stack([enc.pixels(i) for i in ims])
    print("max pixel difference from SiglipImageProcessor", abs(ref-mine).max()); assert abs(ref-mine).max() < 1e-5
    if enc.dev == 'cuda': print("peak GPU memory", torch.cuda.max_memory_allocated()/2**30, "GB")
    enc = F._enc = None
    if model == F.BIG: s = F.silva_scores(X); print("SILVA", s); assert np.isfinite(s).all() and len(set(s.tolist())) == 3
    U = X/np.linalg.norm(X, axis=1, keepdims=True); M = (U @ F.encode_text(['a red circle', 'a blue square'], model)).T; print("text x image\n", M); assert M[0].argmax() == 0 and M[1].argmax() == 1

def test_16bit(tmp_path):
    a = np.linspace(1000, 60000, 64*64).reshape(64, 64); Image.fromarray(a.astype(np.uint16)).save(tmp_path/'a.png'); Image.fromarray(a.astype(np.float32)).save(tmp_path/'a.tif')
    for f in ('a.png', 'a.tif'): b = np.asarray(F.load_image(tmp_path/f)); assert b.min() == 0 and b.max() == 255 and abs(b[..., 0] - np.linspace(0, 255, 64*64).reshape(64, 64)).max() <= 1

def test_open_another_folder_and_quit(tmp_path):
    """The whole program: switch the folder in the page, a second program in the same folder is refused, quit"""
    import os, socket, subprocess; from playwright.sync_api import sync_playwright
    A, B, E = (tmp_path/n for n in ('A', 'B', 'empty')); [d.mkdir() for d in (A, B, E)]; pictures(A); pictures(B); (B/'noise.png').unlink()
    with socket.socket() as s: s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]
    env = dict(os.environ, XDG_CACHE_HOME=str(tmp_path/'cache'), HF_HOME=os.environ.get('HF_HOME', str(Path.home()/'.cache'/'huggingface'))); run = lambda d: subprocess.Popen([sys.executable, '-m', 'imgrank', str(d), '--port', str(port)], cwd=Path(__file__).parents[1], env=env)
    P = run(A)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True); g = b.new_page(); g.set_default_timeout(40000); errs = []; g.on('pageerror', lambda e: errs.append(str(e))); t = time.time()
            while True:
                try: g.goto(f'http://localhost:{port}'); break
                except Exception: assert time.time() - t < 30; time.sleep(.2)
            g.wait_for_function("()=>$('root').textContent.endsWith('/A')"); q = run(A); assert q.wait(30) == 1   # the folder is in use
            g.click('#root'); g.fill('#path', str(E)); g.click('#openGo'); g.wait_for_function("()=>$('openE').textContent.includes('no images')"); g.fill('#path', str(B)); g.click('#openGo')
            g.wait_for_function("()=>typeof $!='undefined'&&$('root')&&$('root').textContent.endsWith('/B')"); g.wait_for_function('()=>document.querySelectorAll(".card").length==2'); assert P.poll() is None and (A/'.imgrank'/'index.json').exists()
            g.click('#root'); g.wait_for_selector('#recent button'); assert g.inner_text('#recent button') == str(A); g.click('#recent button'); g.wait_for_function("()=>typeof $!='undefined'&&$('root')&&$('root').textContent.endsWith('/A')"); g.wait_for_function('()=>document.querySelectorAll(".card").length==3')
            g.click('#quitB'); g.wait_for_selector('#ended'); assert P.wait(20) == 0 and not errs
    finally: P.kill()

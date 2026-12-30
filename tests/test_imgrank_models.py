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

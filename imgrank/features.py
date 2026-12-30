"""
Images -> vectors. Everything slow happens here, once per image; the results are cached.

SigLIP2 gives the vector. 'small' does ~30 images/s on GTX 1650, 'big' ~1.7 images/s.
The first guess of quality: with 'big' the SILVA head (7 MB MLP on its vector), otherwise similarity to the words GOOD minus BAD (weaker, but works with any SigLIP).
Always float32: GTX 16xx cards are known to give NaN in half precision.
"""
import ctypes, multiprocessing, os, signal
import numpy as np
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from PIL import Image, ImageOps

os.environ.setdefault('CUDA_MODULE_LOADING', 'LAZY')   # must be set before anything touches CUDA (even torch.cuda.is_available()), otherwise the driver loads all kernels of torch: 3 GB of RAM and 0.7 GB of GPU memory

SMALL      = 'google/siglip2-base-patch16-224'     # 1.5 GB download
BIG        = 'google/siglip2-so400m-patch14-384'   # 4.5 GB download; SILVA works only with this one
MODELS     = {'small': SMALL, 'big': BIG}
GOOD, BAD  = 'a beautiful masterful illustration', 'an ugly low quality picture'
SILVA_HEAD = 'Jannchie/silva-luna'                 # https://github.com/Jannchie/silva (MIT)

def load_image(path):
    """Image as 8-bit RGB. High bit-depth grayscale (typical for AFM/STM) is stretched min..max, plain convert('RGB') would clip it to white"""
    im = Image.open(path)
    if im.mode == 'F' or im.mode.startswith('I'):
        a = np.asarray(im).astype(float); lo, hi = a.min(), a.max()
        im = Image.fromarray(((a - lo)*(255/(hi - lo) if hi > lo else 0)).astype(np.uint8))
    return ImageOps.exif_transpose(im).convert('RGB')

def silva_scores(X):
    """SILVA score from raw SigLIP2 vectors: LayerNorm -> MLP(1024,512,256) -> latent. Its last step, a calibration table to 0..1, is left out: it does not change the order, but gives the same number to all bad images"""
    import torch, torch.nn.functional as F
    from huggingface_hub import hf_hub_download
    from safetensors.torch import load_file
    p = load_file(hf_hub_download(SILVA_HEAD, 'model.safetensors'))
    x = F.layer_norm(torch.from_numpy(np.asarray(X, np.float32)), (X.shape[1],), p['norm.weight'], p['norm.bias'])
    for k in (0, 3, 6): x = F.gelu(F.linear(x, p[f'trunk.{k}.weight'], p[f'trunk.{k}.bias']))
    return F.linear(x, p['head.latent.weight'], p['head.latent.bias'])[:, 0].numpy()

class ImageEncoder:
    def __init__(self, model=SMALL):
        import torch
        from transformers import AutoConfig, SiglipVisionModel
        cfg = AutoConfig.from_pretrained(model)
        if cfg.model_type != 'siglip': raise ValueError(f"{model} has model_type '{cfg.model_type}', only fixed-resolution SigLIP/SigLIP2 is supported")
        self.torch = torch; self.model = model; self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'; self.size = cfg.vision_config.image_size
        self.net = SiglipVisionModel.from_pretrained(model, torch_dtype=torch.float32).to(self.dev).eval()

    def pixels(self, im):
        """Same as SiglipImageProcessor: squeeze to a square, bilinear, range -1..1"""
        return (np.asarray(im.resize((self.size, self.size), Image.BILINEAR), np.float32)/127.5 - 1).transpose(2, 0, 1)

    def __call__(self, pix):
        with self.torch.inference_mode(): X = self.net(pixel_values=self.torch.from_numpy(np.stack(pix)).to(self.dev)).pooler_output.cpu().numpy()
        if not np.isfinite(X).all(): raise FloatingPointError("NaN/Inf in image vectors")
        return X

def _child():
    signal.signal(signal.SIGINT, signal.SIG_IGN)       # Ctrl+C is handled by the main process, which lets the current batch finish
    ctypes.CDLL(None).prctl(1, int(signal.SIGTERM))    # PR_SET_PDEATHSIG: do not survive the main process if it is killed

def worker():
    """Separate process for the networks: when it ends, all their RAM and GPU memory is really returned, which torch alone cannot do"""
    return ProcessPoolExecutor(1, mp_context=multiprocessing.get_context('spawn'), initializer=_child)

_enc = None
def encode_images(paths, model=SMALL, batch=4):
    """Returns (paths, vectors, unreadable). The network stays loaded for the next call in the same process"""
    global _enc
    if _enc is None or _enc.model != model: _enc = ImageEncoder(model)
    def load(p):
        try: return _enc.pixels(load_image(p))
        except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as e: return e   # broken file; reported by the caller, not hidden
    good, X, bad = [], [], []
    with ThreadPoolExecutor(4) as pool:
        for b in range(0, len(paths), batch):
            ps = paths[b:b + batch]; res = list(pool.map(load, ps)); ok = [(p, r) for p, r in zip(ps, res) if not isinstance(r, Exception)]
            bad += [(p, f'{type(r).__name__}: {r}') for p, r in zip(ps, res) if isinstance(r, Exception)]
            if ok: good += [p for p, _ in ok]; X.append(_enc([r for _, r in ok]))
    return good, np.concatenate(X) if X else None, bad

def encode_text(texts, model=SMALL):
    """Unit vectors of texts (as columns), comparable with unit image vectors. On CPU, takes a few seconds"""
    import torch
    from transformers import AutoTokenizer, SiglipTextModel
    net = SiglipTextModel.from_pretrained(model, torch_dtype=torch.float32).eval()
    tok = AutoTokenizer.from_pretrained(model)([t.lower() for t in texts], padding='max_length', max_length=64, truncation=True, return_tensors='pt')
    with torch.inference_mode(): v = net(input_ids=tok['input_ids']).pooler_output.numpy().T
    return v/np.linalg.norm(v, axis=0)

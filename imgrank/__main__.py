"""Command line of imgrank, see README.md"""
import argparse, os
from .ranker import Ranker

ap = argparse.ArgumentParser(prog='python -m imgrank', description='Teach a small model your taste in images by correcting its ranking')
ap.add_argument('root',         help='folder with images (with subfolders)')
ap.add_argument('--criteria',   default='taste', help='comma-separated things to rank independently, e.g. realistic,correct')
ap.add_argument('--stars',      help='import star ratings (.csv with columns path,stars or .json {path: stars}), report how the pretrained judge agrees with them, and exit')
ap.add_argument('--export',     help='write the ranking to this .csv and exit')
ap.add_argument('--tag',        action='append', default=[], help='export only images with this tag (can be repeated)')
ap.add_argument('--prior',      choices=['silva', 'words', 'none'], help='first guess of the ranking; default: silva with --model big, otherwise words')
ap.add_argument('--model',      default='small', help='small (default), big (slower, sees finer details, SILVA as the first guess), or a name of another SigLIP/SigLIP2 model')
ap.add_argument('--features',   help='.npz with vectors from your own network: names, X, optionally prior or prior_<criterion>')
ap.add_argument('--port',       type=int, default=8377)
a = ap.parse_args(); crits = [c.strip() for c in a.criteria.split(',') if c.strip()]
if not os.path.isdir(a.root): ap.error(f"folder does not exist: {a.root}")
R = Ranker(a.root, a.model, a.prior, a.features, background=not (a.stars or a.export))
for t in a.tag:
    if t not in R.has: ap.error(f"tag '{t}' was not found in the images")
if a.stars: n, r = R.import_stars(a.stars, crits[0]); print(f"imgrank: {n} rated images, Spearman(stars, first guess) = {'n/a' if r is None else f'{r:.2f}'}")
if a.export: R.export(a.export, crits, a.tag); print(f"imgrank: ranking written to {a.export}")
if not (a.stars or a.export):
    from .server import make_server
    S = make_server(R, crits, a.port); print(f"imgrank: {R.load['total']} images   ->   http://localhost:{a.port}", flush=True)
    try: S.serve_forever()
    except KeyboardInterrupt:
        R.stop = True
        if R.thread and R.thread.is_alive(): print('\nimgrank: finishing the current batch...'); R.thread.join()

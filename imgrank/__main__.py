"""Command line of imgrank, see README.md"""
import argparse, multiprocessing, os, sys
from pathlib import Path
from .ranker import Ranker

ap = argparse.ArgumentParser(prog='python -m imgrank', description='Teach a small model your taste in images by correcting its ranking')
ap.add_argument('root',         help='folder with images (with subfolders)')
ap.add_argument('--criteria',   default='taste', help='comma-separated things to rank independently, e.g. realistic,correct')
ap.add_argument('--stars',      help='import star ratings (.csv with columns path,stars or .json {path: stars}), report how the pretrained judge agrees with them, and exit')
ap.add_argument('--export',     help='write the ranking to this .csv and exit')
ap.add_argument('--tag',        action='append', default=[], help='export only images with this tag (can be repeated)')
ap.add_argument('--export-taste', metavar='FILE', help='write what the model has learned to this .npz (no images inside), to be used in another folder, and exit')
ap.add_argument('--import-taste', metavar='FILE', action='append', default=[], help='start with a taste learned elsewhere (can be repeated); it is copied to this collection, so it is needed only once')
ap.add_argument('--prior',      choices=['silva', 'words', 'none'], help='first guess of the ranking; default: silva with --model big, otherwise words')
ap.add_argument('--model',      default='small', help='small (default), big (slower, sees finer details, SILVA as the first guess), or a name of another SigLIP/SigLIP2 model')
ap.add_argument('--features',   help='.npz with vectors from your own network: names, X, optionally prior or prior_<criterion>')
ap.add_argument('--port',       type=int, default=8377)
a = ap.parse_args(); crits = [c.strip() for c in a.criteria.split(',') if c.strip()]
if not os.path.isdir(a.root): ap.error(f"folder does not exist: {a.root}")
serve = not (a.stars or a.export or a.export_taste)
if serve:
    from .server import lock, make_server, remember
    held = lock(a.root)
    if held is None: ap.exit(1, f"imgrank: {a.root} is already open in another imgrank\n")
R = Ranker(a.root, a.model, a.prior, a.features, background=serve)
for f in a.import_taste:
    try: t = R.import_taste(Path(f).read_bytes(), Path(f).stem, crits[0]); print(f"imgrank: imported taste '{t['name']}' learned on {t['n']} images")
    except (OSError, ValueError) as e: ap.exit(1, f"imgrank: {f}: {e}\n")
for t in a.tag:
    if t not in R.has: ap.error(f"tag '{t}' was not found in the images")
if a.stars: n, r = R.import_stars(a.stars, crits[0]); print(f"imgrank: {n} rated images, Spearman(stars, first guess) = {'n/a' if r is None else f'{r:.2f}'}")
if a.export: R.export(a.export, crits, a.tag); print(f"imgrank: ranking written to {a.export}")
if a.export_taste: Path(a.export_taste).write_bytes(R.export_taste(crits[0])); print(f"imgrank: taste written to {a.export_taste}, {os.path.getsize(a.export_taste)/1e6:.1f} MB")
if serve:
    S = make_server(R, crits, a.port, can_open=not a.features); remember(R.root); print(f"imgrank: {R.load['total']} images   ->   http://localhost:{a.port}", flush=True)
    try: S.serve_forever()
    except KeyboardInterrupt: S.next = None
    R.stop = True
    if R.thread and R.thread.is_alive(): print('\nimgrank: finishing the current batch...', flush=True); R.thread.join()
    if S.next:   # start again in another folder (also after an update of the code); nothing of the old one remains in memory
        for p in multiprocessing.active_children(): p.terminate(); p.join()
        os.execv(sys.executable, [sys.executable, '-m', 'imgrank', str(S.next), '--port', str(a.port), '--criteria', a.criteria, '--model', a.model, *(['--prior', a.prior] if a.prior else [])])

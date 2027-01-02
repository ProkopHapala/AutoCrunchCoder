"""Command line of imgrank, see README.md"""
import argparse, json, multiprocessing, os, sys
from pathlib import Path
from .bank import Bank, read_manifest
from .ranker import Ranker

ap = argparse.ArgumentParser(prog='python -m imgrank', description='Teach a small model your taste in images by correcting its ranking')
ap.add_argument('root',         help='folder with images (with subfolders)')
ap.add_argument('--criteria',   default='taste', help='comma-separated things to rank independently, e.g. realistic,correct. Those added on the page are always included; the first one is used by --export-taste, --import-taste and --stars')
ap.add_argument('--stars',      help='import star ratings (.csv with columns path,stars or .json {path: stars}), report how the pretrained judge agrees with them, and exit')
ap.add_argument('--export',     help='write the ranking to this .csv and exit')
ap.add_argument('--tag',        action='append', default=[], help='export only images with this tag (can be repeated)')
ap.add_argument('--export-taste', metavar='FILE', help='write what the model has learned to this .npz (no images inside), to be used in another folder, and exit')
ap.add_argument('--import-taste', metavar='FILE', action='append', default=[], help='start with a taste learned elsewhere (can be repeated); it is copied to this collection, so it is needed only once')
ap.add_argument('--prior',      choices=['silva', 'words', 'none'], help='first guess of the ranking; default: silva with --model big, otherwise words')
ap.add_argument('--model',      default='small', help='small (default), big (slower, sees finer details, SILVA as the first guess), or a name of another SigLIP/SigLIP2 model')
ap.add_argument('--features',   help='.npz with vectors from your own network: names, X, optionally prior or prior_<criterion>')
ap.add_argument('--export-judgements', metavar='FILE', help='bank of AFM images with references (manifest.json): write the judgements and exit; with --tag only those of one molecule')
ap.add_argument('--import-judgements', metavar='FILE', help='bank of AFM images: continue from judgements made elsewhere, e.g. in rank_app.py')
ap.add_argument('--confirm-seen', action='store_true', help='bank of AFM images: count all images which you looked at and left where the model put them as your own decisions, also in the groups finished before')
ap.add_argument('--port',       type=int, default=8377)
a = ap.parse_args(); crits = [c.strip() for c in a.criteria.split(',') if c.strip()]
if not os.path.isdir(a.root): ap.error(f"folder does not exist: {a.root}")
try: bank = read_manifest(a.root)
except ValueError as e: ap.exit(1, f"imgrank: {e}\n")
if bank:
    crits = [bank['criterion']]
    if a.stars or a.export: ap.error("this folder is a bank of images with references, use --export-judgements and --import-judgements")
elif a.export_judgements or a.import_judgements or a.confirm_seen: ap.error(f"{a.root} is not a bank of images with references (manifest.json)")
serve = not (a.stars or a.export or a.export_taste or a.export_judgements)
from .server import lock, make_server, remember
if serve or a.import_judgements or a.confirm_seen:
    held = lock(a.root)
    if held is None: ap.exit(1, f"imgrank: {a.root} is already open in another imgrank\n")
R = Bank(a.root, a.features) if bank else Ranker(a.root, a.model, a.prior, a.features, background=serve)
if not bank: crits = R.aspects(crits)
if a.import_judgements:
    try: print(f"imgrank: {R.import_judgements(a.import_judgements)} judgements imported")
    except (OSError, ValueError, KeyError) as e: ap.exit(1, f"imgrank: {a.import_judgements}: {e}\n")
if a.confirm_seen: n, g = R.confirm_seen(); print(f"imgrank: {n} images in {g} groups confirmed as your decisions")
if a.export_judgements:
    if len(a.tag) > 1: ap.error('--export-judgements takes only one --tag (molecule)')
    J = R.judgements(*a.tag); R._write(Path(a.export_judgements), json.dumps(J, indent=1)); print(f"imgrank: {len(J['judgements'])} judgements written to {a.export_judgements}")
for f in a.import_taste:
    try: t = R.import_taste(Path(f).read_bytes(), Path(f).stem, crits[0]); print(f"imgrank: imported taste '{t['name']}' learned on {t['n']} images")
    except (OSError, ValueError) as e: ap.exit(1, f"imgrank: {f}: {e}\n")
for t in a.tag:
    if t not in R.has: ap.error(f"tag '{t}' was not found in the images")
if a.stars: n, r = R.import_stars(a.stars, crits[0]); print(f"imgrank: {n} rated images, Spearman(stars, first guess) = {'n/a' if r is None else f'{r:.2f}'}")
if a.export: R.export(a.export, crits, a.tag); print(f"imgrank: ranking written to {a.export}")
if a.export_taste: Path(a.export_taste).write_bytes(R.export_taste(crits[0])); print(f"imgrank: taste written to {a.export_taste}, {os.path.getsize(a.export_taste)/1e6:.1f} MB")
if serve:
    if bank: R._write_judgements()
    S = make_server(R, crits, a.port, can_open=not a.features); remember(R.root); print(f"imgrank: {R.load['total']} images   ->   http://localhost:{a.port}", flush=True)
    try: S.serve_forever()
    except KeyboardInterrupt: S.next = None
    R.stop = True
    if R.thread and R.thread.is_alive(): print('\nimgrank: finishing the current batch...', flush=True); R.thread.join()
    if S.next:   # start again in another folder (also after an update of the code); nothing of the old one remains in memory
        for p in multiprocessing.active_children(): p.terminate(); p.join()
        os.execv(sys.executable, [sys.executable, '-m', 'imgrank', str(S.next), '--port', str(a.port), '--criteria', a.criteria, '--model', a.model, *(['--prior', a.prior] if a.prior else [])])

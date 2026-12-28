"""Replays recorded output of one agent in the real window and clicks with the real event path. usage: check.py NAME PROJECT_DIR WORD=EXPECTED_PATH ..."""
import os, sys, re, time, ctypes
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tempfile, agentterm as A; A.CONFIG = tempfile.mktemp(); A.PROMPTS = tempfile.mktemp(); from agentterm import Gtk, Gdk, GLib
name, cwd = sys.argv[1:3]; want = [w.split('=', 1) for w in sys.argv[3:]]; here = os.path.dirname(os.path.abspath(__file__))
def spin(s):
    t = time.time()
    while time.time() - t < s:
        while Gtk.events_pending(): Gtk.main_iteration()
        time.sleep(.005)
win = A.App(cwd, ['sh', '-c', f'stty -echo; sleep 1; cat {here}/{name}.raw; sleep 60']); app = win.tab; win.move(0, 0); app.box.hide(); spin(.4); t = app.term
al = t.get_allocation(); w, h = win.get_size(); win.resize(w - al.width + 110 * t.get_char_width() + 2, h - al.height + 40 * t.get_char_height() + 2); spin(1.6)
X = ctypes.CDLL('libX11.so.6'); T = ctypes.CDLL('libXtst.so.6'); X.XOpenDisplay.restype = ctypes.c_void_p; dpy = ctypes.c_void_p(X.XOpenDisplay(None)); CTRL = X.XKeysymToKeycode(dpy, ctypes.c_ulong(0xffe3))
def hover(x, y): _, ox, oy = t.get_window().get_origin(); T.XTestFakeMotionEvent(dpy, -1, int(ox + x), int(oy + y), 0); X.XSync(dpy, 0)
def click(x, y, ctrl=1):
    "real mouse and Ctrl key through the X server"
    _, ox, oy = t.get_window().get_origin(); T.XTestFakeMotionEvent(dpy, -1, int(ox + x), int(oy + y), 0); ctrl and T.XTestFakeKeyEvent(dpy, CTRL, 1, 0)
    for d in (1, 0): T.XTestFakeButtonEvent(dpy, 1, d, 0)
    ctrl and T.XTestFakeKeyEvent(dpy, CTRL, 0, 0); X.XSync(dpy, 0)
got = []; app.launch = got.append; bad = n = 0; top = app.top(); print(name, 'size', t.get_column_count(), t.get_row_count())
pad = t.get_style_context().get_padding(t.get_state_flags())
for r in range(t.get_row_count()):
    line = app.rows(top + r, top + r).rstrip('\n')
    for word, path in want:
        for m in re.finditer(re.escape(word), line):
            x = pad.left + (m.start() + .5) * t.get_char_width(); y = pad.top + (r + .5) * t.get_char_height(); got.clear(); app.recent = None
            hover(x, y); spin(.7); seen = app.shown
            if seen != path: bad += 1; print('BAD  preview', seen)
            if os.environ.get('SHOT'): w = Gdk.get_default_root_window(); Gdk.pixbuf_get_from_window(w, 0, 0, w.get_width(), w.get_height()).savev(os.environ['SHOT'] + f'/hover-{name}-{n}.png', 'png', [], [])
            click(x, y, n % 2); spin(.25)
            if app.recent: got[:] = [f'list of {len(app.recent.store)}, first {app.recent.store[0][2]}']; app.recent.destroy(); spin(.05)
            ok = got == [path]; n += 1; bad += not ok; print('ok  ' if ok else 'BAD ', repr(line.strip()[:70]), '->', got or app.info.get_text())
if os.environ.get('SHOT'): w = t.get_window(); Gdk.pixbuf_get_from_window(w, 0, 0, w.get_width(), w.get_height()).savev(os.environ['SHOT'] + f'/{name}.png', 'png', [], [])
print(f'{name}: {n - bad} of {n} previews and clicks (every second one without Ctrl) gave the right file'); sys.exit(bool(bad or not n))

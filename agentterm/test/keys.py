"""recent files, copy, interrupt, image paste, xdg-open itself, joined lines, memory; in a temporary directory"""
import os, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = os.path.realpath(tempfile.mkdtemp()); os.makedirs(tmp + '/p/sub'); os.makedirs(tmp + '/bin'); os.environ['PATH'] = tmp + '/bin:' + os.environ['PATH']
open(tmp + '/bin/xdg-open', 'w').write(f'#!/bin/sh\necho "$1" >> {tmp}/opened\n'); os.chmod(tmp + '/bin/xdg-open', 0o755)
for i, f in enumerate(['old.txt', 'sub/new.png']): open(f'{tmp}/p/{f}', 'w').write('x'); os.utime(f'{tmp}/p/{f}', (time.time() - 100 + 50 * i,) * 2)
import agentterm as A; from agentterm import Gtk, Gdk; A.PASTED = tmp + '/pasted'; A.CONFIG = tmp + '/conf.json'; A.PROMPTS = tmp + '/prompts.md'
from gi.repository import GdkPixbuf
def spin(s):
    t = time.time()
    while time.time() - t < s:
        while Gtk.events_pending(): Gtk.main_iteration()
        time.sleep(.005)
def key(w, name, mods=0):
    e = Gdk.Event.new(Gdk.EventType.KEY_PRESS); e.window = Gtk.Widget.get_window(w); e.keyval = Gdk.keyval_from_name(name); e.state = Gdk.ModifierType(mods); e.send_event = True
    ok, ks = Gdk.Keymap.get_default().get_entries_for_keyval(e.keyval); e.hardware_keycode = ks[0].keycode; e.set_device(Gdk.Display.get_default().get_default_seat().get_keyboard()); Gtk.main_do_event(e); spin(.3)
def check(what, ok, info=''): print('ok  ' if ok else 'BAD ', what, info); fails.append(what) if not ok else None
fails = []; C = Gdk.ModifierType.CONTROL_MASK; app = A.App(tmp + '/p', ['sh', '-c', 'trap "echo INTERRUPTED" INT; echo hello world; while :; do cat; done']).tab; spin(.8); t = app.term; text = app.seen
key(t, 'F2'); r = app.recent; check('F2: newest first', [x[1] for x in r.store] == ['sub/new.png', 'old.txt'], [list(x)[:2] for x in r.store]); r.find.set_text('old'); spin(.3); check('typing filters', [x[1] for x in r.flt] == ['old.txt'])
key(r, 'Return'); check('Enter runs xdg-open', open(tmp + '/opened').read() == tmp + '/p/old.txt\n')
cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD); t.select_all(); key(t, 'c', C); check('Ctrl+C with selection copies', 'hello world' in (cb.wait_for_text() or '')); check('... and does not interrupt', 'INTERRUPTED' not in text())
key(t, 'c', C); check('Ctrl+C without selection interrupts', 'INTERRUPTED' in text())
cb.set_text('pasted text', -1); key(t, 'v', C); check('Ctrl+V text', 'pasted text' in text())
b = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 20, 10); b.fill(0xff0000ff); cb.set_image(b); key(t, 'v', C); fs = os.listdir(A.PASTED) if os.path.isdir(A.PASTED) else []; check('Ctrl+V image becomes a file and its path', len(fs) == 1 and fs[0] in text().replace('\n', ''), fs)
key(t, 'F4'); check('F4 shows the box', app.box.get_visible()); key(t, 'F4'); check('F4 hides it', not app.box.get_visible()); key(t, 'F4'); ed = app.edit; eb = ed.get_buffer(); S = Gdk.ModifierType.SHIFT_MASK; body = lambda: eb.get_text(*eb.get_bounds(), True)
eb.insert_at_cursor('first'); key(ed, 'Return', S); eb.insert_at_cursor('second'); check('Shift+Enter in the box makes a line', body() == 'first\nsecond', repr(body())); key(ed, 'z', C); check('Ctrl+Z', body() != 'first\nsecond', repr(body())); key(ed, 'z', C | S); check('Ctrl+Shift+Z', body() == 'first\nsecond', repr(body()))
key(ed, 'Return'); check('Enter sends and empties the box', body() == '' and 'first' in text() and 'second' in text())
cb.set_image(b); key(ed, 'v', C); check('image into the box', body().startswith(A.PASTED) and body().endswith('.png '), body()); eb.set_text('')
check('three lines joined', A.candidates(['  see /a/bb', '  cc/dd', '  ee.png now'], 1, 3)[0] == '/a/bbcc/ddee.png'); check('relative link', A.from_uri('src/a.rs') == ('file', 'src/a.rs')); check('other computer refused', A.from_uri('file://elsewhere/x') is None)
check('line numbers', [A.clean(s) for s in ('a.py:12:3', 'a.py:1-5', 'a.py#L1-L5', 'a.py).')] == ['a.py'] * 4)
print('memory', [l.split()[1] + ' kB' for l in open('/proc/self/smaps_rollup') if l.startswith('Pss:')][0]); print(f'keys: {len(fails)} failed'); sys.exit(bool(fails))

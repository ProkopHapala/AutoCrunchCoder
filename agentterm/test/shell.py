"""a plain shell in which the user goes to a project and starts an agent there: everything must follow. Agents are small fakes in a temporary directory; codex runs through an interpreter as the real one does"""
import os, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = os.path.realpath(tempfile.mkdtemp()); os.environ['PATH'] = tmp + '/bin:' + os.environ['PATH']; os.makedirs(tmp + '/bin'); os.makedirs(tmp + '/start')
import agentterm as A; from agentterm import Gtk; A.CONFIG = tmp + '/conf.json'; A.PROMPTS = tmp + '/prompts.md'
def spin(s):
    t = time.time()
    while time.time() - t < s:
        while Gtk.events_pending(): Gtk.main_iteration()
        time.sleep(.005)
def check(what, ok, info=''): print('ok  ' if ok else 'BAD ', what, info); fails.append(what) if not ok else None
fails = []; body = "import sys\nprint('see deep.png and WIDE', flush=True)\nfor l in sys.stdin:\n    print('GOT', l, flush=True)\n    if 'quit' in l: break\n"
for a in ('claude', 'codex', 'agy'):
    os.makedirs(f'{tmp}/{a}-project/sub'); open(f'{tmp}/{a}-project/sub/deep.png', 'w').write('x')
    open(f'{tmp}/bin/{a}', 'w').write('#!/usr/bin/python3\n' + body); os.chmod(f'{tmp}/bin/{a}', 0o755)
win = A.App(tmp + '/start', ['bash', '--norc']); app = win.tab; spin(1); t = app.term; run = lambda s: (t.feed_child(s.encode() + b'\n'), spin(1.2))
check('shell: no box', not app.box.get_visible())
for a in ('claude', 'codex', 'agy'):
    p = f'{tmp}/{a}-project'; run(f'cd {p}'); check(f'{a}: directory followed', app.cwd == p, app.cwd); run(a)
    check(f'{a}: box appears', app.box.get_visible() and app.agent == a, win.get_title()); check(f'{a}: short name found in the project', app.resolve(['deep.png']) == [p + '/sub/deep.png'], app.resolve(['deep.png']))
    A.Recent(app); check(f'{a}: F2 lists the project', [x[1] for x in app.recent.store] == ['sub/deep.png']); app.recent.destroy()
    top = app.top(); r, line = [(r, app.rows(r, r)) for r in range(top, top + t.get_row_count()) if 'see deep.png' in app.rows(r, r)][-1]; pad = t.get_style_context().get_padding(t.get_state_flags())
    hit, _ = app.files_at(pad.left + (line.index('deep') + .5) * t.get_char_width(), pad.top + (r - top + .5) * t.get_char_height(), None, True); check(f'{a}: file under the mouse', hit == [p + '/sub/deep.png'], hit)
    app.send('two\nlines'); spin(.8); check(f'{a}: message from the box arrives', 'GOT lines' in app.seen())
    run('quit'); check(f'{a}: box disappears after the end', not app.box.get_visible() and app.agent is None)
w = t.get_column_count(); t.feed(b'\r\n' + b'x' * (w - 1) + b'Z\r\n'); spin(.3); c = t.get_cursor_position()[1]; check('last column is read', app.rows(c - 1, c - 1).rstrip('\n').endswith('Z') and len(app.rows(c - 1, c - 1).rstrip('\n')) == w)
t.feed(b''.join(b'\r\nold %d' % i for i in range(200))); spin(.3); adj = t.get_vadjustment(); end = adj.get_value()
for d in (60, 60.4, 1.5): adj.set_value(end - d); spin(.2); v = int(adj.get_value()); check(f'scrolled back by {d} lines', app.top() == v, f'{app.top()} {v}')
adj.set_value(end); t.feed(f'\x1b[2J\x1b[Hfile://{tmp}/not-yet.html\r\n'.encode()); spin(.3); pad = t.get_style_context().get_padding(t.get_state_flags())
class Click: button = 1; type = A.Gdk.EventType.BUTTON_PRESS; state = A.Gdk.ModifierType(0); x = pad.left + 12.5 * t.get_char_width(); y = pad.top + .5 * t.get_char_height()
A.Vte.Terminal.hyperlink_check_event = lambda *_: None               # it wants a real event
check('click on a link to a missing file does not reach the agent', app.on_click(t, Click) and not app.press and 'no such file' in app.info.get_text(), app.info.get_text())
u = '● file:///data/some/long_name.html'; check('link works from its first letter to the last', all('///data/some/long_name.html' in A.candidates([u], 0, c) for c in range(2, len(u))) and not A.candidates([u], 0, 1))
two = ['  see', '  file:///data/some/lo      12 body{x', '  ng_name.html              13 a.css', '  end']; check('link in two lines beside a panel', all('///data/some/long_name.html' in A.candidates(two, r, c) for r, c in ((1, 3), (1, 20), (2, 4))), A.candidates(two, 1, 20)); check('file in the panel', 'a.css' in A.candidates(two, 2, 32), A.candidates(two, 2, 32))
print(f'shell: {len(fails)} failed'); sys.exit(bool(fails))

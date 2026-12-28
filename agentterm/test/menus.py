"""menus, opened by real clicks of the right button; fake agents"""
import os, sys, tempfile, time, ctypes
tmp = os.environ['HOME'] = os.path.realpath(tempfile.mkdtemp()); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.makedirs(tmp + '/bin'); os.makedirs(tmp + '/proj'); os.environ.update(PATH=tmp + '/bin:' + os.environ['PATH'], SHELL='/bin/bash')
import agentterm as A; from agentterm import Gtk, Gdk
for a in ('claude', 'codex', 'agy'): open(f'{tmp}/bin/{a}', 'w').write('#!/usr/bin/python3\nprint("see pic.png ready", flush=True)\nwhile True: input()\n'); os.chmod(f'{tmp}/bin/{a}', 0o755)
open(tmp + '/proj/pic.png', 'w').write('x'); fails = []
def spin(s):
    t = time.time()
    while time.time() - t < s:
        while Gtk.events_pending(): Gtk.main_iteration()
        time.sleep(.005)
def until(f, s=6):
    t = time.time()
    while not f() and time.time() - t < s: spin(.05)
    return bool(f())
def check(what, ok, info=''): print('ok  ' if ok else 'BAD ', what, info if not ok else ''); fails.append(what) if not ok else None
X = ctypes.CDLL('libX11.so.6'); T = ctypes.CDLL('libXtst.so.6'); X.XOpenDisplay.restype = ctypes.c_void_p; dpy = ctypes.c_void_p(X.XOpenDisplay(None))
def click(w, x, y, button):
    _, ox, oy = w.get_window().get_origin(); T.XTestFakeMotionEvent(dpy, -1, int(ox + x), int(oy + y), 0); X.XSync(dpy, 0); spin(.1)
    for d in (1, 0): T.XTestFakeButtonEvent(dpy, button, d, 0)
    X.XSync(dpy, 0); spin(.4)
def names(m): return [i.get_label() for i in m.get_children() if not isinstance(i, Gtk.SeparatorMenuItem)]
def choose(m, text): next(i for i in m.get_children() if (i.get_label() or '').startswith(text)).activate(); m.popdown(); spin(.3)
def shot(n):
    if os.environ.get('SHOT'): w = Gdk.get_default_root_window(); Gdk.pixbuf_get_from_window(w, 0, 0, w.get_width(), w.get_height()).savev(f'{os.environ["SHOT"]}/{n}.png', 'png', [], [])
win = A.App(tmp, ['bash', '--norc']); win.move(0, 0); one = win.tab; opened = []; A.Tab.launch = lambda s, p: opened.append(p); spin(.8)
one.term.feed_child(b'cd proj\n'); until(lambda: one.cwd == tmp + '/proj'); one.term.feed_child(b'claude\n'); until(lambda: one.agent == 'claude' and 'ready' in one.seen()); t = one.term
top = one.top(); r, line = next((r, one.rows(r, r)) for r in range(top, top + t.get_row_count()) if 'see pic.png' in one.rows(r, r)); x, y = (line.index('pic') + 1.5) * t.get_char_width(), (r - top + .6) * t.get_char_height()
click(t, x, y, 3); m = win.pop; check('right click opens the menu', m.get_mapped()); n = names(m); check('file, tab and agents are in it', [s in n for s in ('Open pic.png', 'Copy its full path', 'Open its directory', 'Copy', 'Paste', 'Terminal here', 'claude here', 'codex here', 'agy here')] == [True] * 9, n); shot('menu-terminal')
choose(m, 'Open pic.png'); check('opens the file', opened == [tmp + '/proj/pic.png'], opened); click(t, x, y, 3); choose(win.pop, 'Copy its full path'); check('copies the path', Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text() == tmp + '/proj/pic.png')
click(t, x, y, 3); choose(win.pop, 'Paste'); b = one.edit.get_buffer(); check('pastes into the box', b.get_text(*b.get_bounds(), True) == tmp + '/proj/pic.png'); click(t, 600, 300, 3); check('no file, no file items', names(win.pop)[0] == 'Copy', names(win.pop)); win.pop.popdown(); spin(.2)
for a in ('codex', 'agy'):
    win.book.set_current_page(0); spin(.3); click(t, 600, 300, 3); choose(win.pop, a + ' here'); two = win.tab; check(f'{a} starts in the same directory', until(lambda: two.agent == a and two.box.get_visible()) and two.cwd == tmp + '/proj' and two is not one, (two.agent, two.cwd))
win.book.set_current_page(0); spin(.3); click(t, 600, 300, 3); choose(win.pop, 'Terminal here'); check('terminal in the same directory', win.tab.cwd == tmp + '/proj' and win.tab.agent is None and len(win.tabs()) == 4)
click(one.label.get_parent(), 5, 5, 3); check('right click on a tab', win.pop.get_mapped() and 'Close this tab' in names(win.pop)); shot('menu-tab'); choose(win.pop, 'Hand over to'); check('its commands work on that tab', win.tab is one and 'no saved session' in one.info.get_text(), one.info.get_text())
plus = win.book.get_action_widget(Gtk.PackType.END); click(win, *plus.translate_coordinates(win, 8, 8), 1); check('+ opens a menu', win.pop.get_mapped() and names(win.pop) == ['Terminal here', 'claude here', 'codex here', 'agy here'], names(win.pop)); win.pop.popdown(); spin(.2)
bar = win.get_child().get_children()[0]; tops = {i.get_label(): i for i in bar.get_children()}; check('menu bar', list(tops) == ['New tab', 'Edit', 'Agent', 'Files', 'Tab'], list(tops)); i = tops['New tab'].get_allocation(); click(win, i.x + 10, i.y + 8, 1); check('opens by a click', tops['New tab'].get_submenu().get_mapped()); shot('menu-bar'); tops['New tab'].get_submenu().popdown(); bar.deactivate(); spin(.2)
clip = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD); opened.clear(); choose(tops['Files'].get_submenu(), 'Open in file manager'); check('menu bar: file manager', opened == [tmp + '/proj'], opened); clip.set_text('-', -1); choose(tops['Files'].get_submenu(), 'Copy workdir'); check('menu bar: copy workdir', clip.wait_for_text() == tmp + '/proj')
far = win.new_tab(tmp); spin(.6); win.book.set_current_page(0); spin(.3)
for what, w, x, y, d in (('terminal', t, 600, 300, tmp + '/proj'), ('another tab', far.label.get_parent(), 5, 5, tmp)):
    opened.clear(); clip.set_text('-', -1); click(w, x, y, 3); choose(win.pop, 'Copy workdir'); check(f'{what}: copy workdir', clip.wait_for_text() == d, clip.wait_for_text()); click(w, x, y, 3); choose(win.pop, 'Open in file manager'); check(f'{what}: file manager', opened == [d], opened)
win.close(far, ask=False); spin(.2); choose(tops['Agent'].get_submenu(), 'Edit the prompts'); check('edit prompts', opened[-1] == A.PROMPTS and os.path.exists(A.PROMPTS)); choose(tops['Files'].get_submenu(), 'Recent files'); check('recent files', one.recent.get_visible()); one.recent.destroy()
choose(tops['Tab'].get_submenu(), 'Next'); check('next tab', win.tab is win.tabs()[1]); v = one.box.get_visible(); choose(tops['Tab'].get_submenu(), 'Previous'); choose(tops['Edit'].get_submenu(), 'Show or hide'); check('message box is switched', one.box.get_visible() != v)
last = win.tabs()[3]; win.book.set_current_page(3); spin(.2); choose(tops['Tab'].get_submenu(), 'Close'); check('close, without a question for a shell', last not in win.tabs() and len(win.tabs()) == 3)
print(f'menus: {len(fails)} failed'); sys.exit(bool(fails))

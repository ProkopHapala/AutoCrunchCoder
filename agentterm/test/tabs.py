"""tabs and a whole round of review: claude -> codex -> claude, with fake agents which save sessions as the real ones do"""
import os, sys, tempfile, time, ctypes
tmp = os.environ['HOME'] = os.path.realpath(tempfile.mkdtemp()); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.makedirs(tmp + '/bin'); os.makedirs(tmp + '/proj'); os.environ.update(PATH=tmp + '/bin:' + os.environ['PATH'], SHELL='/bin/bash')
import agentterm as A; from agentterm import Gtk, Gdk
FAKE = '''#!/usr/bin/python3
import os, sys, json, select, time
me = os.path.basename(sys.argv[0]); H = os.environ['HOME']; pid = os.getpid(); n = 0
def state(s): os.makedirs(H + '/.claude/sessions', exist_ok=True); json.dump({'sessionId': f'c{pid}', 'status': s}, open(f'{H}/.claude/sessions/{pid}.json', 'w'))
def log(d, *rows):
    os.makedirs(d, exist_ok=True)
    with open(f'{d}/c{pid}.jsonl', 'a') as f: [f.write(json.dumps(r, separators=(',', ':')) + '\\n') for r in rows]
if me == 'claude': state('idle')
print(me, 'ready', flush=True)
while True:
    s = os.read(0, 100000).decode()
    while select.select([0], [], [], .5)[0]: s += os.read(0, 100000).decode()
    s = s.strip(); n += 1; a = f'{me} answer {n}: ' + ('long {task} ' * 50) + 'END'
    if s == 'wait': state('busy'); time.sleep(3); state('idle')
    if me == 'claude': log(H + '/.claude/projects/p', {'type': 'user', 'message': {'content': s}}, {'type': 'assistant', 'message': {'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': a}]}})
    else:
        m = lambda r, t: {'type': 'response_item', 'payload': {'type': 'message', 'role': r, 'content': [{'text': t}]}}
        if n == 1: log(H + '/.codex/sessions/1/1/1', {'type': 'session_meta', 'payload': {'cwd': os.getcwd(), 'source': 'cli'}})
        log(H + '/.codex/sessions/1/1/1', m('user', s), m('assistant', a))
    print('ANSWERED', n, flush=True)
'''
for a in ('claude', 'codex'): open(f'{tmp}/bin/{a}', 'w').write(FAKE); os.chmod(f'{tmp}/bin/{a}', 0o755)
def spin(s):
    t = time.time()
    while time.time() - t < s:
        while Gtk.events_pending(): Gtk.main_iteration()
        time.sleep(.005)
def until(f, s=6):
    t = time.time()
    while not f() and time.time() - t < s: spin(.05)
    return bool(f())
def key(w, name, mods=0):
    e = Gdk.Event.new(Gdk.EventType.KEY_PRESS); e.window = Gtk.Widget.get_window(w); e.keyval = Gdk.keyval_from_name(name); e.state = Gdk.ModifierType(mods); e.send_event = True
    e.hardware_keycode = Gdk.Keymap.get_default().get_entries_for_keyval(e.keyval)[1][0].keycode; e.set_device(Gdk.Display.get_default().get_default_seat().get_keyboard()); Gtk.main_do_event(e); spin(.3)
X = ctypes.CDLL('libX11.so.6'); T = ctypes.CDLL('libXtst.so.6'); X.XOpenDisplay.restype = ctypes.c_void_p; dpy = ctypes.c_void_p(X.XOpenDisplay(None)); code = lambda sym: X.XKeysymToKeycode(dpy, ctypes.c_ulong(sym))
def at(w, r):
    "moves the mouse to the middle of a list row, or of a button"
    if r: x, y = w.convert_bin_window_to_widget_coords(r.x + 40, r.y + r.height // 2); _, ox, oy = w.get_window().get_origin()
    else: a = w.get_allocation(); x, y = a.x + a.width // 2, a.y + a.height // 2; _, ox, oy = w.get_window().get_origin()
    T.XTestFakeMotionEvent(dpy, -1, int(ox + x), int(oy + y), 0); X.XSync(dpy, 0); spin(.1)
def click(w, r, shift=0, ctrl=0):
    held = [code(0xffe1)] * shift + [code(0xffe3)] * ctrl; at(w, r); [T.XTestFakeKeyEvent(dpy, k, 1, 0) for k in held]; T.XTestFakeButtonEvent(dpy, 1, 1, 0); T.XTestFakeButtonEvent(dpy, 1, 0, 0); [T.XTestFakeKeyEvent(dpy, k, 0, 0) for k in held]; X.XSync(dpy, 0); spin(.45)
def drag(w, a, b): at(w, a); T.XTestFakeButtonEvent(dpy, 1, 1, 0); X.XSync(dpy, 0); spin(.1); at(w, b); at(w, b); T.XTestFakeButtonEvent(dpy, 1, 0, 0); X.XSync(dpy, 0); spin(.3)
def shot(n):
    if os.environ.get('SHOT'): w = Gdk.get_default_root_window(); Gdk.pixbuf_get_from_window(w, 0, 0, w.get_width(), w.get_height()).savev(f'{os.environ["SHOT"]}/{n}.png', 'png', [], [])
def check(what, ok, info=''): print('ok  ' if ok else 'BAD ', what, info if not ok else ''); fails.append(what) if not ok else None
fails = []; M = Gdk.ModifierType; C, S, ALT = M.CONTROL_MASK, M.SHIFT_MASK, M.MOD1_MASK; body = lambda t: (b := t.edit.get_buffer()).get_text(*b.get_bounds(), True); chosen = lambda h: h.prompt; aim = lambda h: h.to[h.target]; who = lambda h: [h.msgs[i].who for i in h.picked()]
win = A.App(tmp + '/proj', ['bash', '--norc']); one = win.tab; spin(.8); key(win, 'F5'); check('F5 in a shell explains itself', 'no agent' in one.info.get_text(), one.info.get_text())
one.term.feed_child(b'claude\n'); until(lambda: one.agent == 'claude'); check('agent found', one.agent == 'claude'); key(win, 'F5'); check('F5 before any answer explains itself', 'no saved session' in one.info.get_text() or 'not answered' in one.info.get_text(), one.info.get_text())
one.send('my question'); until(lambda: 'ANSWERED 1' in one.seen()); key(win, 'F5'); h = one.handoff; check('review is offered first', chosen(h) == 'review', chosen(h)); check('the file with prompts was made', os.path.exists(A.PROMPTS))
check('last question and answer are selected', who(h) == ['USER', 'AGENT claude'], who(h)); h.bt.items[h.to.index('codex')].clicked(); spin(.3); two = win.tab; check('new tab in the same directory', two is not one and two.cwd == tmp + '/proj'); until(lambda: two.agent == 'codex' and 'ready' in two.seen())
s = body(two); check('question and full answer are in its box, with speakers', '\n# USER\n\nmy question\n\n# AGENT claude\n\nclaude answer 1' in s and 'END\n\n--- end' in s, s[:400]); check('text of the answer is not taken for a placeholder', s.count('{task}') == 50, s.count('{task}')); check('nothing was sent', 'ANSWERED' not in two.seen()); check('box has the keyboard', two.box.get_visible() and win.get_focus() is two.edit, (two.box.get_visible(), win.get_focus()))
key(two.edit, 'Return'); until(lambda: 'ANSWERED 1' in two.seen()); key(win, 'F5'); h = two.handoff; check('the way back is offered first', chosen(h) == 'implement (back)' and aim(h) is one and who(h) == ['AGENT codex'], (chosen(h), who(h)))
key(h, 'Return'); check('back in the first tab with the analysis', win.tab is one and 'codex answer 1' in body(one) and 'claude answer 1' not in body(one)); key(one.edit, 'Return'); until(lambda: 'ANSWERED 2' in one.seen())
key(win, 'F5'); h = one.handoff; check('second round: review, same partner', chosen(h) == 'review' and aim(h) is two, chosen(h)); s = h.text(); check('second round: the newest answer', 'claude answer 2' in s); check('speakers of the earlier round are quoted', '\n> # AGENT codex' in s and s.count('\n# AGENT') == 1 and s.count('\n# USER') == 1, s[:900])
rows = [h.list.get_cell_area(Gtk.TreePath(i), h.list.get_column(1)) for i in range(4)]; check('all messages are listed', [m.who for m in h.msgs] == ['USER', 'AGENT claude'] * 2); click(h.list, rows[0]); check('click selects one', h.picked() == [0], h.picked()); click(h.list, rows[2], shift=1); check('Shift+click selects a range', h.picked() == [0, 1, 2], h.picked()); check('the range is in the text', h.text().count('\n# USER') == 2 and h.text().count('\n# AGENT') == 1)
click(h.list, rows[0]); click(h.list, rows[3], ctrl=1); check('Ctrl+click adds one, the gap is marked', h.picked() == [0, 3] and '[... 2 messages left out ...]' in h.text(), h.picked()); drag(h.list, rows[1], rows[3]); check('dragging selects a range', h.picked() == [1, 2, 3], h.picked())
n = list(h.prompts); b = h.bp.items[n.index('check rigor')]; a = b.get_allocation(); click(b, None); check('button changes the prompt', chosen(h) == 'check rigor' and h.text().startswith('Check the scientific rigor'), chosen(h)); shot('handoff'); click(h.bp.items[n.index('only the answer')], None); check('only the answer: no marks', '# USER' not in h.text().split('codex answer')[0] and h.text().startswith('claude answer 1'), h.text()[:60]); h.sel.unselect_all(); key(h, 'Return'); check('nothing selected, nothing happens', h.get_visible()); key(h, 'Escape'); check('Esc changes nothing', win.tab is one and body(two) == '')
one.edit.get_buffer().set_text('abc'); click(one.quick.items[1], None); check('quick prompt goes to the box, is not sent', body(one) == 'abc\nDo not change anything yet. First tell me your plan.', body(one)); shot('box'); one.edit.get_buffer().set_text('')
one.send('wait'); check('working is shown', until(lambda: '…' in one.label.get_text()), one.label.get_text()); key(win, '2', ALT); check('Alt+2', win.tab is two); check('finished in the background is shown', until(lambda: '●' in one.label.get_text(), 8), one.label.get_text()); key(win, 'Page_Up', C); check('Ctrl+Page Up', win.tab is one); check('mark disappears when seen', '●' not in one.label.get_text())
key(win, 't', C | S); three = win.tab; check('Ctrl+Shift+T', len(win.tabs()) == 3 and three.cwd == tmp + '/proj' and not three.box.get_visible()); spin(.5); three.term.feed_child(b'exit\n'); check('ended shell closes its tab only', until(lambda: len(win.tabs()) == 2))
pid = two.foreground(); win.close(two, ask=False); spin(.5); gone = lambda: not os.path.exists(f'/proc/{pid}') or ') Z ' in open(f'/proc/{pid}/stat').read(); check('closed tab ends its agent', until(gone, 3)); check('other tab lives', win.tabs() == [one] and one.partner is None)
win.close(one, ask=False); spin(.2); print(f'tabs: {len(fails)} failed'); sys.exit(bool(fails))

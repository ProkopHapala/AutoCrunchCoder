#!/usr/bin/python3
"""agentterm: a terminal for agents (claude, codex, agy) and shells, in tabs. Click opens the file under the mouse, resting on it shows a preview, F2 lists recent files, F5 hands the last answer over to another agent, the box below is for writing long messages. See README.md.
usage: agentterm.py [-C directory] [command ...]"""
import os, re, sys, glob, json, socket, subprocess, time
from urllib.parse import unquote, urlsplit
import gi
gi.require_version('Gtk', '3.0'); gi.require_version('Vte', '2.91'); gi.require_version('GtkSource', '4')
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, GtkSource, Pango, Vte
import sessions

SKIP = {'.git', 'node_modules', 'target', '__pycache__', '.venv', 'venv', '.cache'}
CH = r'[\w.@%+~/=\-]'                                                    # characters of a path
HOVER = r'(?:~|\.{1,2})?/?[\w.@%+=\-]+(?:/[\w.@%+=\-]+)*\.[A-Za-z]\w{0,7}(?::\d+)?|(?:~|\.{1,2})?/[\w.@%+=\-]+(?:/[\w.@%+=\-]+)*/?'  # only for underlining
PASTED = os.path.expanduser('~/.cache/agentterm'); CONFIG = os.path.expanduser('~/.config/agentterm.json')   # the switches
PROMPTS = os.path.expanduser('~/.config/agentterm-prompts.md')
SHELLS = {'sh', 'bash', 'zsh', 'fish', 'dash'}; AGENTS = {'claude', 'codex', 'agy'}
NEW_VTE = (Vte.get_major_version(), Vte.get_minor_version()) >= (0, 76)     # since then get_text and get_text_range return None in python

def clean(s):
    "path without line numbers and punctuation: a/b.py:12:3, a/b.py:1-5, a/b.py#L10, (a/b.py)."
    s = re.sub(r'#L?\d.*$', '', s); s = re.sub(r'(:\d+(-\d+)?)+:?$', '', s)
    return s.rstrip('.,;:)') if s.strip('./~') else s

def from_uri(u):
    "hidden link -> ('web', url) or ('file', path); None for anything we do not open"
    p = urlsplit(u)
    if p.scheme in ('http', 'https'): return 'web', u
    if p.scheme == 'file': return ('file', clean(unquote(p.path))) if p.netloc in ('', 'localhost', socket.gethostname()) else None
    return None if re.match(r'[a-zA-Z][\w+.\-]*://|mailto:', u) else ('file', clean(unquote(u)))   # claude writes relative paths without scheme

def candidates(lines, row, col):
    "texts under (row, col) which may be a path, longest first; agents break long paths into lines by themselves, so neighbour lines are joined"
    line = lines[row]
    if col >= len(line) or not re.match(CH, line[col]): return []
    a = b = col
    while a > 0 and re.match(CH, line[a-1]): a -= 1
    while b < len(line) and re.match(CH, line[b]): b += 1
    mid, left, right = line[a:b], [''], ['']
    if not line[:a].strip(' │┃|▎'):
        for l in reversed(lines[:row]):                                  # upwards while the whole line is one piece of the path
            m = re.search(CH + r'+$', l.rstrip(' │┃|'));
            if not m: break
            left.append(m[0] + left[-1])
            if l[:m.start()].strip(' │┃|▎'): break
    if not line[b:].strip(' │┃|'):
        for l in lines[row+1:]:
            m = re.match(r'[ │┃|▎]*(' + CH + '+)', l)
            if not m: break
            right.append(right[-1] + m[1])
            if l[m.end():].strip(' │┃|'): break
    return sorted({x + mid + y for x in left for y in right}, key=len, reverse=True)

def scan(root, limit=.7):
    "(files below root as {path: mtime}, complete?)"
    out, t = {}, time.time()
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x not in SKIP]
        if time.time() - t > limit: return out, False
        for f in fs:
            p = os.path.join(d, f)
            try: out[p] = os.lstat(p).st_mtime
            except FileNotFoundError: pass                              # removed while we look
    return out, True

def session_files(cwd):
    "files named with full path in the newest logs of claude and codex for this directory"
    logs = sorted(glob.glob(os.path.expanduser('~/.claude/projects/' + re.sub(r'[^A-Za-z0-9]', '-', cwd) + '/*.jsonl')), key=os.path.getmtime)[-1:]
    for l in sorted(glob.glob(os.path.expanduser('~/.codex/sessions/*/*/*/*.jsonl')), key=os.path.getmtime)[-20:][::-1]:
        with open(l, errors='replace') as f:
            if f'"cwd":"{cwd}"' in f.readline().replace('": "', '":"'): logs.append(l); break
    out = {}
    for l in logs:
        with open(l, 'rb') as f:
            f.seek(max(0, os.path.getsize(l) - 4_000_000)); s = f.read().decode('utf8', 'replace')
        for p in set(re.findall(r'(?<![\w.~/])/[\w.@%+=\-]+(?:/[\w.@%+=\-]+)+\.\w{1,8}', s)):
            if os.path.isfile(p): out[p] = os.path.getmtime(p)
    return out

DEFAULT_PROMPTS = """Prompts for F5 in agentterm. Each starts with a line '## name'; '(back)' in the name marks the one offered first when an answer returns to the agent whose work was reviewed.
{from} is the name of the agent, {task} what you asked it, {answer} its last full answer. Text above the first '##' is ignored.

## review
Please review this work from another agent ({from}). Brainstorm, check the scientific rigor and correctness, and suggest optimization opportunities. Do not change any files yet.

--- the task given to {from} ---
{task}

--- answer of {from} ---
{answer}

## implement (back)
Read this analysis of your work from another agent ({from}). Reflect on it critically, say where you disagree, and implement what you agree with.

--- analysis from {from} ---
{answer}

## discuss (back)
Read this analysis of your work from another agent ({from}). Reflect on it critically and tell me what you agree and disagree with. Do not change any files yet.

--- analysis from {from} ---
{answer}

## answer only
{answer}
"""
def prompts():
    "{name: text} from the file of the user, which is created on first use"
    if not os.path.exists(PROMPTS):
        os.makedirs(os.path.dirname(PROMPTS), exist_ok=True)
        with open(PROMPTS, 'w') as f: f.write(DEFAULT_PROMPTS)
    p = re.split(r'^## +(.+?) *$', open(PROMPTS).read(), flags=re.M)[1:]
    if not p: raise sessions.SessionError(f"no prompt ('## name') in {PROMPTS}")
    return {k: v.strip() for k, v in zip(p[::2], p[1::2])}
def fill(template, **values): return re.sub(r'\{(from|task|answer)\}', lambda m: values[m[1]], template)   # in one pass: an answer may contain '{task}' itself

class App(Gtk.Window):
    "the window with tabs"
    def __init__(self, cwd, cmd):
        super().__init__(); self.set_default_size(1000, 700); self.connect('destroy', Gtk.main_quit); self.connect('delete-event', lambda *_: not self.may_close(self.tabs(), 2)); self.connect('key-press-event', self.on_key)
        self.conf = {'click': True, 'preview': True, **(json.load(open(CONFIG)) if os.path.exists(CONFIG) else {})}
        nb = self.book = Gtk.Notebook(scrollable=True, can_focus=False, show_border=False); nb.connect('switch-page', lambda *_: GLib.idle_add(self.on_switch)); nb.connect('page-reordered', lambda *_: self.label())
        plus = Gtk.Button(label='+', relief=Gtk.ReliefStyle.NONE, can_focus=False, tooltip_text='new tab in the same directory'); plus.connect('clicked', lambda *_: self.popup(self.new_items())); plus.show(); nb.set_action_widget(plus, Gtk.PackType.END)
        cur = lambda f: lambda: f(self.tab); bar = Gtk.MenuBar(); Gtk.Settings.get_default().set_property('gtk-menu-bar-accel', '')   # F10 belongs to the programs in the terminal
        for title, items in (('New tab', self.new_items() + [None, ('Choose a directory…', self.choose_dir)]),
                ('Edit', [('Copy    (Ctrl+C)', cur(Tab.copy_any)), ('Paste    (Ctrl+V)', cur(Tab.paste_any)), None, ('Show or hide the message box    (F4)', cur(lambda t: t.common('F4')))]),
                ('Agent', self.agent_items() + [None, ('Edit the prompts…', self.edit_prompts)]),
                ('Files', [('Recent files…    (F2)', cur(lambda t: t.common('F2'))), None] + self.dir_items()),
                ('Tab', [('Next    (Ctrl+Page Down)', lambda: self.step(1)), ('Previous    (Ctrl+Page Up)', lambda: self.step(-1)), None, ('Close    (Ctrl+Shift+W)', cur(self.close))])):
            i = Gtk.MenuItem(label=title); i.set_submenu(self.menu(items)); bar.append(i)
        bar.show_all(); v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); v.pack_start(bar, False, False, 0); v.pack_start(nb, True, True, 0); v.show(); self.add(v); self.new_tab(cwd, cmd); nb.show(); self.show(); self.live = True; self.connect('destroy', lambda *_: setattr(self, 'live', False)); GLib.timeout_add(500, self.tick); GLib.timeout_add(2000, self.tick_busy)
    @property
    def tab(self): return self.book.get_nth_page(self.book.get_current_page())
    def tabs(self): return self.book.get_children()
    def new_tab(self, cwd=None, cmd=None):
        t = Tab(self, cwd or self.tab.cwd, cmd or [os.environ.get('SHELL', '/bin/bash')]); l = t.label = Gtk.Label(); e = Gtk.EventBox(); e.add(l); e.show_all(); e.connect('button-press-event', self.on_label, t)
        n = self.book.append_page(t, e); self.book.set_tab_reorderable(t, True); self.book.set_current_page(n); self.label(); return t
    # --- menus: lists of (text, function), None is a separator; t is the tab they work on, None: the one open at the time of the click
    def menu(self, items):
        m = Gtk.Menu()
        for i in items:
            w = Gtk.MenuItem(label=i[0]) if i else Gtk.SeparatorMenuItem(); m.append(w)
            if i: w.connect('activate', lambda _, f: f(), i[1])
        m.show_all(); return m
    def popup(self, items, e=None): self.pop = self.menu(items); self.pop.attach_to_widget(self); self.pop.popup_at_pointer(e)
    def new_items(self, t=None): return [('Terminal here', lambda: self.new_tab((t or self.tab).cwd))] + [(f'{a} here', lambda a=a: self.new_agent(a, (t or self.tab).cwd)) for a in ('claude', 'codex', 'agy')]
    def agent_items(self, t=None): return [('Hand over the last answer…    (F5)', lambda: self.hand_over(t))]
    def dir_items(self, t=None): return [('Copy workdir', lambda: (t or self.tab).copy_dir()), ('Open in file manager', lambda: (t or self.tab).launch((t or self.tab).cwd))]
    def new_agent(self, a, cwd): t = self.new_tab(cwd); t.first = a; return t      # in a shell, which stays when the agent ends
    def on_label(self, w, e, t):
        if e.button == 2: self.close(t)
        elif e.button == 3: self.popup(self.new_items(t) + [None] + self.dir_items(t) + [None] + self.agent_items(t) + [None, ('Close this tab', lambda: self.close(t))], e)
        return e.button in (2, 3)
    def step(self, d): self.book.set_current_page((self.book.get_current_page() + d) % len(self.tabs()))
    def choose_dir(self):
        d = Gtk.FileChooserDialog(title='New terminal in a directory', transient_for=self, modal=True, action=Gtk.FileChooserAction.SELECT_FOLDER); d.add_buttons('Cancel', Gtk.ResponseType.CANCEL, 'Open', Gtk.ResponseType.OK); d.set_current_folder(self.tab.cwd)
        p = d.get_filename() if d.run() == Gtk.ResponseType.OK else None; d.destroy()
        if p: self.new_tab(p)
    def edit_prompts(self): prompts(); self.tab.launch(PROMPTS)

    def on_switch(self):
        if self.tab: self.tab.unseen = False; self.tab.take_focus(); self.label()
        return False
    def label(self):
        for i, t in enumerate(self.tabs()): t.label.set_text(f'{i + 1} {t.name()}' + (' …' if t.busy else ' ●' if t.unseen else ''))
        if self.tab: self.set_title(f'{self.tab.agent or self.tab.prog} - {self.tab.cwd}')
    def tick(self):
        "what runs in the tabs"
        if not self.live: return False
        for t in self.tabs(): t.follow()
        self.label(); return True
    def tick_busy(self):
        "are the agents working; apart from tick, so that an unknown format of a session stops only this"
        if not self.live: return False
        for t in self.tabs():
            try: t.check_busy()
            except Exception as e: t.busy = False; t.say(f'cannot tell whether {t.agent} is working: {type(e).__name__}: {e}'); raise
        return True
    def may_close(self, tabs, n):
        "asks when n or more agents would be ended"
        run = [t for t in tabs if t.agent]
        if len(run) < n: return True
        d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION, buttons=Gtk.ButtonsType.OK_CANCEL, text='This ends ' + ', '.join(t.name() for t in run) + '.'); r = d.run(); d.destroy(); return r == Gtk.ResponseType.OK
    def close(self, t, ask=True):
        if t not in self.tabs() or ask and not self.may_close([t], 1): return False
        for o in self.tabs():
            if o.origin is t: o.origin = None
            if o.partner is t: o.partner = None
        t.unhover(); t.tip.destroy(); self.book.remove_page(self.book.page_num(t)); t.destroy()    # the program gets SIGHUP
        if not self.tabs(): self.destroy()
        return False
    def on_key(self, w, e):
        k = Gdk.keyval_name(Gdk.keyval_to_lower(e.keyval)); m = e.state & Gtk.accelerator_get_default_mod_mask(); C, S, M = Gdk.ModifierType.CONTROL_MASK, Gdk.ModifierType.SHIFT_MASK, Gdk.ModifierType.MOD1_MASK; n = len(self.tabs())
        if m == C | S and k == 't': self.new_tab()
        elif m == C | S and k == 'w': self.close(self.tab)
        elif m == C and k in ('Page_Up', 'Page_Down'): self.step(1 if k == 'Page_Down' else -1)
        elif m == M and k in list('123456789'): self.book.set_current_page(int(k) - 1) if int(k) <= n else None
        elif m == 0 and k == 'F5': self.hand_over()
        else: return False
        return True
    def hand_over(self, t=None):
        if t: self.book.set_current_page(self.book.page_num(t))
        t = t or self.tab; t.unhover()
        try: Handoff(self, t)
        except sessions.SessionError as e: t.say(str(e))
        except Exception as e: t.say(f'cannot read the session of {t.agent}, perhaps its format has changed: {type(e).__name__}: {e}'); raise

class Tab(Gtk.Box):
    "terminal of one program, with the box for messages"
    def __init__(self, win, cwd, cmd):
        super().__init__(orientation=Gtk.Orientation.VERTICAL); self.win = win; self.cwd = cwd; self.pid = None; self.shell = os.path.basename(cmd[0]) in SHELLS; self.plain = len(cmd) == 1 and self.shell
        self.prog = os.path.basename(cmd[0]); self.agent = self.prog if self.prog in AGENTS else None; self.since = time.time(); self.sent = self.first = ''; self.busy = self.unseen = False   # first: command typed into the new shell
        self.origin = None; self.partner = None                          # tab whose work is reviewed here; tab of the last handoff
        t = self.term = Vte.Terminal(); t.set_allow_hyperlink(True); t.set_scrollback_lines(20000); t.set_mouse_autohide(True); t.set_audible_bell(False)
        rc = os.path.expanduser('~/.config/xfce4/terminal/terminalrc')   # same font as xfce4-terminal
        m = re.search(r'^FontName=(.+)$', open(rc).read(), re.M) if os.path.exists(rc) else None
        if m: t.set_font(Pango.FontDescription.from_string(m[1]))
        t.match_set_cursor_name(t.match_add_regex(Vte.Regex.new_for_match(HOVER, -1, 0x00000400 | 0x00080000), 0), 'pointer')  # PCRE2_MULTILINE | PCRE2_UTF
        t.connect('button-press-event', self.on_click); t.connect('key-press-event', self.on_key); t.connect('child-exited', self.on_exit)
        t.connect('button-release-event', self.on_release); t.connect('motion-notify-event', self.on_motion); t.connect('hyperlink-hover-uri-changed', self.on_link)
        for sig in ('leave-notify-event', 'scroll-event', 'focus-out-event'): t.connect(sig, lambda *_: self.unhover())
        self.link = None; self.press = None; self.timer = 0; self.mouse = (0, 0); self.shown = None; self.cache = (0, {})
        self.tip = Gtk.Window(type=Gtk.WindowType.POPUP); self.tip.set_type_hint(Gdk.WindowTypeHint.TOOLTIP)
        self.info = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.START, label='F2: recent files    F4: input box    F5: hand over the answer    Shift+Enter: new line    Shift+drag: select')
        self.conf = win.conf; self.checks = {}
        low = Gtk.Box(); low.pack_start(self.info, True, True, 0)
        for k, l in (('click', 'open by click'), ('preview', 'preview')):
            c = Gtk.CheckButton(label=l, active=self.conf[k], can_focus=False); c.connect('toggled', self.on_switch, k); self.checks[k] = c; low.pack_start(c, False, False, 4)
        bar = Gtk.Scrollbar(orientation=Gtk.Orientation.VERTICAL, adjustment=t.get_vadjustment())
        h = Gtk.Box(); h.pack_start(t, True, True, 0); h.pack_start(bar, False, False, 0)
        self.edit = GtkSource.View(wrap_mode=Gtk.WrapMode.WORD_CHAR, left_margin=4, monospace=True); self.edit.connect('key-press-event', self.on_edit_key)   # GtkSource and not Gtk.TextView because it has undo
        self.box = Gtk.ScrolledWindow(min_content_height=90, shadow_type=Gtk.ShadowType.IN); self.box.add(self.edit)
        v = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL); v.pack1(h, True, False); v.pack2(self.box, False, False)
        self.pack_start(v, True, True, 0); self.pack_start(low, False, False, 0)
        t.spawn_async(Vte.PtyFlags.DEFAULT, cwd, cmd, None, GLib.SpawnFlags.SEARCH_PATH, None, None, -1, None, self.on_spawn)
        self.show_all(); self.box.set_visible(not self.shell)
    def name(self): return f'{self.agent or self.prog}·{os.path.basename(self.cwd) or "/"}'
    def take_focus(self):
        for k, c in self.checks.items(): c.set_active(self.conf[k])      # may have been changed in another tab
        (self.edit if self.box.get_visible() else self.term).grab_focus()
    def foreground(self):
        "process which has the terminal now; OSError when there is none"
        if not (p := self.term.get_pty()): raise ProcessLookupError('the program has not started yet, or has ended')
        return os.tcgetpgrp(p.get_fd())
    def check_busy(self):
        try: b = sessions.busy(self.agent, self.foreground(), self.cwd, self.since) if self.agent else False
        except OSError: return                                           # just ended
        if b is None: return
        if self.busy and not b and self is not self.win.tab: self.unseen = True
        self.busy = b

    def say(self, s): self.info.set_text(s)
    def on_switch(self, c, k): self.conf[k] = c.get_active(); self.unhover(); json.dump(self.conf, open(CONFIG, 'w'))
    def on_spawn(self, term, pid, err, *a):
        if err: self.say(f'cannot start: {err.message}')
        else:
            self.pid = pid
            if self.first: term.feed_child(self.first.encode() + b'\n')     # before this moment the terminal would lose it
    def follow(self):
        "started as a shell: the project is where the running program is, and the box is shown while an agent runs"
        if not self.shell: return
        try: pid = self.foreground(); cwd = os.readlink(f'/proc/{pid}/cwd'); argv = open(f'/proc/{pid}/cmdline').read().split('\0')
        except OSError: return                                           # program has just ended, or belongs to another user (sudo)
        agent = next((n for n in map(os.path.basename, argv[:2]) if n in AGENTS), None)   # two words, because codex is 'node .../codex'
        if agent != self.agent:                                          # only when it changes, so F4 is respected
            self.box.set_visible(bool(agent)); self.since = time.time(); self.sent = ''; self.busy = False
            if self is self.win.tab: self.take_focus()
        if cwd != self.cwd: self.cache = (0, {})
        self.cwd, self.agent, self.prog = cwd, agent, os.path.basename(argv[0]).lstrip('-')
    def on_exit(self, term, status): GLib.idle_add(self.win.close, self, False) if status == 0 or self.plain else self.say(f'program ended with status {status}')

    # --- opening
    def dirs(self):
        "where relative paths may start: directory of the project, then of the program running now"
        d = [self.cwd]
        try: d.append(os.readlink(f'/proc/{os.tcgetpgrp(self.term.get_pty().get_fd())}/cwd'))
        except OSError: pass                                             # program has just ended
        return d
    def resolve(self, texts):
        "-> list of existing paths; more than one if only the end of the path is known"
        texts = [c for c in map(clean, texts) if c.strip('./~')]
        for s in texts:
            for d in self.dirs():
                p = os.path.normpath(os.path.join(d, os.path.expanduser(s)))
                if os.path.exists(p): return [p]
        if time.time() - self.cache[0] > 5: files, _ = scan(self.cwd); files.update(session_files(self.cwd)); self.cache = (time.time(), files)   # the mouse asks often
        files = self.cache[1]
        for s in texts:
            hit = [p for p in files if p.endswith('/' + s.lstrip('./'))]
            if hit: return sorted(hit, key=files.get, reverse=True)
        return []
    def open(self, p):
        if p.endswith('.desktop'): return self.say(f'not opened, it would start a program: {p}')
        self.say(f'opened {p}'); self.launch(p)
    def launch(self, p): subprocess.Popen(['xdg-open', p], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    def rows(self, r0, r1): t = self.term; n = t.get_column_count(); return t.get_text_range_format(Vte.Format.TEXT, r0, 0, r1, n)[0] or '' if NEW_VTE else t.get_text_range(r0, 0, r1, n - 1, None)[0]
    def seen(self): return self.term.get_text_format(Vte.Format.TEXT) if NEW_VTE else self.term.get_text(None, None)[0]
    def top(self):
        "number of the first visible row; on the full-screen page of a program VTE counts from an offset which the scrollbar does not know"
        t = self.term; n = t.get_row_count(); seen = self.seen().rstrip(); v = int(t.get_vadjustment().get_value()); c = t.get_cursor_position()[1]
        for r in [v] + list(range(max(0, c - n + 1), c + 1)):
            if self.rows(r, r + n - 1).rstrip() == seen: return r
        raise RuntimeError(f'agentterm: visible text not found, scrollbar at {v}, cursor row {c}, {n} rows')
    def text_at(self, x, y):
        "(lines around the mouse, row in them, column)"
        t = self.term; pad = t.get_style_context().get_padding(t.get_state_flags()); top = self.top()
        col = int((x - pad.left) // t.get_char_width()); row = top + int((y - pad.top) / t.get_char_height() + t.get_vadjustment().get_value() % 1); r0 = max(row - 3, 0)
        return [self.rows(r, r).rstrip('\n') for r in range(r0, row + 4)], row - r0, col
    def files_at(self, x, y, uri, strict):
        "(existing files under the mouse, what was looked for); strict: a word must look like a path, 'src' in a sentence does not"
        link = from_uri(uri) if uri else None; texts = candidates(*self.text_at(x, y)); ask = ([link[1]] if link else []) + [c for c in texts if not strict or re.search(r'/|\.\w', c)]
        return ([link[1]] if link and link[0] == 'web' else self.resolve(ask) if ask else []), uri or (texts[-1] if texts else 'nothing under the mouse')
    def open_any(self, hit): self.open(hit[0]) if len(hit) == 1 else Recent(self, {p: os.path.getmtime(p) for p in hit})
    def on_click(self, term, e):
        if e.button == 3 and e.type == Gdk.EventType.BUTTON_PRESS and not e.state & Gdk.ModifierType.SHIFT_MASK: self.on_menu(e); return True   # Shift: for the program
        self.unhover(); self.press = None; ctrl = e.state & Gdk.ModifierType.CONTROL_MASK
        if e.button != 1 or e.state & Gdk.ModifierType.SHIFT_MASK or not (ctrl or self.conf['click']): return False
        if e.type != Gdk.EventType.BUTTON_PRESS: return bool(ctrl)
        hit, what = self.files_at(e.x, e.y, term.hyperlink_check_event(e), not ctrl)
        if hit: self.press = (e.x, e.y, hit); return True                # opened on release; the agent does not see this click
        if ctrl: self.say(f'no such file: {what}')
        return bool(ctrl)
    def on_menu(self, e):
        "right click: what can be done with the file under the mouse, then with this tab"
        self.unhover(); items = []; name = lambda p: p if len(p) < 50 else '…' + p[-49:]
        try: hit, _ = self.files_at(e.x, e.y, self.term.hyperlink_check_event(e), True)
        except RuntimeError as x: hit = []; self.say(str(x))             # the rest of the menu is useful anyway
        if hit:
            p = hit[0]; web = '://' in p; n = f'   ({len(hit)} files of this name…)' if len(hit) > 1 else ''
            items = [(f'Open {name(p if web else os.path.basename(p.rstrip("/")))}{n}', lambda: self.open_any(hit))]
            if len(hit) == 1: items.append(('Copy the link' if web else 'Copy its full path', lambda: Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(p, -1)))
            if len(hit) == 1 and not web: items.append(('Open its directory', lambda: self.launch(os.path.dirname(p.rstrip('/')))))
            items.append(None)
        w = self.win; w.popup(items + [('Copy', self.copy_any), ('Paste', self.paste_any), None] + w.agent_items(self) + [None] + w.dir_items(self) + [None] + w.new_items(self), e)
    def on_release(self, term, e):
        if e.button != 1 or not self.press: return False
        x, y, hit = self.press; self.press = None
        if abs(e.x - x) + abs(e.y - y) < 6: self.open_any(hit)
        return True

    # --- preview under the mouse
    def on_link(self, term, uri, box): self.link = uri
    def on_motion(self, term, e):
        if (e.x, e.y) == self.mouse: return False
        self.mouse = (e.x, e.y)
        if self.timer: GLib.source_remove(self.timer); self.timer = 0
        if self.conf['preview'] and not e.state & Gdk.ModifierType.BUTTON1_MASK: self.timer = GLib.timeout_add(250, self.on_rest, e.x_root, e.y_root)
        return False
    def on_rest(self, X, Y):
        "the mouse stands still"
        self.timer = 0; hit, _ = self.files_at(*self.mouse, self.link, True)
        if len(hit) != 1 or '://' in hit[0]: self.unhover()
        elif hit[0] != self.shown: self.preview(hit[0], X, Y)
        return False
    def unhover(self):
        if self.timer: GLib.source_remove(self.timer); self.timer = 0
        self.tip.hide(); self.shown = None; return False
    def preview(self, p, X, Y):
        self.unhover(); size = os.path.getsize(p); head = f'{os.path.basename(p)}   {size/1000:.1f} kB'; w = None
        if os.path.isdir(p): fs = sorted(os.listdir(p)); head = f'{p}   {len(fs)} items'; text = '\n'.join(f + '/' * os.path.isdir(os.path.join(p, f)) for f in fs[:30])
        elif not os.path.isfile(p): return
        elif (f := GdkPixbuf.Pixbuf.get_file_info(p))[0]:
            head += f'   {f[1]} x {f[2]}'; k = min(1, 520 / f[1], 420 / f[2])
            try: w = Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(p, max(1, int(f[1] * k)), max(1, int(f[2] * k)), True))
            except GLib.Error as e: text = f'broken image: {e.message}'
        else:
            with open(p, 'rb') as f: b = f.read(6000)
            text = 'binary file' if b'\0' in b else '\n'.join(l[:100] for l in b.decode('utf8', 'replace').expandtabs(4).split('\n')[:30])
        if not w: w = Gtk.Label(xalign=0, label=text); a = Pango.AttrList(); a.insert(Pango.attr_family_new('monospace')); w.set_attributes(a)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, border_width=6); v.add(Gtk.Label(xalign=0, label=head)); v.add(w)
        if self.tip.get_child(): self.tip.get_child().destroy()
        self.tip.add(v); v.show_all(); n = v.get_preferred_size()[1]; g = self.get_display().get_monitor_at_point(X, Y).get_geometry()
        y = Y + 18 if Y + 18 + n.height <= g.y + g.height else max(g.y, Y - 18 - n.height)       # below the mouse, or above it
        self.tip.resize(n.width, n.height); self.tip.move(int(max(g.x, min(X, g.x + g.width - n.width))), int(y)); self.tip.show(); self.shown = p

    # --- keys
    def on_key(self, term, e):
        self.unhover(); k = Gdk.keyval_name(Gdk.keyval_to_lower(e.keyval)); ctrl = e.state & Gdk.ModifierType.CONTROL_MASK; shift = e.state & Gdk.ModifierType.SHIFT_MASK
        if self.common(k): return True
        if shift and k in ('Return', 'KP_Enter'): term.feed_child(b'\n'); return True               # VTE sends the same for Enter and Shift+Enter
        if not ctrl or e.state & Gdk.ModifierType.MOD1_MASK: return False
        if k == 'c' and term.get_has_selection(): self.copy(); return True
        if k == 'v': self.paste(term.paste_clipboard, term.paste_text); return True
        return False
    def common(self, k):
        if k == 'F2': Recent(self)
        elif k == 'F4': on = not self.box.get_visible(); self.box.set_visible(on); (self.edit if on else self.term).grab_focus()
        return k in ('F2', 'F4')
    def copy(self): self.term.copy_clipboard_format(Vte.Format.TEXT); self.term.unselect_all()
    def copy_dir(self): Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(self.cwd, -1); self.say(f'copied {self.cwd}')
    def copy_any(self):
        b = self.edit.get_buffer()
        if self.box.get_visible() and b.get_has_selection(): b.copy_clipboard(Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD))
        elif self.term.get_has_selection(): self.copy()
        else: self.say('nothing is selected; while an agent runs, select with Shift+drag')
    def paste_any(self): self.paste_box() if self.box.get_visible() else self.paste(self.term.paste_clipboard, self.term.paste_text)
    def paste_box(self): b = self.edit.get_buffer(); self.paste(lambda: b.paste_clipboard(Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD), None, True), b.insert_at_cursor)
    def paste(self, text, path):
        "text as text; an image is saved and its path pasted"
        c = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        if c.wait_is_text_available() or not c.wait_is_image_available(): return text()
        os.makedirs(PASTED, exist_ok=True); p = f'{PASTED}/{time.strftime("%Y%m%d-%H%M%S")}.png'; c.wait_for_image().savev(p, 'png', [], [])
        path(p + ' '); self.say(f'image saved to {p}')
    KEYS = {'Up': b'\x1b[A', 'Down': b'\x1b[B', 'Return': b'\r', 'KP_Enter': b'\r', 'Tab': b'\t', 'ISO_Left_Tab': b'\x1b[Z'}
    def on_edit_key(self, view, e):
        "input box: Enter sends, Shift+Enter new line; keys which mean nothing in an empty box go to the agent, so its menus work without the mouse"
        k = Gdk.keyval_name(e.keyval); ctrl = e.state & Gdk.ModifierType.CONTROL_MASK; b = view.get_buffer(); empty = b.get_char_count() == 0
        if self.common(k): return True
        if k == 'Escape': self.term.feed_child(b'\x1b'); return True
        if ctrl and k.lower() == 'v': self.paste_box(); return True
        if ctrl and k.lower() == 'c' and not b.get_has_selection():
            if self.term.get_has_selection(): self.copy()
            elif empty: self.term.feed_child(b'\x03')
            return True
        if ctrl or e.state & Gdk.ModifierType.MOD1_MASK: return False
        if k in ('Page_Up', 'Page_Down') and empty: self.term.feed_child(b'\x1b[5~' if k == 'Page_Up' else b'\x1b[6~'); return True
        if empty and k in self.KEYS and not (k == 'Return' and e.state & Gdk.ModifierType.SHIFT_MASK): self.term.feed_child(self.KEYS[k]); return True
        if k in ('Return', 'KP_Enter') and not e.state & Gdk.ModifierType.SHIFT_MASK: self.send(b.get_text(*b.get_bounds(), True)); b.set_text(''); return True
        return False
    def send(self, s): self.sent = s; self.term.paste_text(s); GLib.timeout_add(200, lambda: self.term.feed_child(b'\r') and False)   # Enter separately, otherwise agents take it as a part of the pasted text

class Recent(Gtk.Window):
    "list of files, newest first; typing filters, Enter or double click opens"
    def __init__(self, app, files=None):
        super().__init__(title='Recent files', transient_for=app.win, modal=True); self.app = app; self.set_default_size(800, 450); full = True
        if files is None: files, full = scan(app.cwd); files.update(session_files(app.cwd))
        if not full: app.say(f'{app.cwd} is large: only a part of it was searched')
        self.store = Gtk.ListStore(str, str, str); now = time.time()
        for p in sorted(files, key=files.get, reverse=True)[:2000]:
            s = max(0, now - files[p]); age = f'{s:.0f} s' if s < 60 else f'{s/60:.0f} min' if s < 3600 else f'{s/3600:.0f} h' if s < 86400 else f'{s/86400:.0f} d'
            self.store.append([age, os.path.relpath(p, app.cwd) if p.startswith(app.cwd + '/') else p, p])
        self.find = Gtk.SearchEntry(); self.flt = self.store.filter_new(); self.flt.set_visible_func(lambda m, i, _: all(w in m[i][1].lower() for w in self.find.get_text().lower().split()))
        self.view = Gtk.TreeView(model=self.flt, headers_visible=False, enable_search=False)
        for i in (0, 1): self.view.append_column(Gtk.TreeViewColumn('', Gtk.CellRendererText(), text=i))
        self.find.connect('changed', lambda *_: (self.flt.refilter(), self.first())); self.view.connect('row-activated', lambda v, p, c: self.done(p)); self.connect('key-press-event', self.on_key)
        s = Gtk.ScrolledWindow(); s.add(self.view); v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); v.pack_start(self.find, False, False, 0); v.pack_start(s, True, True, 0); self.add(v)
        self.show_all(); self.find.grab_focus(); self.first(); app.recent = self
    def first(self):
        if len(self.flt): self.view.set_cursor(0)
    def done(self, path): self.app.open(self.flt[path][2]); self.destroy()
    def on_key(self, w, e):
        k = Gdk.keyval_name(e.keyval); cur = self.view.get_cursor()[0]
        if k == 'Escape': self.destroy(); return True
        if k in ('Return', 'KP_Enter') and cur: self.done(cur); return True
        if k in ('Up', 'Down') and cur: i = cur[0] + (1 if k == 'Down' else -1); self.view.set_cursor(min(max(i, 0), len(self.flt) - 1)); return True
        return False

class Handoff(Gtk.Window):
    "gives the last answer of an agent to another one, wrapped in a prompt. The text goes to the box of the other tab, the user sends it. Up/Down: prompt, Left/Right: to whom, Enter: go"
    def __init__(self, win, src):
        super().__init__(title='Hand over the last answer', transient_for=win, modal=True); self.win = win; self.src = src; self.set_default_size(900, 600); src.handoff = self
        if not src.agent: raise sessions.SessionError('no agent is running in this tab')
        self.logs = sessions.logs(src.agent, src.foreground(), src.cwd, src.since, src.sent)[:8]
        if not self.logs: raise sessions.SessionError(f'no saved session of {src.agent} found for {src.cwd}')
        self.prompts = prompts(); self.turn = None
        self.to = [t for t in win.tabs() if t.agent and t is not src] + sorted(AGENTS) + ['clipboard']
        self.which = Gtk.ComboBoxText(can_focus=False, no_show_all=True); self.head = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.lp = self.listbox(self.prompts); self.lt = self.listbox([t.name() + f'   (tab {win.book.page_num(t) + 1})' if isinstance(t, Tab) else t if t == 'clipboard' else f'new tab: {t}' for t in self.to])
        self.view = Gtk.TextView(editable=False, cursor_visible=False, can_focus=False, wrap_mode=Gtk.WrapMode.WORD_CHAR, left_margin=4, monospace=True); s = Gtk.ScrolledWindow(shadow_type=Gtk.ShadowType.IN); s.add(self.view)
        h = Gtk.Box(spacing=6, homogeneous=True)
        for title, w in (('Prompt   (Up, Down)', self.lp), ('To   (Left, Right)', self.lt)): f = Gtk.Frame(label=title); f.add(w); h.pack_start(f, True, True, 0)
        low = Gtk.Box(spacing=6); b = Gtk.Button(label='Edit prompts', can_focus=False); b.connect('clicked', lambda *_: (src.launch(PROMPTS), self.destroy())); low.pack_start(b, False, False, 0)
        low.pack_start(Gtk.Label(label='Enter: put into the box, nothing is sent yet    Esc: cancel'), False, False, 0); b = Gtk.Button(label='Hand over', can_focus=False); b.connect('clicked', lambda *_: self.go()); low.pack_end(b, False, False, 0)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, border_width=6); self.add(v)
        for w, grow in ((self.which, False), (self.head, False), (h, False), (s, True), (low, False)): v.pack_start(w, grow, grow, 0)
        for l in self.logs: self.which.append_text(self.describe(l))
        self.which.set_active(0); self.which.set_visible(len(self.logs) > 1); self.load(); self.which.connect('changed', lambda *_: self.load())
        names = list(self.prompts); back = src.origin in self.to; want = [i for i, n in enumerate(names) if ('(back)' in n) == back] or [0]
        to = src.origin if back else src.partner if src.partner in self.to else self.to[0]
        self.lp.select_row(self.lp.get_row_at_index(want[0])); self.lt.select_row(self.lt.get_row_at_index(self.to.index(to))); self.show_text()
        for l in (self.lp, self.lt): l.connect('row-selected', lambda *_: self.show_text())
        self.connect('key-press-event', self.on_key); self.show_all()
    def listbox(self, names):
        l = Gtk.ListBox(selection_mode=Gtk.SelectionMode.BROWSE)
        for n in names: l.add(Gtk.ListBoxRow(child=Gtk.Label(label=n, xalign=0, margin=3), can_focus=False))
        return l
    def describe(self, log): t = sessions.turns(self.src.agent, log); return time.strftime('%d.%m. %H:%M', time.localtime(os.path.getmtime(log))) + '   ' + (' '.join(t[-1].user.split())[:90] if t else 'empty')
    def load(self):
        "reads the chosen session"
        log = self.logs[self.which.get_active()]
        try: self.turn = sessions.last_answer(self.src.agent, log); state = '' if self.turn.final else '   NOT FINISHED, this is only its last message'
        except sessions.SessionError as e:
            if len(self.logs) == 1: raise
            self.turn = None; state = str(e)
        n = len(self.logs); self.head.set_text((f'{n} sessions are possible, check that this is the right one.   ' if n > 1 else '') + (f'{self.src.name()}: answer of {len(self.turn.answer)} characters to "{" ".join(self.turn.user.split())[:80]}"' if self.turn else '') + state); self.show_text()
    def text(self): return fill(self.prompts[list(self.prompts)[self.lp.get_selected_row().get_index()]], **{'from': self.src.agent, 'task': self.turn.user, 'answer': self.turn.answer})
    def show_text(self): self.view.get_buffer().set_text(self.text() if self.turn and self.lp.get_selected_row() else '')
    def go(self):
        if not self.turn: return
        s = self.text(); to = self.to[self.lt.get_selected_row().get_index()]; back = '(back)' in list(self.prompts)[self.lp.get_selected_row().get_index()]; src = self.src; self.destroy()
        if to == 'clipboard': Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(s, -1); return src.say(f'copied {len(s)} characters')
        if to in AGENTS: a = to; to = self.win.new_agent(a, src.cwd); to.say(f'the text waits in the box; send it with Enter when {a} is ready')
        src.partner = to; to.partner = src
        if not back:                                                     # sent for a review: the answer will go back here
            to.origin = src
            if src.origin is to: src.origin = None
        b = to.edit.get_buffer(); b.begin_user_action(); b.insert(b.get_end_iter(), ('\n\n' if b.get_char_count() else '') + s); b.end_user_action(); b.place_cursor(b.get_start_iter())
        if to.agent: to.box.set_visible(True)
        self.win.book.set_current_page(self.win.book.page_num(to)); GLib.idle_add(self.win.on_switch)
    def on_key(self, w, e):
        k = Gdk.keyval_name(e.keyval); step = {'Up': (self.lp, -1), 'Down': (self.lp, 1), 'Left': (self.lt, -1), 'Right': (self.lt, 1)}.get(k)
        if k == 'Escape': self.destroy()
        elif k in ('Return', 'KP_Enter'): self.go()
        elif step: l, d = step; l.select_row(l.get_row_at_index((l.get_selected_row().get_index() + d) % len(l.get_children())))
        else: return False
        return True

def main(a):
    if a[:1] in (['-h'], ['--help']): return print(__doc__)
    cwd = os.getcwd()
    if a[:1] == ['-C']: cwd = os.path.realpath(a[1]); a = a[2:]
    assert os.path.isdir(cwd), f'not a directory: {cwd}'
    App(cwd, a or [os.environ.get('SHELL', '/bin/bash')]); Gtk.main()

if __name__ == '__main__': main(sys.argv[1:])

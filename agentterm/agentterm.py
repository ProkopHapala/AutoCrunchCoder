#!/usr/bin/python3
"""agentterm: a terminal for one agent (claude, codex, agy) or a shell. Click opens the file under the mouse, resting on it shows a preview, F2 lists recent files, the box below is for writing long messages. See README.md.
usage: agentterm.py [-C directory] [command ...]"""
import os, re, sys, glob, json, socket, subprocess, time
from urllib.parse import unquote, urlsplit
import gi
gi.require_version('Gtk', '3.0'); gi.require_version('Vte', '2.91'); gi.require_version('GtkSource', '4')
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, GtkSource, Pango, Vte

SKIP = {'.git', 'node_modules', 'target', '__pycache__', '.venv', 'venv', '.cache'}
CH = r'[\w.@%+~/=\-]'                                                    # characters of a path
HOVER = r'(?:~|\.{1,2})?/?[\w.@%+=\-]+(?:/[\w.@%+=\-]+)*\.[A-Za-z]\w{0,7}(?::\d+)?|(?:~|\.{1,2})?/[\w.@%+=\-]+(?:/[\w.@%+=\-]+)*/?'  # only for underlining
PASTED = os.path.expanduser('~/.cache/agentterm'); CONFIG = os.path.expanduser('~/.config/agentterm.json')   # the switches
SHELLS = {'sh', 'bash', 'zsh', 'fish', 'dash'}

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

class App(Gtk.Window):
    def __init__(self, cwd, cmd):
        super().__init__(title=' '.join(cmd) + ' - ' + cwd); self.cwd = cwd; self.pid = None
        self.set_default_size(1000, 700); self.connect('destroy', Gtk.main_quit)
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
        self.info = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.START, label='F2: recent files    F4: input box    Shift+Enter: new line    Shift+drag: select')
        self.conf = {'click': True, 'preview': True, **(json.load(open(CONFIG)) if os.path.exists(CONFIG) else {})}
        low = Gtk.Box(); low.pack_start(self.info, True, True, 0)
        for k, l in (('click', 'open by click'), ('preview', 'preview')):
            c = Gtk.CheckButton(label=l, active=self.conf[k], can_focus=False); c.connect('toggled', self.on_switch, k); low.pack_start(c, False, False, 4)
        bar = Gtk.Scrollbar(orientation=Gtk.Orientation.VERTICAL, adjustment=t.get_vadjustment())
        h = Gtk.Box(); h.pack_start(t, True, True, 0); h.pack_start(bar, False, False, 0)
        self.edit = GtkSource.View(wrap_mode=Gtk.WrapMode.WORD_CHAR, left_margin=4, monospace=True); self.edit.connect('key-press-event', self.on_edit_key)   # GtkSource and not Gtk.TextView because it has undo
        self.box = Gtk.ScrolledWindow(min_content_height=90, shadow_type=Gtk.ShadowType.IN); self.box.add(self.edit)
        v = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL); v.pack1(h, True, False); v.pack2(self.box, False, False)
        o = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); o.pack_start(v, True, True, 0); o.pack_start(low, False, False, 0); self.add(o)
        t.spawn_async(Vte.PtyFlags.DEFAULT, cwd, cmd, None, GLib.SpawnFlags.SEARCH_PATH, None, None, -1, None, self.on_spawn)
        self.show_all(); agent = os.path.basename(cmd[0]) not in SHELLS; self.box.set_visible(agent); (self.edit if agent else t).grab_focus()

    def say(self, s): self.info.set_text(s)
    def on_switch(self, c, k): self.conf[k] = c.get_active(); self.unhover(); json.dump(self.conf, open(CONFIG, 'w'))
    def on_spawn(self, term, pid, err, *a):
        if err: self.say(f'cannot start: {err.message}')
        else: self.pid = pid
    def on_exit(self, term, status): Gtk.main_quit() if status == 0 else self.say(f'program ended with status {status}')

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
    def rows(self, r0, r1): return self.term.get_text_range(r0, 0, r1, self.term.get_column_count() - 1, None)[0]
    def top(self):
        "number of the first visible row; on the full-screen page of a program VTE counts from an offset which the scrollbar does not know"
        t = self.term; n = t.get_row_count(); seen = t.get_text(None, None)[0].rstrip(); v = int(t.get_vadjustment().get_value()); c = t.get_cursor_position()[1]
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
        self.unhover(); self.press = None; ctrl = e.state & Gdk.ModifierType.CONTROL_MASK
        if e.button != 1 or e.state & Gdk.ModifierType.SHIFT_MASK or not (ctrl or self.conf['click']): return False
        if e.type != Gdk.EventType.BUTTON_PRESS: return bool(ctrl)
        hit, what = self.files_at(e.x, e.y, term.hyperlink_check_event(e), not ctrl)
        if hit: self.press = (e.x, e.y, hit); return True                # opened on release; the agent does not see this click
        if ctrl: self.say(f'no such file: {what}')
        return bool(ctrl)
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
        if ctrl and k.lower() == 'v': self.paste(lambda: b.paste_clipboard(Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD), None, True), b.insert_at_cursor); return True
        if ctrl and k.lower() == 'c' and not b.get_has_selection():
            if self.term.get_has_selection(): self.copy()
            elif empty: self.term.feed_child(b'\x03')
            return True
        if ctrl or e.state & Gdk.ModifierType.MOD1_MASK: return False
        if k in ('Page_Up', 'Page_Down') and empty: self.term.feed_child(b'\x1b[5~' if k == 'Page_Up' else b'\x1b[6~'); return True
        if empty and k in self.KEYS and not (k == 'Return' and e.state & Gdk.ModifierType.SHIFT_MASK): self.term.feed_child(self.KEYS[k]); return True
        if k in ('Return', 'KP_Enter') and not e.state & Gdk.ModifierType.SHIFT_MASK: self.send(b.get_text(*b.get_bounds(), True)); b.set_text(''); return True
        return False
    def send(self, s): self.term.paste_text(s); GLib.timeout_add(200, lambda: self.term.feed_child(b'\r') and False)   # Enter separately, otherwise agents take it as a part of the pasted text

class Recent(Gtk.Window):
    "list of files, newest first; typing filters, Enter or double click opens"
    def __init__(self, app, files=None):
        super().__init__(title='Recent files', transient_for=app, modal=True); self.app = app; self.set_default_size(800, 450); full = True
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

def main(a):
    if a[:1] in (['-h'], ['--help']): return print(__doc__)
    cwd = os.getcwd()
    if a[:1] == ['-C']: cwd = os.path.realpath(a[1]); a = a[2:]
    assert os.path.isdir(cwd), f'not a directory: {cwd}'
    App(cwd, a or [os.environ.get('SHELL', '/bin/bash')]); Gtk.main()

if __name__ == '__main__': main(sys.argv[1:])

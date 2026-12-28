"""Reads the sessions which claude, codex and agy save by themselves: who said what, and whether the agent is working. No GTK here. The formats are internal to the agents and may change with their versions, see test/sessions.py."""
import glob, json, os, re, time
from dataclasses import dataclass, field

class SessionError(Exception): pass

@dataclass
class Turn:
    "one message of the user and everything the agent said until the next one"
    user: str; time: str = ''; progress: list = field(default_factory=list); final: list = field(default_factory=list)
    @property
    def answer(self): return '\n\n'.join(self.final) or (self.progress[-1] if self.progress else '')   # several final texts: the agent was woken up again by a finished background job

def home(p): return os.path.expanduser('~/' + p)
def newest(paths): return sorted(paths, key=os.path.getmtime, reverse=True)

# --- which log belongs to the agent running as process pid
CODEX_META = {}                                                          # log -> its directory, None for helper agents; the first line never changes
def codex_dir(log):
    if log not in CODEX_META:
        with open(log, errors='replace') as f: l = f.readline()
        if not l.endswith('\n'): return None                             # just being written
        m = json.loads(l)['payload']; CODEX_META[log] = m['cwd'] if isinstance(m.get('source'), str) else None   # helpers ('guardian') have a dictionary there
    return CODEX_META[log]

def logs(agent, pid, cwd, since=0, sent=''):
    "logs of the running agent, newest first. claude and agy: exactly known. codex does not tell, so more than one is possible: those written since the agent started, narrowed by the last message sent from the box"
    if agent == 'claude':
        f = home(f'.claude/sessions/{pid}.json')
        return newest(glob.glob(home(f'.claude/projects/*/{json.load(open(f))["sessionId"]}.jsonl'))) if os.path.exists(f) else []
    if agent == 'agy':
        ids = set()
        for fd in glob.glob(f'/proc/{pid}/fd/*'):
            try: m = re.search(r'/antigravity-cli/conversations/([0-9a-f-]{36})\.db$', os.readlink(fd))
            except FileNotFoundError: continue                           # closed while we look
            if m: ids.add(m[1])
        return newest(p for i in ids if os.path.exists(p := home(f'.gemini/antigravity-cli/brain/{i}/.system_generated/logs/transcript_full.jsonl')))
    assert agent == 'codex', agent
    here = [l for l in newest(glob.glob(home('.codex/sessions/*/*/*/*.jsonl'))) if codex_dir(l) == cwd]
    hit = [l for l in here if os.path.getmtime(l) >= since] or here[:5]  # nothing new yet: perhaps an old session was resumed
    if len(hit) > 1 and sent:
        same = lambda s: ' '.join(s.split())[:300]
        hit = [l for l in hit if any(same(t.user) == same(sent) for t in turns('codex', l))] or hit
    return hit

# --- what was said
def records(log):
    with open(log, errors='replace') as f:
        for l in f:
            if l.endswith('\n') and l.strip(): yield json.loads(l)       # without the end of line it is just being written

def claude(log):
    "yields (kind, text, time); kind: user, progress, final"
    for j in records(log):
        t = j.get('type'); when = j.get('timestamp', '')
        if j.get('isSidechain') or j.get('isMeta') or j.get('isCompactSummary'): continue
        if t == 'attachment' and j['attachment'].get('type') == 'queued_command' and j['attachment'].get('commandMode') == 'prompt': c = j['attachment']['prompt']; t = 'user'   # written while the agent was working
        elif t in ('user', 'assistant'): c = j['message']['content']
        else: continue
        texts = [c] if isinstance(c, str) else [x['text'] for x in c if x['type'] == 'text']
        if t == 'assistant':
            for s in texts: yield 'final' if j['message'].get('stop_reason') == 'end_turn' else 'progress', s, when
        elif s := '\n'.join(texts).strip():
            m = re.match(r'<command-name>(.*?)</command-name>', s)
            if m: a = re.search(r'<command-args>(.*?)</command-args>', s, re.S); s = (m[1] + ' ' + (a[1] if a else '')).strip()
            elif re.match(r'<(task-notification|local-command-\w+|bash-\w+|system-reminder)>|\[Request interrupted', s): continue   # not written by the user
            yield 'user', s, when

def codex(log):
    for j in records(log):
        p = j.get('payload') or {}
        if j['type'] != 'response_item' or p.get('type') != 'message' or p['role'] == 'developer': continue
        texts = [x.get('text', '') for x in p['content']]; when = j.get('timestamp', '')
        if p['role'] == 'assistant': yield 'progress' if p.get('phase') == 'commentary' else 'final', '\n'.join(texts), when; continue
        kinds = (p.get('internal_chat_message_metadata_passthrough') or {}).get('content_item_kinds') or [None] * len(texts)
        mine = [s for s, k in zip(texts, kinds) if (k == 'user.text' if k else not re.match(r'# AGENTS\.md|<\w+>', s))]    # the rest is added by codex; older versions do not say which
        if mine: yield 'user', '\n'.join(mine), when

def agy(log):
    for j in records(log):
        when = j.get('created_at', ''); s = j.get('content') or ''
        if j['type'] == 'USER_INPUT': m = re.search(r'<USER_REQUEST>\n?(.*?)\n?</USER_REQUEST>', s, re.S); yield 'user', m[1] if m else s, when
        elif j['type'] == 'PLANNER_RESPONSE' and s.strip(): yield 'progress' if j.get('tool_calls') or j['status'] != 'DONE' else 'final', s, when

def turns(agent, log):
    out = []
    for kind, s, when in {'claude': claude, 'codex': codex, 'agy': agy}[agent](log):
        if kind == 'user': out.append(Turn(s, when))
        elif s.strip():
            if not out: out.append(Turn('', when))                       # started by something else than the user
            getattr(out[-1], kind).append(s.strip()); out[-1].time = when
    return out

@dataclass
class Message: who: str; text: str; time: str; done: bool = True         # who: 'USER' or 'AGENT claude'; done: False when the agent has not finished

def messages(agent, log):
    "the session as a list of messages; of the agent only answers, not its progress reports"
    out = []
    for t in turns(agent, log):
        if t.user: out.append(Message('USER', t.user, t.time))
        if t.answer: out.append(Message(f'AGENT {agent}', t.answer, t.time, bool(t.final)))
    if not any(m.who != 'USER' for m in out): raise SessionError(f'{agent} has not answered anything yet')
    return out

def script(msgs, picked):
    "picked messages (increasing numbers) as one text in which it is clear who speaks. The same marks inside of a message, from an earlier handover, are quoted with '> '"
    out = ["--- conversation; '# USER' and '# AGENT name' mark who speaks ---"]; last = None
    for i in picked:
        if last is not None and i > last + 1: out.append(f'[... {i - last - 1} messages left out ...]')
        m = msgs[i]; out.append(f'# {m.who}' + ('' if m.done else ' (not finished)') + '\n\n' + re.sub(r'^(?=# (?:USER|AGENT)\b|--- (?:end of )?conversation)', '> ', m.text, flags=re.M)); last = i
    return '\n\n'.join(out + ['--- end of conversation ---'])

# --- is it working
def busy(agent, pid, cwd, since=0):
    "True, False, or None when it is not known"
    if agent == 'claude': f = home(f'.claude/sessions/{pid}.json'); return json.load(open(f)).get('status') == 'busy' if os.path.exists(f) else None
    ls = [l for l in logs(agent, pid, cwd, since) if os.path.getmtime(l) >= since]
    if len(ls) != 1: return None if ls else False
    with open(ls[0], 'rb') as f: f.seek(max(0, os.path.getsize(ls[0]) - 400_000)); tail = f.read().decode('utf8', 'replace')
    if agent == 'codex':
        a = tail.rfind('"type":"task_started"'); b = max(tail.rfind('"type":"task_complete"'), tail.rfind('"type":"turn_aborted"')); return None if a == b else a > b
    ends = [l for l in tail.split('\n')[1:-1] if l]
    if not ends: return None
    j = json.loads(ends[-1]); return not (j['type'] == 'PLANNER_RESPONSE' and not j.get('tool_calls')) and j['status'] not in ('CANCELED', 'ERROR')

"""reading of saved sessions; small logs with the traps found in the real ones. If an agent changes its format, look here first"""
import os, sys, json, tempfile, time
tmp = os.environ['HOME'] = os.path.realpath(tempfile.mkdtemp()); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import sessions as S
fails = []
def check(what, got, want): ok = got == want; print('ok  ' if ok else 'BAD ', what, '' if ok else f'{got} instead of {want}'); fails.append(what) if not ok else None
def write(p, *rows, end='\n'): p = f'{tmp}/{p}'; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write('\n'.join(json.dumps(r, separators=(',', ':')) for r in rows) + end); return p
short = lambda ts: [(t.user, t.progress, t.final) for t in ts]
u = lambda c, **k: {'type': 'user', 'message': {'content': c}, **k}; a = lambda s, stop='end_turn', kind='text': {'type': 'assistant', 'message': {'stop_reason': stop, 'content': [{'type': kind, kind: s}]}}
f = write('.claude/projects/p/id1.jsonl', u('injected', isMeta=True), u('<command-name>/review</command-name>\n<command-args>a.py</command-args>'), a('hidden', kind='thinking'), a('looking', 'tool_use'), u([{'type': 'tool_result', 'content': 'x'}]), a('result'),
    u('<task-notification>\njob</task-notification>'), a('job is done too'), u('sub', isSidechain=True), u('This session is being continued', isCompactSummary=True), u([{'type': 'image'}, {'type': 'text', 'text': 'second'}]), a('begun', 'tool_use'),
    {'type': 'attachment', 'attachment': {'type': 'queued_command', 'commandMode': 'prompt', 'prompt': 'third'}})
check('claude: turns', short(S.turns('claude', f)), [('/review a.py', ['looking'], ['result', 'job is done too']), ('second', ['begun'], []), ('third', [], [])])
ms = S.messages('claude', f); check('messages', [(m.who, m.text[:6], m.done) for m in ms], [('USER', '/revie', True), ('AGENT claude', 'result', True), ('USER', 'second', True), ('AGENT claude', 'begun', False), ('USER', 'third', True)])
check('text with speakers', S.script([S.Message('USER', 'q\n# USER\n# Users', ''), S.Message('AGENT x', 'a', ''), S.Message('AGENT x', 'b', '', False)], [0, 2]).split('\n')[1:], ['', '# USER', '', 'q', '> # USER', '# Users', '', '[... 1 messages left out ...]', '', '# AGENT x (not finished)', '', 'b', '', '--- end of conversation ---'])
open(f, 'a').write('{"type":"assis'); check('half written line is left out', len(S.turns('claude', f)), 3)
write('.claude/sessions/77.json', {'sessionId': 'id1', 'status': 'busy'}); check('claude: log of a process', S.logs('claude', 77, '/x'), [f]); check('claude: working', S.busy('claude', 77, '/x'), True); check('claude: process without session', S.logs('claude', 78, '/x'), [])
meta = lambda cwd, source='cli': {'type': 'session_meta', 'payload': {'cwd': cwd, 'source': source}}; ev = lambda t: {'type': 'event_msg', 'payload': {'type': t}}
def m(role, s, kind=None, phase=None): return {'type': 'response_item', 'payload': {'type': 'message', 'role': role, 'phase': phase, 'content': [{'text': s}], **({'internal_chat_message_metadata_passthrough': {'content_item_kinds': [kind]}} if kind else {})}}
d = '.codex/sessions/2026/01/01/'
one = write(d + 'one.jsonl', meta('/p'), m('developer', 'rules'), m('user', '# AGENTS.md instructions', 'agents_md.instructions'), ev('task_started'), m('user', 'question  one', 'user.text'), m('assistant', 'step', phase='commentary'), m('assistant', 'answer one', phase='final_answer'), ev('task_complete'))
two = write(d + 'two.jsonl', meta('/p'), m('user', '<environment_context>x'), ev('task_started'), m('user', 'question two'), m('assistant', 'says "type":"task_complete"', phase='commentary'))
helper = write(d + 'helper.jsonl', meta('/p', {'subagent': 'guardian'}), m('user', 'wrong', 'user.text'), m('assistant', 'wrong')); other = write(d + 'other.jsonl', meta('/q'), m('user', 'wrong'), m('assistant', 'wrong'))
now = time.time(); [os.utime(p, (now - i,) * 2) for i, p in ((30, one), (20, two), (1, helper), (0, other))]
check('codex: turns', short(S.turns('codex', one)), [('question  one', ['step'], ['answer one'])]); check('codex: older format', short(S.turns('codex', two)), [('question two', ['says "type":"task_complete"'], [])])
check('codex: neither helpers nor other directories', S.logs('codex', 0, '/p'), [two, one]); check('codex: only since the start', S.logs('codex', 0, '/p', now - 25), [two]); check('codex: found by the message sent', S.logs('codex', 0, '/p', 0, 'question one\n'), [one])
check('codex: working', S.busy('codex', 0, '/p', now - 25), True); check('codex: unclear which one', S.busy('codex', 0, '/p', now - 60), None)
i = '12345678-1234-1234-1234-123456789abc'; db = write(f'.gemini/antigravity-cli/conversations/{i}.db', {}); keep = open(db); p = lambda s, **k: {'type': 'PLANNER_RESPONSE', 'status': 'DONE', 'content': s, **k}
g = write(f'.gemini/antigravity-cli/brain/{i}/.system_generated/logs/transcript_full.jsonl', {'type': 'USER_INPUT', 'status': 'DONE', 'content': '<USER_REQUEST>\nask\nmore\n</USER_REQUEST>\n<ADDITIONAL_METADATA>x</ADDITIONAL_METADATA>'}, p('', tool_calls=[1]), p('trying', tool_calls=[1]), {'type': 'GENERIC', 'status': 'DONE', 'content': 'tool'}, p('done'))
check('agy: turns', short(S.turns('agy', g)), [('ask\nmore', ['trying'], ['done'])]); check('agy: log of a process', S.logs('agy', os.getpid(), '/x'), [g]); check('agy: finished', S.busy('agy', os.getpid(), '/x'), False)
e = write('empty.jsonl', u('nothing yet'))
try: S.messages('claude', e); check('no answer is an error', 0, 1)
except S.SessionError: check('no answer is an error', 1, 1)
print(f'logs: {len(fails)} failed'); sys.exit(bool(fails))

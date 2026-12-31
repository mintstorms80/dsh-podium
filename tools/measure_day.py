# Plain PASS/FAIL report of the DSH sessions STARTED since a moment. Usage: python3 measure_day.py [hours=24 | 'YYYY-MM-DD HH:MM']
# Limits: see docs/MEASUREMENTS.md. Prices are list prices for comparison; DeepSeek is not priced.
import collections, glob, json, os, re, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops it
import session_check
P = {'claude-opus-5-6': (4, 20, 8, .2), 'claude-opus-5-5': (4, 20, 8, .2), 'opus': (4, 20, 8, .2), 'claude-sonnet-5-6': (2, 10, 4, .1), 'claude-sonnet-5-5': (2, 10, 4, .1)}
KEYS = ('inputTokens', 'outputTokens', 'cacheWriteTokens', 'cacheReadTokens')


def measure(ev):
    r = dict(role='STRATEGIST', model=None, calls=0, usd=0, rew=0, first=None, out=0, tools=collections.Counter(), start=0, end=0)
    prev = 0
    for e in ev:
        d = e.get('data') or {}
        if e['type'] == 'session' and e.get('agentPreset'):
            r['role'] = e['agentPreset']  # a plain `standard` chat is not a strategist
        if e['type'] == 'agent-preset/selected':
            r['role'] = d.get('agentPreset') or r['role']
        if e['type'] == 'request/header' and d['header'].get('config'):
            r['model'] = r['model'] or d['header']['config'].get('model')
        if e['type'] == 'tool/call':
            r['tools'][d['name']] += 1
            if r['first'] is None and d['name'] in ('helper', 'card_engineer', 'worker', 'worker_claude'):
                r['first'] = prev
        if e['type'] == 'assistant/message' and isinstance(d.get('usage'), dict):
            u = [d['usage'].get(k) or 0 for k in KEYS]
            p = P.get(r['model'])
            r['usd'] += sum(a * b for a, b in zip(u, p)) / 1e6 if p else 0
            r['rew'] += u[2] > 30000 and u[3] < prev * .9
            prev = u[0] + u[2] + u[3]
            r['calls'] += 1
            r['start'] = r['start'] or e['time']
            r['end'] = e['time']
    return r


WAIT = {'job_output', 'job_kill', 'wait_agent', 'send_message', 'compress', 'acp_status'}


def commands(d):
    """Commands inside one tool call: a pwsh script counts its lines and ;/&& parts, any other tool is 1."""
    # shortcut: a rough text count, not a shell parser; a loop body counts once per written line.
    if d['name'] != 'pwsh':
        return 1
    try:
        s = json.loads(d.get('arguments') or '{}').get('command', '')
    except ValueError:
        return 1
    s = re.sub(r"<<-?\s*['\"]?(\w+)['\"]?(.*?)\n.*?^\1\b", r'\2', s, flags=re.S | re.M)  # heredoc body is data
    s = re.sub(r"(?<!-c )@(['\"])\r?\n.*?\n\1@", '', s, flags=re.S)  # here-string is data unless it is bash -c's script
    s = re.sub(r"-c @'|'@", '\n', s)
    s = re.sub(r"'[^'\n]*'|\"[^\"\n]*\"", 'q', s)
    skip = r'(unset|export|set -|cd |done\b|fi\b|\}|#|& q|\$bash\b)'
    return max(1, sum(1 for p in re.split(r'\n|;|&&', s) if p.strip() and not re.match(skip, p.strip())))


def batching(ev):
    """(messages with real tool calls, commands in them): waiting and housekeeping calls are not work"""
    msgs, calls, cur = 0, 0, []
    for e in ev + [{'type': 'assistant/message'}]:
        if e['type'] == 'assistant/message':
            msgs, calls, cur = msgs + bool(cur), calls + sum(cur), []
        elif e['type'] == 'tool/call' and e['data']['name'] not in WAIT:
            cur.append(commands(e['data']))
    return msgs, calls


_m, _c = {'type': 'assistant/message'}, lambda n: {'type': 'tool/call', 'data': {'name': n}}
assert batching([_m, _c('read'), _c('grep'), _m, _c('job_output'), _m, _c('pwsh')]) == (2, 3)
_sh = lambda s: commands({'name': 'pwsh', 'arguments': json.dumps({'command': s})})
assert _sh("git status; git log") == 2
assert _sh("& 'C:\\bash.exe' -c @'\nunset PYTHONPATH; cd x && ls\ngrep 'a;b' f\n'@") == 2
assert _sh("cat > f <<'EOF'\na\nb\nEOF\npython f") == 2
assert _sh("$s=@'\na\nb\n'@\n$s | python -") == 2


# the same commands as HEAVY in aw-card-guard.mjs; the marker on any other command changes nothing
HEAVY = re.compile(r"""aw\.py(?:\\?['"])?\s+(dry-run|card-lint|queue-check)\b|\bbash\s+tools/gate\.sh\b|\b(pnpm|npm|yarn)\s+(run\s+)?gate\b""")


def guard(ev):
    """(commands aw-card-guard refused, refusable commands let through by its `# aw-own:` escape)"""
    return (sum(1 for e in ev if e['type'] == 'tool/result' and 'aw-card-guard:' in json.dumps(e['data'].get('message'))),
            sum(1 for e in ev if e['type'] == 'tool/call' and e['data']['name'] == 'pwsh' and '# aw-own:' in (e['data'].get('arguments') or '')
                and HEAVY.search(e['data'].get('arguments') or '')))


assert guard([{'type': 'tool/result', 'data': {'message': {'content': 'Error: aw-card-guard: no'}}},
              {'type': 'tool/call', 'data': {'name': 'pwsh', 'arguments': '{"command": "bash tools/gate.sh active # aw-own: y"}'}},
              {'type': 'tool/call', 'data': {'name': 'pwsh', 'arguments': '{"command": "ls # aw-own: y"}'}}]) == (1, 1)
assert HEAVY.search(json.dumps({'command': "python3 'C:/p/aw.py\" card-lint x"}))


STARTS = ('helper', 'card_engineer', 'worker', 'worker_claude')


def empty_waits(ev):
    """(waits run before a start of the same message, waits aw-wait-guard refused)"""
    early, waited = 0, False
    for e in ev:
        if e['type'] == 'assistant/message':
            waited = False
        elif e['type'] == 'tool/call':
            if e['data']['name'] == 'wait_agent':
                waited = True
            elif waited and e['data']['name'] in STARTS:
                early, waited = early + 1, False
    return early, sum(1 for e in ev if e['type'] == 'tool/result' and 'aw-wait-guard:' in json.dumps(e['data'].get('message')))


assert empty_waits([_m, _c('wait_agent'), _c('helper'), _m, _c('helper'), _c('wait_agent')]) == (1, 0)


def full_starts(ev):
    """(card_engineer calls made on a full session without the Author's word, rewrites with nothing read = cache expired)"""
    use, late, cold, denied = [], {}, 0, set()
    for e in ev:
        d = e.get('data') or {}
        if e['type'] == 'assistant/message' and isinstance(d.get('usage'), dict):
            u = [d['usage'].get(k) or 0 for k in KEYS]
            cold += bool(use) and u[2] > 30000 and not u[3]
            use.append(u)
        elif e['type'] == 'tool/call' and d['name'] == 'card_engineer' and use:
            if session_check.judge(use)[2] == 'NEW' and 'aw-own:' not in (d.get('arguments') or ''):
                late[d.get('toolCallId') or d.get('callId') or d.get('id') or len(late)] = 1
        elif e['type'] == 'tool/result' and 'aw-session-guard:' in json.dumps(d.get('message')):
            denied.add(len(denied))
    return max(0, len(late) - len(denied)), cold


_u = lambda w, r: {'type': 'assistant/message', 'data': {'usage': {'cacheWriteTokens': w, 'cacheReadTokens': r}}}
_ce = {'type': 'tool/call', 'data': {'name': 'card_engineer'}}
assert full_starts([_u(50000, 0), _ce, _u(80000, 50000), _ce, _u(90000, 0)]) == (1, 1)


def line(ok, text):
    print('   %s %s' % ('PASS' if ok else 'FAIL', text))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    arg = sys.argv[1] if len(sys.argv) > 1 else '24'
    since = time.mktime(time.strptime(arg, '%Y-%m-%d %H:%M')) if '-' in arg else time.time() - float(arg) * 3600
    by = collections.defaultdict(list)
    for f in glob.glob(os.path.join(os.path.expanduser('~'), '.dsh', 'sessions', '*', '*', 'session.v4.jsonl.zstd')):
        if os.path.getmtime(f) < since:
            continue
        raw = subprocess.run(['zstd', '-dc', f], capture_output=True).stdout.decode('utf-8', 'replace')
        ev = []
        for x in raw.split('\n'):  # not splitlines(): U+2028 inside a message cuts a row
            try:
                ev.append(json.loads(x))
            except ValueError:
                pass
        r = measure(ev)
        if r['calls'] and r['start'] / 1000 >= since:
            r['batch'] = batching(ev)
            r['denied'], r['own'] = guard(ev)
            r['early'], r['refused'] = empty_waits(ev)
            r['late'], r['cold'] = full_starts(ev)
            r['web'] = sum(1 for e in ev if e['type'] == 'tool/result' and 'aw-web-guard:' in json.dumps(e['data'].get('message')))
            proj = re.sub(r'~([0-9A-F]{4})', lambda m: chr(int(m[1], 16)), os.path.basename(os.path.dirname(os.path.dirname(f))))
            name = proj.split('Desktop-')[-1].strip('-')
            by[name].append(r)
    print('DSH REPORT, sessions started after %s (now %s)' % (time.strftime('%d.%m %H:%M', time.localtime(since)), time.strftime('%d.%m %H:%M')))
    if not by:
        print('No sessions in this period.')
    hm = lambda t: time.strftime('%d.%m %H:%M', time.localtime(t / 1000))
    for proj, rs in sorted(by.items()):
        if max(r['calls'] for r in rs) < 10:
            continue  # trial sessions
        print('\n=== %s ===' % proj)
        for r in sorted((r for r in rs if r['role'] in ('STRATEGIST', 'aw-conductor') and r['calls'] >= 10), key=lambda r: r['start']):
            t = r['tools']
            print('STRATEGIST %s - %s, calls %d, list price $%.2f ($%.2f per call)' % (
                hm(r['start']), hm(r['end']), r['calls'], r['usd'], r['usd'] / r['calls']))
            line(r['rew'] <= 5, 'cache rewrites: %d (at most 5); after an expired cache: %d' % (r['rew'], r['cold']))
            line(not r['late'], 'new steps started in a full session: %d (0)' % r['late'])
            line(t['pwsh'] < 20, 'own shell calls: %d (under 20)' % t['pwsh'])
            if r['first'] is not None:
                line(r['first'] < 90000, 'context at the first child: %dK (under 90K)' % (r['first'] / 1000))
            own = 100 * (t['read'] + t['grep']) / r['calls']
            line(own < 70, 'own reads and greps per 100 calls: %.0f (under 70)' % own)
        ce = [r for r in rs if r['role'] == 'aw-card-engineer']
        if ce:
            print('CARD ENGINEER, sessions %d, list price $%.2f' % (len(ce), sum(r['usd'] for r in ce)))
            line(max(r['tools']['pwsh'] for r in ce) < 40, 'most shell calls in one session: %d (under 40)' % max(r['tools']['pwsh'] for r in ce))
            line(max(r['rew'] for r in ce) <= 3, 'most cache rewrites in one session: %d (at most 3)' % max(r['rew'] for r in ce))
            none = sum(1 for r in ce if not r['tools']['helper'])
            line(not none, 'sessions without any helper: %d of %d (0); refused by the guard: %d, run with aw-own: %d' % (
                none, len(ce), sum(r['denied'] for r in ce), sum(r['own'] for r in ce)))
        lead = [r for r in rs if r['role'] in ('STRATEGIST', 'aw-conductor', 'aw-card-engineer')]
        if lead:
            early = sum(r['early'] for r in lead)
            line(not early, 'wait before start: %d (0); empty waits refused: %d; web requests refused: %d' % (
                early, sum(r['refused'] for r in lead), sum(r['web'] for r in lead)))
        he = [r for r in rs if r['role'] == 'aw-helper']
        if he:
            per = sum(r['batch'][1] for r in he) / max(1, sum(r['batch'][0] for r in he))
            print('HELPERS, sessions %d' % len(he))
            line(per >= 5, 'commands per message (waits excluded): %.1f (at least 5)' % per)


if __name__ == '__main__':
    main()

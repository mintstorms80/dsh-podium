# Cost, cache rewrites and dead waits per DSH session. Usage: python3 measure_cost.py "YYYY-MM-DD HH:MM" ["YYYY-MM-DD HH:MM"]
# Prices USD/MTok (platform.claude.com pricing, read 2026-12-22): input, output, 1h cache write, cache read. DeepSeek is not priced here.
import collections, glob, json, os, re, subprocess, sys, time
P = {'claude-opus-5-6': (4, 20, 8, .2), 'claude-opus-5-5': (4, 20, 8, .2), 'opus': (4, 20, 8, .2), 'claude-sonnet-5-6': (2, 10, 4, .1), 'claude-sonnet-5-5': (2, 10, 4, .1)}
ms = lambda s: time.mktime(time.strptime(s, '%Y-%m-%d %H:%M')) * 1000
a = ms(sys.argv[1]); b = ms(sys.argv[2]) if len(sys.argv) > 2 else time.time() * 1000
hm = lambda t: time.strftime('%d %H:%M', time.localtime(t / 1000))
rows = []
for f in glob.glob(os.path.expanduser('~/.dsh/sessions/*/*/session.v4.jsonl.zstd')):
    if os.path.getmtime(f) * 1000 < a:
        continue
    raw = subprocess.run(['zstd', '-dc', os.path.abspath(f)], capture_output=True).stdout.decode('utf-8', 'replace')
    ev = [json.loads(l) for l in raw.split('\n') if l.strip()]  # not splitlines(): U+2028 inside a message cuts a row
    cfg = next((e['data']['header']['config'] for e in ev if e['type'] == 'request/header' and e['data']['header'].get('config')), {})
    role = next((e['data'].get('agentPreset') for e in ev if e['type'] == 'agent-preset/selected'), None) or 'STRATEGIST'
    proj = re.sub(r'~([0-9A-F]{4})', lambda m: chr(int(m[1], 16)), os.path.basename(os.path.dirname(os.path.dirname(f)))).split('Desktop-')[-1].strip('-')
    p = P.get(cfg.get('model')); usd = rew = rewusd = calls = dead = prev = 0; tools = collections.Counter(); wait = {}; T = []
    for e in ev:
        if not a <= e.get('time', 0) < b:
            continue
        u = e['data'].get('usage') if e['type'] == 'assistant/message' else None
        if isinstance(u, dict):
            calls += 1; T.append(e['time']); w = u.get('cacheWriteTokens') or 0
            if p:
                usd += ((u.get('inputTokens') or 0) * p[0] + (u.get('outputTokens') or 0) * p[1] + w * p[2] + (u.get('cacheReadTokens') or 0) * p[3]) / 1e6
                if w > 30000 and (u.get('cacheReadTokens') or 0) < prev * .9:  # cache lost; a big NEW text is not a rewrite
                    rew += 1; rewusd += w * p[2] / 1e6
            prev = (u.get('inputTokens') or 0) + w + (u.get('cacheReadTokens') or 0)
        if e['type'] == 'tool/call':
            n = e['data'].get('name'); tools[n] += 1
            if n == 'wait_agent':
                wait[e['data']['callId']] = e['time']
        if e['type'] == 'tool/result':
            t = wait.get(e['data']['message'].get('toolCallId'))
            if t and 'timedOut\\":true' in json.dumps(e['data']):
                dead += (e['time'] - t) / 60000
    if calls:
        rows.append((proj, T[0], role, cfg.get('model'), cfg.get('reasoningEffort'), calls, usd, rew, rewusd, tools, dead, hm(T[-1]), os.path.basename(os.path.dirname(f))[:16]))
for r in sorted(rows, key=lambda r: r[:2]):
    print('%s | %s-%s | %s | %s %s | %s | calls %d tools/call %.1f | $%.2f | rewrites>30K %d ($%.2f) | pwsh %d helper %d card_engineer %d | timed-out waits %.0f min' % (
        r[0], hm(r[1]), r[11], r[2], r[3], r[4], r[12], r[5], sum(r[9].values()) / r[5], r[6], r[7], r[8], r[9]['pwsh'], r[9]['helper'], r[9]['card_engineer'], r[10]))

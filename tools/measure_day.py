# Plain PASS/FAIL report of the DSH sessions of the last N hours. Usage: python3 measure_day.py [hours=24]
# Limits: docs/MEASUREMENTS.md. Prices are list prices for comparison; DeepSeek is not priced.
import collections, glob, json, os, re, subprocess, sys, time
P = {'claude-opus-5-6': (4, 20, 8, .2), 'claude-sonnet-5-6': (2, 10, 4, .1)}
KEYS = ('inputTokens', 'outputTokens', 'cacheWriteTokens', 'cacheReadTokens')


def measure(ev):
    r = dict(role='STRATEGIST', model=None, calls=0, usd=0, rew=0, first=None, out=0, tools=collections.Counter(), start=0, end=0)
    prev = 0
    for e in ev:
        d = e.get('data') or {}
        if e['type'] == 'agent-preset/selected':
            r['role'] = d.get('agentPreset') or r['role']
        if e['type'] == 'request/header' and d['header'].get('config'):
            r['model'] = r['model'] or d['header']['config'].get('model')
        if e['type'] == 'tool/call':
            r['tools'][d['name']] += 1
            if r['first'] is None and d['name'] in ('card_engineer', 'worker', 'worker_claude'):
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


def line(ok, text):
    print('   %s %s' % ('PASS' if ok else 'FAIL', text))


def main():
    hours = float(sys.argv[1]) if len(sys.argv) > 1 else 24
    since = time.time() - hours * 3600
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
        if r['calls'] and r['end'] / 1000 >= since:
            proj = re.sub(r'~([0-9A-F]{4})', lambda m: chr(int(m[1], 16)), os.path.basename(os.path.dirname(os.path.dirname(f))))
            by[proj.split('Desktop-')[-1].strip('-')].append(r)
    print('DSH REPORT, last %g hours (%s)' % (hours, time.strftime('%Y-%m-%d %H:%M')))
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
            line(r['rew'] <= 5, 'cache rewrites: %d (at most 5)' % r['rew'])
            line(t['pwsh'] < 20, 'own shell calls: %d (under 20)' % t['pwsh'])
            if r['first'] is not None:
                line(r['first'] < 90000, 'context at the first card engineer or worker: %dK (under 90K)' % (r['first'] / 1000))
            own = 100 * (t['read'] + t['grep']) / r['calls']
            line(own < 70, 'own reads and greps per 100 calls: %.0f (under 70)' % own)
        ce = [r for r in rs if r['role'] == 'aw-card-engineer']
        if ce:
            print('CARD ENGINEER, sessions %d, list price $%.2f' % (len(ce), sum(r['usd'] for r in ce)))
            line(max(r['tools']['pwsh'] for r in ce) < 40, 'most shell calls in one session: %d (under 40)' % max(r['tools']['pwsh'] for r in ce))
            line(max(r['rew'] for r in ce) <= 3, 'most cache rewrites in one session: %d (at most 3)' % max(r['rew'] for r in ce))
        he = [r for r in rs if r['role'] == 'aw-helper']
        if he:
            per = sum(sum(r['tools'].values()) for r in he) / sum(r['calls'] for r in he)
            print('HELPERS, sessions %d' % len(he))
            line(per >= 3, 'tools per call: %.1f (at least 3)' % per)


if __name__ == '__main__':
    main()

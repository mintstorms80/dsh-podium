# Should the strategist move to a new session? Usage: python3 session_check.py [session.v4.jsonl.zstd]
# No argument = the newest strategist session (session-*) of the current folder. Last line: SESSION KEEP | NEW | UNMEASURED.
# Limits come from a replay of real sessions (docs/MEASUREMENTS.md): with a short start a split at 120K costs the same as a fold (-1..+3%).
import glob, json, os, re, subprocess, sys
CTX, FOLDS = 120000, 3
P = {'claude-opus-5-6': (4, 20, 8, .2), 'claude-sonnet-5-6': (2, 10, 4, .1)}


def judge(use):
    """use = [(input, output, cacheWrite, cacheRead)] per model call -> (context now, folds, verdict)"""
    ctx = [u[0] + u[2] + u[3] for u in use]
    folds = sum(1 for i in range(1, len(use)) if ctx[i - 1] > 100000 and use[i][3] < ctx[i - 1] * .9)
    return ctx[-1], folds, 'NEW' if ctx[-1] >= CTX or folds >= FOLDS else 'KEEP'


def main():
    if len(sys.argv) > 1:
        f = sys.argv[1]
    else:
        enc = re.sub(r'[^A-Za-z0-9_.-]', lambda m: '~%04X' % ord(m[0]), re.sub(r'[\\\\/:]+', '-', os.getcwd()))
        fs = glob.glob(os.path.join(os.path.expanduser('~'), '.dsh', 'sessions', '--%s--' % enc, 'session-*', 'session.v4.jsonl.zstd'))
        if not fs:
            return print('SESSION UNMEASURED no DSH session for', os.getcwd())
        f = max(fs, key=os.path.getmtime)
    raw = subprocess.run(['zstd', '-dc', f], capture_output=True).stdout.decode('utf-8', 'replace')
    use, model = [], None
    for line in raw.split('\n'):  # not splitlines(): U+2028 inside a message would cut a row
        try:
            e = json.loads(line)
        except ValueError:
            continue  # the live file can end in a half-written row
        d = e.get('data') or {}
        if e.get('type') == 'request/header':
            model = model or (d['header'].get('config') or {}).get('model')
        if e.get('type') == 'assistant/message' and isinstance(d.get('usage'), dict):
            use.append([d['usage'].get(k) or 0 for k in ('inputTokens', 'outputTokens', 'cacheWriteTokens', 'cacheReadTokens')])
    if not use:
        return print('SESSION UNMEASURED no model calls in', f)
    ctx, folds, verdict = judge(use)
    p = P.get(model)
    usd = '$%.2f' % (sum(a * b for u in use for a, b in zip(u, p)) / 1e6) if p else 'UNMEASURED'
    print('%s calls %d list-price %s' % (os.path.basename(os.path.dirname(f))[:16], len(use), usd))
    print('SESSION %s context=%dK (limit %dK) folds=%d (limit %d)' % (verdict, ctx // 1000, CTX // 1000, folds, FOLDS))


assert judge([(0, 0, 50000, 0), (0, 0, 9000, 50000)]) == (59000, 0, 'KEEP')
assert judge([(0, 0, 119000, 0), (0, 0, 2000, 119000)]) == (121000, 0, 'NEW')
assert judge([(0, 0, 110000, 0), (0, 0, 40000, 32000)] * 3)[1:] == (3, 'NEW')
if __name__ == '__main__':
    main()

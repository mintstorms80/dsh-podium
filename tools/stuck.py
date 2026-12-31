# Which DSH children are working now, since when they are silent, and what command they wait on. Reads logs only.
# Usage: python3 stuck.py [hours of history=6]
import glob, json, os, subprocess, sys, time

# 20: 53 of 56 child silences over 10 min were normal waits, all under 20 (measured 2026-12-25)
QUIET_MIN, LONG_MIN = 20, 60


def look(ev, now):
    """None for the root session or a finished child, else (label, preset, total min, silent min, pending calls)."""
    head, label, open_turn, pending, last = {}, '', False, {}, 0
    for e in ev:
        t, d = e.get('type'), e.get('data') or {}
        last = e.get('time') or last
        if t == 'session':
            head = e
        elif t == 'subagent/descriptor':
            label = d.get('label', '')
        elif t == 'turn/start':
            open_turn = True
        elif t == 'turn/end':
            open_turn, pending = False, {}
        elif t == 'tool/call':
            pending[d.get('callId')] = (d.get('name'), d.get('arguments') or '', e.get('time') or last)
        elif t == 'tool/result':
            pending.pop(d.get('message', {}).get('toolCallId'), None)
    if head.get('origin') != 'subagent' or not open_turn:
        return None
    mins = lambda ms: (now * 1000 - ms) / 60000
    calls = []
    for name, args, at in pending.values():
        try:
            args = json.loads(args).get('command') or args
        except (ValueError, AttributeError):
            pass
        calls.append((name, ' '.join(args.split())[:160], mins(at)))
    return label, head.get('agentPreset', ''), mins(head.get('createdAt', last)), mins(last), calls


def verdict(total, silent):
    if silent >= QUIET_MIN:
        return 'SILENT %.0f min - probably stuck' % silent
    return 'working for over an hour' if total >= LONG_MIN else 'working'


_h = [{'type': 'session', 'origin': 'subagent', 'createdAt': 0, 'agentPreset': 'p'},
      {'type': 'turn/start', 'time': 1},
      {'type': 'tool/call', 'time': 60000, 'data': {'callId': 'a', 'name': 'pwsh', 'arguments': '{"command": "sleep  9"}'}}]
assert look(_h, 1200)[2:] == (20, 19, [('pwsh', 'sleep 9', 19)])
assert look(_h + [{'type': 'turn/end', 'time': 2}], 1200) is None
assert verdict(30, 25).startswith('SILENT') and verdict(20, 19) == 'working' and verdict(70, 1) == 'working for over an hour'


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    now = time.time()
    hours = float(sys.argv[1]) if len(sys.argv) > 1 else 6
    found = 0
    for f in glob.glob(os.path.join(os.path.expanduser('~'), '.dsh', 'sessions', '*', '*', 'session.v4.jsonl.zstd')):
        if now - os.path.getmtime(f) > hours * 3600:
            continue
        ev = []
        for x in subprocess.run(['zstd', '-dc', f], capture_output=True).stdout.decode('utf-8', 'replace').split('\n'):
            try:
                ev.append(json.loads(x))
            except ValueError:
                pass  # the last frame of a live log may be half written
        r = look(ev, now)
        if not r:
            continue
        found += 1
        label, preset, total, silent, calls = r
        project = os.path.basename(next((e.get('cwd', '') for e in ev if e.get('type') == 'session'), ''))
        print('\n%s | %s | %s\n   %s; started %.0f min ago, last sign %.0f min ago' % (
            project, preset, label, verdict(total, silent), total, silent))
        for name, command, age in calls:
            print('   waiting %.0f min: %s  %s' % (age, name, command))
    if not found:
        print('No running helper or worker (last %g h).' % hours)
    else:
        print('\nIf DSH is closed, the listed ones were interrupted and are not working.')


if __name__ == '__main__':
    main()

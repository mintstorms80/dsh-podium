# Measurements

One machine, one software project, 22 and 23 December 2026. Prices are list prices for comparison. Very small sample: treat it as a hint.

## Before the token rules

| Strategist session | Calls | Cost | Per call | Cache rewrites | Own shell calls |
|---|---|---|---|---|---|
| 22 Dec, folding at 50% of the window | 30 | $4.78 | $0.16 | 5 | 8 |
| 23 Dec, folding at 75% | 122 | $14.63 | $0.12 | 9 | 43 |

The work differed between days, so the drop per call is not only the threshold. Set `"compress": {"maxContextLimit": "75%"}` in `~/.config/billion-context/billion-context.json` if you use that plugin.

- A wait placed beside a start lost up to 60 minutes. After the rule "start, then wait alone": 0 minutes.
- The 23 December session read about 100K tokens in its first 4 minutes and spent $1.98 before the first child started.
- Helpers made 1.0 tool call per model call. DSH allows 10 parallel reads and 8 running children.

## Does splitting a long session save money?

Replay of the 23 December session; the model missed the real cost by 2.3%.

| 4 sessions instead of 1 | Cost |
|---|---|
| start reads 70K tokens | +16% |
| start reads 20K tokens | -1% |
| no split, 30% less text read | -17% |

The start decides, not the number of sessions.

## Still UNMEASURED

- the effect of the helper, cheap start and session-change rules in real DSH sessions
- the light helper in the desktop app: its first context was 54K tokens, about 32K is an estimate
- anything on another machine, another DSH version or macOS/Linux

## Limits used by `measure_day.py`

Strategist: at most 5 rewrites, under 20 own shell calls, under 90K context at the first child, under 70 own reads and greps per 100 calls. Card engineer, per session: under 40 shell calls, at most 3 rewrites, at least one helper. Helpers: at least 5 commands per message.

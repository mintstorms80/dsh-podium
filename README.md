# dsh-podium

**One DeepSeek Harness session that runs a whole team: a strong model plans and judges, a mid model writes exact task cards, a cheap model does the work and the searching.**

[Български](README.bg.md)

You open one session and type `go`. The strategist (the conductor) starts the others itself:

| Role | Default model | Does |
|---|---|---|
| Strategist (conductor) | Claude Opus, medium | plan, order, final verdict |
| Card engineer | Claude Sonnet, medium | byte-exact task cards, dry-runs |
| Worker | DeepSeek V4.1 Flash, max | executes the cards literally |
| Worker (Claude) | Claude Sonnet, low | the same, only for confidential text |
| Helper (up to 4 at once) | DeepSeek V4.1 Flash, high | runs checks, finds `file:line`, never decides |

The point is cost: the expensive models read as little as possible, the cheap one searches and measures for them.

> Unofficial community project. Not affiliated with DeepSeek, Anthropic or Nous Research. Early version, tested on one Windows 10 machine.

## What you need

- Windows 10 or 11, [Git for Windows](https://git-scm.com/download/win), Python 3.12+ with PyYAML (`python -m pip install pyyaml`), `zstd` on PATH (for the reports)
- DeepSeek Harness desktop app, closed while you install
- the DSH plugin [dsh-oh-my-claude](https://github.com/lcestou/dsh-oh-my-claude) with a Claude login, for the Claude roles
- a model route for DeepSeek on the Models page of DSH (default name `opencode-go`)
- a project with [AWKIT](https://github.com/mintstorms80/AWKIT) in it: the cards, gates and ledger that the roles work with
- optional: [billion-context](https://github.com/ranxianglei/billion-context), which folds long sessions

## Install

1. **Read [SECURITY.md](SECURITY.md).** The launcher turns the DSH sandbox off.
2. Quit DSH completely, also from the tray.
3. Double-click `INSTALL.cmd`. It copies tools and roles to `%USERPROFILE%\.dsh\aw-kit` and adds the skills you do not have. It deletes nothing and backs up what it replaces.
4. Optional: put your project path in `%USERPROFILE%\.dsh\aw-kit\podium.env`.
5. Drag your project folder onto `START_CONDUCTOR_DSH.cmd`, open a new session, type `go`.

`MEASURE.cmd` shows a PASS/FAIL report of the last 24 hours: price, cache rewrites, shell calls, tools per helper call.

## How it saves tokens

- **Helpers search.** The strategist asks "FIND where X is set" and reads only the lines that come back.
- **Light helper.** It carries only its own instructions and drops tools it never used.
- **Start, then wait.** Children start in one message, waiting is alone in the next. Beside each other, the wait can run first and sleep its whole timeout.
- **Session change.** After every accept `session_check.py` looks at the context. At 120K tokens or 3 folds the strategist writes a hand-off and reminds you to open a new session.
- **Cheap start.** A new session reads the hand-off, not the whole plan.

## Guards

A rule written only in a role text was ignored often enough, so four are enforced by refusing the call:

| Guard | Refuses |
|---|---|
| `aw-wait-guard` | `wait_agent` with no subagent running below the caller |
| `aw-web-guard` | web requests in the strategist's own shell; the helper does them |
| `aw-card-guard` | dry-run, card lint, queue check and full gate in the card engineer's own shell (escape: `# aw-own: <reason>`) |
| `aw-session-guard` | a new `card_engineer` in a full session (escape: the Author says to continue) |

The numbers behind this, and what is still unproven: [docs/MEASUREMENTS.md](docs/MEASUREMENTS.md).

## Settings: `podium.env`

| Key | Meaning |
|---|---|
| `AW_PROJECT` | project opened by a plain double-click |
| `AW_WORKER_ROUTE` | `provider/model` of worker and helpers |
| `AW_LOCAL_COMMIT` | `1` = local commit without asking after a green accept; never a push. Default `0` |
| `AW_SOULS` | `hermes` = take role texts from your Hermes profiles instead of `roles/` |

Claude models and efforts come from `tools/kit.env` of the project (`MODEL_PLAN`, `EFFORT_PLAN`, `MODEL_CARDS`, `EFFORT_DEFAULT`, `EFFORT_WORKER`).

## What is inside

| Path | What |
|---|---|
| `roles/` | the three role texts |
| `tools/sync_aw_presets.py` | builds the DSH presets; `--check` only reports drift |
| `tools/session_check.py`, `measure_day.py`, `measure_cost.py` | session limit, daily report, detailed cost |
| `tools/aw-*-guard.mjs` | rules the harness enforces (below) |
| `tools/stuck.py` | which child is silent and what it waits on |
| `skills/` | 7 skills for planning, card dry-runs, hand-off and DSH setup |
| | `plan-ambitious` can also call other planning skills; its own `selftest.py` fails when those are not installed |
| `tests/` | `python -m unittest discover -s tests` |

## Undo

Delete the block between `# >>> aw-kit-presets` and `# <<< aw-kit-presets` in `%USERPROFILE%\.dsh\cordis.patch.yml`, or put back one of the `.bak-awkit-*` copies beside it.

MIT. Sources: [NOTICE.md](NOTICE.md).

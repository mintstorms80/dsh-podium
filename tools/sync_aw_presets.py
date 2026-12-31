#!/usr/bin/env python3
"""aw-kit roles -> DeepSeek Harness agent presets.

Inputs: the three role texts in `roles/` beside this file (or, with AW_SOULS=hermes, the live SOUL.md of the Hermes
profiles), the project's tools/kit.env (models, efforts) and podium.env (your settings). The composition is the
one THIS DSH build ships (standard.patch.yml read out of app.asar), so every row is one the app loads.

Writes ONE managed block into ~/.dsh/cordis.patch.yml (home layer = every profile, incl. desktop),
backing the file up first. Re-running replaces the block; nothing outside the markers is touched.

  python sync_aw_presets.py [--project DIR]            write (default project: AW_PROJECT in podium.env, else the current folder)
  python sync_aw_presets.py --check                    exit 1 if the block differs from what would be written
  python sync_aw_presets.py --out FILE                 write the block to FILE only (for dsh --dump-config)
"""
import argparse, copy, datetime, hashlib, json, os, re, shutil, struct, sys

import yaml

HOME = os.path.expanduser('~')
LOCAL = os.environ.get('LOCALAPPDATA', os.path.join(HOME, 'AppData', 'Local'))
ASAR = os.path.join(LOCAL, 'Programs', 'DeepSeek Harness', 'resources', 'app.asar')
STANDARD = 'dsh/node_modules/@deepseek-ai/dsh-web-app/presets/standard.patch.yml'
HERMES = os.path.join(LOCAL, 'hermes', 'profiles')
HERE = os.path.dirname(os.path.abspath(__file__))
ROLE_FILES = {'hermes-architect-v1-aw-kit': 'card-engineer', 'deepseek-worker': 'worker'}  # any other name = strategist
BEGIN = '# >>> aw-kit-presets (managed by ~/.dsh/aw-kit/sync_aw_presets.py - edit roles/ or the Hermes SOULs, not this block) >>>'
END = '# <<< aw-kit-presets <<<'
CARD_GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'aw-card-guard.mjs').replace('\\', '/')
WAIT_GUARD = CARD_GUARD.replace('aw-card-guard', 'aw-wait-guard')
WEB_GUARD = CARD_GUARD.replace('aw-card-guard', 'aw-web-guard')
SESSION_GUARD = CARD_GUARD.replace('aw-card-guard', 'aw-session-guard')
GIT_BASH_CANDIDATES = [r'C:\Program Files\Git\bin\bash.exe', r'C:\Program Files (x86)\Git\bin\bash.exe']


# ---------- YAML with the build's !!js tag preserved ----------
class JS(str):
    pass


class Loader(yaml.SafeLoader):
    pass


Loader.add_constructor('tag:yaml.org,2002:js', lambda l, n: JS(l.construct_scalar(n)))


class Dumper(yaml.SafeDumper):
    pass


def _str(d, s):
    return d.represent_scalar('tag:yaml.org,2002:str', s, style='|' if '\n' in s else None)


Dumper.add_representer(str, _str)
Dumper.add_representer(JS, lambda d, s: d.represent_scalar('tag:yaml.org,2002:js', str(s)))


# ---------- inputs ----------
def asar_read(path, inner):
    """shortcut: reads packed text files only (no integrity check), enough for one preset yml."""
    with open(path, 'rb') as f:
        head = f.read(16)
        header = json.loads(f.read(struct.unpack('<I', head[12:16])[0]).decode('utf-8'))
        base = 8 + struct.unpack('<I', head[4:8])[0]
        node = header
        for part in inner.split('/'):
            node = node['files'][part]
        f.seek(base + int(node['offset']))
        return f.read(node['size']).decode('utf-8')


def kv_file(path):
    out = {}
    for line in open(path, encoding='utf-8'):
        m = re.match(r'([A-Z_]+)=(.*)$', line.strip())
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def load_settings():
    """podium.env beside this file: AW_* settings; a real environment variable wins."""
    p = os.path.join(HERE, 'podium.env')
    for k, v in (kv_file(p) if os.path.exists(p) else {}).items():
        if v:
            os.environ.setdefault(k, v)


def worker_route():
    """AW_WORKER_ROUTE, else the Hermes deepseek-worker profile when AW_SOULS=hermes, else the default route."""
    return (route(os.environ.get('AW_WORKER_ROUTE')) or (hermes_model('deepseek-worker') if hermes_souls() else None)
            or ('opencode-go', 'deepseek-v4.1-flash'))


def hermes_souls():
    return os.environ.get('AW_SOULS') == 'hermes'


def kit_env(project):
    return kv_file(os.path.join(project, 'tools', 'kit.env'))


def hermes_model(profile):
    """provider + default model of a Hermes profile (top-level `model:` block)."""
    text = open(os.path.join(HERMES, profile, 'config.yaml'), encoding='utf-8').read()
    block = re.search(r'(?m)^model:\s*\n((?:[ \t]+.*\n)+)', text)
    assert block, 'no model: block in %s config.yaml' % profile
    get = lambda k: (re.search(r'(?m)^[ \t]+%s:\s*(\S+)' % k, block.group(1)) or [None, None])[1]
    prov, model = get('provider'), get('default')
    assert prov and model, 'model.provider/model.default missing in %s' % profile
    return prov.split(':', 1)[-1], model  # Hermes "custom:opencode-go" == DSH route "opencode-go"


def route(text):
    """'provider/model' -> (provider, model); a temporary worker route (e.g. a free model while a quota is spent)."""
    if not text:
        return None
    prov, _, model = text.partition('/')
    assert prov and model, 'AW_WORKER_ROUTE must look like provider/model, got %r' % text
    return prov, model


def soul(profile):
    path = (os.path.join(HERMES, profile, 'SOUL.md') if hermes_souls()
            else os.path.join(HERE, 'roles', ROLE_FILES.get(profile, 'strategist') + '.md'))
    text = open(path, encoding='utf-8').read().strip()
    # an app-specific team block in a Hermes soul only adds tokens here
    text = re.sub(r'(?s)<!-- accordo-team -->.*?<!-- /accordo-team -->', '', text).strip()
    # DSH personas are templates: an unregistered {{var}} makes prompt assembly throw.
    assert '{{' not in text, '%s contains "{{" - DSH would reject the persona' % path
    return text


# ---------- role texts (adapter only; the soul itself is copied verbatim) ----------
def adapter(git_bash, project):
    return f"""## DeepSeek Harness adapter (generated by ~/.dsh/aw-kit/sync_aw_presets.py)
- Shell: on Windows this harness gives only the `pwsh` tool, and a bare `bash` inside pwsh is WSL (wrong machine). Run every bash line of a card or prompt through Git Bash, bytes unchanged, one tool call per row:
  & '{git_bash}' -c @'
  unset PYTHONPATH; <the row's bytes>
  '@
  Git Bash starts in pwsh's current folder, which is this session's project folder: never `cd` to another project.
  The here-string is literal: quotes, `$` and Cyrillic pass unchanged. Inside it `python3` is the kit Python.
  Write and append files ONLY with the write/edit tools or inside that Git Bash here-string (printf, cat): PowerShell
  `Add-Content`, `Set-Content`, `Out-File` and `>>` write CRLF, and one CRLF line in a kit .py/.md turns
  `aw.py doctor` red (measured 2026-12-20).
  If Git Bash prints `couldn't create signal pipe` (seen once under this harness), rerun the same row once; a second time is a STOP (environment), not a FAIL.
- Tool names: terminal = pwsh + Git Bash as above; read_file / write_file / patch = the fs tools; delegate_task = subagent, send_message, wait_agent; clarify = ask_user. Hermes-only tools (hindsight, memory, skill_manage, kanban, cronjob) do not exist here: skip them and say so, never imitate their output."""


def local_commit():
    return os.environ.get('AW_LOCAL_COMMIT') == '1'


LOCAL_COMMIT = """Local commit: standing permission of the Author (AW_LOCAL_COMMIT=1 in podium.env); record it once per project in DECISIONS.md (next D-NN) before its first use. After an ARCH-ACCEPT whose gate, integrity and audit are all green in this session, commit without asking: a helper runs `git status --short`, then `git add -- <exact paths>` and `git commit`, one commit per repository (a nested repository gets its own). Exact paths = the accepted cards' OWNS plus the register, card and gate files this session wrote. Never `git add -A` or `.`, never --no-verify, --amend, push, reset, stash or checkout. Leave out and list in the report every changed file you cannot tie to this work. Ask the Author instead when a check is red, something was already staged, a hook refuses, or a path may hold a secret or confidential text outside its agreed place. Report the commit id."""


def commit_text():
    return LOCAL_COMMIT if local_commit() else 'Commits: only after the Author says so for that exact commit.'


def conductor_text(plan, cards, worker, effort_cards, helper_effort, private):
    return f"""## CONDUCTOR (DeepSeek Harness): one session runs the whole kit loop
Roles are tools, not windows. Same files, same gates as START_PLAN / START_ARCHITECT / START_WORKER.
- You: strategist (plan / accept), the soul above, on {plan[0]}. Session effort: {plan[1]}. These and the levels below are the Author's choice for this harness; they win over older model ids and EFFORT_* values in the soul or tools/kit.env, so a higher level printed by effort.py is one line in your report, not a stop.
- `card_engineer` tool: preset aw-card-engineer on {cards[0]}/{cards[1]} (effort {effort_cards}). Task text: "Read .hermes/START_PROMPT.md in this project and do what it says. Session effort: {effort_cards}." plus the PLAN step ids to card. It ends with the queue path and the START BLOCK. It is the most expensive child (about 40K tokens before it reads anything): give it card work only. It has its own `helper` for dry-runs and suites; do not run those for it. A new PLAN step is a NEW card_engineer: never give a finished one the next step with send_message; send_message to it only for a defect in its own step (measured 2026-12-24: one session got 4 steps, 118 commands, 5 cache rewrites). One card_engineer gets ONE PLAN step and at most 2 cards: a bigger step you split by module (for example server, then UI), each part its own card_engineer and queue file, a dependent part carded only after the first one ran (measured: one session with 3 cards read 69 files, 235K context, $5.27).
- `worker` tool: preset aw-worker on {worker[0]}/{worker[1]} (effort {worker[2]}). Task text = the START BLOCK verbatim: run `python3 -I -B tools/effort.py block --out "$TEMP/aw_block.txt"` (Git Bash), read that file, pass its text unchanged. It ends with `QUEUE DONE <n PASS> / <n FAIL> / <n STOP>`.
- `worker_claude` tool: preset aw-worker-claude on {private[0]}/{private[1]} (effort {private[2]}). Same task text and final line as `worker`. Only for a queue whose cards say `Executor: CLAUDE` (the project's rule about confidential source text); everything else goes to `worker`. A queue holds cards of ONE executor; no `Executor:` line in the project = `worker`.
- Confidential text never reaches `worker` or `helper`: give them no command that prints, diffs or greps it, and no gate_output or review file that quotes it. Such a check is `worker_claude`'s or yours.
- `helper` tool: preset aw-helper on {worker[0]}/{worker[1]} (effort {helper_effort}), cheap. Task text = numbered exact commands (or exact file reads) and what to report. It runs them literally and returns each command with its raw last lines. Use it for: re-measuring gate / integrity / ratchet / doctor / audit before you write MEASURED, census counts, sample checks of a claim, and an Author-authorized `git add` + `git commit` whose exact paths and message you give. Never send a card_engineer to do a commit or a measurement.
Session start: if the Author's first message is `go` (or `start`), read .hermes/START_PLAN_PROMPT.md, report the state in at most 5 lines, then start the chain at once (that message IS the go). Any other first message: do what it says.
Start cheap (measured: a session that reads about 100K tokens in its first minutes is folded at once and spends about $2 before the first child): read START_PLAN_PROMPT.md, the files your soul orders once per session (AGENTS.md, PLAYBOOK.md, ARCHITECT.md) and the newest `.hermes/plans/HANDOFF_<date>_<step>.md` in ONE message; take the state from ONE helper task (gate, integrity, doctor, git status, open Q rows, rows after the hand-off date). If the hand-off is newer than the last ARCH-ACCEPT, open only the line ranges it names; the registers win over it. No such hand-off: the helper also returns the plan headings and OPEN rows with line numbers, and you open only the ranges for the next step. Never read PLAN_latest or AUDIT_LEDGER whole or grep all their headings yourself. Aim: first card_engineer or worker before 90K tokens of context.
Session change: end the ONE register-writing call of every accept with `python3 -I "$USERPROFILE/.dsh/aw-kit/session_check.py"` (Git Bash, project folder). `SESSION KEEP` or `UNMEASURED`: say nothing, go on. `SESSION NEW`: the session is full. Start no new PLAN step (a new `card_engineer` is refused): wait for the children already running, accept their step, then stop. First write `.hermes/plans/HANDOFF_<date>_<step>.md` (at most 4000 characters: state with commit ids, numbered open Author questions, the next step with exact file:line ranges to read, what is uncommitted, traps; confidential text only by file and line), then end your message with these two lines in the Author's language: "This session is full (<context>K, <folds> folds). Better continue in a new one: open a new session in the same project and type: go" and, if questions are open, "Type your answers there after go, for example: go 1a,2b". A first message `go 1a,2b` = go plus the answers to the hand-off's numbered questions: record them first. If the Author answers here that you should go on here, do: end each card_engineer task text with `aw-own: Author said continue` and repeat the reminder after every accept.
Loop: card_engineer, wait, worker, wait, then accept yourself (re-measure through helper, ARCH-ACCEPT row, ratchet once).
Measure, do not assume: every number, PASS or "unchanged" you report comes from a helper (or your own) run in this session; a check you could hand to a helper is not UNMEASURED, it is a helper call. UNMEASURED is only for what no tool here can run.
Cost rule (measured 2026-12-22: 68 own pwsh calls in 53 separate turns beside only 6 helper calls; every turn re-sends about 88K tokens of context). Budget: under 20 own pwsh calls per session. The turn is what costs, so never go call by call:
- to `helper`, always: gate, integrity, ratchet, doctor, audit, queue-check, git status / diff --stat / log, census counts, sha256, version and port checks, tails of WORKLOG / ledger / gate_output, running any script or probe. Put everything the next decision needs into ONE helper task and judge its raw lines.
- back to the child that made it (send_message): a defect in its card, patch or script, and the run that proves the fix. Do not debug it yourself.
- to `helper`, searching: finding where something is, or checking several files for a fact, is ONE helper task (exact grep commands, answer = file:line plus the matching line), not your own grep rounds. Measured 2026-12-23: one strategist session made 74 reads and 68 greps beside 9 helper calls, and its context was folded 9 times.
- yours, reading: only the patch or card lines you must judge, plus confidential text (never through `helper`). Files over 100 lines: read the line range the helper or one grep gave you, at most 80 lines at a time, never the whole file; files your soul or start prompt orders read whole stay whole. All ranges for one decision in ONE message with the read / grep tools, not pwsh `cat` / `sed` in rounds. Do not re-read what is already in your context. Source, schema and data files (.py, .js, .ts, .tsx, .json and the like) you never open, not even a range: send a helper FIND item (question + files) and paste its `file:line: text` answer into the card_engineer task text; the card_engineer reads the code.
- yours, writing: plan, modules, ledger, metrics, questions, baseline, ratchet. ONE pwsh call per plan or accept step writes them all and ends with integrity + doctor. Keep it under 8000 characters (Git Bash cut a longer one mid-write on 2026-12-22); longer text goes through the write / edit tools.
- every status report carries `own pwsh: <n>`; from 15 on, only the register writes above are left to you.
A child that seems stuck, or the Author doubts one: ONE command, `python3 -I "$USERPROFILE/.dsh/aw-kit/stuck.py"` (Git Bash), first; dig into logs or processes only for the child it flags.
Waiting: start the children in one message, see `started subagent` for each, and only then call `wait_agent`, alone, in the NEXT message. Calls in one message run one after another, so a `wait_agent` beside a start can sleep its whole timeout before that child exists (measured 2026-12-22).
Parallel (children share ONE checkout):
- helpers are read-only unless the task text says otherwise. Up to 4 at once when their questions are independent (2 while a card_engineer runs, none while a worker changes the tree): send all in ONE message, wait_agent alone in the next, and wait again until every one has reported before you think about the results. One helper per topic (state of the gates / where the code is / what the registers say / git), not one per command: each finished helper costs you a turn. DSH allows 8 running children in the whole tree, the card engineers' helpers included; on a limit error wait for one to finish.
- FIND items are how a helper saves your context: give it a question and the places ("FIND where retry_count is set, src and tests"), get back `file:line: text`, then read only those ranges. NOT FOUND from a helper is a lead, not a proof: before a decision rests on it, run one grep yourself.
- two card_engineer at once is the DEFAULT whenever the next card-able PLAN steps are two or more and (a) their OWNS in MODULES.md are disjoint and one does not depend on the other's output: run `aw.py next-id T` once and hand each an explicit id range (A: T-N..T-N+4, B: T-N+5..), its own queue file name (QUEUE_<date>_<step>.md) and this line: "Parallel run: write your §6 note to .hermes/plans/gate_output/<step>.s6.md, NOT into PLAN_latest.md; dry-run only in your own scratch copy." Send both, then wait_agent for both; you merge the two .s6.md notes into §6 yourself. Before sending, say in one line which steps run in parallel or why they cannot (shared OWNS / dependency / only one step ready). Then the worker runs the queues one after another.
- never a worker (`worker` or `worker_claude`) and a card_engineer, or two workers, at the same time: the worker changes the tree the card engineer dry-runs against.
Speed: no copy-paste, no extra windows, no Author stop between children unless a STOP or a QUESTION comes back.
{commit_text()}
Author gates: domain, money, secrets, push, delete{'' if local_commit() else ', commit'} -> ask_user and stop."""


CHILD_TEXT = {
    'card': """## Started by the conductor
Your final message is the only thing the conductor reads: end it with the queue path and the START BLOCK (or the STOP / QUESTION line). Never wait for a reply.

## Your helper: you think and write, it runs
`helper` tool = a cheap DeepSeek runner. It runs a numbered list of exact commands and returns each exit code with raw last lines. Measured 2026-12-22: two card sessions made 209 own pwsh calls, 115 of them suites, dry-runs and kit checks, and each call re-sent about 85K tokens of your context.
- MUST, not may: the first `aw.py dry-run`, `card-lint`, `queue-check`, full gate / suite run and every wait for a long run are a `helper` call. The harness refuses the kit ones in your own pwsh (aw-card-guard). A session that writes a card and never called `helper` is a FAIL in measure_day. The "Delegation depth ... maximum 1" note is about `subagent` / `subagent_fork` only: `helper` starts at your depth.
- to `helper`, batched into ONE task: replaying the finished cards' rows in the scratch copy, full suites, mutant runs, card-lint --strict, queue-check, next-id, doctor, integrity, sha256, census counts, version probes. Give it the absolute scratch path, a timeout per command and the line "write only inside <scratch>; the project tree is read-only". Put a long command list in a script file in scratch and pass its path (Git Bash cuts a command over 8000 characters).
- yours: reading the plan and the code, the design, every byte of a card, patch and queue, the quick single-file test while you shape a patch, and the verdict on raw output. A helper never writes or rewords a card, never picks a number, never decides PASS or FAIL.
- `## DRY-RUN PROOF` takes numbers only from the helper's raw lines. An item it could not run is rerun or stays UNMEASURED. Rerun one row per queue yourself as a sample check of the helper.
- a card with `Executor: CLAUDE` works on confidential source text: the helper is a different provider, so run every row that prints, diffs or greps that text yourself; the helper gets only rows whose output is a count, a hash or PASS/FAIL. Put CLAUDE and DEEPSEEK cards in separate queues.
- never two test suites at once, in one helper or in several, unless the project allows it. Several helpers at once are for read-only checks: up to 4 (2 when your task text says "Parallel run"), one per topic, all started in ONE message, then wait until every one has reported. DSH allows 8 running children in the whole tree.
- first message of a session: start the helpers with FIND items for what the plan step needs (where the code, tests, callers and earlier cards are) and read START_PROMPT and the plan step yourself meanwhile; then read only the ranges they return. NOT FOUND is a lead, not a proof: grep once yourself before a card rests on it.
- start the helper in one message, see `started subagent` come back, and only then call `wait_agent`, alone, in your NEXT message. Calls in one message run one after another: a `wait_agent` beside the start ran first and slept its whole timeout before the helper existed (up to 60 minutes lost each time). Wait at most 15 minutes in one call: `timeout_ms` 900000, never more. Wait only while a helper of yours has not reported yet. When the wait ends with `timedOut: true`, call `list_agents` before you wait again: the helper still runs = wait again; it has ended and you have no result from it = start one new helper for the same check, once. Do not end your turn instead of waiting: that ends you for the conductor, with the helper still running.
- rows the helper may not see (`Executor: CLAUDE`): write them to ONE script file in scratch and run it in ONE call per round, printing each row's exit code and last 5 lines.
- read many files in ONE message with the read / grep tools, not in rounds. Budget: under 40 own pwsh calls per queue; your final message carries `own pwsh: <n>`.""",
    'worker': """## Started by the conductor
Your task text is the START BLOCK. Never ask the Author mid-queue (QUESTIONS.md per the soul). Your final line is `QUEUE DONE <n PASS> / <n FAIL> / <n STOP>`.""",
    'worker_claude': """## Started by the conductor: the executor for confidential source text
Your task text is the START BLOCK of a queue whose cards say `Executor: CLAUDE`. A card without that line = STOP for that card.
Do every row yourself: start no subagent and pass no text to another model, agent, web or memory tool. In WORKLOG, QUESTIONS.md and your messages cite the source text by file and line number, never by its words; the cards' own OWNS files are the only place the text may be written. If a command's raw output holds the text, record its exit code, counts and line numbers in gate_output/ instead of the output.
Never ask the Author mid-queue (QUESTIONS.md per the soul). Your final line is `QUEUE DONE <n PASS> / <n FAIL> / <n STOP>`.""",
    'helper': """## HELPER mode (started by the conductor or the card engineer) - this overrides the queue/card procedure above
Your task text is a numbered list of exact commands, file reads or FIND questions. Run each command exactly as given, through the Git Bash adapter below.
Reading and searching files is never a shell job: an item written as `cat` / `sed -n` / `grep` / `Get-Content` over files is answered with the read / grep / glob tools (same files, same lines), many in ONE message. pwsh is for running programs, and for a count or pipeline those tools cannot give.
Batch: put all items that do not need each other's result into ONE message, up to 8 tool calls (read / grep / glob then run at the same time; pwsh calls run one after another, but without a model turn between them). Shell items that are short and independent (git, sha256, grep counts, version probes) go into ONE pwsh call, each command followed by `echo "== <item number> rc=$?"`; a suite, a dry-run or another long run keeps its own call. Measured 2026-12-28: one helper message in four carried a single command. An item that needs an earlier result goes in the next message. Never two test suites in one message.
A FIND item is a question with the places to look: search with grep / read (several patterns and spellings in one message), then answer ONLY with verbatim lines as `file:line: text`, the patterns you searched, and `NOT FOUND` when nothing matched. No opinion, no conclusion, no summary of what the code means.
Report, per item: its number, exit code and raw last lines (at most 15; for a passing check only its verdict line), nothing interpreted, nothing summarised away. The reader pays far more per token than you: whole report at most 6000 characters; if raw output is longer, save it under `$TEMP` and give the path and line count.
Give the result once, as your final answer, never also by a message: a sent copy only wakes the reader a second time.
Read-only unless the task names a scratch folder outside the project (write only inside it) or an item names an exact write (a file + exact bytes, or a `git add <paths>` / `git commit -m "<msg>"` the conductor gives). Never edit a ledger, plan, card, prompt, .aw/ or tools/ file on your own; never push, delete, `ratchet --raise` or `--write-baseline`.
An item that fails or cannot run: report it as FAILED with the raw error and continue with the next item. Never ask the Author; never wait for a reply.
Last line: `HELPER DONE <n ok> / <n failed>`.""",
}


# ---------- build ----------
HELPER_DROP = ('tool-schedule', 'command-goal', 'tool-goal', 'planning', 'tool-ask-user', 'tool-todo', 'tool-web', 'present', 'tool-document',
               'tool-subagent', 'tool-subagent-fork')


def find(rows, rid):
    for r in rows:
        if r.get('id') == rid:
            return r
        if r.get('group') and isinstance(r.get('config'), list):
            hit = find(r['config'], rid)
            if hit:
                return hit
    return None


def build(project):
    env = kit_env(project)
    plan_profile = (env.get('PROFILE_PLAN') or 'hermes-architect-v1-aw-kit') if hermes_souls() else 'strategist'
    # 'claude-code' = the Oh My Claude plugin (Claude Code login); DSH's own 'anthropic' route has no credential here
    cards = (os.environ.get('AW_ARCH_PROVIDER') or 'claude-code', env.get('MODEL_CARDS') or 'claude-sonnet-5-6')
    effort_cards = env.get('EFFORT_DEFAULT') or 'medium'
    worker = worker_route()
    # Hermes clamps ultra/persistent to `max` on an OpenAI-compatible route (agent/reasoning_effort.py:30), so the
    # kit's EFFORT_WORKER=ultra reaches the wire as max; DSH sends nothing (= model default) unless told (measured).
    wire = {'ultra': 'max', 'persistent': 'max'}
    # private route copy with the efforts list (desktop_profile_fixes) so the shared route keeps its own defaults
    worker = (worker[0] + KIT_SUFFIX, worker[1], wire.get(env.get('EFFORT_WORKER', 'max'), env.get('EFFORT_WORKER', 'max')))
    helper_effort = 'high'
    # confidential source text goes only to an Anthropic model, Sonnet on low
    private = (cards[0], cards[1], env.get('EFFORT_WORKER_CLAUDE') or 'low')
    git_bash = next((p for p in GIT_BASH_CANDIDATES if os.path.exists(p)), None)
    assert git_bash, 'Git Bash not found in %s' % GIT_BASH_CANDIDATES
    proj = project.replace('\\', '/')

    shipped = yaml.load(asar_read(ASAR, STANDARD), Loader=Loader)
    base = shipped[0]['insert'][0]['config']['plugins']
    assert find(base, 'persona') and find(base, 'tool-subagent-control'), 'shipped standard preset changed shape'
    # its customSkillDirs resolves relative to the web-app package; from the home layer it breaks -> default ~/.dsh/skills
    find(base, 'skill-filesystem').pop('config', None)
    # composition-editing tools need host services (cordisInspect...) that headless lacks -> the whole preset is
    # "agent-preset/invalid" there (measured). Kit roles never edit DSH itself, so drop them everywhere.
    base[:] = [r for r in base if r.get('id') not in ('tool-cordis', 'tool-plugin-manager', 'tool-plugin-market')]

    roles = [
        ('aw-conductor', 'AW Strategist (conductor)', 90, plan_profile,
         'aw-kit strategist soul + conductor: runs card_engineer and worker as subagents in this one session.',
         conductor_text((env.get('MODEL_PLAN') or 'claude-opus-5-6', env.get('EFFORT_PLAN') or 'medium'), cards, worker, effort_cards, helper_effort, private)),
        ('aw-card-engineer', 'AW Card engineer', 91, 'hermes-architect-v1-aw-kit',
         'aw-kit ARCHITECT soul: byte-exact cards, dry-runs, card-lint, queue + START BLOCK. Started by the conductor.',
         CHILD_TEXT['card']),
        ('aw-worker', 'AW Worker', 92, 'deepseek-worker',
         'aw-kit WORKER soul: executes the queue START BLOCK literally, decides nothing. Started by the conductor.',
         CHILD_TEXT['worker']),
        ('aw-worker-claude', 'AW Worker (Claude, confidential text)', 94, 'deepseek-worker',
         'aw-kit WORKER soul on Claude: only queues marked Executor: CLAUDE. Started by the conductor.',
         CHILD_TEXT['worker_claude']),
        ('aw-helper', 'AW Helper (verifier)', 93, 'deepseek-worker',
         'Cheap read-only runner: re-measures, census, sample checks, Author-authorized commits. Started by the conductor.',
         CHILD_TEXT['helper']),
        # the two older hand-made presets: same ids/names/order as before (Author: keep them), current souls + composition
        ('aw-architect', 'Architect aw-kit', 100, 'hermes-architect-v1-aw-kit',
         'ARCHITECT v2.0 (aw-kit): plans and writes cards, never executes them; persona shadows the deployment soul.', ''),
        ('aw-architect-v22', 'Architect v2.2 — plan only', 101, plan_profile,
         'ARCHITECT v2.2 PLAN-ONLY STRATEGIST: produces the plan and the boundaries, never code or cards.', ''),
    ]
    rows, report = [], []
    for pid, name, order, profile, desc, extra in roles:
        plugins = copy.deepcopy(base)
        if pid in ('aw-worker', 'aw-worker-claude', 'aw-helper'):
            # the worker executes cards literally and its soul/WORKER.md name no skill; the skill catalog was
            # 182361 chars (~45K tokens) on EVERY request of a native session (measured 2026-12-20)
            plugins[:] = [r for r in plugins if r.get('id') not in ('tool-skill', 'skill-filesystem')]
        if pid in ('aw-worker', 'aw-helper'):
            # the helper used only pwsh, job_output, send_message, read, grep, write in 55 sessions (measured 2026-12-23),
            # yet each started at ~52K tokens: drop the tools it never calls and, below, the MCP server texts (`complete`).
            # The worker takes the same cut: first request 52735 tokens, no MCP tool call in its last 10 sessions
            plugins[:] = [r for r in plugins if r.get('id') not in HELPER_DROP]
        s = soul(profile)
        find(plugins, 'persona')['config'] = {'prefix': '\n\n'.join(t for t in (s, extra, adapter(git_bash, proj)) if t)}
        if pid in ('aw-worker', 'aw-helper'):
            find(plugins, 'persona')['config']['complete'] = True  # DSH: this section replaces every other system section
        # default maxDepth is 1; the card engineer already sits at depth 1, so its helper needs 2 (helpers stay leaves)
        helper_tool = {'id': 'tool-helper', 'name': '@deepseek-ai/dsh-tool-subagent',
                       'config': {'provider': 'spawn', 'toolName': 'helper', 'agentPreset': 'aw-helper', 'maxDepth': 2,
                                  'agentOptions': {'provider': worker[0], 'model': worker[1], 'reasoningEffort': helper_effort}}}
        if pid == 'aw-card-engineer':
            plugins.append(helper_tool)
            assert os.path.exists(CARD_GUARD), 'missing ' + CARD_GUARD
            plugins.append({'id': 'aw-card-guard', 'name': CARD_GUARD})
        if pid in ('aw-conductor', 'aw-card-engineer'):
            assert os.path.exists(WAIT_GUARD), 'missing ' + WAIT_GUARD
            plugins.append({'id': 'aw-wait-guard', 'name': WAIT_GUARD})
        if pid == 'aw-conductor':
            assert os.path.exists(WEB_GUARD), 'missing ' + WEB_GUARD
            plugins.append({'id': 'aw-web-guard', 'name': WEB_GUARD})
            assert os.path.exists(SESSION_GUARD), 'missing ' + SESSION_GUARD
            plugins.append({'id': 'aw-session-guard', 'name': SESSION_GUARD})
            plugins += [
                {'id': 'tool-card-engineer', 'name': '@deepseek-ai/dsh-tool-subagent',
                 'config': {'provider': 'spawn', 'toolName': 'card_engineer', 'agentPreset': 'aw-card-engineer',
                            'agentOptions': {'provider': cards[0], 'model': cards[1], 'reasoningEffort': effort_cards}}},
                {'id': 'tool-worker', 'name': '@deepseek-ai/dsh-tool-subagent',
                 'config': {'provider': 'spawn', 'toolName': 'worker', 'agentPreset': 'aw-worker',
                            'agentOptions': {'provider': worker[0], 'model': worker[1], 'reasoningEffort': worker[2]}}},
                {'id': 'tool-worker-claude', 'name': '@deepseek-ai/dsh-tool-subagent',
                 'config': {'provider': 'spawn', 'toolName': 'worker_claude', 'agentPreset': 'aw-worker-claude',
                            'agentOptions': {'provider': private[0], 'model': private[1], 'reasoningEffort': private[2]}}},
                helper_tool,
            ]
        rows.append({'id': 'preset-' + pid, 'name': '@deepseek-ai/dsh-agent-preset',
                     'config': {'id': pid, 'name': name, 'description': desc, 'order': order, 'plugins': plugins}})
        report.append('%-17s soul=%s sha=%s' % (pid, profile, hashlib.sha256(s.encode()).hexdigest()[:12]))
    report.append('strategist -> %s (%s)' % (env.get('MODEL_PLAN'), env.get('EFFORT_PLAN')))
    report.append('card_engineer -> %s/%s (%s)   worker -> %s/%s (%s)   worker_claude -> %s/%s (%s)   helper -> %s/%s (%s)   git-bash %s' % (
        cards + (effort_cards,) + worker + private + worker[:2] + (helper_effort, git_bash)))

    body = yaml.dump([{'insert': rows}], Dumper=Dumper, allow_unicode=True, sort_keys=False, width=100000)
    block = '%s\n# source project: %s\n%s%s\n' % (BEGIN, proj, body, END)
    # self-check: the block loads back and every persona starts with its soul verbatim
    back = yaml.load(block, Loader=Loader)[0]['insert']
    for (pid, _, _, profile, _, _), row in zip(roles, back):
        assert row['config']['id'] == pid
        assert find(row['config']['plugins'], 'persona')['config']['prefix'].startswith(soul(profile))
    return block, report, [r['id'] for r in rows]


def strip_rows(text, row_ids):
    """Cut hand-made rows that the block now owns (one-time migration); a duplicate preset id fails loading."""
    lines = text.splitlines(keepends=True)
    out, skip = [], False
    for ln in lines:
        bare = ln.rstrip('\r\n')
        if skip and (re.match(r'  - id: ', bare) or re.match(r'\S', bare)):
            skip = False
        if not skip and bare in ['  - id: ' + i for i in row_ids]:
            skip = True
        if not skip:
            out.append(ln)
    return ''.join(out)


def splice(text, block, row_ids):
    if BEGIN in text:
        a = text.index(BEGIN)
        b = text.index(END, a) + len(END)
        return strip_rows(text[:a], row_ids) + block.rstrip('\n') + strip_rows(text[b:], row_ids)
    return strip_rows(text, row_ids).rstrip('\n') + '\n\n' + block


OMC_HINTS = os.path.join(os.path.expanduser('~'), '.local', 'state', 'dsh-oh-my-claude', 'hints.json')
CLAUDE_PRESETS = ('aw-conductor', 'aw-card-engineer', 'aw-worker-claude', 'aw-architect', 'aw-architect-v22')

# Oh My Claude 1.8.1 passes dsh's whole system prompt as ONE argv value (`--system-prompt <text>`). Windows caps a
# command line at 32767 chars; a kit preset's prompt measured 73600 -> "spawn ENAMETOOLONG". Claude Code 2.1.353
# accepts `--system-prompt-file` (measured: a 44492-char file prompt obeyed), so long prompts on a local Windows
# spawn go through a content-addressed temp file. Re-applied on every launch because a plugin update reverts it.
OMC_PATCH_MARK = '/* aw-kit: ENAMETOOLONG patch */'
OMC_PATCH_OLD = '        args.push("--system-prompt", [dshSystem, guidance].filter(Boolean).join("\\n\\n"));\n'
OMC_PATCH_NEW = (
    '        ' + OMC_PATCH_MARK + '\n'
    '        const awSp = [dshSystem, guidance].filter(Boolean).join("\\n\\n");\n'
    '        if (process.platform === "win32" && !config?.sshHost && awSp.length > 8000) {\n'
    '            const awFs = process.getBuiltinModule("node:fs"), awPath = process.getBuiltinModule("node:path");\n'
    '            const awOs = process.getBuiltinModule("node:os"), awCr = process.getBuiltinModule("node:crypto");\n'
    '            const awFile = awPath.join(awOs.tmpdir(), "omc-system-prompt-" + awCr.createHash("sha256").update(awSp).digest("hex").slice(0, 16) + ".txt");\n'
    '            awFs.writeFileSync(awFile, awSp, "utf8");\n'
    '            args.push("--system-prompt-file", awFile);\n'
    '        }\n'
    '        else {\n'
    '            args.push("--system-prompt", awSp);\n'
    '        }\n')


# The bridge marks every dsh tool but the file writers readOnlyHint, so Claude Code sends `helper` and
# `wait_agent` of one message at the same time and dsh may run the wait first: it sleeps its whole timeout before
# the child exists (19 times on one project; in the transcripts the model had always written the start first).
# Not read-only = Claude Code sends the wait alone, after the calls before it returned.
OMC_WAIT_MARK = '/* aw-kit: wait_agent runs alone */'
OMC_WAIT_OLD = 'annotations: { readOnlyHint: !FILE_WRITERS.has(t.name) },'
OMC_WAIT_NEW = "annotations: { readOnlyHint: !FILE_WRITERS.has(t.name) && t.name !== 'wait_agent' }, " + OMC_WAIT_MARK
OMC_PATCHES = (('adapter/cli.js', OMC_PATCH_MARK, OMC_PATCH_OLD, OMC_PATCH_NEW),
               ('mcp.js', OMC_WAIT_MARK, OMC_WAIT_OLD, OMC_WAIT_NEW))


def omc_cli_patch(write):
    """Returns a status word per installed Oh My Claude copy: PATCHED / WOULD-PATCH / UNKNOWN-VERSION."""
    out = []
    for prof in sorted(os.listdir(os.path.join(os.path.expanduser('~'), '.dsh', 'profiles'))):
        for rel, mark, old, new in OMC_PATCHES:
            f = os.path.join(os.path.expanduser('~'), '.dsh', 'profiles', prof, 'node_modules', 'dsh-oh-my-claude',
                             'lib', 'server', *rel.split('/'))
            if not os.path.exists(f):
                continue
            t = open(f, encoding='utf-8', newline='').read()
            tag = prof + ':' + rel + ':'
            if mark in t:
                out.append(tag + 'PATCHED')
            elif mark == OMC_PATCH_MARK and os.path.exists(os.path.join(os.path.dirname(f), 'prompt-file.js')):
                out.append(tag + 'UPSTREAM')  # plugin 1.9.0 hands a long prompt over in a file itself
            elif t.count(old) != 1:
                out.append(tag + 'UNKNOWN-VERSION')  # plugin changed: check by hand, do not guess
            elif write:
                shutil.copy2(f, f + '.bak-awkit')
                open(f, 'w', encoding='utf-8', newline='').write(t.replace(old, new))
                out.append(tag + 'PATCHED')
            else:
                out.append(tag + 'WOULD-PATCH')
    return out


def omc_engine(write):
    """Oh My Claude 'Claude as dsh's engine' for the Claude roles: without it Claude Code gets neither the
    preset persona (the soul) nor isolation from ~/.claude/settings.json (which routes to a local gateway).
    Keys as the plugin's own Settings card writes them (engine-mode.js). Returns the keys still missing."""
    if not os.path.isdir(os.path.dirname(OMC_HINTS)):
        return None  # plugin never ran on this box
    h = json.load(open(OMC_HINTS, encoding='utf-8')) if os.path.exists(OMC_HINTS) else {}
    want = ['engineOn'] + ['enginePreset:' + p for p in CLAUDE_PRESETS]
    # engine mode would set toolLoading 'dsh' = all ~259 bridged tool schemas up front (266116 chars measured);
    # skipping that one option keeps the plugin default 'claude': every MCP tool behind Claude Code's ToolSearch
    want += ['engineSkip:%s:toolLoading' % p for p in CLAUDE_PRESETS]
    missing = [k for k in want if h.get(k) is not True]
    if missing and write:
        h.update({k: True for k in missing})
        open(OMC_HINTS, 'w', encoding='utf-8').write(json.dumps(h))
    return missing


KIT_SUFFIX = '-kit'


def desktop_profile_fixes(worker, write):
    """Edits in the DSH Desktop profile patch, re-applied each launch (the Models / preset UI rewrites the file):
    (1) a private provider `<route>-kit` = a copy of the worker's route with ONE model that declares
        `reasoningEfforts` (without the list DSH sends no effort at all; with it on the shared route every other
        session on that model would default to the first level, `off` - measured), so only kit roles change;
    (2) new sessions open on the conductor preset (`selectedDefault`, the field the UI stores the last pick in)."""
    p = os.path.join(os.path.expanduser('~'), '.dsh', 'profiles', 'desktop', 'cordis.patch.yml')
    if not os.path.exists(p):
        return ['desktop-profile-absent']
    t = open(p, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in t else '\n'
    notes = []
    # undo the earlier in-place efforts list on the shared route (2026-12-21 first attempt)
    old_eff = nl.join(['          - id: %s' % worker[1], '            reasoningEfforts:', '              off:'] +
                      ['              %s: %s' % (e, e) for e in ('low', 'medium', 'high', 'xhigh', 'max')]) + nl
    if old_eff in t:
        t2 = t.replace(old_eff, '          - id: %s' % worker[1] + nl, 1)
        notes.append('shared-route-efforts-removed')
    else:
        t2 = t
    kit = worker[0] + KIT_SUFFIX
    lines = t2.split(nl)
    head = next((i for i, ln in enumerate(lines) if re.match(r'^(\s+)' + re.escape(worker[0]) + r':\s*$', ln)), None)
    if head is None:
        return notes + ['route-%s-not-found' % worker[0]]
    ind = len(lines[head]) - len(lines[head].lstrip())
    if not any(re.match(r'^\s{%d}%s:\s*$' % (ind, re.escape(kit)), ln) for ln in lines):
        prov = next(r for r in yaml.load(t2, Loader=Loader) if isinstance(r, dict) and r.get('id') == 'llm-pi-ai')['config']['providers']
        src = dict(prov[worker[0]])
        src['displayName'] = (src.get('displayName') or worker[0]) + ' (aw-kit roles)'
        src['models'] = [{'id': worker[1], 'reasoningEfforts': {'OFF_KEY': None, **{e: e for e in ('low', 'medium', 'high', 'xhigh', 'max')}}}]
        body = yaml.safe_dump({kit: src}, allow_unicode=True, sort_keys=False, width=100000)
        body = body.replace('OFF_KEY:', "'off':")
        block = [' ' * ind + ln for ln in body.rstrip('\n').split('\n')]
        lines[head:head] = block
        notes.append('kit-route-added:' + kit)
    else:
        notes.append('kit-route-ok:' + kit)
    new = nl.join(lines)
    new, n = re.subn(r'(?m)^(    selectedDefault: )\S+(\r?)$', r'\g<1>aw-conductor\2', new)
    notes.append('selectedDefault=aw-conductor' if n == 1 else 'selectedDefault-not-found')
    if write and new != t:
        shutil.copy2(p, p + '.bak-awkit-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
        open(p, 'w', encoding='utf-8', newline='').write(new)
        chk = next(r for r in yaml.load(open(p, encoding='utf-8'), Loader=Loader)
                   if isinstance(r, dict) and r.get('id') == 'llm-pi-ai')['config']['providers']
        assert kit in chk and worker[0] in chk, 'profile write lost a route'
    return notes + (['changed'] if new != t else ['unchanged'])


def workspace_model(project, write):
    """New Oh My Claude sessions in the project open on the strategist's model and effort from tools/kit.env
    (MODEL_PLAN, EFFORT_PLAN), re-applied every launch: OMC rewrites the row with whatever the last turn ran on.
    A remembered row beats the global default, so the rows of other kit projects already on this model family are
    set too; a folder the Author put on another model (haiku) keeps it."""
    env = kit_env(project)
    mp = env.get('MODEL_PLAN', '')
    model = 'opus' if 'opus' in mp else 'sonnet' if 'sonnet' in mp else None
    if model is None:
        return ['MODEL_PLAN-not-claude(%s)-left-as-is' % mp]
    effort = env.get('EFFORT_PLAN') or None
    p = os.path.join(HOME, '.local', 'state', 'dsh-oh-my-claude', 'workspace-models.json')
    try:
        d = json.load(open(p, encoding='utf-8'))
    except Exception:
        d = {}
    key = os.path.normpath(project)
    notes = []
    # global default for any folder OMC remembers nothing for, so every kit project opens on the strategist model
    dp = os.path.join(os.path.dirname(p), 'new-session-default.json')
    if write:
        os.makedirs(os.path.dirname(p), exist_ok=True)  # Oh My Claude never ran on this machine
    want = {'model': model, 'provider': 'claude-code', **({'effort': effort} if effort else {})}
    try:
        cur_def = json.load(open(dp, encoding='utf-8'))
    except Exception:
        cur_def = {}
    if {k: cur_def.get(k) for k in want} != want:
        if write:
            open(dp, 'w', encoding='utf-8').write(json.dumps(want, indent=2) + '\n')
        notes.append('new-session-default=%s/%s %s' % (model, effort or 'default', 'changed' if write else 'drift'))
    else:
        notes.append('new-session-default=%s/%s ok' % (model, effort or 'default'))
    keys = [key] + [k for k in d if k != key and model in str(d[k].get('model')) and os.path.exists(os.path.join(k, 'tools', 'kit.env'))]
    # OMC stores the exact id (claude-opus-5-6), this script the alias (opus): both are right, an older id is not
    stale = [k for k in keys if d.get(k, {}).get('model') not in (model, mp)
             or any(d.get(k, {}).get(f) != v for f, v in want.items() if f != 'model')]
    if stale and write:
        d.update({k: dict(want, at=int(datetime.datetime.now().timestamp() * 1000)) for k in stale})
        open(p, 'w', encoding='utf-8').write(json.dumps(d, indent=2) + '\n')
    state = 'changed' if write else 'drift'
    return notes + ['%s=%s/%s %s' % (os.path.basename(k), model, effort or 'default', state if k in stale else 'unchanged') for k in keys]


def main():
    # the report holds non-ASCII paths; a cp1252 console or pipe would raise UnicodeEncodeError on print
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')
    load_settings()
    ap = argparse.ArgumentParser()
    ap.add_argument('--project', default=os.environ.get('AW_PROJECT') or os.getcwd())
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--out')
    ap.add_argument('--dsh-home', default=os.environ.get('DSH_HOME') or os.path.join(HOME, '.dsh'))
    a = ap.parse_args()
    if not os.path.exists(os.path.join(a.project, 'tools', 'kit.env')):
        sys.exit('Not a kit project (no tools/kit.env): %s' % a.project)
    block, report, row_ids = build(os.path.abspath(a.project))
    print('\n'.join(report))
    if a.out:
        open(a.out, 'w', encoding='utf-8', newline='\n').write(block)
        print('AW-PRESETS BLOCK ->', a.out)
        return
    target = os.path.join(a.dsh_home, 'cordis.patch.yml')
    # newline='' keeps the file's own (mixed CRLF/LF) endings byte-for-byte outside the block
    old = open(target, encoding='utf-8', newline='').read() if os.path.exists(target) else ''
    new = splice(old, block, row_ids)
    miss = omc_engine(write=not a.check)
    print('OMC-ENGINE', 'plugin-absent' if miss is None else ('DRIFT ' + ' '.join(miss)) if (miss and a.check)
          else 'ON ' + ' '.join(CLAUDE_PRESETS))
    print('OMC-CLI-PATCH', ' '.join(omc_cli_patch(write=not a.check)) or 'plugin-absent')
    wk = worker_route()
    notes = desktop_profile_fixes(wk, write=not a.check)
    print('DESKTOP-PROFILE', ' '.join(notes))
    if any(n.endswith('-not-found') and n.startswith('route-') for n in notes):
        print('WARNING: DSH has no model route "%s". Add it on the Models page of DSH, or set AW_WORKER_ROUTE in podium.env;' % wk[0])
        print('         until then worker and helper cannot start.')
    print('WORKSPACE-MODEL', ' '.join(workspace_model(os.path.abspath(a.project), write=not a.check)))
    if new == old:
        print('AW-PRESETS IN-SYNC', target)
        return
    if a.check:
        print('AW-PRESETS DRIFT', target)
        sys.exit(1)
    # guard: the whole file still parses and every preset id occurs once (a duplicate fails the declaration load)
    ids = [it.get('id') for r in yaml.load(new, Loader=Loader) if isinstance(r, dict)
           for it in (r.get('insert') or []) if isinstance(it, dict) and str(it.get('id', '')).startswith('preset-')]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    assert not dup and all(i in ids for i in row_ids), 'refusing to write: duplicate/missing preset ids %s' % dup
    if old:
        shutil.copy2(target, target + '.bak-awkit-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    # direct write: os.replace hit WinError 5 here (scanner handle on the fresh tmp); the backup above covers a torn write
    open(target, 'w', encoding='utf-8', newline='').write(new)
    print('AW-PRESETS WRITTEN', target)


if __name__ == '__main__':
    main()

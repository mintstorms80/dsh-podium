---
name: plan-synth
description: "Use when a goal needs a deterministic autonomous plan."
version: 1.2.2
author: Hermes Agent (deepseek-worker profile)
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [planning, orchestration, subagents, idempotency, fail-fast, slash-command, control-points, template]
    related_skills: [plan-project, plan-ambitious, be-ambitious]
    source_protocol: references/protocol-v3.5.md
    template: templates/PLAN_TEMPLATE_v35.md
---

# Plan Synthesis — `/plan-synth <goal>` (protocol v3.5)

Installed-skill slash command. Invocation:

```
/plan-synth <raw goal in one or two lines>
```

Produces a 100% deterministic, idempotent, self-executable **Master Operational Plan** for
autonomous CLI subagents. The protocol is `references/protocol-v3.5.md` (verbatim SOTA v3.5:
LAW-1..LAW-4, Control Points, INPUT CONTEXT schema) — read it before synthesizing a plan for the
first time in a session. The chablon the scaffolder renders is `templates/PLAN_TEMPLATE_v35.md`.

## When to Use

- The user types `/plan-synth <goal>` or asks for a
  Master Operational Plan / master plan template for autonomous subagents.
- A deterministic, idempotent, re-runnable execution plan in markdown is wanted.
- The operator wants the plan template pre-filled instead of an empty form to complete by hand.
- An existing plan must be re-synthesized against the current environment.

Do NOT use for: dumping an already-drafted workflow to `.hermes/plans/` (built-in
`/plan`), or for architecture prose with no executable steps.

## KIT MODE - decide the world first

Run from the project root:

```bash
test -f tools/aw.py && test -f .aw/KIT_VERSION && echo KIT $(cat .aw/KIT_VERSION) || echo NOKIT
```

- **NOKIT**: the protocol below, unchanged. Run `scripts/scaffold_plan.sh` from this skill's own directory (the `skill_dir` that `skill_view` printed): `$HERMES_HOME/skills/software-development/` has no `plan-synth` for skills loaded through `skills.external_dirs`.
- **KIT** (the Architect-Worker kit, `~/Desktop/awkit`): the goal becomes CARDS, not a CP plan. `scaffold_plan.sh` now stops with `REFUSED:` (exit 3) when `AUDIT_LEDGER.md` is in the plan dir; before that guard it swapped the Architect's `PLAN_latest.md` for a CP skeleton (old copy to `archive/`) while `integrity` and `doctor` stayed green. Planning is the Architect's turn (PLAYBOOK §4: who may write what): loaded from a START BLOCK as the Worker -> STOP: `python3 -I -B tools/aw.py ask 'plan requested in a worker session'`.

Where v3.5 lands in the kit: LAW-1..4 = PLAYBOOK LAW-1..4 (+ LAW-5..10); a CP's lines = card sections (Purpose = `## GOAL`, Idempotency guard = `## PRE-FLIGHT`, Command = `## STEPS`, Rollback = `## ROLLBACK`, Verify + Exit = `## GATE`); the failure event = the FAIL format of `WORKER.md` + `aw.py ask`; INPUT CONTEXT = `PLAN_latest.md` §2 facts (tags DETECTED/DECLARED/INFERRED/ASSUMED) + §3 assumptions; DoD = §1 Passport (ONE command `=>` exact output).

Editing: change existing plan files with the `patch` tool; `write_file` is for new files and refuses one you read in parts (`stale_write_blocked`), so `mv` that file to `.hermes/plans/backups/<name>.<date>.md` first and then write the new one.

Steps (each prints the line shown; a mismatch -> `aw.py ask` and stop):
1. **Facts** replace the host probe: `python3 -I -B tools/aw.py doctor` -> `DOCTOR PASS warn=<n> fail=0`, then `ratchet`, `integrity`, `bash tools/gate.sh active` -> `GATE OK count=<N> min=<N>`, `git status --short`. Unhealthy -> BLOCK 0 steps 3-6 of `START_BLOCKS.md` first. No git repo or no commit yet -> the first commit is the Author's (BLOCK 0 step 9): `aw.py ask` it, hold the hand-off until answered, and keep the sha256 of every file outside `.hermes/plans/` as your before/after check (mtimes prove nothing: `aw.py` re-touches `.aw/*.json`).
2. **DoD.** One command + exact expected output. Not measurable -> ONE `clarify` question with 2-4 options (RULE 0 below); no one to ask -> `aw.py ask` (several -> one `QUESTIONNAIRE_<date>.md` made from its template) and the dependent work waits as a `PLAN_latest.md` §6 row `BLOCKED/AUTHOR Q-NNN` without a card id (`next-id` does not read PLAN_latest.md). A value only the Author can give is never defaulted (AGENTS.md rule #1).
3. **Module.** The goal sits inside one `MODULES.md` row. None fits -> add a row: first delete the EXAMPLE rows, the example wave rows and the Critical path/Float example text (`modules` counts EXAMPLE rows), then `next-id M`, `OWNS` globs without spaces, `Decides` = `architect` or `author`, `Status` = `PLANNED`; then `python3 -I -B tools/aw.py modules` -> `MODULES OK modules=<n> waves=<n>`.
4. **Cards.** Id from `python3 -I -B tools/aw.py next-id T`; copy `.hermes/plans/TASK_CARD.template.md` to `.hermes/plans/cards/<ID>.md`; lane and shape from `CARD_PATTERNS.md` §3-4 (ROTE exact bytes | CENSUS read-only | SPEC strong executor only). One step = one command + its expected output; an unmeasured number says UNMEASURED; no step may need judgement. Dry-run duty (kit 2.9.10+): run `python3 -I -B tools/aw.py dry-run <ID>`; it runs the PRE-FLIGHT, BACKUP, STEPS, RED PROOF and GATE rows in a scratch copy outside the project, writes `gate_output/<ID>.dryrun.txt` and first prints `DRY-RUN <ID> ROWS sha=<12 hex> n=<rows>`. Paste its output under `## DRY-RUN PROOF` and keep that first line there (card-lint L61 compares it with the current command rows, so any later row edit needs a new dry run). Rows it reports as SKIP (no `timeout --signal=KILL`, an absolute path) and ROLLBACK run by hand in a scratch copy, their output pasted too; not run -> `Dry-run: UNMEASURED` (lint-clean is not proof: a run caught heredocs that wrote into a missing directory). Variable output (paths, timings) -> `a line starting X` / `last line Y` (table cells cannot hold `|`); an existing file -> `aw.py patch`, or a whole-file quoted heredoc pinned by a `cksum` pre-flight row plus a backup; inputs the source does not give are derived from its stated words only and listed as assumptions.
5. **Lint.** `python3 -I -B tools/aw.py card-lint <ID> --strict` -> `CARD-LINT OK errors=0 warn=0` (card-lint includes L47: no bare `&` in a shell block; check `python3 -I -B tools/effort.py stage` before writing cards). It checks a SUBSET of the kit's rules (kit repo `docs/HONEST_LIMITS.md` item 13), so the dry-run proof stays the real check.
6. **Queue**, always, even for one card (`final=` feeds the ratchet, the file carries the START BLOCK): `.hermes/plans/cards/QUEUE_<date>.md` from `cards/QUEUE.template.md` (an older copy: delete the worked example at its end, it holds a second `Chain:` line), then `python3 -I -B tools/aw.py queue-check <file>` -> `QUEUE-CHECK OK chain=<base> -> ... -> <final>` (the real line adds `; after all PASS: ratchet --raise <final> --i-am-architect`, then a second line `QUEUE-CHECK integrity: INTEGRITY OK ...`; no QUEUE-WARN is expected).
7. **`PLAN_latest.md`.** `mkdir -p .hermes/plans/backups && cp -n .hermes/plans/PLAN_latest.md .hermes/plans/backups/PLAN_latest.<date>.md` first (`-n`: never overwrite a backup; a second rewrite the same day is `PLAN_latest.<date>.2.md`), then patch or append; never drop a section: add §6 queue rows and the §2 facts you measured. §1 is the project's passport: touch it only when this goal IS the project's and the Author said so (fleet/roles.md: `START_PLAN.cmd` / `claude-opus-5-5` owns §1-§4; `START_ARCHITECT.cmd` / `claude-sonnet-5-5` owns cards, queues and §6).
8. **Reply** in the output shape of ARCHITECT.md (`Wrote:` paths; `/model` target per fleet/roles.md: `START_WORKER.cmd` / `deepseek-worker` after cards, `START_PLAN.cmd` / `claude-opus-5-5` for queue acceptance). Hand-off = double-click `START_WORKER.cmd` (or paste the queue's START BLOCK into `deepseek-worker`) once every question that blocks it is answered. Language: the one named in line 2 of `.hermes/prompts/ARCHITECT.md` (`Reply in ...`); ids, markers and card section names stay Latin.

## RULE 0 — the user NEVER fills the input context

The `/plan-synth` argument is the ONLY thing the user types. Every
`INPUT CONTEXT` field is resolved automatically:

| Field | Resolution |
|---|---|
| Target System / Objective | the text after `/plan-synth` |
| Current Bottlenecks | probe the repo/dir (`git status`, test/CI config, TODOs, error logs); if none found write `none observed` — never invent |
| System & Resource Limits | probe the host: `uname -a`, `nproc`, disk free, RAM, VRAM if `nvidia-smi` exists |
| Execution Environment | probe: OS, kernel, arch, `$SHELL`, `$BASH_VERSION`, cwd, user, non-root?, available binaries |
| Definition of Done | derive from the goal; if it is not measurable, ask ONE `clarify` question with 2-4 concrete DoD options — do not ask the user to write YAML |
| Failure Escalation Contact | default `stderr` + `$HERMES_HOME/logs/` unless the goal names one |

Forbidden: printing the schema and asking the user to complete it, asking more
than one question, or leaving a field as `<...>` in the finished plan. Every
resolved value carries its provenance (`# from: uname -m`). Anything that had to
be assumed goes into `## ASSUMPTIONS (verify before run)` in the plan file and
is reported to the user in chat as a labelled inference, never as fact.

## Workflow

1. Parse the goal from the invocation text.
2. One batched probe call — no interactive commands, no prompts:

```bash
uname -srm; echo "$SHELL"; echo "$BASH_VERSION"; pwd; id -un; id -u; nproc;
df -h . | tail -1; command -v timeout git docker jq curl gh node python3 python rsync sqlite3 ffmpeg;
git -C . status --porcelain 2>/dev/null | head; ls .github/workflows 2>/dev/null
```

3. Run the scaffolder — it writes the plan skeleton with the context already
   filled (archives any previous `PLAN_latest.md`, never overwrites):

```bash
bash "<skill_dir>/scripts/scaffold_plan.sh" \
  "<goal text>"
```

   (`<skill_dir>` is the `skill_dir` that `skill_view` printed; the script defaults its output to
   `$PWD/.hermes/plans`.)
4. Fill the step table, rollbacks and verification rows. Do not invent probe
   results — re-run a probe if a value is missing.
5. Chat reply: 3 bullets (target state, step count, DoD) + the plan path.

## Prime directives — every plan MUST satisfy all four

**PD-1 Atomicity & Idempotency.** Each step is one indivisible mutation, safe to
re-run 1/10/100 times with the same end state. Guards are mandatory:
`test -f`, `mkdir -p`, `grep -q`, `[ -d ]`, `ln -sf`, `rsync -u`,
`docker inspect` before `docker run`, `git rev-parse` before any git mutation,
`ON CONFLICT DO NOTHING` / `INSERT OR IGNORE` for SQL, `--no-clobber` for
copies. A step whose second run changes anything is not done.

**PD-2 Single-attempt fail-fast.** No `until`, no `while` retry, no LLM
re-prompting after a failure. On `$? != 0`: halt the workstream, run that step's
pre-defined rollback, emit
`{"status":"FAILURE","step_id":"<ID>","exit_code":<CODE>,"timestamp":"<ISO8601>"}`,
propagate the exact exit code. Every step row in the plan carries its rollback
command; a step with no rollback says `rollback: none (read-only)`.

**PD-3 Anti-stall & timeout bounds.** Wrap every CLI execution:
`timeout --signal=KILL <DUR> <CMD>`. If `timeout` is absent (probe it), emit the
portable wrapper instead:

```bash
_tmo() { local d="$1"; shift; "$@" & local p=$!; (sleep "$d"; kill -9 "$p" 2>/dev/null) & local w=$!;
  wait "$p"; local rc=$?; kill "$w" 2>/dev/null; return $rc; }
```

Interactive prompts are prohibited: `-y`, `--batch`, `--non-interactive`,
`--yes`, `DEBIAN_FRONTEND=noninteractive`, `GIT_TERMINAL_PROMPT=0`,
`CI=1`, `npm --no-fund --no-audit`.

**PD-4 Quote-safe payloads.** Never interpolate raw shell strings into generated
files. Multi-line content is written with a **quoted heredoc** (`<<'EOF'`) or a
base64 payload (`base64 -d > f <<'B64'`). Escaping collisions are a plan defect.

## Plan file structure (scaffold output — keep the skeleton)

The exact chablon the scaffolder renders is `templates/PLAN_TEMPLATE_v35.md`. Structure:

```
# MASTER OPERATIONAL PLAN — <goal>
> generated <ISO8601> | protocol plan-synth v3.5 | target model: <model> | host | workspace

## 0. INPUT CONTEXT (auto-filled, provenance tag per field)
<yaml — Project Name & Goal | Primary Scope & Modules | Dependencies & External Seeds |
 System & Resource Limits | Execution Environment | Definition of Done | Failure Escalation
 Endpoint | Current Bottlenecks | Git State | Available Binaries>

## I. IMMUTABLE EXECUTION LAWS      <LAW-1..LAW-4, verbatim>

## II. CONTROL POINTS               <### CP-001 … six lines each:
   Purpose | Idempotency guard | Command (timeout-wrapped) | Rollback | Verify | Exit criteria/DoD>

## III. STRUCTURED FAILURE EVENT    <the JSON event emitted on any non-zero exit>

## IV. ROLLBACK MATRIX              <CP | rollback command | post-rollback state check>

## V. DEFINITION OF DONE            <one executable gate, exact threshold>

## VI. OPEN INPUTS                  <max 3, each with the command that resolves it>

## VII. ASSUMPTIONS (verify before run)  <only real inferences, each labelled and dated>
```

Legacy plans written under the older `STEP TABLE` / `Target System` wording stay readable —
map `Target System / Objective` → `Project Name & Goal`, `Failure Escalation Contact` →
`Failure Escalation Endpoint`.

## Verification before replying (all must pass)

- [ ] `grep -c '^### CP-' .hermes/plans/PLAN_latest.md` >= 4 and every CP has all six lines
- [ ] every mutating command has an idempotency guard AND a timeout wrapper
- [ ] every CP has a non-empty `Rollback:` line (read-only CPs say `none (read-only)`)
- [ ] the DoD is ONE executable command with an exact pass threshold
- [ ] no INPUT CONTEXT field is empty and every field carries a provenance tag
- [ ] chat reply is 3 bullets + the plan path — the plan itself is never restated in chat
- [ ] the plan language mirrors the invocation language (Bulgarian instruction → Bulgarian plan;
      commands, JSON keys, and code stay verbatim)

## Windows / MSYS notes (this host)

- Shell is git-bash: POSIX syntax works, PowerShell builtins do not.
- Paths passed to NATIVE tools (git, node, python, rg) must be
  `C:/Users/...` forward-slash native form — MSYS does not translate them.
- Prefer `$HERMES_HOME` / `$LOCALAPPDATA` over `~/.hermes` hardcoding.
- `timeout` on this host resolves to GNU coreutils 8.32 (via w64devkit) and works as a wrapper.
  Never accept `C:/Windows/System32/timeout.exe` as the wrapper — that binary only *waits*, it
  never runs the command, so `timeout 300 cmd` would silently do nothing but burn 300s.
  Prove it per PD-3 with `timeout --version` before writing it into a plan.
- Never write a plan step that needs an interactive sudo/UAC prompt; plan an
explicit user checkpoint instead.
- **`curl -o /dev/null` is broken on this MSYS host** (curl 8.18.0): it exits **23**
  (CURLE_WRITE_ERROR), so a readiness gate written as `curl -sf -o /dev/null URL && ...`
  is permanently false and burns the whole poll window. Never emit `-o /dev/null` in a plan;
  write the gate as a helper and compare the code:
  `code() { curl -s -w "%{http_code}" "$1" | tail -c 3; }` then `[ "$(code URL)" = "200" ]`.
  (`curl -sf URL > /dev/null` also works — the shell redirects, not curl.)
- **Top-level `&` is rejected** by this project's executors: start a scratch server only *nested*
  inside `timeout --signal=KILL <D> bash -c 'CMD & P=$!; ...; kill $P'`.
- **Timeout-owned readiness, not blind `sleep`:** poll a real health route in a bounded loop
  (`for i in $(seq 20)`) with a hard `exit 6` when it never answers. Measured here: `server.py`
  answers `/api/health` with 200 within ~1 s, so a 20 s window is ample.
- **Zero-mutation proof for read-only CPs:** require `sha256sum <db>` before == after in the CP's
  Verify line — a checkable claim, not prose.

Version history: 1.2.0 (2026-11-12) kit 2.8.4: effort ladder (`tools/effort.py stage`), `START_PLAN.cmd` / `START_ARCHITECT.cmd` / `START_WORKER.cmd` (fleet/roles.md), card-lint L47, reply pointer to `ARCHITECT.md` (D-03), `related_skills` added. 1.1.0 KIT MODE and `scaffold_plan.sh` guard.

---
name: plan-project
description: "/plan-project: whole-project, multi-module plan pack."
version: 1.2.1
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [planning, slash-command, project, multi-module, waves, orchestration, subagents]
    related_skills: [plan-synth, plan-ambitious, be-ambitious]
    project_template: templates/PROJECT_TEMPLATE.md
    module_renderer: plan-synth/scripts/scaffold_plan.sh
---

# /plan-project — Whole-Project Plan Pack (v3.5, multi-module)

One command for a WHOLE project: many modules, many waves, one tracker. It is the layer above
`/plan-synth` (one plan, one deliverable) and the producer for `plan-fleet-execution`
(which censuses `.hermes/plans/*plan*.md` and dispatches N agents).

## When to Use

- The operator says `/plan-project <project>` / `за целия проект` / "цялостен план" — more than one
  module, milestone, or workstream, and it must survive many sessions.
- The project needs phases, a module registry, a dependency order, and wave/agent assignment.
- NOT for one deliverable in one file — that is `/plan-synth <goal>`. NOT for "what is the status of
  the existing plans" — that is `/plan-fleet-execution`.

## KIT MODE - decide the world first

Run from the project root:

```bash
test -f tools/aw.py && test -f .aw/KIT_VERSION && echo KIT $(cat .aw/KIT_VERSION) || echo NOKIT
```

- **KIT** (the Architect-Worker kit, `~/Desktop/awkit`): this section REPLACES everything from `## Invocation contract` down (LEGACY MODE). The plan layer already holds the registry (`MODULES.md`), phases (`ROADMAP.md`), the living plan (`PLAN_latest.md`), cards and queues, all checked by `tools/aw.py`; a second pack (`PROJECT_latest.md`, `modules/PLAN-MOD-*`) only duplicates it and `aw.py modules` never reads it. Both scaffolders now stop with `REFUSED:` (exit 3) when `AUDIT_LEDGER.md` is in the plan dir. Measured before that guard: `scaffold_plan.sh` swapped the Architect's `PLAN_latest.md` for a CP skeleton (old copy to `archive/`) while `integrity` and `doctor` stayed green.
- **NOKIT**: LEGACY MODE below. A long-lived or multi-module project and a user to ask -> ONE `clarify` question first: install the kit here (gates, cards, audit; recommended) or legacy plan pack only. Install: `python3 ~/Desktop/awkit/init_project.py <dir> --name <N> --lang bg --owner <O>`, then run `/plan-project` again. Nobody to ask -> legacy, plus one hint line with that command.
- Run the legacy scripts from this skill's own `scripts/` (the `skill_dir` that `skill_view` printed): `$HERMES_HOME/skills/planning/` does not exist for skills loaded through `skills.external_dirs`.

A KIT MODE turn is an ARCHITECT turn (PLAYBOOK §4: who may write what; fleet/roles.md: `START_PLAN.cmd` on `claude-opus-5-5` writes `PLAN_latest.md` §1-§4, `MODULES.md`, `ROADMAP.md` and accepts queues; `START_ARCHITECT.cmd` on `claude-sonnet-5-5` writes cards/queues and §6; `python3 -I -B tools/effort.py stage` checks the effort ladder). The session starts with `python3 -I -B tools/aw.py improve` (read-only): each `IMPROVE ACTION` line is an input for `PLAN_latest.md` §4 (risks) or a QUESTIONS row, never something to "fix" inside the plan. Loaded from a START BLOCK as the Worker -> STOP: `python3 -I -B tools/aw.py ask 'plan requested in a worker session'`. Write plan-layer files only (`.hermes/plans/`): no code, never `WORKLOG.md`, no registered ledger row, nothing under `.aw/` or `tools/`. RULE 0 (zero manual filling) still holds: the user types only the invocation; facts come from commands (DETECTED) or the invocation (DECLARED), the rest is INFERRED/ASSUMED and listed in `PLAN_latest.md` §3. A value only the Author can give (domain, money, secrets) becomes a question (`aw.py ask`, batched in a `QUESTIONNAIRE_<date>.md` made from its template), never a default (AGENTS.md rule #1).

**`IDEA.md` can veto the whole turn: read it before writing any plan file.** A filled idea -> plan as below. A template header only, or a META-PROMPT (it tells you to analyse/merge other project folders; it names no stack, no base project, no depth, no DoD, no success metric) -> write NO plan file, NO MODULES row, NO card: the goal, the stack and the threshold would all be invented, and rule #1 forbids every one of them. The deliverable of that turn is a one-page `QUESTIONNAIRE_<date>.md` whose options carry a measured census of each source tree, then STOP: base project, server stack, merge depth now (census-only vs full multi-phase), scope in/out, signature line - each with a letter, a cost and a default. The census command and the full recipe: skill `aw-kit-orchestration`, `references/kit-mode-planning-intake.md`. Editing: change existing plan files with the `patch` tool; `write_file` is for new files and refuses one you read in parts (`stale_write_blocked`), so `mv` that file to `.hermes/plans/backups/<name>.<date>.md` first and then write the new one.

Legacy -> kit: `PROJECT_latest.md` = `MODULES.md` + `ROADMAP.md` + `PLAN_latest.md` | `PLAN-MOD-NNN` = row `M-NN` | `CP-NNN` = card `T-NNN` | fleet dispatch = ONE Worker running the queue's START BLOCK. Parallel agents are read-only analysts via `SWARM.md`, never writers. LAW-1..4 are the kit's LAW-1..4 (PLAYBOOK §2); the kit adds LAW-5..10.

Steps in order (BLOCK 0 steps 7-8 of `START_BLOCKS.md` list the same; each prints the line shown, a mismatch -> `aw.py ask` and stop):
0. **Genesis true?** `python3 -I -B tools/aw.py doctor` -> `DOCTOR PASS warn=<n> fail=0`; `python3 -I -B tools/aw.py ratchet` -> `RATCHET min_tests=<N>`; `python3 -I -B tools/aw.py integrity` -> `INTEGRITY OK frozen=<n> metrics=<m>`; `bash tools/gate.sh active` -> `GATE OK count=<N> min=<N>`. Not -> BLOCK 0 steps 3-6 first, never plan on an unmeasured floor. VCS: `git rev-parse --short HEAD` prints a hash; no repo or no commit yet -> the first commit is the Author's (BLOCK 0 step 9): `aw.py ask` it and hold the hand-off until answered. Keep `git status --short` for step 7; without git keep the sha256 of every file outside `.hermes/plans/` instead (mtimes prove nothing: `aw.py` re-touches `.aw/*.json`).
1. **Modules.** The `::` list is authoritative; otherwise probe README, AGENTS.md, entry points, top-level dirs, CI and derive 3-7 modules, one per ownership boundary. `Purpose` starts `DECLARED:` for a module named in `::` and `INFERRED:` for a derived one, each followed by its source (for example `README.md:5`).
2. **`MODULES.md`.** Replace the two EXAMPLE rows, the example wave rows and the Critical path/Float example text in place (the first real modules keep `M-01`, `M-02`; further ids from `next-id M`; `Decides` = `architect` or `author`, `Status` = `PLANNED`). `OWNS` = comma-separated globs, no spaces; `Depends` only for real edges; a module's wave is later than all it depends on; no two modules of one wave write the same file; shared test infrastructure has ONE owner. Fill the wave table (partition, gate, rollback) and the critical-path line. OUT: `python3 -I -B tools/aw.py modules` -> `MODULES OK modules=<n> waves=<n>`.
3. **`ROADMAP.md`.** Fill `PH-0` (the running queue) and `PH-1`; further phases from `next-id PH`. Gate = a command `=>` its exact expected output. Dates only from a stated deadline or a measured duration (next phase exact, later ones ranges marked UNMEASURED); with none, UNMEASURED. A later change is an `## Addendum <date>` block at the end, never a rewrite.
4. **`PLAN_latest.md`.** `mkdir -p .hermes/plans/backups && cp -n .hermes/plans/PLAN_latest.md .hermes/plans/backups/PLAN_latest.<date>.md` first (`-n`: a backup is never overwritten; a second rewrite the same day is `PLAN_latest.<date>.2.md`), then patch or append, never drop a section (the ledger relies on them): §1 Passport (the goal in the Author's words = the invocation, DECLARED; DoD = ONE command `=>` exact output; `<fill>` stays where the Author has not said), §2 facts with tags, §3 assumptions, §4 risks, §6 queue.
5. **Cards for the FIRST wave only** (<= 10; later waves are planned when this wave's gate is green; a running queue is never reordered). Per card follow `/plan-synth` KIT MODE steps 4-5 (skill `plan-synth`, load it with `skill_view`). A module whose territory no command has measured yet starts with a CENSUS card (read-only deliverable `gate_output/<ID>.md`). Work that waits for an Author answer gets NO card yet: list it in `PLAN_latest.md` §6 as `BLOCKED/AUTHOR Q-NNN` without an id and file the question (`next-id` does not read PLAN_latest.md, a reserved id would be issued again).
6. **Queue.** `.hermes/plans/cards/QUEUE_<date>.md` from `cards/QUEUE.template.md` (an older copy: delete the worked example at its end, it holds a second `Chain:` line); it carries its own START BLOCK. OUT: `python3 -I -B tools/aw.py queue-check <file>` -> `QUEUE-CHECK OK chain=<base> -> ... -> <final>` (the real line adds `; after all PASS: ratchet --raise <final> --i-am-architect`, then a second line `QUEUE-CHECK integrity: INTEGRITY OK ...`; no QUEUE-WARN is expected).
7. **Verify, then reply.** `modules`, `card-lint <ID> --strict` per card (including L47: no bare `&` in a shell block), `queue-check`, `integrity` all green; `git status --short` (or the sha256 list of step 0) differs from step 0 only under `.hermes/plans/`. Reply in the output shape of ARCHITECT.md (`Wrote:` paths; `/model` target per fleet/roles.md: `START_ARCHITECT.cmd` / `claude-sonnet-5-5` after a plan turn, `START_WORKER.cmd` / `deepseek-worker` after a card turn, `START_PLAN.cmd` / `claude-opus-5-5` for acceptance). Hand-off = double-click `START_WORKER.cmd` (or paste the queue's START BLOCK into `deepseek-worker`) once every question that blocks it is answered, not `plan-fleet-execution`.

## Invocation contract

```
/plan-project <project name & goal>            # modules inferred from the workspace
/plan-project <project> :: mod1, mod2, mod3    # explicit module list (authoritative)
```

A `/plan-project` turn is ARCHITECT mode: it writes plan artifacts only — never project code, never
mutating commands against the target system.

## RULE 0 — zero manual filling (same law as plan-synth)

1. Derive every project INPUT CONTEXT field from: (a) the invocation, (b) the AUTO-PROBE, (c) the
   workspace scan, (d) conversation/memory. Field map: see `/plan-synth` RULE 0 table.
2. Module list: use the explicit `::` list when given. Otherwise derive 3–7 modules from the
   workspace (entry points, top-level dirs, `README`, `AGENTS.md`, CI config) and mark the field
   `INFERRED`. Never leave the registry empty.
3. Unresolved values get `ASSUMED` + the one command that would confirm them, and the plan still
   gets written. Open questions → the `OPEN INPUTS` section (max 3).
4. Provenance tags on every field: `DETECTED` / `DECLARED` / `INFERRED` / `ASSUMED`.

## Step 1 — AUTO-PROBE (one batched call)

```bash
date -Iseconds; echo "USER=$(whoami)"; echo "PWD=$(pwd -W 2>/dev/null || pwd)"; uname -srm
nproc 2>/dev/null || echo "CPUS=${NUMBER_OF_PROCESSORS:-?}"; df -h . | tail -1
awk '/MemTotal/{printf "%.1f GiB RAM\n", $2/1048576}' /proc/meminfo 2>/dev/null
git remote -v 2>/dev/null | head -2; git rev-parse --abbrev-ref HEAD 2>/dev/null
timeout --version 2>&1 | head -1   # must say GNU coreutils (see plan-synth pitfall)
ls -d */ 2>/dev/null | head -30                       # module candidates
ls pyproject.toml package.json requirements*.txt Cargo.toml go.mod 2>/dev/null
find . -maxdepth 3 -name AGENTS.md -o -maxdepth 3 -name README.md 2>/dev/null | head
```

## Step 2 — build the pack (deterministic first, prose second)

```bash
bash "<skill_dir>/scripts/scaffold_project.sh" \
  "<project name & goal>" "<mod1,mod2,mod3>"
```

The script probes the host, creates the archive, renders the project skeleton and
**one real v3.5 plan per module** (it calls `plan-synth/scripts/scaffold_plan.sh` for each module, so
module plans carry LAW-1..LAW-4, the INPUT CONTEXT schema and the CP blocks), then appends a
fleet-triage checklist to every file.

```
.hermes/plans/
  PROJECT_latest.md                 # project master: registry, waves, DoD, rollback
  modules/PLAN-MOD-001-<slug>.md    # one v3.5 plan per module (name matches the fleet's *plan* glob)
  modules/PLAN-MOD-002-<slug>.md
  archive/                          # every previous version, never destroyed
```

The file names are load-bearing: `plan-fleet-execution` finds plans with
`find ... -iname '*plan*'` and triages them with `grep -c '^\s*- \[ \]'` — hence
`PROJECT_latest.md` + `PLAN-MOD-*-*.md` and a checkbox line per phase and per CP. Archived modules are
renamed on the way out (`PLAN-MOD-001-x.md` → `archive/MOD-001-x_<stamp>.md`), so a stale archived
module can never be picked up as live work by that glob.

**Where to write it (fleet compatibility).** The scaffolder defaults to `$PWD/.hermes/plans`, while
`plan-fleet-execution` scans `$HOME/.hermes/plans`. To have the fleet triage the pack with no extra
arguments, either run with `out_dir=$HOME/.hermes/plans` or pass the pack path explicitly to the
fleet run. Never point the two at different copies of the same plan.

### Step 2b — fill the pack (the scaffold output is deliberately generic)

The scaffold hands you structure, not content: CP titles read `<indivisible state change>`, the
registry `Depends on` column reads `fill`, the wave table's ownership and gate cells are
placeholders. Replace all of it, then re-append the triage checklist.

1. **Master:** `mv` the current fixed-name file into `archive/` FIRST, then `write_file` the new one.
2. **Modules:** same move-aside per module, then `write_file` a full plan with real CP blocks.
3. **Re-append `## PHASE CHECKLIST (fleet triage)`** with one `- [ ]` line per CP plus a module-gate
   and an evidence line. A full-file rewrite silently drops the scaffold's checklist, and a module
   plan with zero boxes is invisible to `plan-fleet-execution` — the pack looks complete and
   dispatches nothing.
4. **Re-derive the waves.** The scaffold groups in blind threes; regroup from the real dependency
   graph and record the file-ownership partition per wave so no two modules in a wave share a file.
5. **Shared test infrastructure** (harness, DOM stub) gets exactly one owning module; the others
   extend it by ADDING files into a glob-discovered directory, never by editing a shared index.
- **Probe the interpreter the DoD depends on, in the same non-interactive form** the DoD will use,
  before writing it — a DoD built on a binary that only runs in a tty fails at dispatch time.
- **Derive every DoD threshold from the recipe, not from a guess.** Count the items the CP recipes
  actually specify (`grep -cE '^\s+[0-9]+\.'`), add them to the measured baseline, and write that
  sum. A threshold that implies one more test than any recipe provides is a plan that can never
  reach GREEN — and it is invisible to every structural check.
- **An idempotency guard must name a post-state marker that is ABSENT from the target today.**
  A guard like `grep -q 'items.append' file` is already satisfied by the pre-existing code, so the CP
  reports `ALREADY-DONE` and never runs — the plan looks complete and does nothing. Verify
  empirically: for every guard, check the pattern is absent from the target file as it stands.
  Choose markers that only the CP itself can introduce (e.g. a new helper name, a new constant).

Then fill, in this order:

1. **Module registry** — `ID | module | plan file | depends on | CP count | wave | status`.
   `depends on` is only written when the dependency is real (imports, shared files, ordering
   constraints); an empty column is honest, an invented edge is not.
2. **Dependency order → waves.** Topological order first, then group into waves of ≤ 3–4 modules.
   A wave must be dispatchable in parallel, which means **no two modules in one wave write the same
   file** — record the file-ownership partition per wave in the wave table.
3. **Per-module CPs** — every module plan gets ≥ 4 CP blocks, each with the six lines
   (`Purpose | Idempotency guard | Command | Rollback | Verify | Exit criteria/DoD`), all four laws
   honoured (`/plan-synth` has the full spec).
4. **Project DoD** — one executable command + exact threshold that proves the WHOLE project, plus a
   per-phase gate. A phase with no measurable gate is not a phase.
5. **Risk / rollback / escalation** — one global rollback per wave, escalation to
   `${HERMES_HOME}/logs/`, and the named owner of any step that needs a human (restart, credential).

## Pitfalls (all hit and fixed in the reference implementation)

- A format string starting with `-` breaks bash's `printf` (`printf '---\n'` → `printf: --: invalid option`).
  Use the `p_line` helper (`printf '%s\n' "$1"`) for any literal line that starts with a dash.
- Never split a module list with `for x in $(...)`: a module named `Dashboard UI` becomes two modules.
  Split on the comma into a file and read it with `while IFS= read -r`.
- `printf '%s' "$list" | tr ',' '\n'` drops the LAST element (no trailing newline → `read` returns
  non-zero at EOF and the body never runs). Always `printf '%s\n'`.
- CRLF: these skill files are checked out with CRLF on Windows. Patch with anchored `patch` calls
  (`bash -n` after every edit); never round-trip the file through a Python string rewrite.
- **A `write_file` rewrite of a module plan silently deletes the fleet-triage checklist.** The scaffold
  appends `## PHASE CHECKLIST` + `- [ ]` lines at the end of the file; a full rewrite replaces the whole
  file, and a module plan whose `grep -c '^\s*- \[ \]'` returns 0 is invisible to
  `plan-fleet-execution`. Re-append the checklist as the last step of every fill and re-count.
- **The fleet glob `find ... -iname '*plan*'` matches the whole archive tree, not just `modules/`.**
  Earlier packs and hand-made files (`MASTER_PLAN_*.md`, `PRE-FILL-PLAN-MOD-*.md`, a stray
  `PLAN_latest.md`) get re-dispatched as live work. Audit before dispatch and quarantine them into a
  subdirectory whose own name also lacks `plan`.
- **`write_file` refuses a plan file last read with offset/limit pagination** (`stale_write_blocked`).
  For the fixed-name files, `mv` the current file into `archive/` first and then `write_file` the new
  one — the moved-away path needs no prior read, so the block never fires.
- **Never let a verification gate contain the very pattern it counts.** A gate such as
  `test $(grep -c '(fill' FILE) -eq 0` counts its own footprint in FILE and always fails. Gates must
  reference a structural anchor the gate text itself cannot match — e.g. registry row count vs
  `ls modules/*.md | wc -l`.
- **`PROJECT_latest.md` does NOT match the fleet's `-iname '*plan*'` glob — measured.** Lowercased,
  `project_latest.md` contains no `plan` substring, so `find … -iname '*plan*'` cannot return the
  master. Combined with `modules/PLAN-MOD-*.md` sitting at **depth 5** (`.hermes/plans/modules/`),
  a pack built only from the scaffolder's own layout is **completely invisible** to
  `plan-fleet-execution` (`-maxdepth 4` from `$HOME/.hermes/plans` / `$HOME/Desktop`).
  Fix: create a **plan-named index at depth 4** — `.hermes/plans/PLAN-MOD-INDEX.md` — that lists
  every module plan by absolute path, and give it at least one `- [ ]` line per module
  (a file with zero checkboxes is invisible to the fleet's triage, which reads
  `grep -c '^\s*- \[ \]'`). Verify with the fleet's exact command before handoff:
  `find "$HOME/.hermes/plans" "$HOME/Desktop" -maxdepth 4 -type f -iname '*plan*' | grep <project>`.
- **A pack can be structurally perfect and still dispatch nothing.** Always run the fleet's own
  discovery command against the finished pack and assert the project's files appear in the output.
  `verify_pack.sh` checks the pack's internals; it does NOT check fleet visibility.
- **`patch` can collapse lines when the replacement omits the trailing newline**, merging two markdown
  lines into one. Include the trailing newline in BOTH `old_string` and `new_string` for any multi-line
  patch, then re-read the patched region.
- **Probe the interpreter the DoD depends on before writing the DoD, in the same non-interactive form**
  the DoD command will use; a binary that works only in a tty fails at dispatch, not while authoring.
- **A CP `Command` that pipes an unset `$PAYLOAD_*` variable through `base64 -d` into a source
  file is broken before any agent runs it.** LAW-4 is satisfied on paper, but the variable holds
  no value at execution time and the file lands empty. Write that step as an instruction instead
  ("create `src/NN-*.js` with the executor's write tool, then run the Verify command") and keep
  the Verify/Exit lines as runnable one-liners.
- **A `Rollback` written as `grep -v -A<n> 'fn' f.js > /tmp/x && cp /tmp/x f.js` destroys the file
  it claims to restore.** Write every rollback as a backup/restore pair
  (`cp f.js f.js.bak-pre-<step>` … `cp -f f.js.bak-pre-<step> f.js`) so a child that follows it
  lands on the previous bytes instead of a truncated file.

## Step 3 — reply contract

At most 10 lines, telegraphic:
- 3 bullets: project goal, module count + wave count, project DoD command;
- the project file path and the `modules/` path;
- the handoff line: dispatch the waves with the `plan-fleet-execution` skill
  (`зареди агентите` / "execute the plans") once the operator wants execution.

Language rule: mirror the invocation language — Bulgarian instruction → Bulgarian plan text; keep
commands, paths, JSON keys and code verbatim.

## Verification before replying (all must pass)

- [ ] `PROJECT_latest.md` exists and `modules/` holds one `PLAN-MOD-*-*.md` per declared module
- [ ] `grep -c '^\s*- \[ \]'` > 0 in EVERY file (the fleet triage reads that; a file with zero boxes is
      invisible to it) — re-count AFTER the fill rewrite, not only after the scaffold
- [ ] no leftover scaffold placeholders in the live pack (`(fill`, `AUTO: `, `<indivisible state change>`)
- [ ] no gate command matches the pattern it counts (a gate containing its own probe string fails itself)
- [ ] `find "$PLAN_DIR" -iname '*plan*.md'` returns ONLY `PROJECT_latest.md` + `modules/PLAN-MOD-*.md`
      — anything else in the tree gets re-dispatched by the fleet glob

Run `scripts/verify_pack.sh [plan_dir]` (exit 0 = the checklist above passes) before handing the pack
to the fleet.

| Check | Rule |
|---|---|
| pack structure | `PROJECT_latest.md` exists; `modules/` holds one `PLAN-MOD-*.md` per declared module |
| fleet visibility | `grep -c '^\s*- \[ \]'` > 0 in EVERY file — re-count after the fill rewrite, not only after the scaffold |
| placeholders | no leftover scaffold text in the live pack: `(fill`, `AUTO: `, `<indivisible state change>` |
| self-matching gates | no gate command contains the pattern it counts (it fails itself) |
| glob hygiene | `find "$PLAN_DIR" -iname '*plan*.md'` returns ONLY `PROJECT_latest.md` + `modules/PLAN-MOD-*.md` |
| registry integrity | registry rows == number of module plans; every row's path resolves (`test -f`) |
| CP blocks | every module plan carries >= 4 `### CP-` blocks, each with all six lines |
| waves | every wave lists its file-ownership partition and its acceptance gate |
| project DoD | ONE executable command with an exact threshold |
| provenance | no INPUT CONTEXT field empty; every field carries a provenance tag |

Run `scripts/verify_pack.sh [plan_dir]` (exit 0 = the checks above pass) before handing the pack to
the fleet.

## Hard rules (inherited from plan-synth v3.5)

- LAW-1 atomic + convergent idempotency · LAW-2 single-attempt fail-fast · LAW-3 timeout-bounded,
  non-interactive · LAW-4 no raw interpolation (Base64 / quoted heredoc).
- `PROJECT_latest.md` is a fixed name with an `archive/` trail — never a new `-v2` file, never a
  `write_file` over an unread plan file (read first, then patch or archive+rewrite).
- The plan folder is a shared append target: re-read the bytes immediately before every edit and
  assert the anchor is unique.

Version history: 1.2.0 (2026-11-12) kit 2.8.4: effort ladder (`tools/effort.py stage`), `START_PLAN.cmd` / `START_ARCHITECT.cmd` / `START_WORKER.cmd` (fleet/roles.md), card-lint L47, reply pointer to `ARCHITECT.md` (D-03), `related_skills` graph closed. 1.1.0 KIT MODE and `verify_kit_mode.py`.

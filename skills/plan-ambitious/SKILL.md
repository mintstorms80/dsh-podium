---
name: plan-ambitious
description: "v1 - Plan ambitiously: be-ambitious + all plan-* skills."
version: 1.3.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [planning, quality, orchestration, routing]
    related_skills: [be-ambitious, plan-synth, plan-project]
---

# Plan ambitious (v1.3.0)

One entry for planning. `be-ambitious` decides how high, deep and wide the plan aims and what judges it; the `plan-*` skills write, review, run and verify it. Parts are loaded with `skill_view`, never copied here: their pitfalls live in them and get patched there.

## When to Use

- `/plan-ambitious <goal>`, or: "ambitious plan", "амбициозен план", "цялостен амбициозен план".
- Not for: a quick throwaway plan (`plan-smart`), only running a plan that already exists (`plan-execution`, `plan-fleet-execution`), only sharpening a prompt (`be-ambitious`).

## Parts

| Part | Role here | Load when |
|---|---|---|
| `be-ambitious` | ambition pass: field, goal beyond the goal, Altitude / Depth / Range, outside judge, Rules 1-7 | always, first |
| `plan-synth` | engine A: ONE goal in ONE module, a single master plan of CP blocks (KIT: the goal sits inside one MODULES.md row; cards + queue) | route A |
| `plan-project` | engine B: the WHOLE project, many modules and waves, one plan per module made with plan-synth's scaffold (KIT: MODULES, ROADMAP, PLAN_latest) | route B |
| `plan-smart` | engine C: light, plan-only Bulgarian `PLAN_latest.md`, no CP blocks; NOKIT only | route C |
| `marketing-plan`, `sprint-plan`, `qa-plan`, `weekly-review-planning`, `planning-and-task-breakdown` | engine D: domain plans with their own structure; NOKIT only | route D |
| `plan-canvas` | review in the browser (`ecc-plan-canvas`; skip with one line if it is not on PATH) | the user wants to point at things |
| `plan-execution` | run ONE plan phase by phase | after "go" |
| `plan-fleet-execution` | N agents over many plans, claims verified; it knows nothing about the kit | after "go" with an agent count, or "зареди агентите" |

A part that does not load with `skill_view`: STOP and name it. Never rebuild it from memory.

## Procedure

0. **World.** `test -f tools/aw.py && test -f .aw/KIT_VERSION && echo KIT $(cat .aw/KIT_VERSION) || echo NOKIT`. KIT: the project's AGENTS.md and PLAYBOOK beat this skill, this is an ARCHITECT turn (write under `.hermes/plans/` only) and the engine's KIT MODE section decides where everything lands. Loaded in a Worker session: STOP (`python3 -I -B tools/aw.py ask 'plan requested in a worker session'`).
1. **Goal.** The text after the command, else the user's latest request; none: ask in one line and stop. Read only what the goal names (be-ambitious Rule 7): the project root, never parent or sibling folders. Steps 1-3 write nothing.
2. **Ambition pass.** `skill_view be-ambitious`; run its field, types, per-type and needs steps under its Rules 1-7. The task here is always "write the plan": its task-or-prompt split and its "Next: do it" do not apply, and the project is not executed or changed this turn (the engine's own dry-run, made in a copy OUTSIDE the project, is part of writing the plan). Print the brief, one short line each (about 160 characters at most); fill every line or write `skipped: <why>`:

   ```
   AMBITION BRIEF
   Field: <field> | Beyond-goal: <one line> (INFERRED)
   Types: <picked>; skipped <type>: <why>
   Raw material: <what, where> (have|missing)
   Methods: <tool or command - why>
   Ladder: R1 <understand> > R2 <decide> > R3 <replace the ritual>, cut at the highest rung that has a judge
   Judge: <command | named outside reviewer, never the plan's own author>
   Gate: PASS if <exact output or number> | FAIL if <exact> (from a measured baseline or the recipe)
   Stretch: <hard target, number + unit> | UNMEASURED until step 1
   Crew: <field: method; ...> | skipped
   Needs: <data, tool, access> (have|missing)
   ROUTE: <A|B|C|D> <skill> - <why, at most 8 words>
   ```

3. **Route** (never ask; take the smaller engine and say so on the ROUTE line):
   - KIT: A or B only, whatever else is said (C overwrites the kit's living `PLAN_latest.md`; the D skills write outside `.hermes/plans/` (`production/`, `tasks/`), and the Architect writes plan-layer files only).
   - The goal starts with an engine name and a colon (`plan-synth:`, `plan-project:`, `plan-smart:`, a domain skill): that engine, the user chose it.
   - A domain word (marketing / GTM, sprint, QA or test plan, weekly review, "break this spec into tasks"): D.
   - More than one module, milestone or workstream, many sessions, "цялостен", "за целия проект": B.
   - One goal in one module or one session, or a named file or function: A.
   - "Just a quick plan", no structure wanted: C.

   The user can answer with the letter to re-route; the engine archives the previous plan.
4. **Write.** `skill_view` the engine and follow it as written (its KIT or NOKIT rules, scaffolds, lint, verification). The brief enters it here:

   | Brief line | A `plan-synth` | B `plan-project` | C `plan-smart` | KIT (A or B) |
   |---|---|---|---|---|
   | Goal, beyond-goal | INPUT CONTEXT goal (DECLARED); beyond-goal under ASSUMPTIONS | master goal (DECLARED); beyond-goal in OPEN INPUTS | Goal; beyond-goal as a labelled assumption | `PLAN_latest.md` §1 = the Author's words only; beyond-goal in §3 as ASSUMED, plus `aw.py ask` if it would change scope |
   | Judge, Gate | DEFINITION OF DONE = ONE command + exact output | project DoD + each wave's Gate (`cmd => exact output`) | the success criterion of EVERY step | §1 DoD and card `## GATE`: a gate command |
   | Stretch | one line under the DoD | beside the DoD in the master | a line under the criteria | §4 risks / §6 as UNMEASURED, in no card gate |
   | Ladder | CP groups in rung order | R1 = wave 1, R2 = wave 2, R3 = last wave, each Gate green before the next | ordered steps | R1 cards now; R2, R3 as `BLOCKED/AUTHOR Q-NNN` rows without a card id |
   | Raw material, Methods | first CP reads the raw material, later CPs name the method | per module, the first step reads the raw material | first step reads the data | CENSUS card first |
   | Crew | read-only analysts | one analyst per module | skip | `SWARM.md` analysts |
   | Needs | OPEN INPUTS (max 3) | OPEN INPUTS (max 3) | unknowns | QUESTIONS rows (`aw.py ask`) |

   D: the engine's own structure; Judge becomes its north-star or success metric, Stretch the target beside it.

   A and C (NOKIT): end the plan with `## PHASE CHECKLIST (fleet triage)`, one `- [ ]` line per CP or step. The plan-synth template has no checkboxes (measured) and a plan without any is invisible to `plan-fleet-execution`; B's scaffold adds its own.
5. **Check** before replying:
   - Judge is a command with exact output, or a named outside reviewer with a pass and a fail condition. "Looks right" is not a judge.
   - Gate and Stretch are separate lines. The Gate comes from a measured baseline or the recipe (a threshold nobody can reach is a plan that never turns green); the Stretch is reported, not enforced; no baseline: `UNMEASURED until step 1`.
   - Every step that deletes, overwrites, spends, sends, publishes, commits or pushes starts with `NEEDS-GO:` (be-ambitious Rule 6). The executor stops there and asks.
   - Nothing is bigger than the goal: every module, CP or card traces to the goal text, a probe line or a brief line (Rule 1).
   - The engine's own verification ran; paste its last line.
6. **Reply.** The brief is already printed; add the engine's own reply contract, not the plan. User's language; ids, paths, markers, MEASURED / UNMEASURED stay Latin.
7. **Go** only on an explicit "go" / "изпълни". A go is not a go for a `NEEDS-GO:` step.
   - KIT: check `python3 -I -B tools/effort.py stage` first; roles follow fleet/roles.md (`START_PLAN.cmd` on `claude-opus-5-5` for §1, §3, §4 and queue acceptance; `START_ARCHITECT.cmd` on `claude-sonnet-5-5` for dry-run, cards/queue with card-lint L47 and §6; `START_WORKER.cmd` on `deepseek-worker` for the queue); hand-off = double-click `START_WORKER.cmd` or paste the queue's START BLOCK into the Worker. The Architect does not execute, except on an explicit "fix it"; `plan-fleet-execution` is never used in KIT (several writers).
   - NOKIT, one plan: `plan-execution`, its generic loop only (read with `read_file`, check state first, remaining phases in order, each phase's check, report). Its wiki, cron and profile steps are leftovers of one old plan. For a plan-synth plan: phase = CP, state check = its Idempotency guard, phase check = Verify + Exit criteria; on a failure run its Rollback, emit the FAILURE event and stop (no retry, LAW-2); tick the box only after Verify passed.
   - Many plans or an agent count: `plan-fleet-execution`. Its recon may leave the project root only when the go says "all plans"; otherwise pass the plan paths.
8. **Judge.** Run the Gate command and report in real numbers against Gate and Stretch: the raw tail or `UNMEASURED`. A Stretch missed and measured is a good result, a faked one is not (Rule 4). No gate output, no "done".

Review loop (optional): `plan-canvas` when the user wants to point at the plan. Its verdict replaces a typed yes.

## Example

Shape only, do not reuse its content. `/plan-ambitious make our nightly backup reliable`:

```
AMBITION BRIEF
Field: backup and disaster-recovery engineering | Beyond-goal: a restore is proven every week (INFERRED)
Types: Altitude, Depth; skipped Range: one system, one owner
Raw material: backup job logs and the last 30 restore attempts (missing)
Methods: restore into a scratch copy and diff checksums - proves the data, not the job exit code
Ladder: R1 find why runs fail > R2 decide retention and alert rules > R3 weekly automatic restore test
Judge: scratch restore + `sha256sum -c` over a 100-file sample
Gate: PASS if 100/100 files match | FAIL if any mismatch or a missing file
Stretch: full-set restore under 20 min | UNMEASURED until step 1
Crew: skipped
Needs: job logs (missing), a scratch disk (have)
ROUTE: A plan-synth - one system, one session
```

## Pitfalls

- Bigger instead of better: extra modules or phases nobody asked for. Ambition adds a judge, raw data and a ladder, not scope.
- Copying an engine's text into the plan by hand. The plan comes from the engine's template or scaffold; this skill adds only the brief.
- Rungs R2 and R3 are proposals (INFERRED). In KIT they never go straight into a card or §1.
- A Stretch inside a card gate, a queue `final=` or a `ratchet --raise`. Only the Architect raises the ratchet, once, to a measured count.
- Two writers. The Range crew are read-only analysts that return text; the planner is the only writer.
- A judge written by the executor that runs the step. Add one independent check where it matters (KIT: `.aw/checks.d/`).
- A second question on top of `plan-project` NOKIT, which already asks "kit or legacy?". Fold the brief's questions into that one.
- The word PASS directly followed by an equals sign, with or without spaces: Hermes' output redactor masks the value after it (measured), so the Gate arrives with its number gone. Write `PASS if ...` and `FAIL if ...`.

## Verification

- The brief shows every line of its template and ends with the ROUTE line; the engine's plan file exists and its own verification line is pasted.
- The project is unchanged: no file was written outside what the engine owns (`.hermes/plans/`, or the pack paths of `plan-project` NOKIT). The only runs were read-only probes and the engine's dry-run in a copy OUTSIDE the project.
- After a part changes: `python scripts/check_parts.py` prints `PARTS OK n=12 desc=56 twins=<k>`.
- Before relying on the chain: `python scripts/selftest.py` prints `SELFTEST OK`. No model needed; the engine checks need git-bash and the kit checks need the awkit checkout (`AWKIT_DIR`, else `~/Desktop/awkit`); a missing one is skipped, and said so.
- KIT: after a kit upgrade or an edit of this skill also run `plan-project/scripts/verify_kit_mode.py`: it walks the procedure of `plan-synth` and `plan-project` against the kit and prints `KIT-MODE PASS held=<n> failed=0`.

Version history: 1.3.0 (2026-11-12) kit 2.8.4: effort ladder (`tools/effort.py stage`), `START_PLAN.cmd` / `START_ARCHITECT.cmd` / `START_WORKER.cmd` (fleet/roles.md), card-lint L47, `related_skills` graph closed; Parts as of 2026-11-12: be-ambitious 2.2.0, plan-synth 1.2.0, plan-project 1.2.0, worker-v9 1.3.0, aw-kit-orchestration 1.9.0, aw-kit-architect 1.1.0. 1.2.0 KIT routing sentence corrected (the D skills write outside `.hermes/plans/`, they do not overwrite `PLAN_latest.md`), selftest checks what this skill says about the kit. 1.1.1 wording: the engine's dry-run in a copy outside the project is allowed. 1.1.0 Gate wording without the redactor trigger, engine override by name, a checklist for A and C, the plan-execution mapping for plan-synth plans, selftest. 1.0.0 first version.

# PROJECT MASTER PLAN — <project name & goal>

> generated <ISO8601> | protocol: **plan-project v1 (v3.5 laws)** | host `<os/shell>` | workspace `<native path>`
> project file: `.hermes/plans/PROJECT_latest.md` (fixed name, previous version archived) | module plans: `.hermes/plans/modules/PLAN-MOD-<id>-<slug>.md`
> target model: `<model>` | fleet: `/plan-fleet-execution`

## 0. PROJECT INPUT CONTEXT (auto-filled — provenance tag per field)

```yaml
[INPUT CONTEXT]:
  Project Name & Goal        : <project>          # DECLARED
  Primary Scope & Modules    : <n modules>        # DECLARED (:: list) / INFERRED
  Dependencies & External Seeds: <manifests, versions>   # DETECTED / ASSUMED
  System & Resource Limits   : <cpu, RAM, disk, gpu>     # DETECTED
  Execution Environment      : <OS, shell, cwd, timeout impl>  # DETECTED
  Definition of Done (DoD)   : <one executable command + threshold>  # DECLARED / ASSUMED
  Failure Escalation Endpoint: <$HERMES_HOME/logs/>       # DETECTED
  Git State                  : <repo, branch, dirty files>  # DETECTED
  Available Binaries         : <present/absent list>      # DETECTED
```

---

## I. PHASE PLAN (fleet triage reads these checkboxes)

- [ ] Phase 0 — intake: probe host, confirm module list, resolve OPEN INPUTS
- [ ] Phase 1 — fill every module plan (CP blocks, guards, rollbacks, per-module DoD)
- [ ] Phase 2 — execute wave 1 (see §III) and run its acceptance gate
- [ ] Phase 3 — execute wave 2, then the project DoD gate
- [ ] Phase 4 — hand-over: registry + archive updated, wiki/report filed

## II. MODULE REGISTRY

| ID | Module | Plan file | Depends on | CPs | Wave | Status |
|----|--------|-----------|------------|-----|------|--------|
| MOD-001 | <name> | `modules/PLAN-MOD-001-<slug>.md` | — | 0 | W1 | planned |

## III. WAVE DISPATCH TABLE

| Wave | Modules | Agents | File-ownership partition (one writer per file) | Acceptance gate |
|------|---------|--------|-----------------------------------------------|-----------------|
| W1 | MOD-001 | 1 | `<paths>` | `<command + threshold>` |

## IV. DEPENDENCY ORDER

`topological order` → waves. A wave is parallel-safe only when no two modules in it write the same file.

## V. GLOBAL ROLLBACK & ESCALATION

- Per-CP rollback lives in each module plan; the wave rollback is the union of its CPs' rollbacks.
- On any non-zero exit: halt → rollback → emit
  `{"status":"FAILURE","control_point":"<ID>","exit_code":<CODE>,"timestamp":"<ISO8601>"}` → escalate to `<path>`.

## VI. PROJECT DEFINITION OF DONE

```bash
<the single command that proves the whole project>   # expected: <output / exit code>
```

## VII. OPEN INPUTS (max 3)

1. <question + the one command that resolves it>

## VIII. ASSUMPTIONS (verify before run)

- <only real inferences, each labelled with source and date>

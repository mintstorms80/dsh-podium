#!/usr/bin/env bash
# scaffold_project.sh — whole-project plan pack (plan-project v1, plan-synth v3.5 laws).
# Creates: PROJECT_latest.md + modules/PLAN-MOD-<id>-<slug>.md (a real v3.5 plan per module,
# rendered by plan-synth/scripts/scaffold_plan.sh when present) + archive/ of everything replaced.
# Deterministic, non-interactive, idempotent: previous files are archived, never destroyed.
#
# Usage: scaffold_project.sh "<project name & goal>" "<mod1,mod2,mod3>" [out_dir]
#   out_dir default: $HERMES_PLAN_DIR, else $PWD/.hermes/plans
set -eu

PROJECT="${1:-}"
MODULES_CSV="${2:-}"
OUT_DIR="${3:-${HERMES_PLAN_DIR:-$PWD/.hermes/plans}}"
if [ -z "$PROJECT" ] || [ -z "$MODULES_CSV" ]; then
  printf 'usage: scaffold_project.sh "<project name & goal>" "<mod1,mod2,mod3>" [out_dir]\n' >&2
  exit 2
fi

# kit plan layer (AUDIT_LEDGER.md present): MODULES.md + cards are its registry, a second pack would only duplicate it
if [ -f "$OUT_DIR/AUDIT_LEDGER.md" ]; then
  printf 'REFUSED: %s holds a kit plan layer (AUDIT_LEDGER.md); use KIT MODE in plan-project SKILL.md or pass another out_dir\n' "$OUT_DIR" >&2
  exit 3
fi

HERMES_ROOT="${HERMES_HOME:-$HOME/.hermes}"
# the sibling category under the same skills root first (right for skills.external_dirs too), then the active profile
MODULE_RENDERER="$(cd "$(dirname "$0")" && pwd)/../../../software-development/plan-synth/scripts/scaffold_plan.sh"
[ -f "$MODULE_RENDERER" ] || MODULE_RENDERER="$HERMES_ROOT/skills/software-development/plan-synth/scripts/scaffold_plan.sh"

# ---------- probes (read-only, failure-tolerant) ----------
TS="$(date -Iseconds 2>/dev/null || date -u +%Y-%m-%dT%H:%M:%SZ)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TODAY="$(date +%Y-%m-%d)"
NATIVE_PWD="$(pwd -W 2>/dev/null || pwd)"
OS_NAME="$(uname -s 2>/dev/null || echo unknown)"
OS_REL="$(uname -r 2>/dev/null || echo unknown)"
ARCH="$(uname -m 2>/dev/null || echo unknown)"
case "$OS_NAME" in
  MSYS_NT-*|MINGW*|CYGWIN*) HOST="Windows + ${OS_NAME} (Git-Bash) | ${OS_NAME} ${OS_REL} ${ARCH}" ;;
  *)                        HOST="${OS_NAME} ${OS_REL} ${ARCH}" ;;
esac
USER_NAME="${USER:-${USERNAME:-unknown}}"
CPUS="$(nproc 2>/dev/null || echo "${NUMBER_OF_PROCESSORS:-unknown}")"
MEM="$(awk '/MemTotal/{printf "%.1f GiB RAM", $2/1048576}' /proc/meminfo 2>/dev/null || echo 'RAM unknown')"
DISK="$(df -h . 2>/dev/null | awk 'NR==2{print $4" free of "$2}' || echo unknown)"
GPU="$( (command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi --query-gpu=name,memory.total --format=csv,noheader 2>/dev/null | head -1) || echo none-detected)"
GIT_REPO="$(git rev-parse --is-inside-work-tree 2>/dev/null || echo false)"
GIT_BRANCH="$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo n/a)"
GIT_DIRTY="$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')"
TIMEOUT_IMPL="$(timeout --version 2>&1 | head -1)"
ESCALATION="$HERMES_ROOT/logs/"
MODEL="${HERMES_PLAN_MODEL:-deepseek-v4.1-flash}"
BINS=""
for b in timeout git docker jq curl gh node python3 python rsync sqlite3 ffmpeg rg; do
  if command -v "$b" >/dev/null 2>&1; then BINS="${BINS}${b}=present "; else BINS="${BINS}${b}=absent "; fi
done
DEPS=""
for f in pyproject.toml requirements.txt setup.py package.json Cargo.toml go.mod composer.json; do
  [ -f "$f" ] && DEPS="${DEPS}${f}; "
done
[ -n "$DEPS" ] || DEPS="none declared; "
DEPS="${DEPS}$(python --version 2>&1 | head -1)"
ENV_DESC="OS=${OS_NAME} ${OS_REL} ${ARCH}; shell=${SHELL:-?}; bash=${BASH_VERSION:-not-bash}; user=${USER_NAME}; cwd=${NATIVE_PWD}; timeout=[${TIMEOUT_IMPL}]"
LIMITS="cpu=${CPUS}; ${MEM}; disk=${DISK}; gpu=${GPU}"
GITSTATE="repo=${GIT_REPO}, branch=${GIT_BRANCH}, dirty_files=${GIT_DIRTY}"

# ---------- archive, never destroy ----------
mkdir -p "$OUT_DIR/modules" "$OUT_DIR/archive"
PROJECT_FILE="$OUT_DIR/PROJECT_latest.md"
if [ -f "$PROJECT_FILE" ]; then
  mv "$PROJECT_FILE" "$OUT_DIR/archive/PROJECT_${STAMP}.md"
  printf 'archived previous project plan -> %s\n' "$OUT_DIR/archive/PROJECT_${STAMP}.md" >&2
fi
for old in "$OUT_DIR"/modules/PLAN-MOD-*.md; do
  [ -e "$old" ] || continue
  # archive WITHOUT the PLAN- prefix: the fleet triage glob is `-iname '*plan*'`, so a stale
  # archived module can never be re-dispatched as live work.
  base="$(basename "$old" .md)"
  mv "$old" "$OUT_DIR/archive/${base#PLAN-}_${STAMP}.md"
done

slugify() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]' | tr -cs 'a-z0-9' '-' | sed -e 's/^-*//' -e 's/-*$//' | cut -c1-32; }

# ---------- helpers ----------
p_line() { printf '%s\n' "$1"; }

# ---------- one real v3.5 plan per module ----------
REG="$OUT_DIR/modules/.registry.$$.tmp"
: > "$REG"
MOD_LIST="$OUT_DIR/modules/.modules.$$.tmp"
printf '%s\n' "$MODULES_CSV" | tr ',' '\n' > "$MOD_LIST"
n=0
while IFS= read -r raw; do
  m="$(printf '%s' "$raw" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')"
  [ -n "$m" ] || continue
  n=$((n + 1))
  id="$(printf '%03d' "$n")"
  slug="$(slugify "$m")"
  [ -n "$slug" ] || slug="module-$id"
  wave=$(( (n - 1) / 3 + 1 ))
  target="$OUT_DIR/modules/PLAN-MOD-${id}-${slug}.md"
  tmp="$OUT_DIR/modules/.tmp-$id"
  mkdir -p "$tmp"
  if [ -f "$MODULE_RENDERER" ]; then
    bash "$MODULE_RENDERER" "${PROJECT} — module ${id}: ${m}" "$tmp" >/dev/null 2>&1 || true
    if [ -f "$tmp/PLAN_latest.md" ]; then mv "$tmp/PLAN_latest.md" "$target"; fi
  fi
  if [ ! -f "$target" ]; then
    printf 'module renderer unavailable (%s) — writing a v3.5-compatible stub\n' "$MODULE_RENDERER" >&2
    {
      printf '# MASTER OPERATIONAL PLAN — %s — module %s: %s\n\n' "$PROJECT" "$id" "$m"
      printf '> generated %s | protocol: plan-synth v3.5 laws | module %s of the project pack\n' "$TS" "$id"
      printf '> project master: `%s` | target model: `%s`\n\n' "$PROJECT_FILE" "$MODEL"
      printf '## 0. INPUT CONTEXT (auto-filled)\n\n```yaml\n[INPUT CONTEXT]:\n'
      printf '  Project Name & Goal         : %s                                  # DECLARED\n' "$PROJECT"
      printf '  Primary Scope & Modules     : module %s — %s                      # DECLARED\n' "$id" "$m"
      printf '  Dependencies & External Seeds: %s                      # DETECTED / ASSUMED\n' "$DEPS"
      printf '  System & Resource Limits    : %s         # DETECTED\n' "$LIMITS"
      printf '  Execution Environment       : %s   # DETECTED\n' "$ENV_DESC"
      printf '  Definition of Done (DoD)    : AUTO — one executable command + exact threshold (agent must synthesise)\n'
      printf '  Failure Escalation Endpoint : %s                      # DETECTED\n' "$ESCALATION"
      printf '```\n\n## I. LAWS — LAW-1 atomicity/idempotency, LAW-2 single-attempt fail-fast, LAW-3 timeout bounds,\nLAW-4 quote-safe Base64 transport. Full text: plan-synth/references/protocol-v3.5.md\n\n'
      printf '## II. CONTROL POINTS (six lines each)\n\n### CP-001 — <indivisible state change>\n\n**Purpose:**\n**Idempotency guard:**\n**Command:** `timeout --signal=KILL 300 <non-interactive cmd>`\n**Rollback:**\n**Verify:**\n**Exit criteria / DoD:**\n\n### CP-002 — <indivisible state change>\n\n(same six lines)\n\n### CP-003 — <verification / hand-off>\n\n(same six lines)\n\n'
    } > "$target"
  fi
  {
    printf '\n---\n\n## MODULE METADATA (project pack)\n\n'
    printf '| Field | Value |\n|---|---|\n'
    printf '| Project | %s |\n' "$PROJECT"
    printf '| Module ID | MOD-%s |\n' "$id"
    printf '| Module | %s |\n' "$m"
    printf '| Wave | W%s |\n' "$wave"
    printf '| Project master plan | `%s` |\n' "$PROJECT_FILE"
    printf '| Fleet dispatch | `plan-fleet-execution` skill |\n\n'
    printf '## PHASE CHECKLIST (fleet triage)\n\n'
    p_line '- [ ] CP-001 — <first indivisible state change>'
    p_line '- [ ] CP-002 — <second indivisible state change>'
    p_line '- [ ] CP-003 — <verification / hand-off>'
    p_line '- [ ] module gate — the module DoD command passes at the exact threshold'
    p_line '- [ ] evidence — path + command output recorded for every CP'
    printf '\n_rendered by plan-project/scripts/scaffold_project.sh on %s_\n' "$TODAY"
  } >> "$target"
  rm -rf "$tmp"
  printf '| MOD-%s | %s | `modules/%s` | fill | 0 | W%s | planned |\n' "$id" "$m" "$(basename "$target")" "$wave" >> "$REG"
done < "$MOD_LIST"
rm -f "$MOD_LIST"

if [ "$n" -eq 0 ]; then
  printf 'scaffold_project.sh: no modules parsed from "%s"\n' "$MODULES_CSV" >&2
  rm -f "$REG"
  exit 2
fi
WAVES=$(( (n + 2) / 3 ))

# ---------- project master ----------
{
  printf '# PROJECT MASTER PLAN — %s\n\n' "$PROJECT"
  printf '> generated %s | protocol: **plan-project v1 (plan-synth v3.5 laws)** | host `%s` | workspace `%s`\n' "$TS" "$HOST" "$NATIVE_PWD"
  printf '> project file: `%s` (fixed name; previous version in `archive/`) | modules: %s | waves: %s | target model: `%s`\n\n' "$PROJECT_FILE" "$n" "$WAVES" "$MODEL"
  printf '## 0. PROJECT INPUT CONTEXT (auto-filled — provenance tag per field)\n\n```yaml\n[INPUT CONTEXT]:\n'
  printf '  Project Name & Goal         : %s                       # DECLARED\n' "$PROJECT"
  printf '  Primary Scope & Modules     : %s modules — %s                       # DECLARED\n' "$n" "$MODULES_CSV"
  printf '  Dependencies & External Seeds: %s                      # DETECTED (manifests) / ASSUMED\n' "$DEPS"
  printf '  System & Resource Limits    : %s         # DETECTED\n' "$LIMITS"
  printf '  Execution Environment       : %s   # DETECTED\n' "$ENV_DESC"
  printf '  Definition of Done (DoD)    : AUTO — ONE executable command + exact threshold (agent must synthesise)   # ASSUMED\n'
  printf '  Failure Escalation Endpoint : %s                      # DETECTED\n' "$ESCALATION"
  printf '  Git State                   : %s                    # DETECTED\n' "$GITSTATE"
  printf '  Available Binaries          : %s                      # DETECTED\n' "$BINS"
  printf '```\n\n---\n\n## I. PHASE PLAN (the fleet triage reads these checkboxes)\n\n'
  p_line '- [ ] Phase 0 — intake: confirm the module list, resolve OPEN INPUTS'
  p_line '- [ ] Phase 1 — fill every module plan: CP blocks, guards, rollbacks, module DoD'
  p_line '- [ ] Phase 2 — execute wave 1 + run its acceptance gate'
  p_line "- [ ] Phase 3 — execute wave 2..W${WAVES}, then halt at the project DoD gate"
  p_line '- [ ] Phase 4 — hand-over: registry + archive updated, report filed'
  p_line ''
  printf '## II. MODULE REGISTRY\n\n| ID | Module | Plan file | Depends on | CPs | Wave | Status |\n|---|---|---|---|---|---|---|\n'
  cat "$REG"
  printf '\n## III. WAVE DISPATCH TABLE\n\n| Wave | Modules | Agents (max 3–4) | File-ownership partition (one writer per file) | Acceptance gate |\n|---|---|---|---|---|\n'
  w=1
  while [ "$w" -le "$WAVES" ]; do
    ids=""
    k=$(( (w - 1) * 3 + 1 ))
    while [ "$k" -le "$n" ] && [ "$k" -le $(( w * 3 )) ]; do
      ids="${ids}MOD-$(printf '%03d' "$k"), "
      k=$((k + 1))
    done
    printf '| W%s | %s | (fill) | (fill: no two modules in a wave write the same file) | (fill: command + threshold) |\n' "$w" "$(printf '%s' "$ids" | sed -e 's/, *$//')"
    w=$((w + 1))
  done
  printf '\n## IV. DEPENDENCY ORDER\n\nModules are listed in topological order; a wave is parallel-safe only when no two of its modules write the same file.\nRewrite the order here if the scan found a real dependency (import, shared file, ordering constraint).\n\n'
  printf '## V. GOVERNANCE & FAILURE PROTOCOL\n\n- LAW-1 atomic + convergent idempotency — a CP re-run 1..N times yields the identical state.\n- LAW-2 single-attempt fail-fast — on `$? != 0`: halt the workstream, run that CP rollback, emit\n  `{"status":"FAILURE","control_point":"<ID>","exit_code":<CODE>,"timestamp":"<ISO8601>"}`, propagate the code.\n- LAW-3 timeout bounds — `timeout --signal=KILL <DUR> <CMD>` (probe: `%s`); no interactive prompts.\n- LAW-4 quote-safe transport — Base64 / quoted heredoc only.\n- Escalation endpoint: `%s`.\n\n' "$TIMEOUT_IMPL" "$ESCALATION"
  printf '## VI. PROJECT DEFINITION OF DONE\n\n- Exit condition: AUTO — one measurable whole-project condition (agent must synthesise)\n- Proof command:\n\n```bash\n# <the single command that proves the whole project>   # expected: <output / exit code>\n```\n\n'
  printf '## VII. OPEN INPUTS (max 3 — each with the one command that resolves it)\n\n1. none — every INPUT CONTEXT field resolved by probe\n\n'
  printf '## VIII. ASSUMPTIONS (verify before run)\n\n- Module split and wave assignment are a first draft derived from the argument list, not a measurement.\n- Dependencies, file ownership and the DoD threshold are placeholders until the agent scans the workspace.\n\n'
  p_line '---'
  p_line ''
  printf '_generated by `plan-project/scripts/scaffold_project.sh` on %s — hand off to the `plan-fleet-execution` skill to dispatch the waves.\n' "$TODAY"
} > "$PROJECT_FILE"
rm -f "$REG"

printf '%s\n' "$PROJECT_FILE"
printf '%s\n' "$OUT_DIR/modules"
printf '[INFO] modules=%s waves=%s host=%s timeout=%s\n' "$n" "$WAVES" "$HOST" "$TIMEOUT_IMPL"
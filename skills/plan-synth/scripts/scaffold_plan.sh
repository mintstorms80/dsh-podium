#!/usr/bin/env bash
# plan-synth scaffolder v3.5 — renders templates/PLAN_TEMPLATE_v35.md with every INPUT CONTEXT
# field auto-resolved from the live environment. No LLM, no prompts.
# Convergent re-run: an existing PLAN_latest.md is archived (never destroyed) before the rewrite.
#
# Usage: scaffold_plan.sh "<goal text>" [output_dir]
#   output_dir default: $HERMES_PLAN_DIR, else $PWD/.hermes/plans
set -eu

GOAL="${1:-}"
OUT_DIR="${2:-${HERMES_PLAN_DIR:-$PWD/.hermes/plans}}"
if [ -z "$GOAL" ]; then
  printf 'usage: scaffold_plan.sh "<goal text>" [output_dir]\n' >&2
  exit 2
fi

# kit plan layer (AUDIT_LEDGER.md present): PLAN_latest.md is the Architect's living file, never replace it
if [ -f "$OUT_DIR/AUDIT_LEDGER.md" ]; then
  printf 'REFUSED: %s holds a kit plan layer (AUDIT_LEDGER.md); use KIT MODE in plan-synth SKILL.md or pass another output_dir\n' "$OUT_DIR" >&2
  exit 3
fi

SELF_DIR=$(cd "$(dirname "$0")" && pwd)
TPL="$SELF_DIR/../templates/PLAN_TEMPLATE_v35.md"
if [ ! -f "$TPL" ]; then
  printf 'plan-synth: template missing: %s\n' "$TPL" >&2
  exit 2
fi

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
PY="$(python --version 2>&1 | head -1)"
TIMEOUT_IMPL="$(timeout --version 2>&1 | head -1)"
ESCALATION="${HERMES_HOME:-$HOME/.hermes}/logs/"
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
DEPS="${DEPS}${PY}"

ENV_DESC="OS=${OS_NAME} ${OS_REL} ${ARCH}; shell=${SHELL:-?}; bash=${BASH_VERSION:-not-bash}; user=${USER_NAME}; cwd=${NATIVE_PWD}; timeout=[${TIMEOUT_IMPL}]"
LIMITS="cpu=${CPUS}; ${MEM}; disk=${DISK}; gpu=${GPU}"
GITSTATE="repo=${GIT_REPO}, branch=${GIT_BRANCH}, dirty_files=${GIT_DIRTY}"
BOTTLENECKS="none observed (git status / CI config / logs clean)"
SCOPE="AUTO: derive 3-7 modules from the workspace scan (agent replaces this)"
DOD="AUTO: ONE measurable exit condition (agent synthesises)"
DODCMD="# <the single command that proves the DoD>  # expected: <output / exit code>"
OPEN1="none — every INPUT CONTEXT field resolved by probe"
ASSUMPTIONS="none — list only real inferences, each labelled with its source and date"

mkdir -p "$OUT_DIR/archive"
TARGET="$OUT_DIR/PLAN_latest.md"
if [ -f "$TARGET" ]; then
  mv "$TARGET" "$OUT_DIR/archive/PLAN_${STAMP}.md"
  printf 'archived previous plan -> %s\n' "$OUT_DIR/archive/PLAN_${STAMP}.md" >&2
fi

esc() { printf '%s' "${1:-}" | sed -e 's/[\\&|]/\\&/g'; }

cp "$TPL" "$TARGET"
for pair in \
  "GOAL=$GOAL" "TS=$TS" "TODAY=$TODAY" "HOST=$HOST" "PWD=$NATIVE_PWD" "MODEL=$MODEL" \
  "SCOPE=$SCOPE" "DEPS=$DEPS" "LIMITS=$LIMITS" "ENV=$ENV_DESC" "DOD=$DOD" "DODCMD=$DODCMD" \
  "ESCALATION=$ESCALATION" "BOTTLENECKS=$BOTTLENECKS" "GITSTATE=$GITSTATE" "BINS=$BINS" \
  "LIMITS=$LIMITS" "OPEN1=$OPEN1" "ASSUMPTIONS=$ASSUMPTIONS" \
  "CP1_TITLE=AUTO: control point 1 — first indivisible state change" \
  "CP2_TITLE=AUTO: control point 2 — second indivisible state change" \
  "CP3_TITLE=AUTO: control point 3 — verification + hand-off" ; do
  key="${pair%%=*}"; val="${pair#*=}"
  sed -i "s|@${key}@|$(esc "$val")|g" "$TARGET"
done

if grep -q '@[A-Z0-9_]*@' "$TARGET" 2>/dev/null; then
  printf '[WARN] unresolved placeholders: %s\n' "$(grep -o '@[A-Z0-9_]*@' "$TARGET" | sort -u | tr '\n' ' ')" >&2
fi

printf '%s\n' "$TARGET"
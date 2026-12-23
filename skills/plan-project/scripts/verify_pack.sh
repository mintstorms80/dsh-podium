#!/usr/bin/env bash
# verify_pack.sh — plan-project pack integrity gate.
#
# Usage: verify_pack.sh [plan_dir]     # default: $PWD/.hermes/plans
# Exit 0 = the pack is safe to hand to `plan-fleet-execution`.
# Exit 1 = at least one failure printed above.
#
# Encodes the plan-project "Verification before replying" checklist so it is re-runnable
# after every fill, not just at scaffold time.
set -u

DIR="${1:-$PWD/.hermes/plans}"
fail=0

p_ok()   { printf 'OK   %s\n' "$1"; }
p_fail() { printf 'FAIL %s\n' "$1"; fail=1; }

[ -d "$DIR" ] || { printf 'FAIL plan dir not found: %s\n' "$DIR"; exit 1; }

# --- 1. master plan exists -------------------------------------------------
if [ -f "$DIR/PROJECT_latest.md" ]; then
  p_ok "PROJECT_latest.md present"
else
  p_fail "PROJECT_latest.md present"
  printf 'cannot continue without the master plan\n' >&2
  exit 1
fi

# --- 2. module plans exist, each with checkboxes and >=4 six-line CPs ------
shopt -s nullglob
MODULES=("$DIR"/modules/PLAN-MOD-*.md)
if [ "${#MODULES[@]}" -eq 0 ]; then
  p_fail "modules/PLAN-MOD-*.md present"
else
  p_ok "module plans found: ${#MODULES[@]}"
fi

for f in "$DIR/PROJECT_latest.md" "${MODULES[@]}"; do
  [ -e "$f" ] || continue
  # A checklist must EXIST for the pack to be well-formed. Whether its boxes are
  # OPEN is a separate dispatch-readiness question, not an integrity one: a module
  # whose CPs are all done is a COMPLETED plan, and counting only `- [ ]` reported
  # it as malformed ("checkboxes=0 ... invisible to fleet triage") the moment a
  # child ticked its boxes. Count open + ticked. (Matches the plan-fleet-execution
  # copy of this gate.)
  boxes=$(grep -c '^[[:space:]]*- \[ \]' "$f" || true)
  ticked=$(grep -ci '^[[:space:]]*- \[x\]' "$f" || true)
  boxes="${boxes:-0}"; ticked="${ticked:-0}"
  if [ "$((boxes + ticked))" -gt 0 ]; then
    p_ok "checkboxes=$((boxes + ticked)) $(basename "$f") (${boxes} open / ${ticked} done)"
  else
    p_fail "checkboxes=0 $(basename "$f") (no checklist at all — invisible to fleet triage)"
  fi
  if [ "$boxes" -eq 0 ] && [ "$ticked" -gt 0 ]; then
    printf 'NOTE  %s: no open boxes - module complete, nothing left to dispatch\n' "$(basename "$f")"
  fi
done

for f in "${MODULES[@]}"; do
  [ -e "$f" ] || continue
  base=$(basename "$f")
  cp=$(grep -c '^### CP-' "$f")
  [ "$cp" -ge 4 ] || p_fail "CP blocks=$cp (need >=4) $base"
  for key in '\*\*Idempotency guard:\*\*' '\*\*Command:\*\*' '\*\*Rollback:\*\*' '\*\*Verify:\*\*' '\*\*Exit criteria / DoD:\*\*'; do
    n=$(grep -c "^$key" "$f")
    [ "$n" -eq "$cp" ] || p_fail "six-line CP key count=$n vs CP=$cp ($key) $base"
  done
done

# --- 3. registry rows == module plan files, every path resolves ------------
rows=$(grep -c '^| MOD-' "$DIR/PROJECT_latest.md")
files=${#MODULES[@]}
if [ "$rows" -eq "$files" ]; then
  p_ok "registry rows=$rows == module plans=$files"
else
  p_fail "registry rows=$rows != module plans=$files"
fi

missing=0
while IFS= read -r rel; do
  [ -n "$rel" ] || continue
  if [ -f "$DIR/$rel" ]; then
    :
  else
    p_fail "registry path does not resolve: $rel"
    missing=$((missing + 1))
  fi
done < <(grep -o 'modules/PLAN-MOD-[A-Za-z0-9._-]*\.md' "$DIR/PROJECT_latest.md" | sort -u)
[ "$missing" -eq 0 ] && p_ok "all registry paths resolve"

# --- 4. waves carry ownership + gate ---------------------------------------
wav=$(grep -c '^| W[0-9] | MOD-' "$DIR/PROJECT_latest.md")
[ "$wav" -ge 1 ] && p_ok "wave rows with modules=$wav" || p_fail "wave rows with modules=$wav"

# --- 5. leftover scaffold placeholders in the LIVE pack --------------------
ph=$(grep -rn '(fill\|AUTO: \|<indivisible state change>' "$DIR/PROJECT_latest.md" "${MODULES[@]}" 2>/dev/null | wc -l)
[ "$ph" -eq 0 ] && p_ok "no scaffold placeholders" || p_fail "scaffold placeholders remain: $ph (grep '(fill\|AUTO: \|<indivisible' the pack)"

# --- 6. fleet glob hygiene: nothing else in the tree is re-dispatchable -----
# A file under a 'stale-*' quarantine directory is parked on purpose (its own directory
# name lacks 'plan'); everything else matching the glob is stale live work that the
# fleet would re-dispatch. Exclude nothing else.
stale=0
while IFS= read -r f; do
  [ -n "$f" ] || continue
  p_fail "matches fleet glob '*plan*' but is not live work: $f"
  stale=$((stale + 1))
done < <(find "$DIR" -iname '*plan*.md' -type f \
            ! -name 'PROJECT_latest.md' ! -name 'PLAN-MOD-*.md' \
            ! -path '*/stale-*/*')
[ "$stale" -eq 0 ] && p_ok "no stale *plan* files outside modules/ (quarantine excluded)"

# --- verdict ----------------------------------------------------------------
if [ "$fail" -eq 0 ]; then
  printf 'PACK OK  (%s)\n' "$DIR"
  exit 0
fi
printf 'PACK BROKEN  (%s)\n' "$DIR"
exit 1

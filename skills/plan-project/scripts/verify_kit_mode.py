#!/usr/bin/env python3
"""verify_kit_mode.py - proves that KIT MODE of /plan-project and /plan-synth still matches the Architect-Worker kit.

Builds a throw-away kit project, walks the procedure the two skills prescribe, executes every command whose output the
skill text states, checks every kit file/section it names, and tests the two scaffolder guards. Exit 0 only if every
claim holds. Run it after a kit upgrade and after editing either skill:

    python3 verify_kit_mode.py [KIT_DIR]        (default: ~/Desktop/awkit)

Needs python3 and Git's bash (a bare `bash` seen from Python on Windows can be WSL: this script finds Git's bash itself;
no Git bash -> the guard tests are reported as SKIP, never as PASS)."""
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve()
PP = HERE.parent.parent                     # .../skills/planning/plan-project
PS = PP.parent.parent / "software-development" / "plan-synth"
KIT = Path(sys.argv[1] if len(sys.argv) > 1 else "~/Desktop/awkit").expanduser().resolve()
PAY = KIT / "payload"
PY = sys.executable
res, skipped = [], []


def claim(label, ok, got=""):
    res.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + label + ("" if ok else "  <- " + str(got).replace("\n", " | ")[:260]))


def rm(f, p, e):
    os.chmod(p, stat.S_IWRITE)
    f(p)


def run(args, cwd, env=None):
    e = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    e["PYTHONIOENCODING"] = "utf-8"
    e.update(env or {})
    r = subprocess.run(args, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace", env=e)
    return r.returncode, ((r.stdout or "") + (r.stderr or "")).replace("\r", "").strip()


def aw(p, *a):
    return run([PY, "-I", "-B", "tools/aw.py", *a], p)


def w(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="")


def find_bash():
    for c in (shutil.which("bash") or "", "C:/Program Files/Git/bin/bash.exe", "C:/Program Files/Git/usr/bin/bash.exe"):
        if c and Path(c).is_file() and "system32" not in c.lower().replace("\\", "/"):
            return c
    return None


ROTE = """# {cid} - {title}
Status: READY | Lane: ROTE | Depends: {dep} | Module: {mod} | Author decisions needed: none

## GOAL
After this card `{path}` exists, proven by `GATE OK count=3 min=3`.

## OWNS
- {path}

## READ-ONLY
- everything else

## PRE-FLIGHT
| # | Command | Expected |
|---|---|---|
| 1 | `timeout --signal=KILL 590 bash tools/gate.sh pre-{cid}` | `GATE OK count=3 min=3` |
| 2 | `timeout --signal=KILL 120 python3 -I -B tools/aw.py integrity` | `INTEGRITY OK frozen=0 metrics=0` |

## BACKUP
`timeout --signal=KILL 120 python3 -I -B tools/aw.py start {cid}`
NEW: {path}

## STEPS
| # | Action | Expected |
|---|---|---|
| 1 | write `{path}` (block below) | `file exists` |

```bash
cat > {path} <<'EOF'
x = 1
EOF
```

## RED PROOF
n/a - characterization: the check must pass on the first run

## GATE
CHAIN: ran=3 +0 -> ran=3 (MEASURED)
| # | Command | Expected |
|---|---|---|
| 1 | `timeout --signal=KILL 590 bash tools/gate.sh {cid}` | `GATE OK count=3 min=3` |
| 2 | `timeout --signal=KILL 300 env OWNS='{path}' bash tools/re_audit.sh {cid}` | `AUDIT PASS` |

## INVARIANTS
- no frozen file, no new dependency, no commit

## STOP
Mismatch => ROLLBACK, FAIL format, `--ask`.

## ROLLBACK
`python3 -I -B tools/aw.py restore {cid}` => `RESTORED 0 file(s) from backups/{cid}/`.

## EVIDENCE
gate_output/{cid}.txt + WORKLOG entry.

## AFTER
Architect: re-baseline? no.

## DRY-RUN PROOF
```
$ bash tools/gate.sh pre-{cid}
GATE OK count=3 min=3
```
"""

TMP = Path(tempfile.mkdtemp(prefix="verify_kit_mode_"))
try:
    # ------------------------------------------------------------------ 1. project in the state the skills expect (genesis done)
    run([PY, "-B", str(KIT / "init_project.py"), str(TMP / "p"), "--name", "Walk", "--lang", "bg", "--owner", "Ivo"], TMP)
    P = TMP / "p"
    w(P / "tests/__init__.py", "")
    w(P / "tests/test_a.py", "import unittest\nclass T(unittest.TestCase):\n    def test_1(self): pass\n    def test_2(self): pass\n    def test_3(self): pass\n")
    ke = (P / "tools/kit.env").read_text(encoding="utf-8")
    ke = re.sub(r"(?m)^TEST_CMD=.*$", lambda m: "TEST_CMD=" + PY.replace("\\", "/") + " -I -B -m unittest discover -s tests -t .", ke)
    ke = re.sub(r"(?m)^COUNT_REGEX=.*$", lambda m: r"COUNT_REGEX=Ran ([0-9]+) tests?", ke)
    w(P / "tools/kit.env", ke)
    w(P / ".gitignore", ".env\nbackups/\nkit_stage/\n")
    aw(P, "gate", "baseline")
    aw(P, "ratchet", "--raise", "3", "--i-am-architect")
    aw(P, "integrity", "--write-baseline", "--i-am-architect")
    _, doc = aw(P, "doctor")
    _, rat = aw(P, "ratchet")
    _, itg = aw(P, "integrity")
    claim("step 0: genesis true (no DOCTOR FAIL, RATCHET min_tests=3, INTEGRITY OK)", "DOCTOR FAIL" not in doc and "RATCHET min_tests=3" in rat and itg.startswith("INTEGRITY OK"), (doc[-100:], rat, itg))
    probe = "test -f tools/aw.py && test -f .aw/KIT_VERSION && echo KIT $(cat .aw/KIT_VERSION) || echo NOKIT"
    bash = find_bash()
    if bash:
        _, kp = run([bash, "-c", probe], P)
        _, np_ = run([bash, "-c", probe], TMP)
        claim("probe: KIT <version> inside the project, NOKIT outside", re.fullmatch(r"KIT \d+\.\d+\.\d+", kp) is not None and np_ == "NOKIT", (kp, np_))
    else:
        skipped.append("probe")
    # ------------------------------------------------------------------ 2. modules
    md = (P / ".hermes/plans/MODULES.md").read_text(encoding="utf-8")
    md = md.replace(
        "| M-01 | core | EXAMPLE: shared library | src/core/**,tests/core/**,tests/conftest.py | - | W-1 | bash tools/gate.sh M-01 | architect | EXAMPLE |\n"
        "| M-02 | api | EXAMPLE: HTTP layer on core | src/api/**,tests/api/** | M-01 | W-2 | bash tools/gate.sh M-02 | author | EXAMPLE |\n",
        "| M-01 | core | INFERRED: shared library | src/core/**,tests/core/** | - | W-1 | bash tools/gate.sh M-01 | architect | PLANNED |\n"
        "| M-02 | api | INFERRED: HTTP layer on core | src/api/**,tests/api/** | M-01 | W-2 | bash tools/gate.sh M-02 | author | PLANNED |\n")
    md = md.replace("| W-1 | M-01 | tests/conftest.py -> M-01 |", "| W-1 | M-01 | none shared |")
    w(P / ".hermes/plans/MODULES.md", md)
    _, mo = aw(P, "modules")
    claim("step 2: MODULES OK modules=2 waves=2 after replacing the EXAMPLE rows in place", mo.splitlines()[-1].startswith("MODULES OK modules=2 waves=2"), mo)
    _, nm = aw(P, "next-id", "M")
    claim("step 2: next-id M gives the id after the two real modules (M-03)", nm == "M-03", nm)
    # ------------------------------------------------------------------ 3. roadmap ids
    _, ph = aw(P, "next-id", "PH")
    claim("step 3: next-id PH after the template's PH-0/PH-1 rows is PH-02", ph == "PH-02", ph)
    # ------------------------------------------------------------------ 4. PLAN_latest.md backup + append
    plan = P / ".hermes/plans/PLAN_latest.md"
    bfile = P / ".hermes/plans/backups" / f"PLAN_latest.{time.strftime('%Y-%m-%d')}.md"
    claim("step 4: .hermes/plans/backups/ exists in a fresh install and the backup name is free", bfile.parent.is_dir() and not bfile.exists(), bfile)
    shutil.copyfile(plan, bfile)
    before = plan.read_text(encoding="utf-8")
    w(plan, before + "\n## goal: two modules\n- DoD: `bash tools/gate.sh final` => `GATE OK count=3 min=3`\n")
    heads = lambda t: re.findall(r"(?m)^## .+$", t)
    claim("step 4: PLAN_latest.md keeps every section and the backup holds the old bytes",
          all(h in heads(plan.read_text(encoding="utf-8")) for h in heads(before)) and bfile.read_text(encoding="utf-8") == before)
    # ------------------------------------------------------------------ 5. cards + queue
    _, t1 = aw(P, "next-id", "T")
    claim("step 5: next-id T on the fresh plan layer is T-001", t1 == "T-001", t1)
    w(P / ".hermes/plans/cards/T-001.md", ROTE.format(cid="T-001", title="core module", dep="-", mod="M-01", path="src/core/a.py"))
    _, t2 = aw(P, "next-id", "T")
    claim("step 5: next-id T sees the card just written (its '# T-001 - ...' title)", t2 == "T-002", t2)
    w(P / ".hermes/plans/cards/T-002.md", ROTE.format(cid="T-002", title="api module", dep="T-001", mod="M-02", path="src/api/b.py"))
    for cid in ("T-001", "T-002"):
        _, dr = aw(P, "dry-run", cid)
        cp = P / f".hermes/plans/cards/{cid}.md"
        ct = cp.read_bytes().decode("utf-8")
        assert ct.endswith("```\n") and dr.strip(), dr
        w(cp, ct[:-4] + f"$ python3 -I -B tools/aw.py dry-run {cid}\n{dr.splitlines()[0]}\n```\n")
        _, cl = aw(P, "card-lint", cid, "--strict")
        claim(f"step 5: card-lint {cid} --strict -> CARD-LINT OK errors=0 warn=0", cl.splitlines()[-1] == "CARD-LINT OK errors=0 warn=0", cl)
    qf = ".hermes/plans/cards/QUEUE_2026-11-01.md"
    w(P / qf, "# QUEUE 2026-11-01 - Walk - cards T-001..T-002\nBaseline (MEASURED 2026-11-01, HEAD none): 3 passed | INTEGRITY OK | RATCHET min_tests=3\n"
              "Chain: base=3 | T-001:+0 T-002:+0 | final=3\nArithmetic: base = live ratchet floor. final = base + sum(k).\nOrder: only READY cards.\n\n"
              "| # | ID | Lane | Adds | Depends | On FAIL | Title |\n|---|---|---|---|---|---|---|\n"
              "| 1 | T-001 | ROTE | +0 | - | STOP | core module |\n| 2 | T-002 | ROTE | +0 | T-001 | CONTINUE | api module |\n\n"
              "On FAIL: CONTINUE = no later card shares a file with this one; STOP = a later card depends on it.\n")
    _, qc = aw(P, "queue-check", qf)
    claim("step 6: queue-check -> a line QUEUE-CHECK OK chain=3 -> ... -> 3, then the last line QUEUE-CHECK integrity: INTEGRITY OK", any(l.startswith("QUEUE-CHECK OK chain=3") for l in qc.splitlines()) and qc.splitlines()[-1].startswith("QUEUE-CHECK integrity: INTEGRITY OK"), qc)
    claim("step 6: the real queue-check line adds '; after all PASS: ratchet --raise', and no QUEUE-WARN is printed on a queue without a QUEUE DONE line", "; after all PASS: ratchet --raise" in qc and "QUEUE-WARN" not in qc, qc)
    kv = tuple(int(x) for x in (PAY / ".aw/KIT_VERSION").read_text(encoding="utf-8").strip().split("."))
    claim(f"kit version {kv} is at least 2.0.2 (the skills say 'kit 2.0.2+' for the one-Chain-line queue template)", kv >= (2, 0, 2), kv)
    claim("QUEUE.template.md has exactly one line starting with Chain: (queue-check counts indented ones)", sum(1 for ln in (PAY / ".hermes/plans/cards/QUEUE.template.md").read_text(encoding="utf-8").splitlines() if ln.strip().startswith("Chain:")) == 1)
    _, ask = aw(P, "ask", "Which timeout should the api module use? options: 30 s (default) / 60 s")
    claim("worker/architect channel: aw.py ask -> ASKED Q-001", ask == "ASKED Q-001", ask)
    _, t3 = aw(P, "next-id", "T")
    claim("after two cards next-id T is T-003", t3 == "T-003", t3)

    # ------------------------------------------------------------------ 3. what the skill TEXT claims
    engine_help = aw(P, "--help")[1]
    engine_cmds = set(re.findall(r"(?m)^  ([a-z][a-z-]+)\b", engine_help))
    payload_names = {x.name for x in PAY.rglob("*") if x.is_file()}
    rd = lambda rel: (PAY / rel).read_text(encoding="utf-8")
    START, PLAYBOOK, PATTERNS, ARCH, PLAN = rd(".hermes/plans/START_BLOCKS.md"), rd(".hermes/plans/PLAYBOOK.md"), rd(".hermes/plans/CARD_PATTERNS.md"), rd(".hermes/prompts/ARCHITECT.md"), rd(".hermes/plans/PLAN_latest.md")
    MODS, ROAD, QT, AGENTS = rd(".hermes/plans/MODULES.md"), rd(".hermes/plans/ROADMAP.md"), rd(".hermes/plans/cards/QUEUE.template.md"), rd("AGENTS.md")
    HL = (KIT / "docs/HONEST_LIMITS.md").read_text(encoding="utf-8")
    for name, path in (("plan-project", PP / "SKILL.md"), ("plan-synth", PS / "SKILL.md")):
        raw = path.read_bytes()
        txt = raw.decode("utf-8")
        cr, lf = raw.count(b"\r\n"), raw.count(b"\n") - raw.count(b"\r\n")
        claim(f"{name}: one line-ending style (crlf={cr} bare-lf={lf})", cr == 0 or lf == 0, (cr, lf))
        m = re.search(r"(?ms)^## KIT MODE - decide the world first\r?\n(.*?)(?=^## (?!KIT MODE))", txt)
        claim(f"{name}: KIT MODE section exists", m is not None)
        if not m:
            continue
        block = m.group(1)
        used = set(re.findall(r"aw\.py (?:-I -B )?([a-z][a-z-]+)", block))
        claim(f"{name}: every aw.py subcommand it names exists ({sorted(used)})", used <= engine_cmds, used - engine_cmds)
        for cmd, out in re.findall(r"`((?:python3 -I -B tools/aw\.py|bash tools/gate\.sh) [^`]+)` -> `([^`]+)`", block):
            cmd2 = cmd.replace("<ID>", "T-001").replace("<file>", qf)
            if cmd2.startswith("bash "):
                if not bash:
                    skipped.append(cmd2)
                    continue
                got = run([bash, "-c", cmd2], P)[1]
            else:
                got = run([PY, "-I", "-B"] + cmd2.split()[3:], P)[1]
            rx = re.sub(r"<[A-Za-z]+>", ".+?", re.escape(out).replace(r"\ ", " ").replace(r"\<", "<").replace(r"\>", ">"))
            claim(f"{name}: `{cmd2.replace('python3 -I -B tools/aw.py ', 'aw.py ')}` prints `{out}`", re.search(rx, got) is not None, got[-200:])
        for f in sorted(set(re.findall(r"`((?:[A-Za-z_.]+/)*[A-Za-z_]+(?:\.template)?\.md)`", block))):
            base = f.rsplit("/", 1)[-1]
            ok = base in payload_names or (KIT / f).is_file() or base in {"SKILL.md", "QUESTIONNAIRE_<date>.md", "PROJECT_latest.md"} or base.startswith(("QUEUE_", "PLAN_latest."))
            claim(f"{name}: file `{f}` exists in the kit", ok)
        claim(f"{name}: PLAYBOOK section 2 laws (LAW-5..LAW-10) and section 4 file ownership exist", all(s in PLAYBOOK for s in ("## 2. Laws", "LAW-5 SECRETS", "LAW-10 GENERATED", "## 4. File ownership")))
        claim(f"{name}: START_BLOCKS has BLOCK 0 steps 3,6,7,8 and BLOCK Q", all(s in START for s in ("## BLOCK 0", "\n3 CONFIG", "\n6 FIRST AUDIT", "\n7 PLAN+MODULES+ROADMAP", "\n8 FIRST QUEUE", "## BLOCK Q")))
        claim(f"{name}: CARD_PATTERNS sections 3-4 and the ROTE/CENSUS/SPEC lanes exist", "## 3. Lanes and executors" in PATTERNS and "## 4. Recurring card shapes" in PATTERNS and all(x in PATTERNS for x in ("| ROTE |", "| CENSUS |", "| SPEC |")))
        claim(f"{name}: ARCHITECT.md has the output shape and `Dry-run: UNMEASURED`", "## Output shape" in ARCH and "Dry-run: UNMEASURED" in ARCH)
        claim(f"{name}: AGENTS.md rule #1 exists", "Rule #1 - NOTHING IS INVENTED" in AGENTS)
        claim(f"{name}: PLAN_latest sections 1,2,3,4,6 + BLOCKED/AUTHOR + the four tags exist", all(s in PLAN for s in ("## 1. Passport", "## 2. Facts", "## 3. Assumptions", "## 4. Risks", "## 6. Queue", "BLOCKED/AUTHOR", "DETECTED = a command printed it", "DECLARED")))
        claim(f"{name}: HONEST_LIMITS item 13 is the card-lint subset statement", re.search(r"(?m)^13\. \*\*`card-lint` is a subset", HL) is not None)
        claim(f"{name}: the queue template carries its own START BLOCK", "## START BLOCK" in QT)
        claim(f"{name}: the PLAN_latest backup command creates backups/ first and never overwrites (older installs have no backups/)", "mkdir -p .hermes/plans/backups && cp -n .hermes/plans/PLAN_latest.md .hermes/plans/backups/PLAN_latest.<date>.md" in block)
        bad = re.findall(r'(?m)^bash "\$HERMES_HOME/skills/[^"]+scripts/scaffold_[a-z]+\.sh"', txt)
        claim(f"{name}: no executable line still uses the $HERMES_HOME/skills/... script path", not bad, bad)
    claim("plan-project: MODULES template has exactly the two EXAMPLE rows", len(re.findall(r"(?m)^\| M-0\d \|.*EXAMPLE", MODS)) == 2)
    claim("plan-project: ROADMAP template has PH-0 (running queue), PH-1 and the Addendum rule", "| PH-0 |" in ROAD and "| PH-1 |" in ROAD and "Current work" in ROAD and "## Addendum <YYYY-MM-DD>" in ROAD)

    # ------------------------------------------------------------------ 4. the two scaffolders: guard + renderer path
    sp, sj = PS / "scripts/scaffold_plan.sh", PP / "scripts/scaffold_project.sh"
    if not bash:
        skipped.append("scaffolder guards (no Git bash found)")
    else:
        def sh(script, args, cwd):
            rc, out = run([bash, str(script).replace("\\", "/"), *args], cwd)
            return rc, out

        def sha(p):
            import hashlib
            return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:12]

        claim("bash -n scaffold_plan.sh and scaffold_project.sh", run([bash, "-n", str(sp).replace("\\", "/")], TMP)[0] == 0 and run([bash, "-n", str(sj).replace("\\", "/")], TMP)[0] == 0)
        ga, gb = TMP / "ga", TMP / "gb"
        shutil.copytree(P, ga)
        shutil.copytree(P, gb)
        h0 = sha(ga / ".hermes/plans/PLAN_latest.md")
        rc, out = sh(sp, ["demo goal"], ga)
        claim("kit project: scaffold_plan.sh exits 3 with REFUSED:, PLAN_latest.md unchanged, no archive/",
              rc == 3 and "REFUSED:" in out and sha(ga / ".hermes/plans/PLAN_latest.md") == h0 and not (ga / ".hermes/plans/archive").exists(), (rc, out[-160:]))
        rc, out = sh(sj, ["Walk", "core,api"], gb)
        claim("kit project: scaffold_project.sh exits 3 with REFUSED:, no PROJECT_latest.md, no modules/",
              rc == 3 and "REFUSED:" in out and not (gb / ".hermes/plans/PROJECT_latest.md").exists() and not (gb / ".hermes/plans/modules").exists(), (rc, out[-160:]))
        rc, out = sh(sp, ["demo goal", ".hermes/plans/synth"], ga)
        claim("kit project: an explicit other output_dir works and leaves the kit PLAN_latest.md alone",
              rc == 0 and (ga / ".hermes/plans/synth/PLAN_latest.md").is_file() and sha(ga / ".hermes/plans/PLAN_latest.md") == h0, (rc, out[-160:]))
        gc, gd = TMP / "gc", TMP / "gd"
        gc.mkdir()
        gd.mkdir()
        rc1, _ = sh(sp, ["demo goal"], gc)
        time.sleep(1.2)
        rc2, _ = sh(sp, ["demo goal two"], gc)
        first = (gc / ".hermes/plans/PLAN_latest.md").read_text(encoding="utf-8").splitlines()[0]
        n = len(list((gc / ".hermes/plans/archive").glob("*"))) if (gc / ".hermes/plans/archive").is_dir() else 0
        claim("no kit: scaffold_plan.sh twice -> rc 0/0, plan heading kept, previous plan archived", rc1 == 0 and rc2 == 0 and n == 1 and first.startswith("# MASTER OPERATIONAL PLAN"), (rc1, rc2, n, first))
        rc, out = sh(sj, ["Walk", "core,api"], gd)
        mp = gd / ".hermes/plans/modules/PLAN-MOD-001-core.md"
        claim("no kit: scaffold_project.sh finds the real module renderer (no stub) and writes the pack",
              rc == 0 and "renderer unavailable" not in out and (gd / ".hermes/plans/PROJECT_latest.md").is_file() and mp.is_file()
              and "II. CONTROL POINTS" in mp.read_text(encoding="utf-8"), (rc, out[-200:]))
finally:
    shutil.rmtree(TMP, onexc=rm)

print(f"\nKIT-MODE {'PASS' if all(res) else 'FAIL'} held={sum(res)} failed={len(res) - sum(res)} skipped={len(skipped)}" + (f" ({'; '.join(skipped)})" if skipped else "") + f" kit={KIT}")
sys.exit(0 if all(res) else 1)

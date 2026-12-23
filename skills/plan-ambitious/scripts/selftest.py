#!/usr/bin/env python3
"""Self-test for plan-ambitious: stdlib only, no model, no network.

    python selftest.py   ->   SELFTEST OK ran=<n> skipped=<k>   |   SELFTEST FAIL <names>   (exit 1)

Checks: parts + twins + description, the brief template and the redactor-safe wording, the engine scaffolds,
their KIT guards and the gate negative controls (need git-bash), the canvas CLI, and what this skill says about the kit
(needs the awkit checkout: AWKIT_DIR, else ~/Desktop/awkit). A missing prerequisite is skipped, and said so.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_parts as cp  # noqa: E402

TEXT = (cp.SKILL / "SKILL.md").read_text(encoding="utf-8")
ran, skipped, failed = 0, [], []


def t(name, ok, note=""):
    global ran
    ran += 1
    print(("ok    " if ok else "FAIL  ") + name + ("" if ok or not note else " - " + note))
    if not ok:
        failed.append(name)


def git_bash():
    for b in (shutil.which("bash"), r"C:\Program Files\Git\bin\bash.exe"):
        if not b or not os.path.exists(b):
            continue
        try:
            u = subprocess.run([b, "-c", "uname -s"], capture_output=True, text=True, timeout=30).stdout.strip()
        except Exception:
            continue
        if u and (os.name != "nt" or u.startswith(("MSYS", "MINGW"))):  # on Windows plain bash.exe may be WSL
            return b
    return None


def sh(b, script, *args):
    r = subprocess.run([b, Path(script).as_posix(), *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=180)
    return r.returncode, r.stdout + r.stderr


problems, info = cp.check()
t("parts resolve, twins identical, description <= 60", not problems, "; ".join(problems))

brief = (re.search(r"AMBITION BRIEF\n(.*?)```", TEXT, re.S) or [None, ""])[1]
keys = ["Field:", "Types:", "Raw material:", "Methods:", "Ladder:", "Judge:", "Gate:", "Stretch:", "Crew:", "Needs:", "ROUTE:"]
t("brief template has all 11 keys", all(k in brief for k in keys), str([k for k in keys if k not in brief]))
t("no PASS-equals wording (Hermes redactor masks it)", not re.search(r"PASS\s*=", TEXT))
ver = re.search(r"^version:\s*(\d+)\.(\d+)\.(\d+)", TEXT, re.M)
v = ".".join(ver.groups()) if ver else "?"
t("version agrees in frontmatter, H1 and description",
  bool(ver) and f"# Plan ambitious (v{v})" in TEXT and f'description: "v{ver.group(1)} - ' in TEXT, f"version={v}")

cat = cp.catalog()


def script(skill, rel):
    return next((p.parent / rel for p in cat.get(skill, []) if (p.parent / rel).exists()), None)


b = git_bash()
S = dict(synth=script("plan-synth", "scripts/scaffold_plan.sh"), proj=script("plan-project", "scripts/scaffold_project.sh"),
         vproj=script("plan-project", "scripts/verify_pack.sh"), vfleet=script("plan-fleet-execution", "scripts/verify_pack.sh"))
if not b or not all(S.values()):
    skipped.append("engines: " + ("no git-bash" if not b else f"missing scripts {[k for k, x in S.items() if not x]}"))
else:
    tmp = Path(tempfile.mkdtemp(prefix="plan_ambitious_"))
    try:
        a, kit, pk = tmp / "a", tmp / "kit", tmp / "b"
        rc, out = sh(b, S["synth"], "selftest goal", a.as_posix())
        plan = a / "PLAN_latest.md"
        cps = len(re.findall(r"^### CP-", plan.read_text(encoding="utf-8"), re.M)) if plan.exists() else 0
        t("A: plan-synth scaffold writes PLAN_latest.md with CP blocks", rc == 0 and cps >= 4, f"rc={rc} cp={cps}")
        rc, out = sh(b, S["synth"], "selftest goal 2", a.as_posix())
        t("A: a re-run archives the previous plan", rc == 0 and any((a / "archive").glob("PLAN_*.md")), f"rc={rc}")
        kit.mkdir()
        (kit / "AUDIT_LEDGER.md").write_text("", encoding="utf-8")
        for name, key, made in (("plan-synth", "synth", "PLAN_latest.md"), ("plan-project", "proj", "PROJECT_latest.md")):
            args = ("x", kit.as_posix()) if key == "synth" else ("x", "a,b", kit.as_posix())
            rc, out = sh(b, S[key], *args)
            t(f"KIT guard: {name} scaffold refuses (rc 3)", rc == 3 and "REFUSED" in out and not (kit / made).exists(), f"rc={rc}")
        rc, out = sh(b, S["proj"], "selftest project", "alpha,beta,gamma", pk.as_posix())
        mods = sorted((pk / "modules").glob("PLAN-MOD-*.md"))
        t("B: plan-project scaffold writes the master + 3 module plans",
          rc == 0 and (pk / "PROJECT_latest.md").exists() and len(mods) == 3, f"rc={rc} modules={len(mods)}")
        for key, word in (("vproj", "PACK BROKEN"), ("vfleet", "PACK FAILED")):
            rc, out = sh(b, S[key], pk.as_posix())
            t(f"gate has teeth: {key} rejects the raw scaffold", rc == 1 and word in out, f"rc={rc}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

def kit_payload():
    for c in (os.environ.get("AWKIT_DIR"), Path.home() / "Desktop" / "awkit"):
        if c and (Path(c) / "payload" / "tools" / "aw.py").exists():
            return Path(c) / "payload"


pay = kit_payload()
if not pay:
    skipped.append("kit contract: no awkit checkout (set AWKIT_DIR)")
else:
    rd = lambda rel: (pay / rel).read_text(encoding="utf-8", errors="replace")
    ptxt, awtxt = rd(".hermes/plans/PLAN_latest.md"), rd("tools/aw.py")
    heads = dict(re.findall(r"^## (\d+)\. (\w+)", ptxt, re.M))
    expect = {"1": "Passport", "3": "Assumptions", "4": "Risks", "6": "Queue"}
    cited = set(re.findall(r"§(\d+)", TEXT))
    t("kit: the PLAN_latest sections this skill cites are the ones it means (DoD sits in section 1)",
      cited <= set(expect) and all(heads.get(n) == w for n, w in expect.items()) and "DoD" in ptxt.split("## 2.")[0],
      f"cited={sorted(cited)} headings={heads}")
    subs = set(re.findall(r"aw\.py (\w[\w-]*)", TEXT))
    t("kit: every aw.py subcommand this skill cites exists; ratchet --raise needs --i-am-architect",
      all(f"def cmd_{s.replace('-', '_')}(" in awtxt for s in subs) and "def cmd_ratchet(" in awtxt and "--i-am-architect" in awtxt,
      f"cited={sorted(subs)}")
    need = [".hermes/prompts/SWARM.md", ".hermes/plans/PLAYBOOK.md", ".hermes/plans/START_BLOCKS.md",
            ".hermes/plans/QUESTIONS.md", ".aw/checks.d", "AGENTS.md"]
    t("kit: the files this skill cites exist in the payload", all((pay / n).exists() for n in need),
      str([n for n in need if not (pay / n).exists()]))
    t("kit: BLOCKED/AUTHOR is a PLAN_latest convention; the Architect prompt has the 'fix it' rule",
      "BLOCKED/AUTHOR" in ptxt and bool(re.search(r"fix it", rd(".hermes/prompts/ARCHITECT.md"), re.I)))
    probe = re.search(r"`(test -f tools/aw\.py[^`]+)`", TEXT)
    if not b:
        skipped.append("kit probe line: no git-bash")
    else:
        d1, d2 = (Path(tempfile.mkdtemp(prefix=f"plan_ambitious_{k}_")) for k in "kn")
        try:
            (d1 / "tools").mkdir()
            (d1 / "tools" / "aw.py").write_text("", encoding="utf-8")
            (d1 / ".aw").mkdir()
            (d1 / ".aw" / "KIT_VERSION").write_text("9.9.9\n", encoding="utf-8")
            probe_out = lambda d: subprocess.run([b, "-c", probe.group(1)], cwd=str(d), capture_output=True, text=True,
                                                 timeout=60).stdout.strip() if probe else None
            got = (probe_out(d1), probe_out(d2))
            t("kit: the KIT/NOKIT probe line of this skill says 'KIT 9.9.9' in a kit and 'NOKIT' outside",
              got == ("KIT 9.9.9", "NOKIT"), str(got))
        finally:
            shutil.rmtree(d1, ignore_errors=True)
            shutil.rmtree(d2, ignore_errors=True)

cv = shutil.which("ecc-plan-canvas")
if cv:
    r = subprocess.run([cv, "pending"], capture_output=True, text=True, timeout=60)
    t("canvas CLI answers (ecc-plan-canvas pending)", r.returncode == 0 and "status" in r.stdout, f"rc={r.returncode}")
else:
    skipped.append("canvas: ecc-plan-canvas not on PATH")

for s in skipped:
    print("skip  " + s)
print("SELFTEST FAIL " + ", ".join(failed) if failed else f"SELFTEST OK ran={ran} skipped={len(skipped)}")
sys.exit(1 if failed else 0)

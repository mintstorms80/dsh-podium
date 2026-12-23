#!/usr/bin/env python3
"""dryrun.py - replay the OWN bytes of aw-kit cards in a scratch copy of the project (stdlib only).
  python3 dryrun.py PROJECT_ROOT CARD_DIR [--ids T-001,T-002] [--proof OUT_DIR]
For every card (queue order = the order of --ids, else file-name order) it extracts PRE-FLIGHT / BACKUP / STEPS / GATE rows and the heredoc
blocks with the project's own tools/aw.py parse_card, runs each through git-bash in ONE scratch copy and checks the Expected cell:
  every `span` must occur in the output; `(exit N)` sets the wanted exit code (default 0); `none` = empty output; UNMEASURED or `record` = info.
Last lines: DRYRUN OK rows=<n> | DRYRUN BAD rows=<n> bad=<m>. The scratch copy is left in place (path printed); nothing outside it is written
except --proof files. Commands run on the real machine: a card that touches paths outside the project does touch them (read-only cards only).
"""
import importlib.util, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path


def load_aw(root):
    spec = importlib.util.spec_from_file_location("aw_dry", str(Path(root) / "tools/aw.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def rows_of(d, aw, sec):
    out = []
    for i, ln in aw._sec_lines(d, sec):
        if not ln.startswith("|") or d["infence"][i]:
            continue
        c = [x.strip() for x in aw._cells(ln)]
        c = c[1:] if c and c[0] == "" else c
        c = c[:-1] if c and c[-1] == "" else c
        if len(c) == 3 and c[0].isdigit():
            out.append((int(c[0]), c[1], c[2]))
    return out


def extract(md, aw):
    d = aw.parse_card(md)
    st = d["secs"]["STEPS"]
    fenced = [d["lines"][a:b - 1] for a, b, _lg in d["fenced"] if st[0] < a < st[1]]
    used, plan = 0, []
    for sec in ("PRE-FLIGHT", "BACKUP", "STEPS", "GATE"):
        if sec == "BACKUP":
            plan += [(sec, 0, "cmd", ln.strip("`"), "") for _i, ln in aw._sec_lines(d, sec) if ln.startswith("`") and ln.endswith("`")]
            continue
        for num, act, exp in rows_of(d, aw, sec):
            spans = re.findall(r"`([^`]+)`", act)
            if sec == "STEPS" and re.search(r"\(blocks? below\)", act):
                for p in spans:
                    body = "\n".join(fenced[used]) + "\n"
                    assert body.startswith(f"cat > {p} <<'EOF'\n"), (num, p)
                    used += 1
                    plan.append((sec, num, "block", body, exp, p))
            else:
                assert len(spans) == 1, (sec, num, act)
                plan.append((sec, num, "cmd", spans[0], exp, None))
    assert used == len(fenced), "fenced blocks and write rows disagree"
    return d, [(p + (None,))[:6] for p in plan]


def verdict(exp, rc, out):
    m = re.search(r"\(exit (\d+)\)", exp)
    want = int(m.group(1)) if m else 0
    if rc != want:
        return False, f"rc={rc} want {want}"
    toks = [t for t in re.findall(r"`([^`]+)`", exp) if t != "file exists"]
    miss = [t for t in toks if t not in out]
    if miss:
        return False, "missing " + repr(miss)
    if exp.strip() == "none" and out.strip():
        return False, "expected no output"
    return True, "ok"


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")  # `python3 -I` ignores PYTHONIOENCODING; a `│` in a row died on cp1252
    root, cards = Path(argv[1]), Path(argv[2])
    ids = argv[argv.index("--ids") + 1].split(",") if "--ids" in argv else sorted(p.stem for p in cards.glob("*.md") if not p.stem.startswith("QUEUE"))
    proof = Path(argv[argv.index("--proof") + 1]) if "--proof" in argv else None
    # --max-cmd N: the worker's Hermes terminal sends `cd "<root>" && <call>` through `bash -c`; on Windows git-bash the whole
    # wrapped script is cut at 8191 chars (MSYS glob on), so a call above N fails or runs truncated there while this harness
    # (script file) passes it. N = the largest call measured to pass in the worker's own session.
    maxcmd = int(argv[argv.index("--max-cmd") + 1]) if "--max-cmd" in argv else None
    pre = len(f'cd "{root.resolve().as_posix()}" && ')
    biggest = (0, "")
    tmp = Path(tempfile.mkdtemp(prefix="dryrun_", dir=os.environ.get("TMPDIR")))
    work = tmp / root.name
    shutil.copytree(root, work)
    for f in cards.glob("*.md"):
        shutil.copyfile(f, work / ".hermes/plans/cards" / f.name)
    aw = load_aw(work)
    bash = aw.find_bash()
    assert bash, "no git-bash found (bare bash from Python is WSL): set AW_BASH"
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env.update(PYTHONIOENCODING="utf-8", MSYS_NO_PATHCONV="1", MSYS2_ARG_CONV_EXCL="*")
    total = bad = 0
    for cid in ids:
        d, plan = extract((cards / f"{cid}.md").read_text(encoding="utf-8"), aw)
        if d["lane"] == "CENSUS":   # the worker procedure step 3 runs `start` for every card
            plan.insert(next(i for i, p in enumerate(plan) if p[0] == "STEPS"), ("BACKUP", 0, "cmd", f"python3 -I -B tools/aw.py start {cid}", "", None))
        lines = [f"# {cid}"]
        for sec, num, kind, body, exp, path in plan:
            sh = tmp / "_step.sh"
            sh.write_text(body if body.endswith("\n") else body + "\n", encoding="utf-8", newline="\n")
            t0 = time.time()
            r = subprocess.run([bash, str(sh).replace("\\", "/")], cwd=str(work), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900)
            out = r.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
            if kind == "block":
                ok, note = (work / path).is_file() and r.returncode == 0, "block " + path
            elif sec == "BACKUP":
                ok, note = r.returncode == 0, f"rc={r.returncode}"
            else:
                ok, note = verdict(exp, r.returncode, out)
                if ok is not False and ("UNMEASURED" in exp or re.search(r"\brecord\b", exp)):
                    note = "info"
            total += 1
            bad += 0 if ok else 1
            print(f"{cid:8} {sec[:4]} {num:>2} {'ok ' if ok else 'BAD'} rc={r.returncode} {time.time() - t0:5.1f}s {(path or body)[:70]!r} | {note[:60]}", flush=True)
            lines += [f"$ {path or body.strip()}"] + out.rstrip("\n").split("\n")[-12:]
            call = pre + len(body.rstrip("\n"))
            biggest = max(biggest, (call, f"{cid} {sec[:4]} {num}"))
            if ok and maxcmd and call > maxcmd:
                ok, bad = False, bad + 1
                print(f"   CALL {call} > --max-cmd {maxcmd}: the worker's terminal cuts it (AUD-38) -> split the block or extract it")
            if not ok:
                print("   OUT:", out[-500:].replace("\n", "\n        "))
                break
        if proof:
            proof.mkdir(parents=True, exist_ok=True)
            (proof / f"{cid}.proof.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"scratch copy: {work}")
    print(f"MAXCALL {biggest[0]} at {biggest[1]} (limit {maxcmd or 'not set'})")
    print(f"DRYRUN OK rows={total}" if not bad else f"DRYRUN BAD rows={total} bad={bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

"""build_replica.py LIVE OUT [IGNORED_GLOB ...] - scratch replica of a dirty live tree, the PROJECT_ROOT for dryrun.py.

HEAD via `git clone` (origin removed: a stray push can never reach LIVE), files deleted in LIVE removed, then every
non-ignored file of LIVE byte for byte (a fresh checkout differs in line endings), then the git-ignored inputs the
suite reads, e.g. 'data/*.json'. LIVE is only read. Last line: REPLICA OK files=<n> | REPLICA BAD <n>: [...].
"""
import hashlib, shutil, subprocess, sys
from pathlib import Path

live, out, extra = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3:]
assert not out.exists(), f"{out} exists: use a fresh name"
git = lambda *a, cwd=live: subprocess.run(["git", *a], cwd=str(cwd), capture_output=True, check=True).stdout
git("clone", "--no-hardlinks", "-q", str(live), str(out))
git("remote", "remove", "origin", cwd=out)
ents = [e for e in git("status", "--porcelain=v1", "-z", "--untracked-files=all").decode("utf-8").split("\0") if e]
assert not any("R" in e[:2] for e in ents), "rename in status: handle by hand"
for e in ents:
    if "D" in e[:2]: (out / e[3:]).unlink(missing_ok=True)
rels = [r for r in git("ls-files", "-co", "--exclude-standard", "-z").decode("utf-8").split("\0") if r and (live / r).is_file()]
rels += [p.relative_to(live).as_posix() for g in extra for p in sorted(live.glob(g)) if p.is_file()]
for rel in rels:
    (out / rel).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(live / rel, out / rel)
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
bad = [r for r in rels if h(live / r) != h(out / r)]
print(f"status entries={len(ents)} copied={len(rels)}")
print("REPLICA OK files=%d" % len(rels) if not bad else "REPLICA BAD %d: %s" % (len(bad), bad[:8]))

#!/usr/bin/env python3
"""Drift check for plan-ambitious (stdlib only): description <= 60 chars, every part resolves, twins identical.

    python check_parts.py   ->   PARTS OK n=<n> desc=<len> twins=<k>   |   PARTS FAIL ... (exit 1)

Twins = the same skill name found in two roots (this skills dir + external_dirs); they must hold the same text.
"""
import hashlib
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]  # <skills root>/plan-ambitious


def roots():
    """This skills dir + the external_dirs of the profile config next to it (<profile>/skills/<skill>)."""
    out = [SKILL.parent]
    cfg = SKILL.parents[1] / "config.yaml"
    if cfg.exists():
        block = re.search(r"external_dirs:\s*\n((?:[ \t]+-[^\n]*\n?)+)", cfg.read_text(encoding="utf-8"))
        if block:
            out += [Path(p.strip().strip("'\"")) for p in re.findall(r"-\s*(\S[^\n]*)", block.group(1))]
    return out


def catalog():
    """name -> [SKILL.md paths] over every root (archives skipped)."""
    cat = {}
    for root in roots():
        for md in root.rglob("SKILL.md"):
            if ".archive" in md.parts:
                continue
            m = re.search(r"^name:\s*\"?([\w.-]+)", md.read_text(encoding="utf-8", errors="replace")[:1500], re.M)
            if m:
                cat.setdefault(m.group(1), []).append(md)
    return cat


def parts(text):
    out = set()
    for cell in re.findall(r"^\| (`[^|]+?) \|", text, re.M):  # first cell of the Parts table rows
        out.update(re.findall(r"`([a-z0-9-]+)`", cell))
    return out


def digest(p):
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def check():
    """-> (problems, info); problems == [] means OK."""
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    desc = re.search(r'^description:\s*"?(.*?)"?\s*$', text, re.M).group(1)
    want, cat, bad = parts(text), catalog(), []
    if len(desc) > 60:
        bad.append(f"description {len(desc)} chars")
    if not want:
        bad.append("no parts found")
    missing = sorted(want - set(cat))
    if missing:
        bad.append(f"missing {missing}")
    names = want | {SKILL.name}
    diverged = sorted(n for n in names if len({digest(p) for p in cat.get(n, [])}) > 1)
    if diverged:
        bad.append(f"twins diverged {diverged}")
    return bad, dict(n=len(want), desc=len(desc), twins=sum(len(cat.get(n, [])) > 1 for n in names))


if __name__ == "__main__":
    problems, info = check()
    print("PARTS FAIL " + "; ".join(problems) if problems else "PARTS OK n={n} desc={desc} twins={twins}".format(**info))
    sys.exit(1 if problems else 0)

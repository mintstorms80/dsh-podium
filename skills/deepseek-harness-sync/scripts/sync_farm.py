"""Mirror Hermes skills into the DeepSeek Harness user skill root as junctions.

DSH only discovers <root>/<name>/SKILL.md at the ROOT level; Hermes nests skills
by category, so each skill is exported as a directory junction named after its
frontmatter name. Additive: existing entries are left alone, so re-run it after
adding or renaming Hermes skills and then reload the DSH window (Ctrl+R).
"""
import os, re, subprocess, sys

import yaml

HERMES = os.path.join(os.environ['LOCALAPPDATA'], 'hermes')
WORKER = os.path.join(HERMES, 'profiles', 'deepseek-worker')
OUT = os.path.join(os.path.expanduser('~'), '.dsh', 'skills')

def parse(path):
    try:
        text = open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return None
    m = re.match(r'^---\s*\r?\n(.*?)\r?\n---', text, re.S)
    if not m:
        return None
    try:
        fm = yaml.safe_load(m.group(1))
    except Exception:
        return None
    if not isinstance(fm, dict):
        return None
    name, desc = fm.get('name'), fm.get('description')
    if not isinstance(name, str) or not isinstance(desc, str):
        return None
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name):
        return None
    return name

def collect(root, prio, depth_prio=0):
    found = []
    if not os.path.isdir(root):
        return found
    for dirpath, _, files in os.walk(root):
        if 'SKILL.md' not in files:
            continue
        rel = os.path.relpath(dirpath, root)
        depth = rel.count(os.sep) + 1
        name = parse(os.path.join(dirpath, 'SKILL.md'))
        if name:
            found.append((prio, depth_prio + depth, dirpath, name))
    return found

cands = []
cands += collect(os.path.join(WORKER, 'skills'), 0)
cands += collect(os.path.join(HERMES, 'skills'), 1)
plugin_root = os.path.join(WORKER, 'plugins')
if os.path.isdir(plugin_root):
    for i, entry in enumerate(sorted(os.listdir(plugin_root))):
        cands += collect(os.path.join(plugin_root, entry, 'skills'), 2, i)

chosen = {}
for prio, depth, src, name in sorted(cands):
    chosen.setdefault(name, src)

os.makedirs(OUT, exist_ok=True)
created = skipped = 0
for name, src in sorted(chosen.items()):
    dst = os.path.join(OUT, name)
    if os.path.exists(dst):
        skipped += 1
        continue
    subprocess.run(['powershell', '-NoProfile', '-Command',
                    "New-Item -ItemType Junction -Path '%s' -Target '%s' | Out-Null" % (dst, src)],
                   check=False, capture_output=True)
    if os.path.exists(os.path.join(dst, 'SKILL.md')):
        created += 1
    else:
        print('FAILED', name, src, file=sys.stderr)

print('hermes skills:', len(chosen), 'created:', created, 'already present:', skipped)
print('now export a reload of the DeepSeek Harness window (Ctrl+R) so the / menu re-reads the catalog.')

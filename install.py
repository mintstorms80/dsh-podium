#!/usr/bin/env python3
"""Copy tools, roles and missing skills into ~/.dsh. Nothing is deleted; a replaced file is backed up first.

  python install.py [--dry-run] [--dsh-home DIR]
"""
import argparse, datetime, filecmp, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def files(root):
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x != '__pycache__']
        for n in names:
            yield os.path.relpath(os.path.join(d, n), root)


def dsh_running():
    if os.name != 'nt':
        return False
    out = subprocess.run(['tasklist'], capture_output=True).stdout.decode('utf-8', 'replace')
    return 'DeepSeek Harness' in out


def install(home, dry=False):
    """-> (copied, backed_up, skipped_skills)"""
    kit = os.path.join(home, 'aw-kit')
    backup = os.path.join(kit, 'backups', datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    jobs = [(os.path.join(HERE, 'tools', f), f) for f in files(os.path.join(HERE, 'tools'))]
    jobs += [(os.path.join(HERE, 'roles', f), os.path.join('roles', f)) for f in files(os.path.join(HERE, 'roles'))]
    if not os.path.exists(os.path.join(kit, 'podium.env')):
        jobs.append((os.path.join(HERE, 'podium.env.example'), 'podium.env'))
    copied, saved, skipped = [], [], []
    for src, rel in jobs:
        dst = os.path.join(kit, rel)
        if os.path.exists(dst):
            if filecmp.cmp(src, dst, shallow=False):
                continue
            saved.append(rel)
            if not dry:
                os.makedirs(os.path.dirname(os.path.join(backup, rel)), exist_ok=True)
                shutil.copy2(dst, os.path.join(backup, rel))
        copied.append(rel)
        if not dry:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
    for name in sorted(os.listdir(os.path.join(HERE, 'skills'))):
        dst = os.path.join(home, 'skills', name)
        if os.path.lexists(dst):  # yours wins: never touched
            skipped.append(name)
            continue
        copied.append('skill ' + name)
        if not dry:
            shutil.copytree(os.path.join(HERE, 'skills', name), dst)
    return copied, saved, skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--dsh-home', default=os.environ.get('DSH_HOME') or os.path.join(os.path.expanduser('~'), '.dsh'))
    a = ap.parse_args()
    if not a.dry_run and dsh_running():
        sys.exit('DeepSeek Harness is running. Quit it completely (also from the tray), then run this again.')
    try:
        import yaml  # noqa: F401  (the generator needs it)
    except ImportError:
        print('WARNING: PyYAML is missing. Run: "%s" -m pip install pyyaml' % sys.executable)
    copied, saved, skipped = install(a.dsh_home, a.dry_run)
    print('%s %d item(s) into %s' % ('WOULD COPY' if a.dry_run else 'COPIED', len(copied), a.dsh_home))
    for x in copied:
        print('  +', x)
    if saved:
        print('Backed up first (aw-kit/backups): ' + ', '.join(saved))
    if skipped:
        print('Skills you already have, left alone: ' + ', '.join(skipped))
    print('INSTALL OK. Next: START_CONDUCTOR_DSH.cmd')


if __name__ == '__main__':
    main()

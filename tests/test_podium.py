"""Run: python -m unittest discover -s tests -v   (Windows; the build test needs DeepSeek Harness installed)"""
import importlib.util, os, re, sys, tempfile, unittest
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import install


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'tools', name + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def repo_files():
    for d, dirs, names in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in ('.git', '__pycache__')]
        for n in names:
            yield os.path.join(d, n)


class Repo(unittest.TestCase):
    def test_no_secret_or_personal_path(self):
        bad = re.compile(r'sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}'
                         r'|-----BEGIN [A-Z ]*PRIVATE KEY|[A-Za-z]:[\\/]+Users[\\/]+(?!<|%|you\b|\.\.\.)\w+')
        hits = []
        for f in repo_files():
            for i, line in enumerate(Path(f).read_text(encoding='utf-8').split('\n'), 1):
                if bad.search(line):
                    hits.append('%s:%d' % (os.path.relpath(f, ROOT), i))
        self.assertEqual(hits, [])

    def test_roles_are_valid_personas(self):
        for r in ('strategist', 'card-engineer', 'worker'):
            text = Path(os.path.join(ROOT, 'roles', r + '.md')).read_text(encoding='utf-8')
            self.assertGreater(len(text), 3000)
            self.assertNotIn('{{', text)

    def test_every_skill_has_frontmatter(self):
        for s in os.listdir(os.path.join(ROOT, 'skills')):
            text = Path(os.path.join(ROOT, 'skills', s, 'SKILL.md')).read_text(encoding='utf-8')
            self.assertRegex(text, r'(?s)\A---\n.*?\bname: .*?\n---\n', s)


class Tools(unittest.TestCase):
    def test_session_check(self):
        judge = load('session_check').judge
        self.assertEqual(judge([(0, 0, 50000, 0), (0, 0, 9000, 50000)])[2], 'KEEP')
        self.assertEqual(judge([(0, 0, 119000, 0), (0, 0, 2000, 119000)])[2], 'NEW')

    def test_measure_counts_a_rewrite_but_not_a_big_new_text(self):
        def call(write, read):
            return {'type': 'assistant/message', 'time': 1, 'data': {'usage': {'cacheWriteTokens': write, 'cacheReadTokens': read}}}
        measure = load('measure_day').measure
        self.assertEqual(measure([call(100000, 0), call(40000, 100000)])['rew'], 0)
        self.assertEqual(measure([call(100000, 0), call(40000, 32000)])['rew'], 1)

    def test_install_twice_keeps_user_files(self):
        with tempfile.TemporaryDirectory() as home:
            os.makedirs(os.path.join(home, 'skills', 'plan-synth'))
            copied, saved, skipped = install.install(home)
            self.assertIn('sync_aw_presets.py', copied)
            self.assertEqual((saved, skipped), ([], ['plan-synth']))
            env = os.path.join(home, 'aw-kit', 'podium.env')
            Path(env).write_text('AW_PROJECT=mine\n')
            Path(os.path.join(home, 'aw-kit', 'roles', 'worker.md')).write_text('edited')
            copied, saved, _ = install.install(home)
            self.assertEqual(copied, saved)
            self.assertEqual([os.path.basename(x) for x in saved], ['worker.md'])
            self.assertEqual(Path(env).read_text(), 'AW_PROJECT=mine\n')
            kept = [f for f in install.files(os.path.join(home, 'aw-kit', 'backups')) if f.endswith('worker.md')]
            self.assertEqual(len(kept), 1)


class Build(unittest.TestCase):
    def setUp(self):
        try:
            import yaml  # noqa: F401
        except ImportError:
            self.skipTest('PyYAML missing')
        self.g = load('sync_aw_presets')  # from the repository: the guards sit beside it
        self.g.HERE = os.path.join(ROOT)  # roles/ of the repository
        for k in ('AW_SOULS', 'AW_LOCAL_COMMIT', 'AW_WORKER_ROUTE'):
            os.environ.pop(k, None)

    def test_commit_is_opt_in(self):
        self.assertIn('only after the Author says so', self.g.commit_text())
        os.environ['AW_LOCAL_COMMIT'] = '1'
        self.assertIn('standing permission', self.g.commit_text())

    def test_presets_build(self):
        if not os.path.exists(self.g.ASAR):
            self.skipTest('DeepSeek Harness not installed')
        with tempfile.TemporaryDirectory() as proj:
            os.makedirs(os.path.join(proj, 'tools'))
            Path(os.path.join(proj, 'tools', 'kit.env')).write_text('MODEL_CARDS=claude-sonnet-5-6\n')
            block, _, ids = self.g.build(proj)
        self.assertEqual(len(ids), len(set(ids)))
        rows = self.g.yaml.load(block, Loader=self.g.Loader)[0]['insert']
        helper = next(r for r in rows if r['id'] == 'preset-aw-helper')['config']['plugins']
        self.assertTrue(self.g.find(helper, 'persona')['config']['complete'])
        self.assertIsNone(self.g.find(helper, 'tool-web'))
        mounted = {r['id']: {p.get('id') for p in r['config']['plugins']} for r in rows}
        self.assertTrue({'aw-wait-guard', 'aw-web-guard', 'aw-session-guard'} <= mounted['preset-aw-conductor'])
        self.assertTrue({'aw-wait-guard', 'aw-card-guard'} <= mounted['preset-aw-card-engineer'])


if __name__ == '__main__':
    unittest.main()

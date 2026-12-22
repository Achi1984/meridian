import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('auftrag', ROOT / 'scripts/claude-auftrag.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
FLOW = (ROOT / '.github/workflows/claude-auftrag.yml').read_text()


def person(login):
    return {'login': login}


class Auftrag(unittest.TestCase):
    def test_only_owner_text_reaches_claude(self):
        issue = {'user': person('Achi1984'), 'title': '[CLAUDE] X', 'body': 'Ziel'}
        rows = [{'user': person(u), 'created_at': 't', 'body': b}
                for u, b in (('fremd', 'BOESE'), ('Achi1984', 'NACHTRAG'))]
        text = mod.brief(issue, rows)
        self.assertIn('NACHTRAG', text)
        self.assertNotIn('BOESE', text)
        with self.assertRaises(ValueError):
            mod.brief({**issue, 'user': person('fremd')}, [])

    def test_protected_paths(self):
        for path in ('.github/workflows/a.yml', 'x/.claude/settings.json', 'AGENTS.md', 'v11/CLAUDE.md',
                     'MERIDIAN_LEAD_LEASE.json', 'scripts/claude-auftrag.py', 'docs/claude/STOP',
                     'test/test_claude_auftrag.py', '.gitattributes'):
            self.assertTrue(mod.problems([path], 1), path)
        self.assertEqual(mod.problems(['STATUS.md', 'scripts/lab150/board.py'], 1), [])
        self.assertTrue(mod.problems(['a'], mod.MAX_BYTES + 1))
        self.assertTrue(mod.problems([str(i) for i in range(mod.MAX_FILES + 1)], 1))

    def test_real_patch(self):
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                return subprocess.run(['git', '-C', d, '-c', 'user.name=t', '-c', 'user.email=t@t', *a],
                                      check=True, capture_output=True).stdout
            git('init', '-q')
            (Path(d) / 'AGENTS.md').write_text('eins\nzwei\ndrei\n')
            git('add', '-A'); git('commit', '-qm', 'a')
            (Path(d) / 'AGENTS.md').rename(Path(d) / 'ä neu.md')
            git('add', '-A')
            patch = Path(d) / 'p.patch'
            patch.write_bytes(git('diff', '--cached', '--binary', '--no-renames'))
            self.assertEqual(mod.patch_paths(patch), ['AGENTS.md', 'ä neu.md'])
            patch.write_bytes(git('diff', '--cached', '--binary', '-M'))
            with self.assertRaises(ValueError):
                mod.patch_paths(patch)
            git('reset', '-q', '--hard')
            (Path(d) / 'link').symlink_to('/etc/passwd')
            git('add', 'link')
            patch.write_bytes(git('diff', '--cached', '--binary'))
            with self.assertRaises(ValueError):
                mod.patch_paths(patch)

    def test_workflow_boundaries(self):
        build, publish = FLOW.split('\n  veroeffentlichen:')
        self.assertNotIn('contents: write', build)
        self.assertNotIn('CLAUDE_CODE_OAUTH_TOKEN', publish)
        self.assertNotIn('claude-code-action', publish)
        for rule in ("github.event.issue.user.login == 'Achi1984'", "github.actor == 'Achi1984'",
                     "github.event.comment.user.login == 'Achi1984'", 'persist-credentials: false'):
            self.assertIn(rule, build)
        for unsafe in ('github.event.issue.title }}', 'github.event.issue.body', 'github.event.comment.body }}',
                       'gh pr merge', 'id-token'):
            self.assertNotIn(unsafe, FLOW)


if __name__ == '__main__':
    unittest.main()

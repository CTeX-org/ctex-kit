"""Offline tests for the version stamps and hand-written release notes."""
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from zhmetrics_uptex_release import PACKAGE, release_notes


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = PACKAGE.parent / 'tmp'
        tmp.mkdir(exist_ok=True)
        work = tempfile.TemporaryDirectory(dir=tmp)
        self.addCleanup(work.cleanup)
        self.pkg = Path(work.name)
        for name in ('build.lua', 'README.md', 'makemetrics.lua', 'build-legacy.lua'):
            shutil.copyfile(PACKAGE / name, self.pkg / name)
        self.log = self.pkg / 'CHANGELOG.md'
        self.version = re.search(r'^version = "([^"]+)"',
                                 (self.pkg / 'build.lua').read_text(), re.M)[1]
        self.log.write_text(f'## v{self.version}\n\n- Current.\n\n## v0.0\n\n- Old.\n')

    def test_exact_section(self):
        self.assertEqual(release_notes(self.pkg, self.version), '- Current.')
        with self.assertRaises(ValueError):
            release_notes(self.pkg, self.version + '0')

    def test_incomplete_notes(self):
        title = '## v' + self.version
        for text in ('', title, title + '\n\n## v0.0\n- Old.',
                     (title + '\n- Change.\n') * 2, '## v0.0\n- Wrong.'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.log.write_text(text)
                release_notes(self.pkg)

    def test_missing_duplicate_and_stale_stamps(self):
        for name in ('README.md', 'makemetrics.lua', 'build-legacy.lua'):
            path = self.pkg / name
            original = path.read_text()
            for text in ('', original * 2, original.replace(self.version, '0.0')):
                with self.subTest(file=name), self.assertRaises(ValueError):
                    path.write_text(text)
                    release_notes(self.pkg)
            path.write_text(original)

    def test_bump_and_no_date_churn(self):
        path = self.pkg / 'build.lua'
        path.write_text(path.read_text().replace(f'version = "{self.version}"',
                                                 'version = "99.2a"'))
        self.log.write_text('## v99.2a\n- Next.\n\n' + self.log.read_text())
        for date in ('2030-01-02', '2030-01-03'):
            subprocess.run(['l3build', 'tag', '--date', date], cwd=self.pkg,
                           check=True, stdout=subprocess.DEVNULL)
            self.assertEqual(release_notes(self.pkg, '99.2a'), '- Next.')
            self.assertIn('**2030/01/02 Ver 99.2a**', (self.pkg / 'README.md').read_text())


if __name__ == '__main__':
    unittest.main()

"""Exercise CJKpunct release metadata independently of the installed package."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from check_cjkpunct_release import PACKAGE, check


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        tmp = PACKAGE.parent / 'tmp'
        tmp.mkdir(exist_ok=True)
        work = tempfile.TemporaryDirectory(dir=tmp)
        self.addCleanup(work.cleanup)
        self.pkg = Path(work.name) / 'CJKpunct'
        self.pkg.mkdir()
        for name in ('build.lua', 'CJKpunct.dtx'):
            shutil.copyfile(PACKAGE / name, self.pkg / name)
        support = self.pkg.parent / 'support'
        support.mkdir()
        for name in ('build-config.lua', 'ctan-upload.lua'):
            shutil.copyfile(PACKAGE.parent / 'support' / name, support / name)
        self.source = self.pkg / 'CJKpunct.dtx'
        self.version = check(self.pkg)

    def test_wrong_tag(self):
        with self.assertRaises(ValueError):
            check(self.pkg, self.version + '0')

    def test_missing_and_duplicate_stamps(self):
        text = self.source.read_text(encoding='utf-8')
        for field in ('fileversion', 'filedate'):
            line = next(s for s in text.splitlines() if s.startswith('\\def\\' + field + '{'))
            for replacement in ('', line + '\n' + line):
                self.source.write_text(text.replace(line, replacement), encoding='utf-8')
                with self.subTest(field=field, replacement=replacement), self.assertRaises(ValueError):
                    check(self.pkg)

    def test_tag_repairs_stale_date_and_version(self):
        original = self.source.read_bytes()
        stale = re.sub(rb'(?m)^\\def\\filedate\{[^}]+\}', rb'\\def\\filedate{2000/01/01}', original)
        stale = stale.replace(b'\\def\\fileversion{' + self.version.encode() + b'}',
                              b'\\def\\fileversion{0.0.0}')
        self.source.write_bytes(stale)
        with self.assertRaises(ValueError):
            check(self.pkg)
        for _ in range(2):
            subprocess.run(['l3build', 'tag'], cwd=self.pkg, check=True, stdout=subprocess.DEVNULL)
            self.assertEqual(self.source.read_bytes(), original)

    def test_missing_changes(self):
        self.source.write_bytes(self.source.read_bytes().replace(b'\\changes{', b'\\other{'))
        with self.assertRaises(ValueError):
            check(self.pkg)


    def test_release_workflow(self):
        # Exercise the package-specific checks without downloading or uploading.
        workflow = (PACKAGE.parent / '.github/workflows/release-ctan-upload.yml').read_text()
        branch = workflow.split('            CJKpunct-v*)', 1)[1].split(';;', 1)[0]
        check_asset = workflow.split('          if [[ "$MODULE" = cjkpunct ]]; then', 1)[1]
        check_asset = check_asset.split('\n          else', 1)[0]
        env = dict(os.environ, GITHUB_OUTPUT=str(self.pkg / 'output'))
        for tag, ok in [(f'CJKpunct-v{self.version}', True),
                        (f'CJKpunct-v{self.version}-rc1', False), ('CJKpunct-v0.0.0', False)]:
            result = subprocess.run(['bash', '-euc', branch], cwd=PACKAGE.parent,
                                    env=dict(env, TAG=tag), capture_output=True)
            self.assertEqual(result.returncode == 0, ok, tag)
        downloads = self.pkg / 'downloaded'
        downloads.mkdir()
        env.update(RELEASE_TAG=f'CJKpunct-v{self.version}', SOURCE_SHA='abc1234' + '0' * 33)
        for suffix, ok in [('-abc1234', True), ('-943e10eb', False), ('-rc1-abc1234', False)]:
            asset = downloads / f'cjkpunct-v{self.version}{suffix}.zip'
            asset.touch()
            result = subprocess.run(['bash', '-euc', check_asset], cwd=self.pkg,
                                    env=env, capture_output=True)
            self.assertEqual(result.returncode == 0, ok, suffix)
            asset.unlink()


if __name__ == '__main__':
    unittest.main()

"""Offline samples and failure cases; no external commands or downloads."""
import hashlib
import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import track as t

OLD = '4f10414927f439cb1197593b0d310b2e90802ae9'
NEW = '2a086ea5121944b66d32ef803077803e6caf531b'
CORE = 'src/patches/lltjcore.sty'


def tree(files, commit=NEW):
    rows = [dict(path='src', mode='040000', type='tree', sha=t.tree_id(files))]
    rows.extend(dict(path=p, type=k, mode=m, sha=s) for p, (k, m, s) in files.items())
    return dict(sha=commit, truncated=False, tree=rows)


def blob(data):
    return 'blob', '100644', hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


class Tracking(unittest.TestCase):
    def setUp(self):
        self.old = t.load(OLD)[1]
        self.new = t.load(NEW)[1]
        self.base, self.files, self.items = t.review()
        self.history = (t.HERE / 'review.tsv').read_text(encoding='utf8')
        temp = t.HERE.parents[1] / 'tmp'
        temp.mkdir(exist_ok=True)
        scratch = tempfile.TemporaryDirectory(dir=temp)
        self.addCleanup(scratch.cleanup)
        self.tmp = Path(scratch.name)

    def test_samples(self):
        self.assertEqual(len(self.old), 105)
        self.assertEqual(len(self.new), 105)
        self.assertEqual(sum(p.startswith('src/patches/') for p in self.new), 20)
        self.assertEqual(t.changes(self.old, self.new), ['src/luatexja.sty', CORE])
        self.assertEqual(t.changes(self.new, self.new), [])
        result, report = t.report(OLD, self.old, NEW, self.new, self.items)
        self.assertEqual(result, 1)
        for value in ('待审查', f'compare/{OLD}...{NEW}', f'blob/{NEW}/{CORE}',
                      self.old[CORE][2], self.new[CORE][2], 'verb01', 'setref03'):
            self.assertIn(value, report)

    def test_recursive_delta(self):
        before = self.new.copy()
        before[CORE] = blob(b'abc\n')
        after = before.copy()
        after[CORE] = blob(b'abc\n% note\n')
        after['src/patches/lltjp-probe.sty'] = blob(b'new')
        after['src/other/nested/<test>.ext'] = after.pop('src/patches/lltjp-array.sty')
        after['src/ltj-base.lua'] = ('blob', '100755', before['src/ltj-base.lua'][2])
        data = tree(after)
        data['tree'].append({'path': 'outside'})
        result, text = t.report(OLD, before, NEW, t.manifest(NEW, data)[1], {})
        self.assertEqual(result, 1)
        for word in ('待分类（2）', '修改 <code>' + CORE, '删除', '新增（优先）',
                     'other/nested/%3Ctest%3E.ext', '外围文件（1）', '100755'):
            self.assertIn(word, text)
        self.assertNotIn('<test>', text)
        self.assertNotIn('outside', text)

    def test_repeat_and_head_pin(self):
        replies = [{'sha': OLD}, tree(self.old, OLD)]
        with patch.object(t, 'api', side_effect=replies * 2) as api:
            first = t.monitor()
            self.assertEqual(first, t.monitor())
            self.assertEqual(first[0], 1)
            self.assertEqual([c.args[0] for c in api.call_args_list],
                             ['commits/HEAD', f'git/trees/{OLD}?recursive=1'] * 2)
        self.assertEqual(self.history, (t.HERE / 'review.tsv').read_text(encoding='utf8'))

    def test_incomplete(self):
        good = tree(self.new)
        missing = [r for r in good['tree'] if r['path'] != 'src/ltj-latex.sty']
        empty = [r for r in good['tree'] if not r['path'].startswith('src/patches/')]
        errors = [dict(good, truncated=True), dict(good, tree=missing), dict(good, tree=[]),
                  dict(good, tree=empty), dict(good, tree=good['tree'][:-1]), {},
                  dict(good, sha=OLD), subprocess.TimeoutExpired('gh', 60)]
        for data in errors:
            with self.subTest(error=type(data)), patch.object(t, 'api', side_effect=[{'sha': NEW}, data]):
                self.assert_incomplete()
        with patch.object(t.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1)):
            self.assert_incomplete()

    def assert_incomplete(self):
        output = self.tmp / 'report.md'
        with patch.object(sys, 'argv', ['track', '--monitor', str(output)]), redirect_stderr(io.StringIO()):
            self.assertEqual(t.main(), 2)
        text = output.read_text(encoding='utf8')
        self.assertIn('检查未完成', text)
        self.assertNotIn('无变化', text)
        self.assertNotIn('删除', text)

    def test_bad_baseline(self):
        original = t.load
        bad = self.tmp / 'snapshots'
        bad.mkdir()
        (bad / (self.base + '.tsv')).write_text(t.dump('0' * 40, self.files))
        with patch.object(t, 'load', side_effect=lambda *args: original(self.base, self.tmp)):
            self.assert_incomplete()

    def test_review(self):
        (self.tmp / 'snapshots').symlink_to(t.HERE / 'snapshots', target_is_directory=True)
        review = self.tmp / 'review.tsv'
        rows = self.history.splitlines()
        for data in [rows[0], '\n'.join(r for r in rows if '\t' + CORE + '\t' not in r),
                     self.history.replace('已移植', '忽略', 1),
                     self.history.replace(rows[1].split('\t')[3], ' ', 1),
                     self.history.replace('#1139', '无任务'), self.history.replace(rows[0][-40:], '0' * 40)]:
            review.write_text(data)
            with self.assertRaises(ValueError):
                t.review(self.tmp)
        review.write_text(self.history.replace(rows[1], rows[1] + '修改历史'))
        with self.assertRaises(ValueError):
            t.review(self.tmp, self.history)

    def test_pending_survives(self):
        snaps = self.tmp / 'snapshots'
        snaps.mkdir()
        for p in (t.HERE / 'snapshots').glob('*.tsv'):
            (snaps / p.name).symlink_to(p)
        candidate = self.files.copy()
        candidate[CORE] = blob(b'new')
        root = t.tree_id(candidate)
        commit = 'a' * 40
        (snaps / (commit + '.tsv')).write_text(t.dump(root, candidate))
        header = self.history + f'\n{commit}\t{root}\n'
        review = self.tmp / 'review.tsv'
        review.write_text(header + '版本\tsrc/luatexja.sty\t另行处理\t仅换版本\t源码\n')
        with self.assertRaises(ValueError):
            t.review(self.tmp)
        review.write_text(header + f'测试\t{CORE}\t另行处理\t测试变化\t源码\n')
        version, files, items = t.review(self.tmp, self.history)
        result, text = t.report(version, files, version, files, items)
        self.assertEqual(result, 0)
        self.assertIn('无变化', text)
        for key, row in self.items.items():
            if row[2] == '待核实':
                self.assertIn(key, text)


if __name__ == '__main__':
    unittest.main(verbosity=2)

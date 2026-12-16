"""Offline tests for the decisions shared by test.yml and release.yml."""

import json
from pathlib import Path
import textwrap
import os
import subprocess
import unittest
from unittest.mock import patch

import ci_status as ci


SHA = 'a' * 40
REPO = 'example/project'


def run(number, result='success', event='push', **fields):
    return dict(id=number, run_attempt=1, head_sha=SHA, event=event, head_repository={'full_name': REPO},
                status='completed' if result else 'queued', conclusion=result,
                html_url=f'https://github.com/{REPO}/actions/runs/{number}') | fields


def matrix():
    jobs = [dict(name=name, conclusion='success') for name in ('changes', 'test-result')]
    for os_name in ('ubuntu-latest', 'windows-latest', 'macos-latest'):
        jobs.append(dict(name=f'warmup-tl on {os_name}', conclusion='success'))
        for pkg in ('ctex', 'ctex-luatex', 'xeCJK', 'zhnumber', 'xpinyin', 'CJKpunct', 'zhlineskip'):
            jobs.append(dict(name=f'test-{pkg} / on {os_name}', conclusion='success',
                             steps=[dict(name='Test ' + pkg.split('-')[0], conclusion='success')]))
    return jobs


class RegressionTests(unittest.TestCase):
    def history(self, *runs, jobs=None, current=None):
        with patch.object(ci, 'pages', side_effect=[runs] + [matrix() if jobs is None else jobs] * len(runs)):
            return ci.history(SHA, REPO, current)

    def test_reuse_original_across_pages(self):
        responses = [
            [{'workflow_runs': [run(5, None), run(4, 'failure'), run(3, 'cancelled')]},
             {'workflow_runs': [run(2), run(1)]}],
            [{'jobs': []}],  # Failed run.
            [{'jobs': matrix()[:2]}],  # Reuse-only run.
            [{'jobs': matrix()[:12]}, {'jobs': matrix()[12:]}],
        ]
        with patch.object(subprocess, 'check_output', side_effect=list(map(json.dumps, responses))) as api:
            self.assertEqual(ci.history(SHA, REPO), ('success', run(1)['html_url'] + '/attempts/1'))
            for call in api.call_args_list:
                self.assertIn('--paginate', call.args[0])

    def test_earlier_complete_attempt_survives_rerun(self):
        for result in ('failure', 'success', None):
            latest = run(1, result) | {'run_attempt': 2}
            replies = [json.dumps([{'workflow_runs': [latest]}])]
            if result:
                replies.append(json.dumps([{'jobs': matrix()[:2]}]))
            replies.extend([json.dumps(run(1)), json.dumps([{'jobs': matrix()}])])
            with patch.object(subprocess, 'check_output', side_effect=replies) as api:
                self.assertEqual(ci.history(SHA, REPO), ('success', latest['html_url'] + '/attempts/1'))
                self.assertIn('/attempts/1/jobs?', api.call_args.args[0][-1])

    def test_attempts_cannot_be_pooled(self):
        latest = run(1) | {'run_attempt': 2}
        with patch.object(ci, 'pages', side_effect=[[latest], matrix()[:10], matrix()[10:]]),                 patch.object(subprocess, 'check_output', return_value=json.dumps(run(1))):
            self.assertEqual(ci.history(SHA, REPO)[0], 'missing')

    def test_selection_outage_does_not_block_next_push(self):
        failed = dict(name='Look for a full regression on this commit', conclusion='failure')
        jobs = [dict(name='changes', conclusion='failure', steps=[failed])]
        self.assertEqual(self.history(run(1, 'failure'), jobs=jobs, current=2)[0], 'missing')
        failed['name'] = 'Check regression selection rules'
        self.assertEqual(self.history(run(1, 'failure'), jobs=jobs, current=2)[0], 'failed')

    def test_reject_unrelated_and_incomplete_runs(self):
        self.assertEqual(self.history(run(1, event='pull_request'), run(2, head_sha='b' * 40),
                                      run(3, head_repository={'full_name': 'other/fork'}),
                                      run(4, None), current=4)[0], 'missing')
        for job in matrix():
            self.assertFalse(ci.full_matrix(j for j in matrix() if j['name'] != job['name']))
        jobs = matrix()
        jobs[-1]['steps'][0]['conclusion'] = 'skipped'
        self.assertEqual(self.history(run(1), jobs=jobs)[0], 'missing')
        self.assertEqual(self.history(run(1), jobs=[])[0], 'missing')

    def test_workflow_summary(self):
        workflow = Path(__file__).resolve().parents[1] / '.github/workflows/test.yml'
        job = workflow.read_text().split('\n  test-result:\n', 1)[1]
        lines = job.split('        run: |\n', 1)[1].splitlines()
        script = []
        for line in lines:
            if line and not line.startswith('          '):
                break
            script.append(line)
        shell = textwrap.dedent('\n'.join(script))
        for full, status, changes, expected in [
            ('true', 'success', 'success', 0), ('true', 'skipped', 'success', 1),
            ('false', 'skipped', 'success', 0), ('false', 'skipped', 'failure', 1),
            ('false', 'skipped', 'skipped', 0), ('false', 'failure', 'success', 1),
        ]:
            with self.subTest(full=full, status=status, changes=changes):
                env = dict.fromkeys(('R_WARMUP', 'R_CTEX', 'R_CTEX_LUATEX', 'R_XECJK',
                                     'R_XPINYIN', 'R_ZHNUMBER', 'R_CJKPUNCT', 'R_ZHLINESKIP'), status)
                env.update(REQUIRE_FULL=full, R_CHANGES=changes)
                result = subprocess.run(['bash', '-eu', '-c', shell], env=env, capture_output=True)
                self.assertEqual(result.stderr, b'')
                self.assertEqual(result.returncode, expected)

    def test_full_manual_and_weekly_runs_count(self):
        for event in ('schedule', 'workflow_dispatch'):
            self.assertEqual(self.history(run(1, event=event))[0], 'success')

    def test_no_success(self):
        self.assertEqual(self.history()[0], 'missing')
        self.assertEqual(self.history(run(1, 'cancelled'))[0], 'missing')
        self.assertEqual(self.history(run(1, 'failure'))[0], 'failed')
        self.assertEqual(self.history(run(1, 'failure'), run(2, None))[0], 'pending')
        self.assertEqual(self.history(run(1, 'failure'), run(2, None), current=3)[0], 'failed')

    @patch.dict(os.environ, GITHUB_SHA=SHA, GITHUB_REPOSITORY=REPO, GITHUB_RUN_ID='7')
    def test_push_does_not_wait_behind_itself(self):
        with patch.object(ci, 'history', return_value=('pending', None)) as query:
            ci.check_tests(wait=False)
            query.assert_called_once_with(SHA, REPO, 7)

    @patch.dict(os.environ, GITHUB_SHA=SHA, GITHUB_REPOSITORY=REPO)
    @patch('builtins.print')
    def test_release_retries_but_never_accepts_api_failure(self, _log):
        with patch.object(ci, 'history', side_effect=[('missing', None), ('pending', None),
                                                     subprocess.CalledProcessError(1, 'gh')]), \
                patch.object(ci.time, 'sleep'), patch.object(ci.time, 'monotonic', side_effect=[0, 1, 2, 3601]):
            with self.assertRaisesRegex(SystemExit, 'Timed out'):
                ci.check_tests(wait=True)
        with patch.object(ci, 'history', return_value=('failed', None)):
            with self.assertRaisesRegex(SystemExit, 'failed'):
                ci.check_tests(wait=True)


@patch.dict(os.environ, GITHUB_REF_NAME='xeCJK-v3.11.0', GITHUB_SHA=SHA)
class ReleaseTests(unittest.TestCase):
    def check(self, assets, *, draft=False, remote=SHA, tag='xeCJK-v3.11.0'):
        releases = [dict(tag_name=tag, draft=draft, assets=assets, html_url='example')]
        with patch.object(subprocess, 'check_output', return_value=remote), \
                patch.object(ci, 'pages', return_value=releases), patch.object(ci, 'output') as out:
            ci.check_release('xecjk', '3.11.0')
            return out.call_args.args

    def test_existing_and_other_tags(self):
        asset = dict(name='xecjk-v3.11.0-aaaaaaaa.zip', state='uploaded', size=321)
        self.assertEqual(self.check([asset]), ('exists', 'true'))
        self.assertEqual(self.check([asset], tag='ctex-v2.6.8'), ('exists', 'false'))

    def test_duplicate_draft_in_either_order(self):
        asset = dict(name='xecjk-v3.11.0-aaaaaaaa.zip', state='uploaded', size=321)
        published = dict(tag_name='xeCJK-v3.11.0', draft=False, assets=[asset], html_url='example')
        releases = [published, published | {'draft': True}]
        for order in (releases, releases[::-1]):
            with patch.object(subprocess, 'check_output', return_value=SHA),                     patch.object(ci, 'pages', return_value=order), self.assertRaisesRegex(SystemExit, 'Conflicting'):
                ci.check_release('xecjk', '3.11.0')

    def test_inconsistent_releases_require_manual_inspection(self):
        asset = dict(name='xecjk-v3.11.0-aaaaaaaa.zip', state='uploaded', size=321)
        for assets in ([], [asset, asset], [asset | {'state': 'starter'}], [asset | {'size': 0}],
                       [asset | {'name': 'xecjk-v3.11.0-bbbbbbbb.zip'}]):
            with self.assertRaises(SystemExit):
                self.check(assets)
        with self.assertRaises(SystemExit):
            self.check([asset], draft=True)
        with self.assertRaises(SystemExit):
            self.check([asset], remote='b' * 40)


if __name__ == '__main__':
    unittest.main()

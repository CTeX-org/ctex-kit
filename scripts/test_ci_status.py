"""Offline tests for the decisions shared by test.yml and release.yml."""

from itertools import takewhile
import json
from pathlib import Path
import tempfile
import textwrap
import os
import subprocess
import unittest
from unittest.mock import patch

import ci_status as ci


SHA = 'a' * 40
REPO = 'example/project'
ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / '.github/workflows'


def run(number, result='success', event='push', **fields):
    return dict(id=number, run_attempt=1, head_sha=SHA, event=event, head_repository={'full_name': REPO},
                status='completed' if result else 'queued', conclusion=result,
                html_url=f'https://github.com/{REPO}/actions/runs/{number}') | fields


def matrix():
    jobs = [dict(name=name, conclusion='success') for name in ('changes', 'test-result')]
    for platform in ('linux', 'windows', 'macos'):
        jobs.append(dict(name=f'{platform} / warmup-tl', conclusion='success'))
        for pkg in ('ctex', 'ctex-luatex', 'xeCJK', 'zhnumber', 'xpinyin', 'CJKpunct', 'zhlineskip'):
            jobs.append(dict(name=f'{platform} / test-{pkg} / run', conclusion='success',
                             steps=[dict(name='Test ' + pkg.split('-')[0], conclusion='success')]))
    return jobs


def job_text(workflow, job):
    text = (WORKFLOWS / workflow).read_text().split(f'\n  {job}:\n', 1)[1]
    return '\n'.join(takewhile(lambda line: not line or line.startswith('    '), text.splitlines()))


def job_script(workflow, job):
    lines = job_text(workflow, job).split('        run: |\n', 1)[1].splitlines()
    return textwrap.dedent('\n'.join(takewhile(lambda line: not line or line.startswith(' ' * 10), lines)))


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

    def test_platforms_are_independent(self):
        for platform in ci.PLATFORMS:
            self.assertIn('    needs: changes\n', job_text('test.yml', platform) + '\n')
        for suite in ci.SUITES:
            self.assertIn('    needs: warmup-tl\n', job_text('_test-platform.yml', f'test-{suite}'))
        self.assertIn('    - name: Test ${{ inputs.pkg }}\n', job_text('_test-package.yml', 'run'))

    def test_workflow_summaries(self):
        for workflow, job in (('test.yml', 'test-result'), ('_test-platform.yml', 'result')):
            script = job_script(workflow, job)
            for skip, results, expected in [
                ('false', ['success', 'success'], 0), ('false', ['success', 'skipped'], 1),
                ('true', ['success', 'skipped'], 0), ('true', ['skipped', 'skipped'], 0),
                ('true', ['failure', 'skipped'], 1), ('true', ['success', 'cancelled'], 1),
            ]:
                with self.subTest(job=job, skip=skip, results=results):
                    needs = {str(i): {'result': r, 'outputs': {}} for i, r in enumerate(results)}
                    env = dict(os.environ, NEEDS=json.dumps(needs), ALLOW_SKIPPED=skip)
                    result = subprocess.run(['bash', '-e', '-c', script], env=env, capture_output=True)
                    self.assertEqual((result.stderr, result.returncode), (b'', expected))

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


class WeeklyIssueTests(unittest.TestCase):
    """Run the real script of the weekly issue job with a stub for gh."""

    LOST = [dict(name=f'macos / test-{pkg} / run', conclusion='cancelled', steps=[], runner_id=0,
                 labels=['macos-latest']) for pkg in ('ctex', 'xeCJK')]
    FAILED = dict(name='linux / test-ctex / run', conclusion='failure', runner_id=5,
                  steps=[dict(name='Test ctex', conclusion='failure')], labels=['ubuntu-latest'])
    # Summaries repeat other failures. This job itself is still running.
    NOISE = [dict(name=name, conclusion=result, runner_id=6, labels=['ubuntu-latest'],
                  steps=[dict(name='x', conclusion='failure')])
             for name, result in (('macos / result', 'failure'), ('test-result', 'failure'),
                                  ('windows / warmup-tl', 'success'), ('file-issue', None))]
    STUB = r"""#!/bin/bash
case "$1 $2" in
  api*) cat "$STUB/jobs" ;;
  'issue list') echo "$EXISTING" ;;
  'run download') [ -n "$DIFF" ] && echo "$DIFF" > "${@: -1}/sample.diff" ;;
  issue*) printf '%s\n' "$@" > "$STUB/issue" ;;
esac
"""

    def issue(self, jobs, existing='', diff='', checkout=True):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            (tmp / 'gh').write_text(self.STUB)
            (tmp / 'gh').chmod(0o700)
            if jobs is not None:
                (tmp / 'jobs').write_text(json.dumps([{'jobs': jobs + self.NOISE}]))
            env = dict(os.environ, PATH=f"{tmp}:{os.environ['PATH']}", TMPDIR=directory, STUB=directory,
                       EXISTING=existing, DIFF=diff, REPO=REPO, RUN_ID='7', SERVER='https://github.com',
                       GITHUB_REPOSITORY=REPO, GITHUB_RUN_ID='7', GITHUB_RUN_ATTEMPT='1')
            result = subprocess.run(['bash', '-e', '-c', job_script('test.yml', 'file-issue-on-schedule-failure')],
                                    cwd=ROOT if checkout else tmp, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            return (tmp / 'issue').read_text()

    def test_only_missing_machines(self):
        text = self.issue(self.LOST)
        self.assertTrue(text.startswith('issue\ncreate\n'))
        for part in ('macOS 缺机器，建议重跑', '- `macos / test-xeCJK / run`\n',
                     f'gh run rerun 7 --repo {REPO} --failed'):
            self.assertIn(part, text)
        for part in ('失败的任务', '排查入口', 'result`', 'Linux'):
            self.assertNotIn(part, text)

    def test_failures_and_missing_machines(self):
        text = self.issue([self.FAILED, *self.LOST], diff='-old')
        for part in ('- `linux / test-ctex / run`: failure\n', 'macOS 缺机器，建议重跑',
                     '```diff\n-old\n', '## 排查入口'):
            self.assertIn(part, text)
        self.assertNotIn('缺机器', self.issue([self.FAILED]))

    def test_later_failure_in_the_same_week(self):
        text = self.issue(self.LOST, existing='12')
        self.assertTrue(text.startswith('issue\ncomment\n12\n'))
        self.assertIn('macOS 缺机器，建议重跑', text)

    def test_missing_information_still_files_the_issue(self):
        self.assertIn('      - uses: actions/checkout@v7\n        continue-on-error: true\n',
                      job_text('test.yml', 'file-issue-on-schedule-failure'))
        for text in (self.issue(None), self.issue(self.LOST, checkout=False)):
            self.assertTrue(text.startswith('issue\ncreate\n'))
            self.assertIn('- `test-result`（汇总）: failure', text)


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

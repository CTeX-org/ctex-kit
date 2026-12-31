"""Decide whether a push needs tests or a tag can be published, and explain failed runs."""

import json
import os
import re
import subprocess
import sys
import time
from urllib.parse import quote


# Job names come from test.yml, _test-platform.yml and _test-package.yml.
PLATFORMS = ('linux', 'windows', 'macos')
SUITES = ('ctex', 'ctex-luatex', 'xeCJK', 'xpinyin', 'zhnumber', 'CJKpunct', 'zhlineskip')
FULL_EVENTS = ('push', 'schedule', 'workflow_dispatch')


def pages(path, field=None):
    data = subprocess.check_output(
        ['gh', 'api', '--paginate', '--slurp', 'repos/{owner}/{repo}/' + path],
        timeout=60,
    )
    for page in json.loads(data):
        yield from page[field] if field else page


def full_matrix(jobs):
    # A green workflow may have skipped all reusable workflows. Check the
    # actual test steps, not just the caller and the final aggregate job.
    passed = {job['name']: job for job in jobs if job['conclusion'] == 'success'}
    if not {'changes', 'test-result'} <= passed.keys():
        return False
    for platform in PLATFORMS:
        if f'{platform} / warmup-tl' not in passed:
            return False
        for suite in SUITES:
            job = passed.get(f'{platform} / test-{suite} / run', {})
            step = 'Test ' + ('ctex' if suite == 'ctex-luatex' else suite)
            if not any(s['name'] == step and s['conclusion'] == 'success'
                       for s in job.get('steps', [])):
                return False
    return True


def attempts(run):
    # The runs endpoint only exposes the most recent attempt for each run ID.
    base = f"actions/runs/{run['id']}"
    latest = run['run_attempt']
    for number in range(latest, 0, -1):
        path = f'{base}/attempts/{number}'
        if number == latest:
            result = run
        else:
            result = json.loads(subprocess.check_output(
                ['gh', 'api', 'repos/{owner}/{repo}/' + path], timeout=60,
            ))
        yield result, path, f"{run['html_url']}/attempts/{number}"


def selection_failed(jobs):
    return any(job['name'] == 'changes' and job['conclusion'] == 'failure'
               and any(step['name'] == 'Look for a full regression on this commit'
                       and step['conclusion'] == 'failure' for step in job.get('steps', []))
               for job in jobs)


def history(sha, repo, current=None):
    pending = failed = False
    for run in pages(f'actions/workflows/test.yml/runs?head_sha={sha}&per_page=100',
                     'workflow_runs'):
        if (run['id'] == current or run['head_sha'] != sha or run['event'] not in FULL_EVENTS
                or (run.get('head_repository') or {}).get('full_name') != repo):
            continue
        for attempt, path, url in attempts(run):
            if attempt['status'] != 'completed':
                # Queued pushes cannot run while this push holds the SHA slot.
                if current is None or run['event'] != 'push':
                    pending = True
            elif attempt['conclusion'] == 'success':
                if full_matrix(pages(f'{path}/jobs?per_page=100', 'jobs')):
                    return 'success', url
            elif attempt['conclusion'] not in ('cancelled', 'skipped', 'neutral'):
                # An outage before warmup is not a failed package regression.
                if not failed and not selection_failed(pages(f'{path}/jobs?per_page=100', 'jobs')):
                    failed = True
    if pending:
        return 'pending', None
    return ('failed' if failed else 'missing'), None


def failures(jobs, run, repo):
    """Describe failed jobs and jobs without a machine in Markdown."""
    failed, waiting = [], []
    for job in jobs:
        if job['conclusion'] in (None, 'success', 'skipped', 'neutral'):
            continue
        # GitHub cancels a queued job when no machine picks it up.
        if job['conclusion'] == 'cancelled' and not job['runner_id'] and not job['steps']:
            waiting.append(job)
        elif job['name'].split(' / ')[-1] not in ('result', 'test-result'):
            failed.append(job)
    no_machine = ''
    if waiting:
        names = {'ubuntu': 'Linux', 'windows': 'Windows', 'macos': 'macOS'}
        labels = [job['labels'][0] for job in waiting]
        systems = '、'.join(dict.fromkeys(names.get(x.split('-')[0], x) for x in labels))
        no_machine = '\n'.join([
            f'**{systems} 缺机器，建议重跑。** GitHub 没有给下列任务分配机器。'
            '它们没有运行，不算测试失败；依赖它们的任务也被跳过。',
            '',
            *(f"- `{job['name']}`" for job in waiting),
            '',
            '重跑只会执行没有成功的任务和依赖它们的任务：',
            '',
            '```bash',
            f'gh run rerun {run} --repo {repo} --failed',
            '```',
        ])
    return {'failed': '\n'.join(f"- `{job['name']}`: {job['conclusion']}" for job in failed),
            'no_machine': no_machine}


def output(name, value):
    with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
        print(f'{name}={value}', file=out)


def check_tests(wait):
    env = os.environ
    sha = env['GITHUB_SHA']
    # Pushes hold the same-SHA concurrency slot. Waiting for queued pushes
    # from inside that slot would deadlock. Release jobs run independently.
    current = None if wait else int(env['GITHUB_RUN_ID'])
    deadline = time.monotonic() + (3600 if wait else 90)
    while True:
        try:
            state, url = history(sha, env['GITHUB_REPOSITORY'], current)
        except (subprocess.SubprocessError, json.JSONDecodeError) as error:
            state, url = 'API error', None
            print(f'::warning::Cannot read test history: {type(error).__name__}')
        if state == 'success':
            print(f'Full regression passed: {url}')
            with open(env['GITHUB_STEP_SUMMARY'], 'a') as out:
                print(f'Full regression for `{sha}`: [original run]({url})', file=out)
            if not wait:
                output('reuse', 'true')
            return
        if state == 'failed':
            sys.exit('::error::Full regression failed. Re-run the test workflow to retry.')
        if not wait and state != 'API error':
            print('No full regression to reuse; testing this push.')
            return
        if time.monotonic() >= deadline:
            sys.exit(f'::error::Timed out checking tests for {sha}: {state}')
        print(f'Tests for {sha}: {state}; retrying in 30s', flush=True)
        time.sleep(30)


def check_release(module, version):
    tag = os.environ['GITHUB_REF_NAME']
    sha = os.environ['GITHUB_SHA']
    # An annotated tag points at a tag object. Resolve it to its commit.
    remote = subprocess.check_output(
        ['gh', 'api', 'repos/{owner}/{repo}/commits/' + quote('refs/tags/' + tag, safe=''),
         '--jq', '.sha'], text=True, timeout=60,
    ).strip()
    if remote != sha:
        sys.exit('::error::Tag no longer points to the triggering commit.')
    # Listing also sees drafts that the published-release-by-tag endpoint omits.
    matches = [r for r in pages('releases?per_page=100') if r['tag_name'] == tag]
    if len(matches) > 1:
        sys.exit('::error::Conflicting releases for this tag. Inspect them manually.')
    if matches:
        release = matches[0]
        assets = [a for a in release['assets'] if a['name'].endswith('.zip')]
        if len(assets) == 1 and not release['draft']:
            asset = assets[0]
            match = re.fullmatch(re.escape(f'{module}-v{version}-') + r'([0-9a-f]{7,40})\.zip',
                                 asset['name'])
            if (match and sha.startswith(match[1]) and asset['state'] == 'uploaded'
                    and asset['size'] > 0):
                print('Release already published:', release['html_url'])
                output('exists', 'true')
                return
        sys.exit('::error::Release exists but is incomplete or inconsistent. Inspect it manually.')
    output('exists', 'false')


if __name__ == '__main__':
    if sys.argv[1] == 'release':
        check_release(*sys.argv[2:])
    elif sys.argv[1] in ('push', 'wait'):
        check_tests(wait=sys.argv[1] == 'wait')
    elif sys.argv[1] == 'failures':
        run, attempt = os.environ['GITHUB_RUN_ID'], os.environ['GITHUB_RUN_ATTEMPT']
        jobs = pages(f'actions/runs/{run}/attempts/{attempt}/jobs?per_page=100', 'jobs')
        print(json.dumps(failures(jobs, run, os.environ['GITHUB_REPOSITORY'])))
    else:
        sys.exit('Expected push, wait, release, or failures')

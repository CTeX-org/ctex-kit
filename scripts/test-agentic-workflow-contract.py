#!/usr/bin/env python3
"""Check the consumer-side Agent contracts without contacting GitHub."""

import json
import os
import re
import subprocess
import tempfile
import textwrap
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / '.github/workflows'
UPSTREAM = 'Lightspeed-Intelligence/agentic-workflow-template/.github/workflows/'
SETUP = '.github/scripts/agentic/setup-agent-tools.sh'
REPO_GUARD = "github.repository == 'CTeX-org/ctex-kit'"
SAME_REPO = 'github.event.pull_request.head.repo.full_name == github.repository'


def workflow(name):
    return yaml.load((WORKFLOWS / f'{name}.yml').read_text(), Loader=yaml.BaseLoader)


def test_callers():
    refs = set()
    for name, remote, permissions in [
        ('pr-review', 'pr-review', {'contents': 'read', 'pull-requests': 'write'}),
        ('issue-dispatch', 'issue-dispatch', {'contents': 'read', 'issues': 'write'}),
        ('llmdoc-updater', 'update-llmdoc', {'contents': 'write', 'pull-requests': 'write'}),
    ]:
        caller = workflow('agentic-' + name)
        assert caller['permissions'] == {}
        job, = caller['jobs'].values()
        path, ref = job['uses'].split('@')
        assert path == UPSTREAM + remote + '.yml' and re.fullmatch('[a-f0-9]{40}', ref)
        refs.add(ref)
        assert job['permissions'] == permissions
        guard = REPO_GUARD
        inputs = {
            'restore_setup_caches': 'true', 'setup_script': SETUP, 'use_feishu_notify': 'true',
            'fail_on_setup_error': 'true', 'setup_timeout_minutes': '20', 'agent_timeout_minutes': '60',
            'codex_reasoning_effort': 'high', 'codex_service_tier': 'priority',
        }
        fields = ['ANTHROPIC_API_KEY', 'ANTHROPIC_BASE_URL', 'OPENAI_API_KEY', 'OPENAI_BASE_URL']
        mapping = {field: field for field in fields}
        if name == 'pr-review':
            assert caller['on'] == {'pull_request_target': {'types': ['opened', 'synchronize', 'reopened']}}
            guard += ' && ' + SAME_REPO
            inputs.update(review_drafts='true', same_repo_only='true', fail_on_blocker='false',
                          use_feishu_notify='false')
            assert (ROOT / '.github/scripts/pr-review/prepare-review-history.sh').is_file()
        elif name == 'issue-dispatch':
            assert caller['on'] == {'issues': {'types': ['opened']}}
            mapping['FEISHU_WEBHOOK_TOKEN'] = 'FEISHU_WEBHOOK_TOKEN'
        else:
            assert set(caller['on']) == {'schedule', 'workflow_dispatch'}
            assert caller['on']['schedule'] == [{'cron': '0 21 * * *'}]
            assert caller['on']['workflow_dispatch']['inputs']['since_period']['default'] == '24 hours ago'
            inputs.update(target_branch='master', since_period="${{ inputs.since_period || '24 hours ago' }}")
            mapping.update(PAT_TOKEN='PAT_TOKEN', FEISHU_WEBHOOK_TOKEN='FEISHU_LLMDOC_WEBHOOK_TOKEN')
        assert job['if'] == guard and job['with'] == inputs
        assert job['secrets'] == {k: '${{ secrets.' + v + ' }}' for k, v in mapping.items()}
    assert len(refs) == 1


def test_cache_manifest():
    # Compare against the producer, not a second copy of the cache templates.
    version = workflow('test')['env']['TL_VERSION']
    assert f'tl_version={version}\n' in read(ROOT / SETUP)
    jobs = workflow('_check-doc-package')['jobs']
    caches = [step['with'] for job in jobs.values() for step in job['steps']
              if step.get('uses', '').startswith('actions/cache@')]
    manifest = json.loads(read(ROOT / '.github/agentic/caches.json'))
    assert len(manifest) == 3
    for group in manifest:
        path = '${{ ' + group['root'] + ' }}/' + group['path']
        producer, = [c for c in caches if c['path'].replace('${{ inputs.tl-version }}', version) == path]
        template = producer['key'].replace('${{ inputs.tl-version }}', version)
        template = template.replace('${{ inputs.tl-cache-week }}', '{iso_week}').replace('${{ runner.os }}', '{runner.os}')
        template = re.sub(r"\$\{\{ hashFiles\('([^']+)'\) \}\}", r'{hashFiles:\1}', template)
        assert group['key'] == template and set(group) == {'root', 'path', 'key'}
        for filename in re.findall(r'{hashFiles:([^}]+)}', template):
            assert (ROOT / filename).is_file()
    assert [g['path'] for g in manifest] == [f'setup-texlive-action/{version}', '.font-cache', '.xecjk-font-cache']
    check = workflow('check-agentic-workflows')
    assert check['permissions'] == {'contents': 'read'}
    assert '.github/agentic/**' in check['on']['pull_request']['paths']
    smoke = check['jobs']['setup']
    steps = smoke['steps']
    setup, = [step for step in steps if step.get('id') == 'setup']
    assert setup['env'] == {'FAIL_ON_SETUP_ERROR': 'true', 'SETUP_HOOK_TIMEOUT': '20m'}
    assert int(smoke['timeout-minutes']) > int(setup['timeout-minutes']) == 22
    assert SETUP in setup['run'] and 'run-setup-hook.sh' in setup['run']
    assert 'continue-on-error' not in setup
    assert len([s for s in steps if s.get('uses', '').startswith('actions/cache/restore@')]) == 3
    assert not any('secrets.' in str(s) or 'actions/cache@' in str(s) for s in steps)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def run(
    args: list[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    input_text: str | None = None,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        cwd=cwd,
        env=env,
        input=input_text,
        text=True,
        capture_output=True,
        check=check,
    )


def require_all(source: str, fragments: tuple[str, ...], label: str) -> None:
    missing = [fragment for fragment in fragments if fragment not in source]
    assert not missing, f"{label} 缺少合同片段: {missing}"


def test_tl_mirrors() -> None:
    """Run the Agent retry chain offline, using the warmup job as reference."""
    steps = workflow('test')['jobs']['warmup-tl']['steps']
    mirrors = [step['with']['repository'] for step in steps
               if step.get('uses', '').startswith('TeX-Live/setup-texlive-action@')]
    assert len(mirrors) == 3
    for name in ('_test-package', '_check-doc-package', 'release', 'release-ctan-upload', 'check-tag'):
        groups = [[step for step in job.get('steps', [])
                   if step.get('uses', '').startswith('TeX-Live/setup-texlive-action@')]
                  for job in workflow(name)['jobs'].values()]
        assert any(groups), name
        for attempts in filter(bool, groups):
            assert [step['with']['repository'] for step in attempts] == mirrors, name
            assert [step.get('continue-on-error', 'false') for step in attempts] == ['true', 'true', 'false']
            for prev, step in zip(attempts, attempts[1:]):
                assert step['if'] == f"steps.{prev['id']}.outcome == 'failure'", name

    setup = read(ROOT / SETUP)
    start = setup.index('  install_tl()')
    chain = setup[start:setup.index('\nfi', start)]
    with tempfile.TemporaryDirectory(prefix='ctex-tl-') as directory:
        tmp = Path(directory)
        (tmp / 'tl_packages').write_text('yinshui\n')
        node = tmp / 'node'
        node.write_text('#!/bin/bash\necho "$INPUT_REPOSITORY"\n[[ $INPUT_REPOSITORY == "$target" ]]\n')
        node.chmod(0o700)
        for index, target in enumerate([*mirrors, 'none']):
            result = run(['bash', '-euc', 'tl_version=2026; installer=stub; ' + chain],
                         cwd=tmp, check=False, env={'PATH': f'{tmp}:/usr/bin:/bin', 'target': target})
            assert result.stdout.splitlines() == mirrors[:index + 1]
            assert (result.returncode == 0) == (index < len(mirrors))


def test_tool_setup_script(setup_source: str) -> None:
    """安装脚本必须校验字体完整性，并且不在 Agent 启动前留下未验证的工具链。"""
    require_all(
        setup_source,
        (
            "set -euo pipefail",
            "command -v l3build",
            "command -v xelatex",
            "::error::CJK 字体缓存不完整。",
            "::error::xeCJK 字体缓存缺少文件：",
        ),
        "Agent 工具安装脚本",
    )
    require_all(setup_source, ("sha256sum --check --status", 'INPUT_CACHE=false',
                               '"$tl_bin/tlmgr" version',
                               '"$github_dir/font-urls.txt"'), "Agent setup")
    with tempfile.TemporaryDirectory(prefix="ctex-tool-setup-") as tmp_name:
        tmp = Path(tmp_name)
        workspace = tmp / "workspace"
        workspace.mkdir()
        font_cache = workspace / ".font-cache"
        xecjk_cache = workspace / ".xecjk-font-cache"
        for cache in (font_cache, xecjk_cache):
            cache.mkdir()
            (cache / ".done").write_text("", encoding="utf-8")

        # 从脚本里取出字体完整性校验片段，用预置的不完整缓存验证它会失败。
        validator = setup_source[
            setup_source.index("shopt -s nullglob") : setup_source.index("sudo mkdir -p /usr/share/fonts")
        ]
        env = os.environ | {
            "GITHUB_WORKSPACE": str(workspace),
            # 片段读取脚本内部变量名，直接以同名环境变量注入。
            "font_cache": str(font_cache),
            "xecjk_font_cache": str(xecjk_cache),
        }
        empty = run(["bash", "-euo", "pipefail", "-c", validator], env=env, check=False)
        assert empty.returncode != 0, "空的 CJK 字体缓存必须被拒绝"

        (font_cache / "NotoSansCJK-Regular.ttc").write_bytes(b"cache")
        partial = run(["bash", "-euo", "pipefail", "-c", validator], env=env, check=False)
        assert partial.returncode != 0, "只有 Sans 的 CJK 字体缓存必须被拒绝"

        (font_cache / "NotoSerifCJK-Regular.ttc").write_bytes(b"cache")
        missing_xecjk = run(["bash", "-euo", "pipefail", "-c", validator], env=env, check=False)
        assert missing_xecjk.returncode != 0, "xeCJK 文档字体缺失必须被拒绝"

        (xecjk_cache / "HanaMinB.ttf").write_bytes(b"cache")
        (xecjk_cache / "NotoSansSymbols2-Regular.ttf").write_bytes(b"cache")
        run(["bash", "-euo", "pipefail", "-c", validator], env=env)


def test_pre_push_bot_comment_audit() -> None:
    hook = read(ROOT / ".githooks" / "check-pr-ci.sh")
    audit_start = hook.index('new_bot_comment_after_push="$(gh api')
    audit_end = hook.index("| jq -r", audit_start)
    audit_fetch = hook[audit_start:audit_end]
    assert "gh api --paginate --slurp" in audit_fetch
    assert "comments?per_page=100" in audit_fetch
    match = re.search(
        r"(?ms)^\s*# BEGIN BOT_COMMENT_AUDIT_JQ\n(.*?)^\s*# END BOT_COMMENT_AUDIT_JQ",
        hook,
    )
    assert match, "找不到 pre-push Bot 评论审计过滤器"
    jq_filter = textwrap.dedent(match.group(1))
    head_time = "2026-07-27T12:00:00Z"
    comments = [
        {
            "user": {"login": "github-actions[bot]", "type": "Bot"},
            "created_at": "2026-07-27T12:01:00Z",
            "updated_at": "2026-07-27T12:03:00Z",
            "html_url": "https://example.invalid/bot",
        },
        {
            "user": {"login": "maintainer", "type": "User"},
            "author_association": "OWNER",
            "created_at": "2026-07-27T12:02:00Z",
            "html_url": "https://example.invalid/stale-reply",
        },
    ]
    stale_reply = run(
        ["jq", "-r", "--arg", "t", head_time, jq_filter],
        input_text=json.dumps([comments]),
    )
    assert "github-actions[bot]\tCOMMENT\t2026-07-27T12:03:00Z" in stale_reply.stdout

    comments.append(
        {
            "user": {"login": "maintainer", "type": "User"},
            "author_association": "OWNER",
            "created_at": "2026-07-27T12:04:00Z",
            "html_url": "https://example.invalid/fresh-reply",
        }
    )
    fresh_reply = run(
        ["jq", "-r", "--arg", "t", head_time, jq_filter],
        input_text=json.dumps([comments]),
    )
    assert fresh_reply.stdout == "", "只有 Bot 评论最后更新之后的维护者回复才能关闭审计"

    old_page = [
        {
            "user": {"login": f"user-{index}", "type": "User"},
            "author_association": "NONE",
            "created_at": "2026-07-27T11:00:00Z",
            "html_url": f"https://example.invalid/old-{index}",
        }
        for index in range(100)
    ]
    second_page_bot = {
        "user": {"login": "github-actions[bot]", "type": "Bot"},
        "created_at": "2026-07-27T12:05:00Z",
        "updated_at": "2026-07-27T12:06:00Z",
        "html_url": "https://example.invalid/second-page-bot",
    }
    second_page_reply = run(
        ["jq", "-r", "--arg", "t", head_time, jq_filter],
        input_text=json.dumps([old_page, [second_page_bot]]),
    )
    assert "second-page-bot" in second_page_reply.stdout, (
        "当前 head 的 Bot 评论位于第二页时也必须被审计"
    )


if __name__ == '__main__':
    test_callers()
    test_cache_manifest()
    test_tl_mirrors()
    test_tool_setup_script(read(ROOT / SETUP))
    test_pre_push_bot_comment_audit()
    print('Agent workflow contracts passed.')

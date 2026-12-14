"""Track LuaTeX-ja source objects without checking out upstream code."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
REPO = 'luatexja/luatexja'
URL = 'https://github.com/' + REPO
ENTRY = {'src/luatexja.sty', 'src/luatexja-core.sty', 'src/ltj-latex.sty'}
MODES = {'100644': 'blob', '100755': 'blob', '120000': 'blob', '160000': 'commit'}
STATES = {'已移植', '另行处理', '不适用', '待核实', '已撤销'}


class Incomplete(ValueError):
    """Only these messages (never raw API errors) are safe to publish."""


def require(condition, message):
    if not condition:
        raise Incomplete(message)


def sha(value):
    require(re.fullmatch('[0-9a-f]{40}', value), '对象 ID 无效')
    return value


def tree_id(files):
    """Reconstruct Git's src tree, including implicit directories."""
    dirs = {}
    for path, (kind, mode, oid) in files.items():
        parts = path.split('/')
        require(parts[0] == 'src' and len(parts) > 1 and path.isprintable()
                and not {'', '.', '..'}.intersection(parts), '路径异常')
        require(mode in MODES and MODES[mode] == kind, '类型与模式不符')
        parent, name = path.rsplit('/', 1)
        dirs.setdefault(parent, {})[name] = (mode, sha(oid))
        while parent != 'src':
            parent = parent.rsplit('/', 1)[0]
            dirs.setdefault(parent, {})
    require(ENTRY <= files.keys() and all(files[p][1].startswith('100') for p in ENTRY),
            '入口缺失或不是常规文件')
    require('src/patches' in dirs, '补丁目录缺失或为空')
    for directory in sorted(dirs, reverse=True):
        entries = []
        for name, (mode, oid) in dirs[directory].items():
            key = name + ('/' if mode == '40000' else '')
            data = (mode + ' ' + name).encode() + b'\0' + bytes.fromhex(oid)
            entries.append((key, data))
        body = b''.join(data for _, data in sorted(entries))
        digest = hashlib.sha1(b'tree %d\0' % len(body) + body).hexdigest()
        if directory == 'src':
            return digest
        parent, name = directory.rsplit('/', 1)
        require(name not in dirs[parent], '文件与目录冲突')
        dirs[parent][name] = ('40000', digest)


def manifest(commit, response):
    require(response['truncated'] is False, '递归树被截断')
    require(response['sha'] == sha(commit), '树与指定提交不符')
    files, dirs = {}, {}
    for item in response['tree']:
        path = item['path']
        require(isinstance(path, str), '路径异常')
        if path != 'src' and not path.startswith('src/'):
            continue
        require(path not in files and path not in dirs, '重复路径')
        oid = sha(item['sha'])
        if item['type'] == 'tree':
            require(item['mode'] == '040000', '目录模式异常')
            dirs[path] = oid
        else:
            files[path] = (item['type'], item['mode'], oid)
    require(tree_id(files) == dirs.get('src'), 'src 目录缺失或树校验失败')
    return dirs['src'], files


def dump(root, files):
    return root + '\n' + ''.join('\t'.join((p, *files[p])) + '\n' for p in sorted(files))


def load(commit, directory=HERE):
    text = (directory / 'snapshots' / (sha(commit) + '.tsv')).read_text(encoding='utf8')
    root, *rows = text.splitlines()
    files = {}
    for row in rows:
        path, kind, mode, oid = row.split('\t')
        files[path] = kind, mode, oid
    require(tree_id(files) == root and dump(root, files) == text, '清单损坏或排序异常')
    return root, files


def changes(before, after):
    return [p for p in sorted(before.keys() | after.keys()) if before.get(p) != after.get(p)]


def priority(path):
    return path in ENTRY or path.startswith('src/patches/')


def review(directory=HERE, previous=''):
    """Replay reviewed deltas; pending items survive until explicitly resolved."""
    text = (directory / 'review.tsv').read_text(encoding='utf8')
    require(not previous or text == previous or text.startswith(previous.rstrip('\n') + '\n\n'),
            '请追加审查记录，不要覆盖历史')
    files, items, seen = {}, {}, set()
    for block in text.strip('\n').split('\n\n'):
        header, *rows = block.splitlines()
        commit, expected = header.split('\t')
        root, new = load(commit, directory)
        require(commit not in seen and root == expected, '审查版本重复或树 ID 不符')
        seen.add(commit)
        required = set(changes(files, new)) if files else {p for p in new if priority(p)}
        updated = set()
        for row in rows:
            key, path, status, reason, evidence = row.split('\t')
            require(all(part.strip() for part in row.split('\t')) and status in STATES,
                    '审查记录缺少场景、状态、理由或证据')
            require(key not in updated and (path in new or path in files or key in items),
                    '审查项重复或路径不存在')
            require(status != '待核实' or re.search(r'#\d+', evidence), '待核实项缺少任务链接')
            require(status == '待核实' or path in new or status == '已撤销', '删除项须说明撤销或待核实')
            if key in items:
                require(items[key][1] == path, '不得复用其他路径的审查编号')
            items[key] = (commit, path, status, reason, evidence)
            updated.add(key)
            required.discard(path)
        require(rows and not required, '缺少审查记录')
        files = new
    snapshots = {p.stem for p in (directory / 'snapshots').glob('*.tsv')}
    require(snapshots == seen | {'4f10414927f439cb1197593b0d310b2e90802ae9'},
            '存在缺少审查记录的快照或缺少离线样本')
    return commit, files, items


def api(endpoint):
    result = subprocess.run(['gh', 'api', f'repos/{REPO}/{endpoint}'], capture_output=True, timeout=60)
    require(result.returncode == 0, '上游 API 失败或限流')
    return json.loads(result.stdout)


def fetch(commit):
    return manifest(commit, api(f'git/trees/{sha(commit)}?recursive=1'))


def code(text):
    safe = ''.join(c if c.isalnum() or c in '/._-' else f'&#{ord(c)};' for c in text)
    return '<code>' + safe + '</code>'


def report(old, before, current, after, items):
    diff = changes(before, after)
    status = '待审查' if diff else '无变化'
    lines = [f'# LuaTeX-ja：{status}', '', f'基线：`{old}`', '', f'上游：`{current}`', '',
             f'[完整比较]({URL}/compare/{old}...{current})，共 {len(diff)} 条路径变化。',
             '仅比较两个端点。版本、日期和注释也会触发审查；删除时检查本地引用和旧补丁。']
    groups = {'入口与补丁': [], '待分类': [], '外围文件': []}
    for path in diff:
        if path not in before or Path(path).suffix not in {'.sty', '.lua', '.tex', '.cls', '.clo', '.ins', '.dtx'}:
            group = '待分类'
        else:
            group = '入口与补丁' if priority(path) else '外围文件'
        groups[group].append(path)
    for title, paths in groups.items():
        lines += ['', f'## {title}（{len(paths)}）']
        for path in paths:
            action = '新增' if path not in before else '删除' if path not in after else '修改'
            if title == '待分类' and priority(path):
                action += '（优先）'
            links = []
            for commit, files in ((old, before), (current, after)):
                if path in files:
                    links.append(f'[`{" ".join(files[path])}`]({URL}/blob/{commit}/{quote(path)})')
                else:
                    links.append('—')
            lines.append(f'- {action} {code(path)}：' + ' → '.join(links))
    lines += ['', '## 关联测试与持续待核实项', '',
              '回归入口：`ctex/test/testfiles/`；真实分页：`scripts/luatexja/page.tex`。', '']
    for key, (version, path, status, reason, evidence) in sorted(items.items()):
        if path in diff or status == '待核实':
            source = f'[{key}]({URL}/blob/{version}/{quote(path)})'
            if path not in before:
                source = f'{key}（已删除）'
            lines.append(f'- {status} {source}：{reason}（{evidence}）')
    return int(bool(diff)), '\n'.join(lines) + '\n'


def monitor(directory=HERE):
    old, before, items = review(directory)
    current = sha(api('commits/HEAD')['sha'])
    _, after = fetch(current)
    return report(old, before, current, after, items)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--snapshot', metavar='SHA')
    group.add_argument('--monitor', type=Path, metavar='REPORT')
    group.add_argument('--check', action='store_true')
    parser.add_argument('--previous', type=Path)
    args = parser.parse_args()
    try:
        if args.snapshot:
            sys.stdout.write(dump(*fetch(args.snapshot)))
            return 0
        if args.check:
            review(previous=args.previous.read_text(encoding='utf8') if args.previous else '')
            return 0
        result, text = monitor()
    except (OSError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired) as error:
        detail = str(error) if isinstance(error, Incomplete) else '请检查 API 响应、基线和审查表'
        result, text = 2, f'# LuaTeX-ja：检查未完成\n\n{detail}\n'
    if args.monitor:
        args.monitor.write_text(text, encoding='utf8')
    print(text.splitlines()[0], file=sys.stderr)
    return result


if __name__ == '__main__':
    sys.exit(main())

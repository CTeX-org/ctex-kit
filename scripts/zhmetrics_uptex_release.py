"""Check the non-DTX version stamps and print the current release notes."""
import argparse
from pathlib import Path
import re
import sys

PACKAGE = Path(__file__).resolve().parents[1] / 'zhmetrics-uptex'
VERSION = r'(\d+\.\d+(?:\.\d+)?[a-z]?)'


def release_notes(directory, expected=None):
    def stamp(name, pattern):
        lines = (directory / name).read_text(encoding='utf-8')
        matches = re.findall(pattern, lines, re.MULTILINE)
        if len(matches) != 1:
            raise ValueError(f'{name}: expected one version line')
        return matches[0]

    version = stamp('build.lua', rf'^version[ \t]*=[ \t]*"{VERSION}"[ \t]*$')
    if expected is not None and expected != version:
        raise ValueError(f'tag version {expected} differs from build.lua {version}')
    for name, pattern in [
        ('README.md', rf'^\*\*\d{{4}}/\d{{2}}/\d{{2}} Ver {VERSION}\*\*$'),
        ('makemetrics.lua', rf'^-- zhmetrics-uptex v{VERSION}$'),
        ('build-legacy.lua', rf'^-- zhmetrics-uptex v{VERSION}$'),
    ]:
        if stamp(name, pattern) != version:
            raise ValueError(f'{name}: run l3build tag to synchronize v{version}')

    text = (directory / 'CHANGELOG.md').read_text(encoding='utf-8')
    sections = re.split(r'^##[ \t]+([^\n]+)$', text, flags=re.MULTILINE)
    titles = [title.strip() for title in sections[1::2]]
    if not titles or titles[0] != 'v' + version or titles.count('v' + version) != 1:
        raise ValueError(f'CHANGELOG.md: expected a single leading ## v{version} section')
    notes = sections[2].strip()
    if not re.search(r'^- [^\s]', notes, re.MULTILINE):
        raise ValueError(f'CHANGELOG.md: no changes for v{version}')
    return notes


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', help='base version from the release tag')
    args = parser.parse_args()
    try:
        print(release_notes(PACKAGE, args.version))
    except (ValueError, OSError) as error:
        sys.exit(f'zhmetrics-uptex: {error}')

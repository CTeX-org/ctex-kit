"""Check CJKpunct's traditional version fields and release notes."""
from datetime import datetime
from pathlib import Path
import re
import sys

PACKAGE = Path(__file__).resolve().parents[1] / 'CJKpunct'


def check(package, expected=None):
    def field(text, pattern):
        values = re.findall(pattern, text, re.MULTILINE)
        if len(values) != 1:
            raise ValueError(f'expected one match for {pattern}')
        return values[0]

    build = (package / 'build.lua').read_text(encoding='utf-8')
    source = (package / 'CJKpunct.dtx').read_text(encoding='utf-8')
    version = field(build, r'^version[ \t]*=[ \t]*"(\d+\.\d+\.\d+[a-z]?)"$')
    date = field(build, r'^date[ \t]*=[ \t]*"(\d{4}/\d{2}/\d{2})"$')
    datetime.strptime(date, '%Y/%m/%d')
    if expected is not None and expected != version:
        raise ValueError(f'tag {expected} differs from build.lua {version}')
    if (field(source, r'^\\def\\fileversion\{([^}]+)\}$') != version or
            field(source, r'^\\def\\filedate\{([^}]+)\}$') != date):
        raise ValueError('version or date differs from build.lua; run l3build tag')
    if not re.search(r'^%[ \t]*\\changes\{v' + re.escape(version) + r'\}', source, re.MULTILINE):
        raise ValueError(f'missing changes for {version}')
    return version


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: check_cjkpunct_release.py BASE_VERSION')
    try:
        check(PACKAGE, sys.argv[1])
    except (OSError, ValueError) as error:
        sys.exit(f'CJKpunct: {error}')

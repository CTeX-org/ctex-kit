"""Check the ordinary CTAN distribution, not the staged TeX installation."""

from pathlib import Path
from zipfile import ZipFile


PACKAGE = 'zhmetrics-uptex'
ROOT = Path(__file__).resolve().parent


def verify(archive):
    files = {
        'README.md', 'doc/README.md', 'doc/CHANGELOG.md',
        'doc/upzhfandolfonts-test.tex', 'doc/upzhyinshuifonts-test.tex',
        'doc/upzhyinshuifonts-test.pdf',
        'source/makemetrics.lua', 'source/upzhm-h.pl', 'source/upzhm-v.pl',
        'tex/upzhfandolfonts.tex', 'tex/upzhyinshuifonts.tex',
    }
    for family in ('serif', 'serifb', 'serifit', 'sans', 'sansb', 'mono'):
        for direction in ('h', 'v'):
            name = f'{family}-{direction}'
            files.update((f'tfm/up{name}.tfm', f'tfm/upzh{name}.tfm', f'vf/upzh{name}.vf'))

    expected = {f'{PACKAGE}/{name}' for name in files}
    names = [entry.filename for entry in archive.infolist() if not entry.is_dir()]
    if sorted(names) != sorted(expected):
        raise SystemExit(f'Unexpected CTAN layout: missing {sorted(expected - set(names))}, '
                         f'extra {sorted(set(names) - expected)}, duplicates {len(names) - len(set(names))}')
    for name in names:
        data = archive.read(name)
        if not data:
            raise SystemExit(f'Empty CTAN file: {name}')
        if name.endswith(('.tfm', '.vf')):
            generated = ROOT / 'build' / 'unpacked' / Path(name).name
            if data != generated.read_bytes():
                raise SystemExit(f'CTAN file differs from generated metric: {name}')
    if archive.read(f'{PACKAGE}/README.md') != archive.read(f'{PACKAGE}/doc/README.md'):
        raise SystemExit('The two CTAN README files differ')


if __name__ == '__main__':
    with ZipFile(ROOT / f'{PACKAGE}-ctan.zip') as archive:
        verify(archive)

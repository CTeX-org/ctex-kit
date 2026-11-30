#!/usr/bin/env python3
"""Numbers for the Yinshui fonts (CTeX-org/ctex-kit#1129) compared with Fandol:
character coverage, vertical position and size of the hanzi, and file sizes.

The Yinshui fonts and the two upstream fonts they are compared with are read
from ./fonts/ (see README.md); Fandol is located with kpsewhich. The Table of
General Standard Chinese Characters (tongyong_guifan.txt, 8105 hanzi) is read
from this directory. Requires fontTools.
"""
import os
import subprocess

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.statisticsPen import StatisticsPen
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))


def kpse(name):
    return subprocess.run(["kpsewhich", name], capture_output=True, text=True, check=True).stdout.strip()


def local(name):
    return os.path.join(HERE, "fonts", name)


FONTS = {
    "FandolSong-R": kpse("FandolSong-Regular.otf"),
    "FandolSong-B": kpse("FandolSong-Bold.otf"),
    "FandolHei-R": kpse("FandolHei-Regular.otf"),
    "FandolHei-B": kpse("FandolHei-Bold.otf"),
    "FandolKai-R": kpse("FandolKai-Regular.otf"),
    "FandolFang-R": kpse("FandolFang-Regular.otf"),
    "YinshuiSong-R": local("YinshuiSong-Regular.ttf"),
    "YinshuiSong-B": local("YinshuiSong-Bold.ttf"),
    "YinshuiHei-R": local("YinshuiHei-Regular.ttf"),
    "YinshuiHei-B": local("YinshuiHei-Bold.ttf"),
    "YinshuiWenKai-R": local("YinshuiWenKai-Regular.ttf"),
    "YinshuiZhuqueFang-R": local("YinshuiZhuqueFang-Regular.ttf"),
    # The upstream fonts before the adjustment made in Yinshui.
    "WenKaiGBLite-R (upstream)": local("LXGWWenKaiGBLite-Regular.ttf"),
    "ZhuqueFangsong-R (upstream)": local("ZhuqueFangsong-Regular.ttf"),
}
FANDOL = ("FandolSong-R", "FandolHei-R", "FandolKai-R", "FandolFang-R")
YINSHUI = ("YinshuiSong-R", "YinshuiHei-R", "YinshuiWenKai-R", "YinshuiZhuqueFang-R")
UPSTREAM = {"YinshuiWenKai-R": "WenKaiGBLite-R (upstream)", "YinshuiZhuqueFang-R": "ZhuqueFangsong-R (upstream)"}

URO = set(range(0x4E00, 0xA000))
EXT_A = set(range(0x3400, 0x4DC0))
BOX_HANZI = "国回图圆田固围园"
# Rows 16 to 55 of GB 2312 hold the 3755 level-1 hanzi; the last five cells of row 55 are empty.
LEVEL_1 = [
    bytes([row, cell]).decode("gb2312")
    for row in range(0xB0, 0xD8)
    for cell in range(0xA1, 0xFA if row == 0xD7 else 0xFF)
]


def gb2312():
    out = set()
    for row in range(16, 88):
        for cell in range(1, 95):
            try:
                out.add(ord(bytes([0xA0 + row, 0xA0 + cell]).decode("gb2312")))
            except UnicodeDecodeError:
                pass
    return out


def tongyong():
    levels = {1: set(), 2: set(), 3: set()}
    n = 0
    with open(os.path.join(HERE, "tongyong_guifan.txt"), encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            n += 1
            cp = int(line.split("\t")[1].strip(), 16)
            levels[1 if n <= 3500 else 2 if n <= 6500 else 3].add(cp)
    return levels


def measure(font):
    """Position and size of the hanzi of a font, in em."""
    upm = font["head"].unitsPerEm
    glyph_set = font.getGlyphSet()
    cmap = font.getBestCmap()
    # Ink box of eight box-shaped hanzi, as in the earlier comparisons.
    centres, areas = [], []
    for character in BOX_HANZI:
        pen = BoundsPen(glyph_set)
        glyph_set[cmap[ord(character)]].draw(pen)
        x_min, y_min, x_max, y_max = pen.bounds
        centres.append((y_min + y_max) / 2 / upm)
        areas.append((x_max - x_min) * (y_max - y_min) / upm**2)
    # Ink distribution of the GB 2312 level-1 hanzi.
    mean_y, dev_x, dev_y, ink = [], [], [], []
    for character in LEVEL_1:
        pen = StatisticsPen(glyphset=glyph_set)
        glyph_set[cmap[ord(character)]].draw(pen)
        mean_y.append(pen.meanY / upm)
        dev_x.append(pen.stddevX / upm)
        dev_y.append(pen.stddevY / upm)
        ink.append(abs(pen.area) / upm**2)
    average = lambda values: sum(values) / len(values)
    return {
        "box_centre": average(centres),
        "box_area": average(areas),
        "centre": average(mean_y),
        "spread_x": average(dev_x),
        "spread_y": average(dev_y),
        "spread_area": average(dev_x) * average(dev_y),
        "ink": average(ink),
    }


GB = gb2312()
TY = tongyong()
TY_ALL = TY[1] | TY[2] | TY[3]
loaded = {name: TTFont(path) for name, path in FONTS.items()}
cs = {name: set(font.getBestCmap()) for name, font in loaded.items()}
m = {name: measure(font) for name, font in loaded.items()}
size = {name: os.path.getsize(path) for name, path in FONTS.items()}

if __name__ == "__main__":
    print("== coverage")
    print("font\tglyphs\tURO\tURO%\tExtA\tGB2312\tTY-1 (3500)\tTY-2 (3000)\tTY-3 (1605)\tTY all (8105)")
    for name in FANDOL + YINSHUI:
        c = cs[name]
        print("\t".join([name, str(loaded[name]["maxp"].numGlyphs), str(len(c & URO)), f"{100 * len(c & URO) / len(URO):.1f}%",
                         str(len(c & EXT_A)), str(len(c & GB)), str(len(c & TY[1])), str(len(c & TY[2])),
                         str(len(c & TY[3])), str(len(c & TY_ALL))]))
    print()
    for label, names in (("Fandol: all four styles", FANDOL), ("Yinshui: all four styles", YINSHUI), ("Yinshui: Song, Hei, Kai", YINSHUI[:3])):
        s = set.intersection(*(cs[name] for name in names))
        print(f"{label}\tURO {len(s & URO)}\tTY all {len(s & TY_ALL)}\tTY-1 {len(s & TY[1])}\tTY-2 {len(s & TY[2])}\tTY-3 {len(s & TY[3])}")
    print()
    for a, b in zip(FANDOL, YINSHUI):
        lost = sorted((cs[a] - cs[b]) & URO)
        print(f"{a} -> {b}: gained {len((cs[b] - cs[a]) & URO)}, lost {len(lost)} {''.join(map(chr, lost))}")
    missing = sorted(TY_ALL - cs["FandolSong-R"])
    print(f"TY hanzi missing from FandolSong: {len(missing)} (level 1: {len(set(missing) & TY[1])} {''.join(chr(c) for c in missing if c in TY[1])}, "
          f"level 2: {len(set(missing) & TY[2])}, level 3: {len(set(missing) & TY[3])})")

    print("\n== position and size of the hanzi (em)")
    print("font\tbox centre\tbox area\tink centre\tspread x\tspread y\tink density")
    for name in FONTS:
        v = m[name]
        print(f"{name}\t{v['box_centre']:.3f}\t{v['box_area']:.3f}\t{v['centre']:.3f}\t{v['spread_x']:.3f}\t{v['spread_y']:.3f}\t{v['ink'] * 100:.1f}%")
    print("\n== relative to the Song of the same set")
    print("font\tbox centre\tbox area ratio\tink centre\tspread area ratio")
    for song, names in (("FandolSong-R", FANDOL[1:]), ("YinshuiSong-R", YINSHUI[1:] + tuple(UPSTREAM.values()))):
        for name in names:
            a, b = m[name], m[song]
            print(f"{name}\t{a['box_centre'] - b['box_centre']:+.3f}\t{a['box_area'] / b['box_area']:.2f}\t"
                  f"{a['centre'] - b['centre']:+.3f}\t{a['spread_area'] / b['spread_area']:.2f}")

    print("\n== file sizes (bytes)")
    for label, names in (("Fandol", FANDOL + ("FandolSong-B", "FandolHei-B")), ("Yinshui", YINSHUI + ("YinshuiSong-B", "YinshuiHei-B"))):
        for name in sorted(names):
            print(f"{name}\t{size[name]}")
        print(f"{label} total\t{sum(size[name] for name in names)}")

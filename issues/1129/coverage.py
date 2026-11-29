#!/usr/bin/env python3
"""Count how many code points of CJK Unified Ideographs (U+4E00-U+9FFF),
Extension A (U+3400-U+4DBF) and the 6763 hanzi of GB 2312 each font covers.

Font files shipped with TeX Live are located with kpsewhich; Noto CJK fonts
are located with fontconfig (fc-match); fonts that are not in TeX Live are
read from ./fonts/ (see README.md for the download URLs). The character set
is read with fc-query. Output is tab-separated (see coverage.tsv).
"""
import os
import subprocess

# (label, how to locate, query): "kpse" -> file name; "fc" -> fontconfig pattern;
# "file" -> path relative to this script
FONTS = [
    ("FandolSong R",           "kpse", "FandolSong-Regular.otf"),
    ("FandolSong B",           "kpse", "FandolSong-Bold.otf"),
    ("FandolHei R",            "kpse", "FandolHei-Regular.otf"),
    ("FandolHei B",            "kpse", "FandolHei-Bold.otf"),
    ("FandolKai R",            "kpse", "FandolKai-Regular.otf"),
    ("FandolFang R",           "kpse", "FandolFang-Regular.otf"),
    ("LXGW NeoZhiSong",        "kpse", "LXGWNeoZhiSong.ttf"),
    ("LXGW NeoZhiSong Screen", "kpse", "LXGWNeoZhiSongScreen.ttf"),
    ("LXGW NeoXiHei",          "kpse", "LXGWNeoXiHei.ttf"),
    ("LXGW NeoXiHei Screen",   "kpse", "LXGWNeoXiHeiScreen.ttf"),
    ("LXGW WenKai GB Lite",    "kpse", "LXGWWenKaiGBLite-Regular.ttf"),
    ("LXGW ZhenKai Slab GB",   "kpse", "LXGWZhenKaiSlabGB-Regular.ttf"),
    ("LXGW Zhuque Fangsong",   "kpse", "LXGWZhuqueFangsong-Regular.ttf"),
    ("Noto Serif CJK SC R",    "fc",   "Noto Serif CJK SC:style=Regular"),
    ("Noto Serif CJK SC B",    "fc",   "Noto Serif CJK SC:style=Bold"),
    ("Noto Sans CJK SC R",     "fc",   "Noto Sans CJK SC:style=Regular"),
    ("Noto Sans CJK SC B",     "fc",   "Noto Sans CJK SC:style=Bold"),
    ("AR PL KaitiM GB",        "kpse", "gkai00mp.ttf"),
    ("ChillKai",               "file", "fonts/ChillKai.ttf"),
    ("Sotyr Fangsong",         "file", "fonts/SotyrFangsong-Regular.ttf"),
    ("Insomnia FangSong Book", "file", "fonts/InsomniaFangSong-Book.ttf"),
    ("Insomnia FangSong Bold", "file", "fonts/InsomniaFangSong-Bold.ttf"),
    ("tkFangSong",             "file", "fonts/tkFangSong.ttf"),
]
BLOCKS = [("URO", 0x4E00, 0x9FFF), ("ExtA", 0x3400, 0x4DBF)]


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()


def locate(how, query):
    """Return (file, face index)."""
    if how == "kpse":
        return run("kpsewhich", query), 0
    if how == "file":
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), query), 0
    file, index = run("fc-match", "-f", "%{file}\n%{index}", query).split("\n")
    return file, int(index)


def charset(path, index):
    cps = set()
    for item in run("fc-query", "-i", str(index), "--format=%{charset}", path).split():
        lo, _, hi = item.partition("-")
        cps.update(range(int(lo, 16), int(hi or lo, 16) + 1))
    return cps


def gb2312_hanzi():
    """The 6763 hanzi of GB 2312 (rows 16-87), decoded with Python's codec."""
    out = set()
    for row in range(16, 88):
        for cell in range(1, 95):
            try:
                out.add(ord(bytes([0xA0 + row, 0xA0 + cell]).decode("gb2312")))
            except UnicodeDecodeError:
                pass
    return out


GB2312 = gb2312_hanzi()
print("font\t" + "\t\t".join(f"{n} ({hi - lo + 1})" for n, lo, hi in BLOCKS)
      + f"\t\tGB2312 ({len(GB2312)})")
for label, how, query in FONTS:
    cps = charset(*locate(how, query))
    row = [label]
    for _, lo, hi in BLOCKS:
        c = sum(1 for x in range(lo, hi + 1) if x in cps)
        row += [str(c), f"{100 * c / (hi - lo + 1):.1f}%"]
    g = len(GB2312 & cps)
    row += [str(g), f"{100 * g / len(GB2312):.1f}%"]
    print("\t".join(row))

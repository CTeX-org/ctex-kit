#!/usr/bin/env python3
"""Numbers for the tentative plan in issue #1129: coverage of the proposed set
(Source Han Serif/Sans CN + LXGW WenKai GB Lite + Zhuque Fangsong) versus Fandol.

Source Han CN subset OTFs are read from ./fonts/ (see README.md); the other
fonts are located with kpsewhich. The Table of General Standard Chinese
Characters (tongyong_guifan.txt, 8105 hanzi) is read from this directory.
"""
import os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))

def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()

def charset(path):
    cps = set()
    for item in run("fc-query", "--format=%{charset}", path).split():
        lo, _, hi = item.partition("-")
        cps.update(range(int(lo, 16), int(hi or lo, 16) + 1))
    return cps

def kpse(name):
    return run("kpsewhich", name)

def local(name):
    return os.path.join(HERE, "fonts", name)

FONTS = {
    "FandolSong":   kpse("FandolSong-Regular.otf"),
    "FandolHei":    kpse("FandolHei-Regular.otf"),
    "FandolKai":    kpse("FandolKai-Regular.otf"),
    "FandolFang":   kpse("FandolFang-Regular.otf"),
    "SourceHanSerifCN": local("SourceHanSerifCN-Regular.otf"),
    "SourceHanSansCN":  local("SourceHanSansCN-Regular.otf"),
    "WenKaiGBLite": kpse("LXGWWenKaiGBLite-Regular.ttf"),
    "ZhuqueFangsong": kpse("LXGWZhuqueFangsong-Regular.ttf"),
}
URO = set(range(0x4E00, 0xA000))
EXT_A = set(range(0x3400, 0x4DC0))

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

GB = gb2312()
TY = tongyong()
TY_ALL = TY[1] | TY[2] | TY[3]
cs = {k: charset(v) for k, v in FONTS.items()}

print("font\tURO\tURO%\tExtA\tGB2312\tTY-1 (3500)\tTY-2 (3000)\tTY-3 (1605)\tTY all (8105)")
for k in FONTS:
    c = cs[k]
    print("\t".join([k, str(len(c & URO)), f"{100*len(c & URO)/len(URO):.1f}%", str(len(c & EXT_A)),
                     str(len(c & GB)), str(len(c & TY[1])), str(len(c & TY[2])), str(len(c & TY[3])),
                     str(len(c & TY_ALL))]))

old = cs["FandolSong"] & cs["FandolHei"] & cs["FandolKai"] & cs["FandolFang"]
new = cs["SourceHanSerifCN"] & cs["SourceHanSansCN"] & cs["WenKaiGBLite"] & cs["ZhuqueFangsong"]
new3 = cs["SourceHanSerifCN"] & cs["SourceHanSansCN"] & cs["WenKaiGBLite"]
print()
for name, s in [("Fandol: all four styles", old), ("New: all four styles", new), ("New: Song, Hei, Kai", new3)]:
    print(f"{name}\tURO {len(s & URO)}\tTY all {len(s & TY_ALL)}\tTY-1 {len(s & TY[1])}\tTY-2 {len(s & TY[2])}\tTY-3 {len(s & TY[3])}")
print()
for a, b in [("FandolSong", "SourceHanSerifCN"), ("FandolHei", "SourceHanSansCN"),
             ("FandolKai", "WenKaiGBLite"), ("FandolFang", "ZhuqueFangsong")]:
    lost = sorted((cs[a] - cs[b]) & URO)
    print(f"{a} -> {b}: gained {len((cs[b] - cs[a]) & URO)}, lost {len(lost)} {''.join(map(chr, lost))}")
miss = sorted(TY_ALL - cs["ZhuqueFangsong"])
print(f"\nTY hanzi missing from ZhuqueFangsong: {len(miss)} (level 1: {len(set(miss) & TY[1])}, level 2: {len(set(miss) & TY[2])}, level 3: {len(set(miss) & TY[3])})")
print("examples:", "".join(map(chr, miss[:40])))
miss = sorted(TY_ALL - cs["WenKaiGBLite"])
print(f"TY hanzi missing from WenKaiGBLite: {len(miss)}", "".join(map(chr, miss[:40])))
for k in ("SourceHanSerifCN", "SourceHanSansCN"):
    miss = sorted(TY_ALL - cs[k]); print(f"TY hanzi missing from {k}: {len(miss)}", "".join(map(chr, miss[:40])))
for k in ("FandolSong",):
    miss = sorted(TY_ALL - cs[k]); print(f"TY hanzi missing from {k}: {len(miss)} (level 1: {len(set(miss) & TY[1])}, level 2: {len(set(miss) & TY[2])}, level 3: {len(set(miss) & TY[3])})")

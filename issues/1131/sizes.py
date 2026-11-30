#!/usr/bin/env python3
"""Chart of the size of the Yinshui fonts next to packages of TeX Live.

Reads tl-sizes.json, which holds the runfiles sizes that the TeX Live package
database (texlive.tlpdb, revision 81352) states, and the sizes of the Yinshui
font files from stats.py. Writes yinshui-size.svg; convert it with
`rsvg-convert -z 2 -o yinshui-size.png yinshui-size.svg`.
"""
import json
import os

import charts

HERE = os.path.dirname(os.path.abspath(__file__))
MB = 1e6


def main():
    st = charts.load_stats()
    tl = json.load(open(os.path.join(HERE, "tl-sizes.json"), encoding="utf-8"))
    run = {name: size for name, size, _ in tl["top"]}
    run.update({name: sizes[0] for name, sizes in tl["named"].items()})
    yinshui = sum(st.size[name] for name in st.YINSHUI + ("YinshuiSong-B", "YinshuiHei-B"))
    rows = [
        ("junicode", "Latin, for medievalists", run["junicode"], False),
        ("yinshui", "Chinese, four styles (饮水字体)", yinshui, True),
        ("noto", "Latin, Greek, Cyrillic and others", run["noto"], False),
        ("alegreya", "Latin", run["alegreya"], False),
        ("roboto", "Latin", run["roboto"], False),
        ("cbfonts", "Greek", run["cbfonts"], False),
        ("haranoaji + haranoaji-extra", "Japanese, from Source Han", run["haranoaji"] + run["haranoaji-extra"], False),
        ("lxgw-fonts", "Chinese", run["lxgw-fonts"], False),
        ("fandol", "Chinese, four styles; marked obsolete", run["fandol"], False),
    ]
    rows.sort(key=lambda row: -row[2])
    row_h, label_w, width = 34, 430, 1120
    svg = charts.Svg(width, 96 + row_h * len(rows) + 34)
    svg.text(28, 34, "安装后的体积，与 TeX Live 中的字体包对照", 14, charts.INK, weight="bold")
    svg.text(28, 53, "Installed size (run files) next to font packages in TeX Live 2026, in MB", 12.5, charts.INK2)
    x0, x1, top = 28 + label_w, width - 90, 78
    bottom = top + row_h * len(rows)
    scale = lambda v: x0 + v / 200e6 * (x1 - x0)
    for tick in (0, 50, 100, 150, 200):
        svg.line(scale(tick * MB), top, scale(tick * MB), bottom, charts.GRID)
        svg.text(scale(tick * MB), bottom + 17, f"{tick}", 11.5, charts.MUTED, "middle")
    svg.line(x0, top - 4, x0, bottom + 4, charts.AXIS, 1)
    for i, (name, note, size, emphasis) in enumerate(rows):
        cy = top + row_h * i + row_h / 2
        svg.text(28, cy + 4.5, name, 13, charts.INK, weight="bold" if emphasis else "normal")
        svg.text(28 + 208, cy + 4.5, note, 11.5, charts.MUTED)
        svg.bar(x0, cy - charts.BAR / 2, scale(size), charts.C_NEW if emphasis else charts.C_OLD)
        svg.text(scale(size) + 6, cy + 4.5, f"{size / MB:.1f}", 12, charts.INK2, halo=True)
    svg.save("yinshui-size.svg")
    for name, _, size, _ in rows:
        print(f"{name}\t{size}\t{size / MB:.1f}")
    print(f"TeX Live run files\t{tl['total_run']}\t{tl['total_run'] / 1e9:.2f} GB\tyinshui share {yinshui / tl['total_run'] * 100:.1f}%")


if __name__ == "__main__":
    main()

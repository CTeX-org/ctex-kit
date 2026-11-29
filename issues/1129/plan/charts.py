#!/usr/bin/env python3
"""Charts for the tentative plan in CTeX-org/ctex-kit#1129.

Writes plan-coverage.svg and plan-alignment.svg into this directory; convert
them with `rsvg-convert -z 2 -o X.png X.svg`. Numbers come from stats.py
(character coverage) and from measure.txt (written by `xetex measure-plan.tex`).
Labels are bilingual so that one image serves both halves of the comment.
"""
import contextlib, importlib.util, io, os

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- palette (light surface; one accent hue + de-emphasis gray) ----------
SURFACE, INK, INK2, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
GRID, AXIS = "#e1e0d9", "#c3c2b7"
C_OLD, C_NEW = "#898781", "#2a78d6"          # Fandol (context), plan (emphasis)
FONT = "'Noto Sans CJK SC', 'Source Han Sans SC', sans-serif"
BAR, GAP = 14, 2                             # bar thickness, gap between the pair


def load_stats():
    spec = importlib.util.spec_from_file_location("stats", os.path.join(HERE, "stats.py"))
    mod = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(mod)
    return mod


def load_measure():
    out = {}
    with open(os.path.join(HERE, "measure.txt")) as f:
        for line in f:
            name, *vals = line.replace("pt", "").split()
            top, bottom, left, right, adv = (float(v) / 10 for v in vals)
            height, width = top + bottom, adv - left - right
            out[name] = {"center": (top - bottom) / 2, "area": height * width}
    return out


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.items = w, h, []
        self.items.append(f'<rect width="{w}" height="{h}" fill="{SURFACE}"/>')

    def text(self, x, y, s, size=13, fill=INK, anchor="start", weight="normal", halo=False):
        s = s.replace("&", "&amp;").replace("<", "&lt;")
        extra = f' stroke="{SURFACE}" stroke-width="4" stroke-linejoin="round" paint-order="stroke"' if halo else ""
        self.items.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" '
                          f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{extra}>{s}</text>')

    def line(self, x1, y1, x2, y2, stroke=GRID, width=1):
        self.items.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                          f'stroke="{stroke}" stroke-width="{width}"/>')

    def bar(self, x0, y, x1, fill):
        """Horizontal bar from baseline x0 to data end x1: square at the
        baseline, 4px rounded at the data end."""
        r = min(4, abs(x1 - x0))
        if abs(x1 - x0) < 0.5:
            return
        if x1 >= x0:
            d = (f"M{x0:.1f},{y:.1f} H{x1 - r:.1f} Q{x1:.1f},{y:.1f} {x1:.1f},{y + r:.1f} "
                 f"V{y + BAR - r:.1f} Q{x1:.1f},{y + BAR:.1f} {x1 - r:.1f},{y + BAR:.1f} H{x0:.1f} Z")
        else:
            d = (f"M{x0:.1f},{y:.1f} H{x1 + r:.1f} Q{x1:.1f},{y:.1f} {x1:.1f},{y + r:.1f} "
                 f"V{y + BAR - r:.1f} Q{x1:.1f},{y + BAR:.1f} {x1 + r:.1f},{y + BAR:.1f} H{x0:.1f} Z")
        self.items.append(f'<path d="{d}" fill="{fill}"/>')

    def swatch(self, x, y, fill):
        self.items.append(f'<rect x="{x}" y="{y}" width="12" height="12" rx="2" fill="{fill}"/>')

    def save(self, name):
        body = "\n".join(self.items)
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                    f'viewBox="0 0 {self.w} {self.h}">\n{body}\n</svg>\n')


def legend(svg, x, y):
    svg.swatch(x, y - 10, C_OLD)
    svg.text(x + 18, y, "Fandol（现状 / current）", 13, INK2)
    svg.swatch(x + 190, y - 10, C_NEW)
    svg.text(x + 208, y, "暂定方案 / tentative plan", 13, INK2)


def panel(svg, x, y, w, title, subtitle, rows, xmin, xmax, ticks, fmt_tick, label_w=118, row_h=50,
          zero_label=None):
    """rows: [(label_zh, label_en, old_value, new_value, old_label, new_label)]"""
    svg.text(x, y, title, 14, INK, weight="bold")
    svg.text(x, y + 19, subtitle, 12.5, INK2)
    px0, px1 = x + label_w, x + w - 76          # plot area; room for tip labels at the right
    top = y + 40
    bottom = top + row_h * len(rows)

    def sx(v):
        return px0 + (v - xmin) / (xmax - xmin) * (px1 - px0)

    for t in ticks:
        svg.line(sx(t), top, sx(t), bottom, GRID)
        svg.text(sx(t), bottom + 17, zero_label if (zero_label and t == 0) else fmt_tick(t), 11.5, MUTED, "middle")
    base = sx(0)
    svg.line(base, top - 4, base, bottom + 4, AXIS, 1)
    for i, (zh, en, old, new, lold, lnew) in enumerate(rows):
        cy = top + row_h * i + row_h / 2
        svg.text(x, cy - 3, zh, 13, INK)
        svg.text(x, cy + 13, en, 11.5, MUTED)
        y_old, y_new = cy - BAR - GAP / 2, cy + GAP / 2
        for yy, v, lab, fill in ((y_old, old, lold, C_OLD), (y_new, new, lnew, C_NEW)):
            svg.bar(base, yy, sx(v), fill)
            if v >= 0:
                svg.text(max(sx(v), base) + 6, yy + BAR - 3, lab, 12, INK2, halo=True)
            else:
                svg.text(sx(v) - 6, yy + BAR - 3, lab, 12, INK2, "end", halo=True)
    return bottom + 26


def coverage_chart(st):
    cs, URO, TY = st.cs, st.URO, st.TY
    pairs = [("宋体", "Song", "FandolSong", "SourceHanSerifCN"), ("黑体", "Hei", "FandolHei", "SourceHanSansCN"),
             ("楷体", "Kai", "FandolKai", "WenKaiGBLite"), ("仿宋", "Fangsong", "FandolFang", "ZhuqueFangsong")]
    rows1 = []
    for zh, en, a, b in pairs:
        o, n = len(cs[a] & URO), len(cs[b] & URO)
        rows1.append((zh, en, o, n, f"{o:,}", f"{n:,}"))
    old4 = cs["FandolSong"] & cs["FandolHei"] & cs["FandolKai"] & cs["FandolFang"]
    new4 = cs["SourceHanSerifCN"] & cs["SourceHanSansCN"] & cs["WenKaiGBLite"] & cs["ZhuqueFangsong"]
    rows2 = []
    for lv, zh in ((1, "一级字"), (2, "二级字"), (3, "三级字")):
        tot, o, n = len(TY[lv]), len(old4 & TY[lv]), len(new4 & TY[lv])
        rows2.append((zh, f"Level {lv}", 100 * o / tot, 100 * n / tot, f"{o:,} / {tot:,}", f"{n:,} / {tot:,}"))
    svg = Svg(1120, 340)
    legend(svg, 28, 30)
    panel(svg, 28, 66, 520,
          "CJK 统一表意文字基本区的覆盖数", "Hanzi covered in the CJK Unified Ideographs block (20,992)",
          rows1, 0, 20992, [0, 5000, 10000, 15000, 20000], lambda t: f"{t:,}")
    panel(svg, 584, 66, 520,
          "《通用规范汉字表》的覆盖数（四种字形都有的字）",
          "Table of General Standard Chinese Characters, hanzi present in all four styles",
          rows2, 0, 100, [0, 25, 50, 75, 100], lambda t: f"{t}%", row_h=66.67)
    svg.save("plan-coverage.svg")
    return rows1, rows2


def alignment_chart(m):
    def rel(a, song):
        return m[a]["center"] - m[song]["center"], m[a]["area"] / m[song]["area"]
    rows = [("黑体", "Hei", "FandolHei-R", "SourceHanSansCN-R"), ("楷体", "Kai", "FandolKai-R", "LXGWWenKaiGBLite"),
            ("仿宋", "Fangsong", "FandolFang-R", "LXGWZhuqueFangsong")]
    r1, r2 = [], []
    for zh, en, a, b in rows:
        (co, ao), (cn, an) = rel(a, "FandolSong-R"), rel(b, "SourceHanSerifCN-R")
        f = lambda v: ("+" if v > 0 else "−" if v < 0 else "") + f"{abs(v):.3f}"
        r1.append((zh, en, co, cn, f(co), f(cn)))
        r2.append((zh, en, ao, an, f"{ao:.2f}", f"{an:.2f}"))
    svg = Svg(1120, 290)
    legend(svg, 28, 30)
    panel(svg, 28, 66, 520,
          "墨迹框竖直中心相对宋体的偏移（em）", "Vertical centre of the ink box relative to Song (em; negative = lower)",
          r1, -0.05, 0.012, [-0.04, -0.02, 0], lambda t: "0" if t == 0 else f"−{abs(t):.2f}",
          zero_label="0（宋体 Song）")
    panel(svg, 584, 66, 520,
          "字面面积与宋体之比", "Face area of the ink box as a ratio of Song",
          r2, 0, 1, [0, 0.25, 0.5, 0.75, 1], lambda t: f"{t:g}")
    svg.save("plan-alignment.svg")
    return r1, r2


if __name__ == "__main__":
    for rows in coverage_chart(load_stats()) + alignment_chart(load_measure()):
        for r in rows:
            print("\t".join(str(v if not isinstance(v, float) else round(v, 4)) for v in r))
        print()

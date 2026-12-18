import json, re, os
V = ["base", "qinglee", "reporter", "v3", "v3grid"]
NAMES = {"base": "现状", "qinglee": "补丁 A", "reporter": "补丁 B", "v3": "试验版", "v3grid": "试验版 grid=true"}
S = [("half", "ratio=1/2，10 字宽，260 例"), ("twothirds", "ratio=2/3，10 字宽，200 例"),
     ("brackets", "带（），30 例"), ("kinsoku", "夹注内有标点，11 例"), ("wide", "ratio=1/2，24 字宽，720 例")]
CAT = [("off-grid", "正文离开字格"), ("overflow", "行伸出版心"), ("short-line", "行未排满"),
       ("second-row-longer", "第二行比第一行长"), ("not-closest-split", "分行未取最接近一半的位置"),
       ("single-row", "能分两行却排成一行"), ("segment-not-at-line-end", "跨行的段未排到行尾"),
       ("broken-segment-rows-differ", "跨行的段两行不等长"), ("orphan-char", "跨行后只剩一个字")]
out = []
for sname, sdesc in S:
    out.append(f"\n**{sdesc}**\n")
    out.append("| 检查项 | " + " | ".join(NAMES[v] for v in V) + " |")
    out.append("|---|" + "---|" * len(V))
    counts = {}
    for v in V:
        r = json.load(open(f"out-final/{v}/{sname}.json"))
        c = {}
        for case in r["cases"]:
            seen = set()
            for i in case["issues"]:
                k = re.sub(r"^L\d+:", "", i).split(" ")[0]
                if k not in seen:
                    c[k] = c.get(k, 0) + 1; seen.add(k)
        counts[v] = c
    for k, d in CAT:
        row = [counts[v].get(k, 0) for v in V]
        if any(row):
            out.append(f"| {d} | " + " | ".join(str(x) for x in row) + " |")
print("每格是出现该问题的用例数（同一用例只计一次）。“正文离开字格”只对行格版式有意义。")
print("\n".join(out))

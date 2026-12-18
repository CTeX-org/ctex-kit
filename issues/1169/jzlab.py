#!/usr/bin/env python3
"""Generate jiazhu test documents, compile them, and check layout invariants.

Layout is measured on a horizontal (unrotated) page.  The line direction of a
vertical document maps to the x axis here, so every check about positions
along the line applies to vertical typesetting unchanged.
"""
import argparse, json, os, re, subprocess, sys
from pdfminer.high_level import extract_pages
from pdfminer.layout import LTChar

BP2PT = 72.27 / 72
POOL = ("甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥天地玄黄宇宙洪荒日月盈昃"
        "宿列张寒来暑往秋收冬藏闰余成岁律吕调阳云腾致雨露结为霜金生丽水玉出昆冈"
        "剑号巨阙珠称夜光果珍李柰菜重芥姜海咸河淡鳞潜羽翔龙师火帝鸟官人皇始制文字")
assert len(set(POOL)) == len(POOL), "pool must be unique"
NO_START = set("。，、；：？！）」』】〕〗》〉”’…—·")
NO_END = set("（「『【〔〖《〈“‘")

# ---------------------------------------------------------------- suites
def note_text(cursor, n):
    return POOL[cursor:cursor + n], cursor + n

def suite_sweep(cfg):
    """Prefix p body characters, one note of n characters, then body text."""
    cases = []
    for p in range(cfg["cells"]):
        for n in range(1, cfg.get("maxn", 26) + 1):
            t, _ = note_text(0, n)
            cases.append({"id": f"p{p}n{n}", "tokens": [("b", "前" * p), ("n", t), ("b", "后" * 6)]})
    return cases

def suite_single(cfg):
    cases = []
    for n in range(1, 13):
        t, _ = note_text(0, n)
        cases.append({"id": f"n{n}", "tokens": [("b", "前" * 2), ("n", t), ("b", "后" * 3)]})
    return cases

def suite_kinsoku(cfg):
    notes = {
        "k1": "甲乙丙，丁",        # comma would open the second row
        "k2": "甲乙丙丁。",        # stop at the end of a 5-char note
        "k3": "甲乙「丙丁戊」",     # opening bracket would end the first row
        "k4": "甲乙丙丁戊己庚，辛壬癸",
        "k5": "甲乙。",
        "k6": "甲，乙丙",
        "k7": "甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳，午未申酉戌亥",
    }
    cases = []
    for k, t in notes.items():
        cases.append({"id": k, "tokens": [("b", "前" * 2), ("n", t), ("b", "后" * 3)]})
    # line-end kinsoku: a comma right at the fold of a straddling note
    for p in range(6, 10):
        cases.append({"id": f"ke{p}", "tokens": [("b", "前" * p), ("n", "甲乙丙丁，戊己庚辛壬癸子丑寅"), ("b", "后" * 3)]})
    return cases

def suite_brackets(cfg):
    cases = []
    for p in range(cfg["cells"]):
        for n in (3, 5, 9):
            t, _ = note_text(0, n)
            cases.append({"id": f"p{p}n{n}", "tokens": [("b", "前" * p), ("n", t), ("b", "后" * 6)]})
    return cases

def suite_multi(cfg):
    a, c = note_text(0, 5)
    b, c = note_text(c, 7)
    d, c = note_text(c, 30)
    e, c = note_text(c, 3)
    return [
        {"id": "start", "tokens": [("n", a), ("b", "后" * 6)]},
        {"id": "end", "tokens": [("b", "前" * 3), ("n", b)]},
        {"id": "two", "tokens": [("b", "前" * 2), ("n", a), ("b", "中" * 2), ("n", b), ("b", "后" * 4)]},

        {"id": "long", "tokens": [("b", "前" * 3), ("n", d), ("b", "后" * 4)]},
        {"id": "longthen", "tokens": [("b", "前" * 7), ("n", d), ("b", "中" * 3), ("n", e), ("b", "后" * 4)]},
    ]

SUITES = {"sweep": suite_sweep, "single": suite_single, "kinsoku": suite_kinsoku,
          "brackets": suite_brackets, "multi": suite_multi}

# ---------------------------------------------------------------- tex
def make_tex(cfg, cases):
    B = cfg["body"]
    W = cfg["cells"] * B
    opts = cfg.get("options", "")
    vertical = cfg.get("vertical", False)
    pre = cfg.get("preamble", "")
    lines = [r"\documentclass{article}",
             r"\usepackage[paperwidth=%gpt,paperheight=%gpt,textwidth=%gpt,textheight=%gpt,left=60pt,top=40pt]{geometry}"
             % (W + 120, cfg.get("paperheight", 900), W, cfg.get("paperheight", 900) - 80),
             r"\usepackage{xeCJK}", r"\usepackage{jiazhu}"]
    if vertical:
        lines += [r"\defaultCJKfontfeatures{RawFeature={vertical:+vert:+vhal}}",
                  r"\usepackage{atbegshi}",
                  r"\AtBeginShipout{\global\setbox\AtBeginShipoutBox\vbox{\special{pdf: put @thispage <</Rotate 90>>}\box\AtBeginShipoutBox}}"]
    lines += [r"\setCJKmainfont{%s}" % cfg.get("font", "Noto Serif CJK TC"),
              r"\jiazhuset{beforeskip=0pt,afterskip=0pt,ratio=%s,ideohtratio=%s,%s}"
              % (cfg["ratio"], "0.5" if vertical else "0.88", opts),
              pre,
              r"\parindent=%s \parskip=0pt \pagestyle{empty}" % cfg.get("parindent", "0pt"),
              r"\newcommand\caseid[1]{\par\vspace{4pt}{\fontsize{5pt}{6pt}\selectfont\noindent #1\par}\nopagebreak}",
              r"\begin{document}",
              r"\fontsize{%gpt}{%gpt}\selectfont" % (B, cfg.get("pitch", 36))]
    if cfg.get("grid"):
        lines.insert(-2, grid_code(cfg))
    for c in cases:
        body = []
        for kind, text in c["tokens"]:
            body.append(text if kind == "b" else r"\jiazhu{%s}" % text)
        lines.append(r"\caseid{%s}" % c["id"])
        lines.append("".join(body) + r"\par")
    lines.append(r"\end{document}")
    return "\n".join(lines) + "\n"

def grid_code(cfg):
    # light grid behind the text block: one cell per body character
    B, n = cfg["body"], cfg["cells"]
    return (r"\usepackage{eso-pic,tikz}" "\n"
            r"\AddToShipoutPictureBG{\AtTextUpperLeft{\begin{tikzpicture}[overlay]"
            r"\foreach \i in {0,...,%d}{\draw[black!18,line width=.3pt] (\i*%gpt,0) -- (\i*%gpt,-\textheight);}"
            r"\end{tikzpicture}}}" % (n, B, B))

# ---------------------------------------------------------------- analysis
def chars_of(pdf):
    out = []
    for pno, page in enumerate(extract_pages(pdf)):
        stack = [page]
        while stack:
            o = stack.pop()
            if isinstance(o, LTChar):
                out.append({"t": o.get_text(), "x0": o.x0 * BP2PT, "x1": o.x1 * BP2PT,
                            "y0": o.y0 * BP2PT, "y1": o.y1 * BP2PT, "adv": o.adv * BP2PT,
                            "latin": "CJK" not in o.fontname, "page": pno})
            elif hasattr(o, "__iter__"):
                stack.extend(list(o))
    return out

def analyse(cfg, cases, pdf, log):
    B = cfg["body"]; s = B * eval(str(cfg["ratio"]))
    W = cfg["cells"] * B
    brackets = set(cfg.get("bracket_chars", ""))
    chars = chars_of(pdf)
    left = 60.0
    # case markers (tiny latin lines)
    ids = [c for c in chars if c["latin"] and c["adv"] < 6.5]
    markers = {}
    for c in ids:
        markers.setdefault((c["page"], round(c["y0"], 1)), []).append(c)
    marks = []
    for (pg, y), cs in markers.items():
        cs.sort(key=lambda c: c["x0"])
        marks.append((pg, y, "".join(c["t"] for c in cs)))
    marks.sort(key=lambda m: (m[0], -m[1]))
    cjk = [c for c in chars if not c["latin"]]
    order = {c["id"]: i for i, c in enumerate(cases)}
    assign = {}
    events = [(pg, -y, 0, name) for (pg, y, name) in marks] + \
             [(c["page"], -c["y1"], 1, i) for i, c in enumerate(cjk)]
    events.sort(key=lambda e: (e[0], e[1], e[2]))
    current = None
    for pg, ny, typ, v in events:
        if typ == 0:
            current = v
        else:
            c = cjk[v]
            c["yc"] = (c["y0"] + c["y1"]) / 2 - 2000 * c["page"]  # pages stack downwards
            assign.setdefault(current, []).append(c)
    overfull = len(re.findall(r"Overfull \\hbox", log))
    results = []
    for case in cases:
        gl = assign.get(case["id"], [])
        results.append(check_case(case, gl, B, s, W, left, brackets, cfg))
    return {"overfull_total": overfull, "cases": results}

def kind(c, B, s, brackets):
    if c["t"] in brackets:
        return "k"
    if abs(c["adv"] - B) < 0.3:
        return "b"
    if abs(c["adv"] - s) < 0.3:
        return "n"
    return "?"

def check_case(case, gl, B, s, W, left, brackets, cfg):
    res = {"id": case["id"], "issues": []}
    if not gl:
        res["issues"].append("no-glyphs"); return res
    for c in gl:
        c["k"] = kind(c, B, s, brackets)
    # cluster into lines by y centre
    gl.sort(key=lambda c: -c["yc"])
    lines, cur = [], [gl[0]]
    for c in gl[1:]:
        if abs(c["yc"] - cur[-1]["yc"]) < 14:
            cur.append(c)
        else:
            lines.append(cur); cur = [c]
    lines.append(cur)
    expected = "".join(t for k, t in case["tokens"] if k == "n")
    note_lens = [len(t) for k, t in case["tokens"] if k == "n"]
    read = ""
    segs = []
    for li, line in enumerate(lines):
        line.sort(key=lambda c: c["x0"])
        bodyc = [c for c in line if c["k"] == "b"]
        centre = (sum(c["yc"] for c in bodyc) / len(bodyc)) if bodyc else None
        if centre is None:
            ns = [c for c in line if c["k"] == "n"]
            centre = (max(c["yc"] for c in ns) + min(c["yc"] for c in ns)) / 2 if ns else 0
        # segments: runs of note glyphs not separated by body or bracket glyphs
        run = []
        def flush():
            if run:
                segs.append({"line": li, "g": list(run), "centre": centre})
                run.clear()
        for c in line:
            if c["k"] == "n":
                run.append(c)
            else:
                flush()
        flush()
        right = max(c["x1"] for c in line) - left
        if right > W + 0.05:
            res["issues"].append(f"L{li}:overflow {right - W:.2f}pt")
        if li < len(lines) - 1 and W - right > 0.05:
            if 0 < W - right < B - 0.05 and line[-1]["k"] in ("n", "k"):
                res.setdefault("notes", []).append(f"L{li}:note-ends-short {W - right:.2f}pt")
            else:
                res["issues"].append(f"L{li}:short-line {W - right:.2f}pt")
        if cfg.get("check_grid", True):
            for c in bodyc:
                off = (c["x0"] - left) / B
                if abs(off - round(off)) > 0.005:
                    res["issues"].append(f"L{li}:off-grid {c['t']}@{off:.3f}")
                    break
        if line[-1]["t"] in NO_END and line[-1]["k"] == "k":
            res["issues"].append(f"L{li}:opening-bracket-at-line-end")
        if line[0]["t"] in NO_START and line[0]["k"] == "k":
            res["issues"].append(f"L{li}:closing-bracket-at-line-start")
    # read each segment: first row (higher) then second row
    pos = 0
    seg_info = []
    for sg in segs:
        r1 = sorted([c for c in sg["g"] if c["yc"] > sg["centre"]], key=lambda c: c["x0"])
        r2 = sorted([c for c in sg["g"] if c["yc"] <= sg["centre"]], key=lambda c: c["x0"])
        t1 = "".join(c["t"] for c in r1); t2 = "".join(c["t"] for c in r2)
        w1 = (r1[-1]["x1"] - r1[0]["x0"]) if r1 else 0
        w2 = (r2[-1]["x1"] - r2[0]["x0"]) if r2 else 0
        seg_info.append({"line": sg["line"], "r1": t1, "r2": t2, "w1": w1, "w2": w2,
                         "x0": min(c["x0"] for c in sg["g"]) - left,
                         "x1": max(c["x1"] for c in sg["g"]) - left,
                         "top": max(c["y1"] - 2000 * c["page"] for c in sg["g"]), "bot": min(c["y0"] - 2000 * c["page"] for c in sg["g"]),
                         "centre": sg["centre"]})
        read += t1 + t2
    res["segments"] = [{k: (round(v, 2) if isinstance(v, float) else v) for k, v in si.items()
                        if k in ("line", "r1", "r2", "w1", "w2", "x0", "x1")} for si in seg_info]
    if read != expected:
        res["issues"].append(f"order: got {read} want {expected}")
    # map segments to notes by cumulative length
    bounds, acc = [], 0
    for L in note_lens:
        bounds.append((acc, acc + L)); acc += L
    acc = 0
    for si in seg_info:
        n = len(si["r1"]) + len(si["r2"])
        start, end = acc, acc + n
        acc = end
        note = next((i for i, (a, b) in enumerate(bounds) if a <= start < b), None)
        if note is None:
            continue
        a, b = bounds[note]
        first, last = start == a, end == b
        tag = f"L{si['line']}"
        # balance: second row never longer, at most one note character shorter
        text = si["r1"] + si["r2"]
        if si["w2"] > si["w1"] + 0.25 * s:
            res["issues"].append(f"{tag}:second-row-longer {si['r1']}/{si['r2']}")
        if last and len(text) > 1:
            # JLReq 3.4.2: split at an allowed position nearest the middle,
            # second row not longer than the first (counted in characters)
            cands = [i for i in range(1, len(text))
                     if text[i] not in NO_START and text[i - 1] not in NO_END and len(text) - i <= i]
            best = min(cands, key=lambda i: 2 * i - len(text)) if cands else len(text)
            got = len(si["r1"])
            if got != best and any(ch in NO_START | NO_END for ch in text):
                res.setdefault("notes", []).append(f"{tag}:split-with-punct {si['r1']}/{si['r2']} (count rule {text[:best]}/{text[best:]})")
            elif got != best:
                kind_ = "single-row" if si["r2"] == "" else "not-closest-split"
                res["issues"].append(f"{tag}:{kind_} {si['r1']}/{si['r2']} (want {text[:best]}/{text[best:]})")
        if not last:
            # a segment broken by the line end fills both rows to the line end
            for r, w, x0 in (("r1", si["w1"], si["x0"]), ("r2", si["w2"], si["x0"])):
                if abs(si["x0"] + w - W) > 0.05 and abs(si["x1"] - W) > 0.05:
                    res["issues"].append(f"{tag}:segment-not-at-line-end {si['r1']}/{si['r2']}")
                    break
            if abs(si["w1"] - si["w2"]) > 0.05:
                res["issues"].append(f"{tag}:broken-segment-rows-differ {si['r1']}/{si['r2']}")
        if not first and si["x0"] > 0.05:
            res["issues"].append(f"{tag}:continuation-not-at-line-start x0={si['x0']:.2f}")
        if (b - a) >= 4 and n == 1:
            res["issues"].append(f"{tag}:orphan-char {si['r1']}{si['r2']}")
        for r in (si["r1"], si["r2"]):
            if r and r[0] in NO_START:
                res["issues"].append(f"{tag}:row-starts-with {r[0]}")
            if r and r[-1] in NO_END:
                res["issues"].append(f"{tag}:row-ends-with {r[-1]}")
        mid = (si["top"] + si["bot"]) / 2
        if si["r1"] and si["r2"] and abs(mid - si["centre"]) > 0.3:
            res["issues"].append(f"{tag}:not-centred {mid - si['centre']:+.2f}pt")
    return res

# ---------------------------------------------------------------- driver
def run(args):
    cfg = json.load(open(args.config)) if args.config else {}
    cfg.setdefault("body", 20); cfg.setdefault("cells", 10); cfg.setdefault("ratio", "0.5")
    for kv in args.set or []:
        k, v = kv.split("=", 1)
        try:
            cfg[k] = json.loads(v)
        except json.JSONDecodeError:
            cfg[k] = v
    cases = SUITES[args.suite](cfg)
    os.makedirs(args.out, exist_ok=True)
    name = args.name or args.suite
    tex = os.path.join(args.out, name + ".tex")
    open(tex, "w", encoding="utf-8").write(make_tex(cfg, cases))
    env = dict(os.environ, TEXINPUTS=os.path.abspath(args.sty) + "//:")
    for _ in range(1):
        subprocess.run(["nice", "xelatex", "-interaction=nonstopmode", "-halt-on-error", name + ".tex"],
                       cwd=args.out, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pdf = os.path.join(args.out, name + ".pdf")
    log = open(os.path.join(args.out, name + ".log"), encoding="utf-8", errors="replace").read()
    if not os.path.exists(pdf) or "! " in log and "Emergency stop" in log:
        print("compile failed", file=sys.stderr); sys.exit(2)
    if cfg.get("vertical"):
        return
    res = analyse(cfg, cases, pdf, log)
    json.dump(res, open(os.path.join(args.out, name + ".json"), "w"), ensure_ascii=False, indent=1)
    bad = [c for c in res["cases"] if c["issues"]]
    print(f"{name}: {len(cases)} cases, {len(bad)} with issues, overfull={res['overfull_total']}")
    cats = {}
    for c in bad:
        for i in c["issues"]:
            k = re.sub(r"^L\d+:", "", i).split(" ")[0]
            cats.setdefault(k, []).append(c["id"])
    for k, v in sorted(cats.items(), key=lambda kv: -len(kv[1])):
        print(f"  {k:36s} {len(v):4d}  e.g. {', '.join(v[:6])}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("suite", choices=SUITES)
    ap.add_argument("--sty", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--name")
    ap.add_argument("--config")
    ap.add_argument("--set", action="append")
    run(ap.parse_args())

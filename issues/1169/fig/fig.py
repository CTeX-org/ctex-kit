#!/usr/bin/env python3
"""Render side-by-side comparison figures of jiazhu variants (vertical text)."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.join(HERE, "..")
LABEL_FONT = os.environ.get("LABEL_FONT") or subprocess.run(
    ["fc-match", "-f", "%{file}", "Noto Sans CJK SC"], capture_output=True, text=True).stdout
VARIANTS = {
    "base": ("sty-base", "", ""),
    "qinglee": ("sty-base", r"\input{%s/patches/qinglee.tex}" % EXP, ""),
    "reporter": ("sty-base", r"\input{%s/patches/reporter.tex}" % EXP, ""),
    "v3": ("sty-v3", "", ""),
    "v3grid": ("sty-v3", "", "grid=true"),
}

def tex(body, cells, opts, preamble, vertical=True, B=20, pitch=34, lines=None, grid=True, extra="", vhal=True):
    W = cells * B
    H = (lines or 6) * pitch + 16
    rot = (r"\defaultCJKfontfeatures{RawFeature={vertical:+vert%s}}" % (":+vhal" if vhal else "") + "\n" +
           r"\usepackage{atbegshi}\AtBeginShipout{\global\setbox\AtBeginShipoutBox\vbox{\special{pdf: put @thispage <</Rotate 90>>}\box\AtBeginShipoutBox}}") if vertical else ""
    gridcode = (r"\usepackage{eso-pic,tikz}\AddToShipoutPictureBG{\AtTextUpperLeft{\begin{tikzpicture}[overlay]"
                r"\foreach \i in {0,...,%d}{\draw[black!22,line width=.4pt] (\i*%gpt,6pt) -- (\i*%gpt,-\textheight-2pt);}"
                r"\draw[red!60,line width=.6pt] (%gpt,8pt) -- (%gpt,-\textheight-4pt);"
                r"\end{tikzpicture}}}" % (cells, B, B, W, W)) if grid else ""
    return "\n".join([
        r"\documentclass{article}",
        r"\usepackage[paperwidth=%gpt,paperheight=%gpt,textwidth=%gpt,textheight=%gpt,left=14pt,top=10pt]{geometry}" % (W + 28, H + 16, W, H),
        r"\usepackage{xeCJK}", r"\usepackage{jiazhu}", rot,
        r"\setCJKmainfont{Noto Serif CJK TC}",
        r"\jiazhuset{beforeskip=0pt,afterskip=0pt,ratio=0.5,ideohtratio=%s,%s}" % ("0.5" if vertical else "0.88", opts),
        preamble, gridcode, extra,
        r"\parindent=0pt \parskip=0pt \pagestyle{empty}",
        r"\begin{document}", r"\fontsize{%gpt}{%gpt}\selectfont" % (B, pitch), body, r"\end{document}", ""])

def panel(name, variant, body, cells, opts="", **kw):
    sty, pre, vopts = VARIANTS[variant]
    o = ",".join(x for x in (vopts, opts) if x)
    d = os.path.join(HERE, "build"); os.makedirs(d, exist_ok=True)
    f = f"{name}-{variant}"
    open(os.path.join(d, f + ".tex"), "w", encoding="utf-8").write(tex(body, cells, o, pre, **kw))
    env = dict(os.environ, TEXINPUTS=os.path.join(EXP, sty) + "//:")
    subprocess.run(["nice", "xelatex", "-interaction=nonstopmode", f + ".tex"], cwd=d, env=env,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    log = open(os.path.join(d, f + ".log"), encoding="utf-8", errors="replace").read()
    over = log.count("Overfull \\hbox")
    subprocess.run(["pdftoppm", "-r", "150", "-singlefile", "-png", f + ".pdf", f], cwd=d, check=True)
    return os.path.join(d, f + ".png"), over

def figure(out, panels):
    """panels: list of (label, png)."""
    tmp = []
    for i, (label, png) in enumerate(panels):
        t = out + f".p{i}.png"
        subprocess.run(["magick", png, "-bordercolor", "white", "-border", "12",
                        "-gravity", "north", "-background", "white", "-splice", "0x56",
                        "-font", LABEL_FONT, "-pointsize", "26", "-fill", "#222",
                        "-annotate", "+0+12", label, t], check=True)
        tmp.append(t)
    subprocess.run(["magick", *tmp, "-background", "#dddddd", "-splice", "4x0", "+append",
                    "-bordercolor", "white", "-border", "6", out], check=True)
    for t in tmp:
        os.remove(t)

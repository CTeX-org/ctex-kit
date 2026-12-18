from fig import *
P = r"\par\vspace{0pt}"
# brackets: grid and line end
body = (r"前前\jiazhu{甲乙丙丁戊}后后后后后后" + P +
        r"前前前前前前前前\jiazhu{甲乙丙丁戊}后后")
ps = []
for v, label in [("base", "现状"), ("reporter", "补丁 B"), ("v3grid", "试验：grid=true")]:
    png, over = panel("f2", v, body, 10, opts="opening=（,closing=）", lines=5, vhal=False)
    print("f2", v, "overfull", over); ps.append((label, png))
figure("fig2-brackets.png", ps)
# kinsoku inside the note
body = (r"前前\jiazhu{甲乙丙，丁}后后后" + P +
        r"前前前前前前前前\jiazhu{甲乙丙丁，戊己庚辛壬癸子丑寅}后后后")
ps = []
for v, label in [("base", "现状"), ("v3", "试验（grid=false）")]:
    png, over = panel("f3", v, body, 10, lines=4, vhal=False)
    print("f3", v, "overfull", over); ps.append((label, png))
figure("fig3-kinsoku.png", ps)
# paragraph pieces: jiazhu vs. an unbreakable box of the same width (not grid)
body = (r"前前前前前前前前前前前前前\jiazhu{甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥天地玄黄宇宙洪}后后后后后后" + P +
        r"前前前前前前前前前前前前前\hbox to 150pt{\hss\fontsize{9pt}{9pt}\selectfont 同宽盒子\hss}后后后后后后")
ps = []
for v, label in [("base", "现状（上：夹注；下：同宽盒子）")]:
    png, over = panel("f4", v, body, 24, lines=5)
    print("f4", v, "overfull", over); ps.append((label, png))
figure("fig4-pieces.png", ps)

from fig import *
P = "\\par\n"
body = (r"前前前前前前前前前\jiazhu{甲乙丙丁戊}后后后" + P +
        r"前前前前前前前前\jiazhu[opening=（,closing=）]{甲乙丙}后后后")
png, over = panel("f5", "v3grid", body, 10, lines=4, vhal=False)
print("f5 overfull", over)
figure("fig5-open.png", [("试验版仍有的情形", png)])
body = r"前前\jiazhu[opening=（,closing=）]{甲乙丙丁戊}后后后"
ps = []
for vh, label in [(True, "加 vhal"), (False, "不加 vhal")]:
    png, over = panel("f6" + ("a" if vh else "b"), "base", body, 10, lines=1, vhal=vh)
    ps.append((label, png))
figure("fig6-vhal.png", ps)

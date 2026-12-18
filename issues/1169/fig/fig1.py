from fig import *
body = (r"康誥曰克明德\jiazhu{康誥周書克能也}大甲曰顧諟天之明命"
        r"\jiazhu{大讀作泰諟古是字大甲商書顧謂常目在之也諟猶此也或曰審也天之明命即天之所以與我而我之所以爲德者也常目在之則無時不明矣}"
        r"帝典曰克明峻德\jiazhu{峻書作俊帝典堯典虞書峻大也皆自明也結所引書皆言自明己德之意}"
        r"大學之道在明明德在親民在止於至善")
ps = []
for v, label in [("base", "现状"), ("qinglee", "补丁 A：撑宽夹注"), ("reporter", "补丁 B：补间距"), ("v3grid", "试验：grid=true")]:
    png, over = panel("f1", v, body, 21, lines=3)
    print(v, "overfull", over)
    ps.append((label, png))
figure("fig1-714.png", ps)

# Issue #1169 — jiazhu 夹注排版的标准与不变量

对应 issue：<https://github.com/CTeX-org/ctex-kit/issues/1169>

复现环境：`xelatex`（TeX Live 2026），基线为 `master` 的 `9cad5106479c86e563fff5b6e4cd489fbaee199c`，
字体用 `Noto Serif CJK TC`。

| 文件 | 说明 |
|---|---|
| `fig1-714.png` | #714 原例（`ratio=0.5`，21 字宽，竖排）：现状、补丁 A、补丁 B、试验版 `grid=true` |
| `fig2-brackets.png` | 带（）的夹注：正文是否回到字格、闭括弧是否伸出行尾 |
| `fig3-kinsoku.png` | 夹注内有标点：第二行是否比第一行长、行末标点是否把夹注挤出版心 |
| `fig4-pieces.png` | 同一行里放夹注和放同宽盒子的对比，说明夹注之前的正文不参与本行伸缩 |
| `fig5-open.png` | 试验版仍会出现的情形：跨行后只剩一个字；闭括弧放不下时本行留白 |
| `fig6-vhal.png` | 竖排字体特性加 `vhal` 时括弧与前一字重叠 |
| `results.md` | 五组扫描用例在五个版本下的检查结果 |
| `jiazhu-experiment.patch` | 试验版相对 `9cad510` 的改动（只改 `jiazhu/jiazhu.dtx`） |
| `jzlab.py` | 生成用例、编译、按字形坐标检查不变量的脚本 |
| `runall.sh`、`table.py` | 跑全部用例并汇总成 `results.md` |
| `patches/qinglee.tex`、`patches/reporter.tex` | #714 中的补丁 A、补丁 B，原样整理成可 `\input` 的文件 |
| `fig/` | 生成上面各图的脚本 |

## 复现

```sh
python3 -m venv venv && venv/bin/pip install pdfminer.six
# sty-base：在 9cad510 上 l3build unpack 得到的 jiazhu.sty
# sty-v3：打上 jiazhu-experiment.patch 后 l3build unpack 得到的 jiazhu.sty
mkdir sty-base sty-v3   # 分别放入对应的 jiazhu.sty
PY=venv/bin/python ./runall.sh   # 结果在 out-final/<版本>/
python3 table.py > results.md
cd fig && python3 fig1.py && python3 fig2.py && python3 fig5.py
```

`jzlab.py` 在横排、不旋转的页面上量字形坐标。竖排只是把页面转了 90 度，
沿行方向的位置关系不变，所以检查结果同样适用于竖排。

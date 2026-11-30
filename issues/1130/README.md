# #1130 的材料

LuaLaTeX 下省略号被换成西文字形的最小例子和对照图。

| 文件 | 内容 |
|---|---|
| `mwe.tex` | 最小例子，`fontset=ubuntu`，宋体是 Noto Serif CJK SC |
| `mwe-fixed.tex` | 同一个例子，重新定义宋体并加上 `Script=CJK` |
| `lualatex-ellipsis.png` | 对照图，三行依次是 LuaLaTeX 编译 `mwe.tex`、LuaLaTeX 编译 `mwe-fixed.tex`、XeLaTeX 编译 `mwe.tex` |

环境是 TeX Live 2026：ctex 2.6.5，luatexja 2026-11-22，fontspec 2.9，LuaHBTeX 1.24.0；Noto Serif CJK SC 2.002。

复现：

```sh
lualatex -jobname=mwe-lualatex mwe.tex
lualatex mwe-fixed.tex
xelatex  -jobname=mwe-xelatex mwe.tex
```

对照图由三份 PDF 用 `pdftoppm -r 600` 转成图片后裁剪、拼接得到。

## 修复 PR 的材料（`pr/`）

| 文件 | 内容 |
|---|---|
| `pr/sample.tex` | 样张的源文件：宋体、黑体、粗宋的“前……后”各一页，再加一页放大的宋体省略号。红线是基线，灰框是一字宽的格子 |
| `pr/figure.tex` | 把三种编译结果拼成对照图，用 XeLaTeX 编译 |
| `pr/ellipsis-compare.png` | 对照图：修改前（LuaLaTeX）、修改后（LuaLaTeX）、XeLaTeX |
| `pr/ellipsis-zoom.png` | 放大的宋体省略号，三列的顺序同上 |
| `pr/measure.tex`、`pr/measure.py` | 测量省略号六个点的高度和间隔 |
| `pr/compare-scripts.tex` | 逐字符比较一款字体在 `script=latn` 和 `script=hani` 下的字形、宽度和字距，用 LuaLaTeX 编译，结果在日志里 |

“修改前”和“修改后”分别是在修复提交的父提交和修复提交上运行 `l3build unpack` 得到的 ctex，编译时用 `TEXINPUTS` 指过去：

```sh
# before/、after/ 各放一份 ctex/build/unpacked 的内容
mkdir -p out/before out/after out/xe
(cd out/before && TEXINPUTS=$PWD/../../before//: lualatex ../../sample.tex)
(cd out/after  && TEXINPUTS=$PWD/../../after//:  lualatex ../../sample.tex)
(cd out/xe     && xelatex ../../sample.tex)
```

`figure.tex` 从当前目录下的 `before/`、`after/`、`xe/` 读取 `sample.pdf`。`measure.py` 从同样的三个目录读取 `pdftoppm -r 288 -gray -png measure.pdf m` 生成的图片，以每页左边的短横线作为基线和 1 em 的标尺，用 ImageMagick 找出六个点的外框。

环境与上面相同，ctex 是仓库里的 2.6.6 开发版。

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

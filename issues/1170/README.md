# xeCJK 与 TikZ 定宽节点换行（#1170）

[议题](https://github.com/CTeX-org/ctex-kit/issues/1170) · TeX Live 2026，XeTeX 0.999998，PGF 3.1.12，发行版 xeCJK 3.11.0（r81597）。

各份文档分开编译：`xelatex -no-shell-escape -interaction=nonstopmode -halt-on-error raw0.tex`。换文件名测其余例子。`0` 表示没有预先分组，`30` 表示先在 30 层分组内排一段文字。核对日志中实际加载的 `xeCJK.sty`。

- `raw0.tex`、`raw30.tex`：依据报告中的两个例子，Latin Modern 只用来检查编译是否成功。换成 `FandolSong-Regular.otf` 也能复现。
- `alt0.tex`、`alt30.tex`：保留宽度，在同一段内换行。`flat0.tex`：不指定宽度，仍使用原换行命令。`english0.tex`、`par0.tex`：英文和显式分段对照。
- 跟踪时可在原例节点前加入 `\tracinggroups=1\tracingmacros=1\tracingcommands=2`。检索 `tikz@fig@collectresetcolor`、`tikz@fig@boxdone`、`pgf@let@token` 和 `boundary_par_level_`，看实际执行顺序。以行首的 `!` 核对首个错误，不要把宏定义里的报错文本当成实际报错。
- 比较历史提交时，在各自的独立目录用 `xetex xeCJK.dtx` 解包，确保 `TEXINPUTS` 能找到仓库的 `support/ctxdocstrip.tex`。把各自的 `xeCJK.sty` 放在测试文档旁边，分别编译，不混用输出目录。

## 实际 PDF 截图

两份原始 PDF 只裁剪正文，外框和标题由 `comparison.tex` 添加。需要 Poppler 和 ImageMagick 7。裁剪坐标针对本次测试的页面布局，若纸张或页边距不同需调整。

```sh
xelatex -halt-on-error flat0.tex
xelatex -halt-on-error alt0.tex
pdftoppm -r 400 -png -singlefile flat0.pdf flat0
pdftoppm -r 400 -png -singlefile alt0.pdf alt0
magick flat0.png -crop 420x310+720+580 +repage -trim +repage -bordercolor white -border 12 -strip ink-crop.png
magick alt0.png -crop 420x310+720+580 +repage -trim +repage -bordercolor white -border 12 -strip teal-crop.png
xelatex -halt-on-error comparison.tex
pdftoppm -singlefile -r 230 -png comparison.pdf comparison
```

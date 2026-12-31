# xeCJK 高频路径：复现材料

基线为 `65cec9849324db477d8de43d298f55283cb7f8ce`，TeX Live 2026、XeLaTeX、饮水宋体、`hyperref`。所有图均为单项对照。`clist`、`split`、`glue` 是预定义列表、拆分捕获分支及内联默认间距，`combo` 是三者合用。这里的 `.diff` 为探索补丁，不是待合入的正式代码。`id`、`peek` 仅用于估计性能潜力，不能安装，尤其不能用固定编号处理不同字体和样式。`prefix` 仅预展开同一字体和样式的前缀。

## 复测

在独立工作树分别检出基线，基线组不打补丁，每个试验组只应用一个 `.diff`。在各自的 `xeCJK/` 下执行 `l3build unpack`。把 `article.tex`、`geo.tex`、`manual.tex` 放入独立空目录，设置对应版本的绝对解包路径。从该目录运行：

```sh
export TEXINPUTS=".:/path/to/xeCJK/build/unpacked:"
xelatex -no-shell-escape -halt-on-error -interaction=nonstopmode -no-pdf article.tex
grep '^TIME:' article.log
xelatex -no-shell-escape -halt-on-error -interaction=nonstopmode geo.tex
xelatex -no-shell-escape -halt-on-error -interaction=nonstopmode manual.tex
```

检查各日志实际加载的 `xeCJK.sty`。`article.json` 中的值是每场景整批毫秒数，来自 `TIME:场景:计数` 的计数乘 1000 再除以 65536。每轮五个版本分别启动新进程，按 base、split、clist、glue、combo 轮转五次，再按各轮的逆序重复一次。每种输入预热后计时，正文宽 35 em，不含进程启动、宏包加载和输出 PDF 的耗时。降幅按 1 − 试验中位数／基准中位数计算；请勿把不同输入之间的绝对数互相比，或将各单项降幅直接相加。

`manual` 提取了两个手册源文件中的 592 个文字片段（共 20,908 字符），每四个拼成一段。`manualBoxes` 额外给一半段落各加一个 `\mbox`，不是完整手册的编译时间。其余输入为合成用例，默认关闭 `CheckSingle`。`geo.tex` 和 `manual.tex` 用于比较不同选项和正文排版。可用 `pdftotext -bbox` 比较正文和坐标，用 `pdftoppm -gray -r 110` 对比页面像素。

## 两项探索

用基线直接运行 `id-bench.tex` 和 `peek-bench.tex`，取 `BENCH:old`、`BENCH:new`。这两份文件在同一进程内交替先后次序、每段计时前预热 3 次。`id` 的对白每批 81 × 172 个源码字符，`peek` 的公式每批 93 × 91 个源码字符。计数乘 1000／65536 后再乘 10000／该场景每批源码字符数。`explore.json` 各行依次为方案、输入、两版中位数、降幅、试验较快轮数和两版原始测量数组（每万源码字符毫秒数）。固定编号只在本试验的单字体、单字号和单样式中使用；不包含未来分配和维护编号的成本。

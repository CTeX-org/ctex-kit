# xeCJK：撤回跨段跟踪的前后对照

对应 [#1170](https://github.com/CTeX-org/ctex-kit/issues/1170)、[#1174](https://github.com/CTeX-org/ctex-kit/issues/1174)。基准为 `3515845d`，撤回版为 `6f51e4f6`。使用 TeX Live 2026、XeLaTeX、Beamer 3.78、tcolorbox 6.11.0。TikZ 例指定饮水宋体，以便核对“中”“文”的位置。

| 源文件 | 撤回前 | 撤回后 |
|---|---|---|
| [tikz0.tex](tikz0.tex) | 读取不存在的第 17 层变量 | “中”“文”分两行，同一横坐标 |
| [tikz30.tex](tikz30.tex) | TikZ 报路径错误 | “中”“文”分两行，同一横坐标 |
| [beamer.tex](beamer.tex) | 第 1 层变量错误 | 1 页，`Hello` |
| [beamer-long.tex](beamer-long.tex) | 第 1 层变量错误 | 显式分页，`First` 和 `Last` 各占一页 |
| [breakable.tex](breakable.tex) | 标题处第 2 层变量错误 | 4 页，末尾为 `sagittis commodo.` |
| [notitle.tex](notitle.tex) | 环境结束时第 2 层变量错误 | 1 页，`Y` |
| [aftergroup.tex](aftergroup.tex) | 第 1 层变量错误 | 正常退出；只设置盒子，不输出页面 |

错误按编译退出码及首个错误判定。即使发生错误，Beamer 也可能已输出部分或全部页面。层数只描述这些具体输入；前文和宏包版本都会影响它。

## [#1110](https://github.com/CTeX-org/ctex-kit/issues/1110) 的代价和替代写法

[spacing.tex](spacing.tex) 的四栏均不缩进，蓝色表示链接文字。比较每栏第二行“后”相对第一行 `Hello` 的起点，不比较框的绝对坐标。

**撤回前**：四栏都对齐。

![撤回前](before.png)

**撤回后**：第二栏“后”右移 3.317 bp（约 3.33 TeX pt）。第三栏把分段移到链接外；第四栏两段各用一个链接。两种写法均与第一栏对齐。

![撤回后](after.png)

## 如何复现

分别检出上面两个代码版本，在各自的 `xeCJK/` 下运行 `l3build unpack`。将本目录中的 `.tex` 文件放入两个独立的空目录，分别从中运行以下命令。把 `sty` 换成对应版本解包目录的绝对路径，检查各 `.log` 中实际加载的 `xeCJK.sty`。末尾的 `:` 保留系统 TeX 搜索路径。

```sh
sty=/path/to/xeCJK/build/unpacked
for f in *.tex; do
  TEXINPUTS=".:$sty:" xelatex -no-shell-escape -halt-on-error -interaction=nonstopmode "$f"
  printf '%s: %s\n' "$f" "$?"
done
pdftotext -bbox spacing.pdf spacing.html
pdftoppm -r 300 -singlefile -png spacing.pdf spacing
magick spacing.png -trim +repage -bordercolor white -border 20 -strip cropped.png
```

在 `spacing.html` 中按栏比较“后”与 `Hello` 的 `xMin`。图像只裁切了页边空白并加白边。字体、字号和间距设置不同，位移量也可能不同。

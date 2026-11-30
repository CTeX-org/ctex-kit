# 饮水字体与 Fandol 的对比材料（0.130）

本目录是介绍饮水字体（Yinshui）现状的那个 issue 用到的图、源文件和脚本。它接替 #1129；#1129 各阶段的材料在 [`../../1129/`](../../1129/)。

## 环境

- TeX Live 2026：ctex 2.6.5（2026-08-11），xeCJK 2026-08-21。Fandol 取自 TeX Live 临时恢复的 `fandol` 包。
- 饮水字体 0.130，取自 [CTeX-org/yinshui 的 v0.130 Release](https://github.com/CTeX-org/yinshui/releases/tag/v0.130)。六个字体文件的 SHA-256 见 `yinshui-0.130.sha256`。
- `stats.py`、`charts.py`、`sizes.py` 需要 Python 和 fontTools 4.69.1。
- 图表用 `rsvg-convert` 转成 PNG，样张用 `pdftoppm` 转成 PNG，用 ImageMagick 拼接。

## 需要另外准备的文件

本目录不存放字体文件和字表，复现前请先准备。

- **饮水字体**：从上面的 Release 下载六个 `.ttf`，放到 `fonts/` 和 `engine/` 两个子目录。
- **楷体和仿宋的底本**（只用于“修正前”的数值）：`LXGWWenKaiGBLite-Regular.ttf`（霞鹜文楷 GB 轻便版 1.530）和 `ZhuqueFangsong-Regular.ttf`（朱雀仿宋 0.212），放到 `fonts/`。饮水仓库的 `build.py` 会把它们下载到 `cache/` 目录，可以直接从那里取。
- **《通用规范汉字表》字表**：`tongyong_guifan.txt`（8105 字），取自 NightFurySL2001/cjktables：<https://github.com/NightFurySL2001/cjktables/blob/575c89051ae2/china/standard/tongyong_guifan.txt>，放到本目录。sha256 为 `e136fad890c9582a1145366f30672ccb2c4aac90934fd359f0d4f5fc3f3e775b`。

## 文件

| 文件 | 内容 |
|---|---|
| `yinshui-specimen.tex`、`yinshui-specimen-A.pdf`、`yinshui-specimen-Y.pdf`、`yinshui-specimen.png` | 样张：同一份源文件分别用 Fandol（A）和饮水字体（Y）排出 |
| `stats.py`、`stats.txt` | 收字、汉字的上下位置和大小、文件体积 |
| `charts.py`、`yinshui-coverage.svg`、`yinshui-coverage.png` | 收字对比 |
| `yinshui-alignment.svg`、`yinshui-alignment.png` | 上下位置和字面大小对比，同样由 `charts.py` 生成 |
| `sizes.py`、`tl-sizes.json`、`sizes.txt`、`yinshui-size.svg`、`yinshui-size.png` | 体积与 TeX Live 中其他字体包的对照 |
| `yinshui-engines.png` | Fandol 与饮水字体在五种编译方式下的效果 |
| `engine/make-fontset.py` | 生成试验字体集 `yinshui`、字体映射文件和 spa 生成脚本 |
| `engine/ctex-fontset-yinshui.def`、`engine/ctex-zhmap-yinshui.tex`、`engine/ctexspa-yinshui.def` | 试验字体集 `yinshui` |
| `engine/engine.tex`、`engine/engine-*.pdf`、`engine/fandol-*.pdf` | 各编译方式的源文件和结果 |
| `engine/fandol-pdflatex.tex` | 图里 Fandol 在 pdfLaTeX 下那一格的说明文字（`fontset=fandol` 在 pdfLaTeX 下不能编译） |

试验字体集的结构照搬 ctex 2.6.5 的 `ctex-fontset-fandol.def`，只替换了字体文件。它只用于试验，不是最终的字体集定义。

## 数据的口径

- **墨迹重心和墨迹分布范围**：对 GB 2312 的 3755 个一级汉字，用 fontTools 的 `StatisticsPen` 按轮廓围成的面积计算重心和标准差，再取平均。“墨迹分布范围之比”是横向、纵向标准差的乘积与宋体之比。
- **体积**：按 1 MB = 10⁶ 字节计。饮水字体是六个字体文件的大小之和；压缩后的体积是把它们打成 tar 包后用 `xz -6` 压缩的结果。
- **TeX Live 中各包的体积**：`tl-sizes.json` 取自 TeX Live 的包数据库 `texlive.tlpdb`（tlnet，修订号 81352）。数据库里 `runfiles size=` 以 4096 字节的块计，这里换算成字节。“整个发行版”指全部 4856 个 `Package` 类别的包，不含各平台的二进制包。

## 复现

```sh
# 样张
xelatex -jobname=yinshui-specimen-A "\def\SET{A}\input{yinshui-specimen}"
xelatex -jobname=yinshui-specimen-Y "\def\SET{Y}\input{yinshui-specimen}"
pdftoppm -r 200 -png -singlefile yinshui-specimen-A.pdf yinshui-specimen-A
pdftoppm -r 200 -png -singlefile yinshui-specimen-Y.pdf yinshui-specimen-Y
magick yinshui-specimen-A.png yinshui-specimen-Y.png +append yinshui-specimen.png

# 统计（需要 kpsewhich 和 fontTools）
python3 stats.py > stats.txt

# 收字、对齐、体积三张图
python3 charts.py
python3 sizes.py > sizes.txt
for n in coverage alignment size; do rsvg-convert -z 2 -o yinshui-$n.png yinshui-$n.svg; done

# 各编译方式：在 engine/ 目录下，把六个饮水字体放进来。FS = yinshui 或 fandol
cd engine
python3 make-fontset.py
xetex -shell-escape make-spa-yinshui.tex
pdflatex -jobname=engine-pdflatex "\def\FS{yinshui}\def\ENG{pdflatex}\input{engine}"
latex    -jobname=engine-latex    "\def\FS{yinshui}\def\ENG{latex + dvipdfmx}\input{engine}"   && dvipdfmx engine-latex.dvi
uplatex  -jobname=engine-uplatex  "\def\FS{yinshui}\def\ENG{uplatex + dvipdfmx}\input{engine}" && dvipdfmx engine-uplatex.dvi
xelatex  -jobname=engine-xelatex  "\def\FS{yinshui}\def\ENG{xelatex}\input{engine}"
lualatex -jobname=engine-lualatex "\def\FS{yinshui}\def\ENG{lualatex}\input{engine}"
```

Fandol 一侧把 `\FS` 换成 `fandol`、输出名换成 `fandol-<编译方式>`；pdfLaTeX 下它不能编译，图里那一格由 `fandol-pdflatex.tex` 排出。各格用 `pdftoppm -r 200` 转成图片后，左右两列分别纵向拼接，再横向拼成一张。

# #1129 默认兜底中文字体的比对材料

本目录存放 #1129 讨论中用到的样张、测量脚本与结果。

## 环境

- TeX Live 2026：ctex 2.6.5（2026-08-11），xeCJK 2026-08-21，`lxgw-fonts` 1.530A。
- Fandol 取自 TeX Live 临时恢复的 `fandol` 包；文鼎楷体取自 `arphic-ttf`（`gkai00mp.ttf`）。
- Noto Serif CJK SC 2.002、Noto Sans CJK SC 2.004 来自系统字体目录，代表思源宋体、思源黑体（两者字形相同）。用 latex/uplatex + dvipdfmx 编译 `ubuntu` 字体集时，需要设置 `OSFONTDIR` 让 kpathsea 找到这些 `.ttc` 文件。

## 文件

| 文件 | 内容 |
|---|---|
| `specimen.tex` | 四组候选字体的样张，`fontset=none` 加显式字体族，只用 XeLaTeX 编译 |
| `specimen-A.pdf` … `specimen-D.pdf`、`specimen-all.png` | 样张结果：A Fandol，B `lxgw-fonts` 全套，C 思源宋黑 + LXGW 楷仿，D 思源宋黑 + 文鼎楷 + 朱雀仿宋 |
| `measure.tex`、`measure-em.txt` | 用 `\XeTeXglyphbounds` 测量“国回图圆田固围园”八个字的墨迹范围 |
| `engine.tex`、`engine/*.pdf`、`engine-matrix.png` | 用实际的 `fontset=fandol`、`lxgw`、`ubuntu` 在五种编译方式下排同一段文字 |
| `coverage.py`、`coverage.tsv` | 统计各字体对 CJK 统一表意文字基本区（U+4E00–U+9FFF）、扩展 A 区（U+3400–U+4DBF）和 GB 2312 汉字的覆盖数 |

## 复现

```sh
# 样张（SET = A, B, C, D）
xelatex -jobname=specimen-A "\def\SET{A}\input{specimen}"

# 测量（输出 measure.txt，单位为 10pt 字号下的 pt）
xetex measure.tex
sed 's/pt//g' measure.txt | awk '{t=$2/10;b=$3/10;w=1-($4+$5)/10;h=t+b;
  printf "%-20s top=%.3f bottom=%.3f height=%.3f width=%.3f center=%.3f area=%.3f\n",
  $1,t,-b,h,w,(t-b)/2,h*w}'

# 编译方式比对（FS = fandol, lxgw, ubuntu）
xelatex  -jobname=engine-lxgw-xelatex  "\def\FS{lxgw}\def\ENG{xelatex}\input{engine}"
lualatex -jobname=engine-lxgw-lualatex "\def\FS{lxgw}\def\ENG{lualatex}\input{engine}"
pdflatex -jobname=engine-lxgw-pdflatex "\def\FS{lxgw}\def\ENG{pdflatex}\input{engine}"
latex    -jobname=engine-lxgw-latex    "\def\FS{lxgw}\def\ENG{latex + dvipdfmx}\input{engine}"   && dvipdfmx engine-lxgw-latex.dvi
uplatex  -jobname=engine-lxgw-uplatex  "\def\FS{lxgw}\def\ENG{uplatex + dvipdfmx}\input{engine}" && dvipdfmx engine-lxgw-uplatex.dvi

# 字符集覆盖（需要 fontconfig 的 fc-query、fc-match 和 kpsewhich）
python3 coverage.py > coverage.tsv
```

## 测量口径

- `top`：墨迹上沿到基线的距离；`bottom`：墨迹下沿相对基线的位置（负数表示在基线以下）。
- `height` = 墨迹高度，`width` = 字宽减去左右两侧空白，`area` = `height` × `width`，即墨迹框占 1 em × 1 em 的比例。
- `center` = 墨迹框竖直中心相对基线的高度。
- 单位均为 em，取八个字的平均值。
- `coverage.tsv` 中每个区段有两列：覆盖的码位数和占该区段的比例。字体文件用 `kpsewhich` 查找，Noto CJK 用 `fc-match` 查找，字符集用 `fc-query` 读取。

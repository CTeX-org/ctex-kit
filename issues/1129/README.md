# #1129 默认兜底中文字体的比对材料

本目录存放 #1129 讨论中用到的样张、测量脚本与结果。

## 环境

- TeX Live 2026：ctex 2.6.5（2026-08-11），xeCJK 2026-08-21，`lxgw-fonts` 1.530A。
- Fandol 取自 TeX Live 临时恢复的 `fandol` 包；文鼎楷体取自 `arphic-ttf`（`gkai00mp.ttf`）。
- Noto Serif CJK SC 2.002、Noto Sans CJK SC 2.004 来自系统字体目录，代表思源宋体、思源黑体（两者字形相同）。用 latex/uplatex + dvipdfmx 编译 `ubuntu` 字体集时，需要设置 `OSFONTDIR` 让 kpathsea 找到这些 `.ttc` 文件。

### 不在 TeX Live 中的字体

`measure.tex`、`coverage.py` 和 `specimen-kaifang.tex` 还会用到下面五个字体文件。它们不在 TeX Live 中，本目录也不存放字体文件；复现时请下载到 `fonts/` 子目录。

| 文件 | 版本 | 下载地址 | sha256 |
|---|---|---|---|
| `ChillKai.ttf`（寒蝉正楷体） | 2.000 | <https://github.com/Warren2060/ChillKai/releases/download/v2.000/ChillKai.zip>（解压后取 `ChillKai.ttf`） | `33a4f5120f80e45c2188445fe710e4cdbf7c7ed6d89fb901a188f164b6c407fc` |
| `SotyrFangsong-Regular.ttf`（仲春仿宋） | 0.23-beta | <https://github.com/Hulenkius/sotyr/releases/download/v0.23-beta/SotyrFangsong-Regular.ttf> | `598bbcbe0e800049a89ecc5c787e4a7608d23be76f4cce3608e1f57fbdb61c49` |
| `InsomniaFangSong-Book.ttf`（不寐仿宋） | 0.102 | <https://github.com/InkPantherType/InsomniaFangsong/releases/download/v0.102/InsomniaFangSong-Book.ttf> | `4526d0b43be59840c9eaa12f73a5fb906e2bb8f9ec3edaa878b9e99b30a40126` |
| `InsomniaFangSong-Bold.ttf`（不寐仿宋） | 0.102 | <https://github.com/InkPantherType/InsomniaFangsong/releases/download/v0.102/InsomniaFangSong-Bold.ttf> | `13e425bdc1e1e85049328f3c3c523a06fedb44abc281bc61c4da09b52164dccd` |
| `tkFangSong.ttf`（剔骨仿宋） | 0.0.1 | <https://raw.githubusercontent.com/LingDong-/tk-fangsong-font/92d6ed24/dist/tkFangSong.ttf> | `a52b998149c50edbdceb19b6e4e85d81bce6b37064aa6a588454d6758664cb97` |

## 文件

| 文件 | 内容 |
|---|---|
| `specimen.tex` | 四组候选字体的样张，`fontset=none` 加显式字体族，只用 XeLaTeX 编译 |
| `specimen-A.pdf` … `specimen-D.pdf`、`specimen-all.png` | 样张结果：A Fandol，B `lxgw-fonts` 全套，C 思源宋黑 + LXGW 楷仿，D 思源宋黑 + 文鼎楷 + 朱雀仿宋 |
| `measure.tex`、`measure-em.txt` | 用 `\XeTeXglyphbounds` 测量“国回图圆田固围园”八个字的墨迹范围和字宽 |
| `engine.tex`、`engine/*.pdf`、`engine-matrix.png` | 用实际的 `fontset=fandol`、`lxgw`、`ubuntu` 在五种编译方式下排同一段文字 |
| `specimen-kaifang.tex`、`specimen-kaifang.pdf`、`specimen-kaifang.png` | 楷体、仿宋候选逐个排出的样张：单独排一行，分别夹在新致宋和思源宋体中，以及“国”字与宋体重叠 |
| `coverage.py`、`coverage.tsv` | 统计各字体对 CJK 统一表意文字基本区（U+4E00–U+9FFF）、扩展 A 区（U+3400–U+4DBF）和 GB 2312 汉字的覆盖数 |

## 复现

```sh
# 样张（SET = A, B, C, D）
xelatex -jobname=specimen-A "\def\SET{A}\input{specimen}"

# 楷体、仿宋候选的样张
xelatex specimen-kaifang

# 测量（输出 measure.txt，单位为 10pt 字号下的 pt）
xetex measure.tex
sed 's/pt//g' measure.txt | awk '{t=$2/10;b=$3/10;a=$6/10;w=a-($4+$5)/10;h=t+b;
  printf "%-22s top=%.3f bottom=%.3f height=%.3f width=%.3f center=%.3f area=%.3f advance=%.3f\n",
  $1,t,-b,h,w,(t-b)/2,h*w,a}'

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
- `advance` = 字宽（字符的前进宽度）。全宽字体为 1 em；仲春仿宋和剔骨仿宋不是全宽。
- `height` = 墨迹高度，`width` = 字宽减去左右两侧空白，`area` = `height` × `width`，即墨迹框占 1 em × 1 em 的比例。
- `center` = 墨迹框竖直中心相对基线的高度。
- 单位均为 em，取八个字的平均值。剔骨仿宋把简体码位映射到繁体字形，所以它的数值量的是“國回圖圓田固圍園”。
- `coverage.tsv` 中每个区段有两列：覆盖的码位数和占该区段的比例。字体文件用 `kpsewhich` 查找，Noto CJK 用 `fc-match` 查找，字符集用 `fc-query` 读取。

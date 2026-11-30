# #1129 饮水字体的材料

本目录是 #1129 中介绍饮水字体（Yinshui）的那条评论用到的图、源文件和脚本。上一级目录的 `plan/` 是此前暂定方案的材料。

## 环境

- TeX Live 2026：ctex 2.6.5（2026-08-11），xeCJK 2026-08-21。Fandol 取自 TeX Live 临时恢复的 `fandol` 包。
- 饮水字体 0.120，由 [CTeX-org/yinshui](https://github.com/CTeX-org/yinshui) 的提交 `b7fd169` 构建。
- `stats.py` 和 `charts.py` 需要 Python 和 fontTools 4.69.1。
- 图表用 `rsvg-convert` 转成 PNG，样张用 `pdftoppm` 转成 PNG，用 ImageMagick 拼接。

## 需要另外准备的文件

本目录不存放字体文件和字表，复现前请先准备。

### 饮水字体

在 CTeX-org/yinshui 仓库里检出上述提交并构建，把 `dist/` 中的六个 `.ttf` 放到本目录的 `fonts/` 和 `engine/` 两个子目录：

```sh
pip install -r requirements.txt
python build.py
```

同一版本的脚本重复构建，得到的文件逐字节相同。六个文件的 SHA-256：

| 文件 | sha256 |
|---|---|
| `YinshuiSong-Regular.ttf` | `bcef1a8b620d17e08fc078881d041e7ae1a724f1702736ce6d949e01816d1a73` |
| `YinshuiSong-Bold.ttf` | `090da17ab8f386272a6505cd700f8c6b2cb07a55b4eb7b742962caf215763556` |
| `YinshuiHei-Regular.ttf` | `6d87edb728ec744d380ce554917e75a29290919b760a346a5a4c15056483df2f` |
| `YinshuiHei-Bold.ttf` | `278f9521ac0ffda80e0e9ac7c405c45f1d0b0a6d288649d59e19e6d5708cab72` |
| `YinshuiWenKai-Regular.ttf` | `85928b328ca3935901dba639be4a653de76fa0daa76e706d5bfdc41f78b43392` |
| `YinshuiZhuqueFang-Regular.ttf` | `d894b0fc8c654cc4e4fc45fc6da1a5c8fa78e75cba5170408ec93abe8719dc30` |

### 楷体和仿宋的底本（只用于表 1 的“修正前”两行）

放到 `fonts/` 子目录。`build.py` 会把它们下载到仓库的 `cache/` 目录，可以直接从那里取。

| 文件 | 版本 | 下载地址 | sha256 |
|---|---|---|---|
| `LXGWWenKaiGBLite-Regular.ttf` | 1.530 | <https://github.com/lxgw/LxgwWenkaiGB-Lite/releases/download/v1.530/LXGWWenKaiGBLite-Regular.ttf> | `8a07213b51a7c5a61d7ce192728f21483cdbbcb9c74cedf461c57ab35a762d45` |
| `ZhuqueFangsong-Regular.ttf` | 0.212 | <https://github.com/TrionesType/zhuque/releases/download/v0.212/ZhuqueFangsong-v0.212.zip>（解压得到） | `558c62730844fe54ba220146ed62f859d4e2880188d92d985f8921c6e3743bc4` |

### 《通用规范汉字表》字表

`stats.py` 读取本目录下的 `tongyong_guifan.txt`（8105 字，按一级 3500、二级 3000、三级 1605 的顺序排列）。取自 NightFurySL2001/cjktables：<https://github.com/NightFurySL2001/cjktables/blob/575c89051ae2/china/standard/tongyong_guifan.txt>，sha256 为 `e136fad890c9582a1145366f30672ccb2c4aac90934fd359f0d4f5fc3f3e775b`。

## 文件

| 文件 | 内容 |
|---|---|
| `yinshui-specimen.tex`、`yinshui-specimen-A.pdf`、`yinshui-specimen-Y.pdf`、`yinshui-specimen.png` | 图 1：同一份源文件分别用 Fandol（A）和饮水字体（Y）排出 |
| `stats.py`、`stats.txt` | 收字、汉字的上下位置和大小、文件体积。表 1、表 2 的数据来自这里 |
| `charts.py`、`yinshui-coverage.svg`、`yinshui-coverage.png` | 图 2：收字对比 |
| `yinshui-alignment.svg`、`yinshui-alignment.png` | 图 3：上下位置和字面大小对比，同样由 `charts.py` 生成 |
| `yinshui-engines.png` | 图 4：试验字体集在五种编译方式下的效果 |
| `engine/make-fontset.py` | 生成试验字体集、字体映射文件和 spa 生成脚本 |
| `engine/ctex-fontset-yinshui.def`、`engine/ctex-zhmap-yinshui.tex`、`engine/ctexspa-yinshui.def` | 试验字体集 `yinshui` |
| `engine/make-spa-yinshui.tex` | 生成标点 spa 数据的脚本 |
| `engine/engine.tex`、`engine/engine-*.pdf` | 各编译方式的源文件和结果 |

试验字体集的结构照搬 ctex 2.6.5 的 `ctex-fontset-fandol.def`，只替换了字体文件；字体映射文件的开头部分取自 ctex 的 `ctex-zhmap-fandol.tex`。它只用于试验，不是最终的字体集定义。

## 数据的口径

- **墨迹重心和墨迹分布范围**：对 GB 2312 的 3755 个一级汉字，用 fontTools 的 `StatisticsPen` 按轮廓围成的面积计算重心和标准差，再取平均。“墨迹分布范围之比”是横向、纵向标准差的乘积与宋体之比。
- **八个方框字**：“国回图圆田固围园”的墨迹框，用 fontTools 的 `BoundsPen` 按轮廓的精确边界计算。上一级目录的 `measure.tex` 用 XeTeX 的 `\XeTeXglyphbounds` 量同一组字，两者在第三位小数上略有出入。
- **体积**：按 1 MB = 10⁶ 字节计。压缩后的体积是把文件打成 tar 包后用 `xz -6` 压缩的结果。

## 复现

```sh
# 图 1
xelatex -jobname=yinshui-specimen-A "\def\SET{A}\input{yinshui-specimen}"
xelatex -jobname=yinshui-specimen-Y "\def\SET{Y}\input{yinshui-specimen}"
pdftoppm -r 200 -png -singlefile yinshui-specimen-A.pdf yinshui-specimen-A
pdftoppm -r 200 -png -singlefile yinshui-specimen-Y.pdf yinshui-specimen-Y
magick yinshui-specimen-A.png yinshui-specimen-Y.png +append yinshui-specimen.png

# 统计（需要 kpsewhich 和 fontTools）
python3 stats.py > stats.txt

# 图 2、图 3
python3 charts.py
rsvg-convert -z 2 -o yinshui-coverage.png yinshui-coverage.svg
rsvg-convert -z 2 -o yinshui-alignment.png yinshui-alignment.svg

# 图 4：在 engine/ 目录下，把六个饮水字体放进来
cd engine
python3 make-fontset.py
xetex -shell-escape make-spa-yinshui.tex
pdflatex -jobname=engine-pdflatex "\def\FS{yinshui}\def\ENG{pdflatex}\input{engine}"
latex    -jobname=engine-latex    "\def\FS{yinshui}\def\ENG{latex + dvipdfmx}\input{engine}"   && dvipdfmx engine-latex.dvi
uplatex  -jobname=engine-uplatex  "\def\FS{yinshui}\def\ENG{uplatex + dvipdfmx}\input{engine}" && dvipdfmx engine-uplatex.dvi
xelatex  -jobname=engine-xelatex  "\def\FS{yinshui}\def\ENG{xelatex}\input{engine}"
lualatex -jobname=engine-lualatex "\def\FS{yinshui}\def\ENG{lualatex}\input{engine}"
for e in pdflatex latex uplatex xelatex lualatex; do pdftoppm -r 200 -png -singlefile engine-$e.pdf engine-$e; done
magick engine-pdflatex.png engine-latex.png engine-uplatex.png engine-xelatex.png engine-lualatex.png -append ../yinshui-engines.png
```

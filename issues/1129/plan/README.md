# #1129 暂定方案的材料

本目录是 #1129 中“暂定方案”那条评论用到的图、源文件和脚本。暂定方案是：宋体、黑体用思源宋体 CN、思源黑体 CN，楷体用霞鹜文楷 GB Lite，仿宋用朱雀仿宋。上一级目录是此前各轮比对的材料。

## 环境

- TeX Live 2026：ctex 2.6.5（2026-08-11），xeCJK 2026-08-21，`lxgw-fonts` 1.530A。Fandol 取自 TeX Live 临时恢复的 `fandol` 包。
- 图表用 `rsvg-convert` 转成 PNG，样张用 `pdftoppm` 转成 PNG。

## 需要另外下载的文件

本目录不存放字体文件和字表，复现前请先下载。

### 思源宋体 CN、思源黑体 CN（Adobe 官方简体子集 OTF）

放到 `fonts/` 子目录。

| 文件 | 版本 | 下载地址 | sha256 |
|---|---|---|---|
| `SourceHanSerifCN-Regular.otf` | 2.003 | <https://github.com/adobe-fonts/source-han-serif/raw/2.003R/SubsetOTF/CN/SourceHanSerifCN-Regular.otf> | `3754ea669c530e2473354f8f6d9f79680a44d7e26ec7d00eeabee4a7e0753c5d` |
| `SourceHanSerifCN-Bold.otf` | 2.003 | <https://github.com/adobe-fonts/source-han-serif/raw/2.003R/SubsetOTF/CN/SourceHanSerifCN-Bold.otf> | `4ee555ae58b3d22f6a95c2c494f2c36b7cccfc1d2224635f6461a03756f0e3c1` |
| `SourceHanSansCN-Regular.otf` | 2.005 | <https://github.com/adobe-fonts/source-han-sans/raw/2.005R/SubsetOTF/CN/SourceHanSansCN-Regular.otf> | `e2bc8a2e7f37474b774fff8db758681ece40bb6947a90d571bce9dd60671a8e4` |
| `SourceHanSansCN-Bold.otf` | 2.005 | <https://github.com/adobe-fonts/source-han-sans/raw/2.005R/SubsetOTF/CN/SourceHanSansCN-Bold.otf> | `62383707c086a32f3afd5e293f34c7eff64c7fea31f579fdc6cbe34d920519a6` |

### TrueType 转换版（只用于试验 pdfLaTeX）

取自 Pal3love/Source-Han-TrueType 的 `2.005-2.003-1.002-R` 版本，下载 `SourceHanSerifCN.zip` 和 `SourceHanSansCN.zip`：<https://github.com/Pal3love/Source-Han-TrueType/releases/tag/2.005-2.003-1.002-R>。解压后取下面四个文件，放到 `engine/` 子目录。

| 文件 | sha256 |
|---|---|
| `SourceHanSerifCN-Regular.ttf` | `8ba5ec09db04b1d1599edeff3fb5627ca11eaaf85e339e5c32684cb94e806993` |
| `SourceHanSerifCN-Bold.ttf` | `fafd6dc09a0ba3be1ac224aec3ff0befab97964c4ffba6b16f789702106577aa` |
| `SourceHanSansCN-Regular.ttf` | `08cb7e16c481e724ff4a646d71f84573eec21b2cdb7b44e77cfa894a27443990` |
| `SourceHanSansCN-Bold.ttf` | `461ce5a12e0b8662fbd20a9e8e4dfcdad0d7a0c85dde01605d247ebfee6bfb1a` |

这些文件保留了“Source Han”的字体名。思源声明了保留字体名“Source”，转换版能否沿用原名有疑问，所以这里只把它用于试验，不作为建议的字体来源。

### 《通用规范汉字表》字表

`stats.py` 读取本目录下的 `tongyong_guifan.txt`（8105 字，按一级 3500、二级 3000、三级 1605 的顺序排列）。取自 NightFurySL2001/cjktables：<https://github.com/NightFurySL2001/cjktables/blob/575c89051ae2/china/standard/tongyong_guifan.txt>，sha256 为 `e136fad890c9582a1145366f30672ccb2c4aac90934fd359f0d4f5fc3f3e775b`。

## 文件

| 文件 | 内容 |
|---|---|
| `plan-specimen.tex`、`plan-specimen-A.pdf`、`plan-specimen-P.pdf`、`plan-specimen.png` | 图 1：同一份源文件分别用 Fandol（A）和暂定方案（P）排出 |
| `stats.py`、`stats.txt` | 收字统计：基本区、扩展 A 区、GB 2312 和《通用规范汉字表》三个级别 |
| `measure-plan.tex`、`measure-plan-em.txt` | 用 `\XeTeXglyphbounds` 测量“国回图圆田固围园”的墨迹范围，口径与上一级目录的 `measure.tex` 相同 |
| `charts.py`、`plan-coverage.svg`、`plan-coverage.png` | 图 2：收字对比 |
| `plan-alignment.svg`、`plan-alignment.png` | 图 3：上下位置和字面大小对比，同样由 `charts.py` 生成 |
| `engine-matrix-plan.png` | 图 4：两份试验字体集在五种编译方式下的效果 |
| `engine/make-draft-fontset.py` | 生成两份试验字体集及其 zhmap、spa 生成脚本 |
| `engine/ctex-fontset-draftotf.def`、`engine/ctex-zhmap-draftotf.tex`、`engine/ctexspa-draftotf.def` | 试验字体集 `draftotf`：宋体、黑体用官方 OTF |
| `engine/ctex-fontset-draftttf.def`、`engine/ctex-zhmap-draftttf.tex`、`engine/ctexspa-draftttf.def` | 试验字体集 `draftttf`：宋体、黑体用 TrueType 转换版 |
| `engine/make-spa-draftotf.tex`、`engine/make-spa-draftttf.tex` | 生成标点 spa 数据的脚本 |
| `engine/engine.tex`、`engine/engine-draft*.pdf` | 各编译方式的源文件和结果 |

两份试验字体集的结构照搬 ctex 2.6.5 的 `ctex-fontset-fandol.def`，只替换了字体文件，仅供试验。有一处不同：官方 OTF 是 Adobe-Identity 的 CID 字体，dvipdfmx 不接受 `UniGB-UTF16-H`，所以 `draftotf` 对思源使用 `unicode` 映射，和现有的 `ubuntu` 字体集对 Noto CJK 的做法相同。

## 复现

```sh
# 图 1
xelatex -jobname=plan-specimen-A "\def\SET{A}\input{plan-specimen}"
xelatex -jobname=plan-specimen-P "\def\SET{P}\input{plan-specimen}"

# 收字统计（需要 fontconfig 的 fc-query 和 kpsewhich）
python3 stats.py > stats.txt

# 墨迹框测量（输出 measure.txt，单位为 10pt 字号下的 pt）
xetex measure-plan.tex

# 图 2、图 3（读取 stats.py 的结果和 measure.txt）
python3 charts.py
rsvg-convert -z 2 -o plan-coverage.png plan-coverage.svg
rsvg-convert -z 2 -o plan-alignment.png plan-alignment.svg

# 图 4：在 engine/ 目录下，把四个 OTF 和四个 TrueType 文件都放进来
cd engine
python3 make-draft-fontset.py
# spa 数据：ctex-spa-macro 按不带扩展名的字体名查找，并且先找 .otf，
# 所以两个版本要分别在只含对应字体文件的目录里生成
xetex -shell-escape make-spa-draftotf.tex    # 目录里只放 .otf
xetex -shell-escape make-spa-draftttf.tex    # 目录里只放 .ttf
# FS = draftotf, draftttf
xelatex  -jobname=engine-draftotf-xelatex  "\def\FS{draftotf}\def\ENG{xelatex}\input{engine}"
lualatex -jobname=engine-draftotf-lualatex "\def\FS{draftotf}\def\ENG{lualatex}\input{engine}"
pdflatex -jobname=engine-draftttf-pdflatex "\def\FS{draftttf}\def\ENG{pdflatex}\input{engine}"
latex    -jobname=engine-draftotf-latex    "\def\FS{draftotf}\def\ENG{latex + dvipdfmx}\input{engine}"   && dvipdfmx engine-draftotf-latex.dvi
uplatex  -jobname=engine-draftotf-uplatex  "\def\FS{draftotf}\def\ENG{uplatex + dvipdfmx}\input{engine}" && dvipdfmx engine-draftotf-uplatex.dvi
```

`draftotf` 在 pdfLaTeX 下不能编译：官方 OTF 是 CFF 轮廓，pdfTeX 不能把它取子集嵌入。

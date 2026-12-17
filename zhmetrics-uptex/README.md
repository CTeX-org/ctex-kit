zhmetrics-uptex
===============================================

**2026/12/16 Ver 1.1**

`zhmetrics-uptex` 提供 upTeX 的中文字体度量和 dvipdfmx 映射。饮水和 Fandol 使用相同的 JFM、VF 和 TFM，不需要加载 `ctex`。

使用饮水字体
------------

在 TeX Live 中安装 `zhmetrics-uptex` 和 `yinshui`，在 upLaTeX 导言区加入：

```tex
\AtBeginDvi{\input{upzhyinshuifonts}}
\font\song=upzhserif-h at 14pt
```

正文中用 `{\song 饮水思源。}` 选择字体。横排使用 `-h`，竖排使用 `-v` 并切换到 `\tate`。映射只指定 dvipdfmx 使用的字体，不改变文档默认字体或排版方向。

| 度量文件名前缀 | 饮水字体 |
| --- | --- |
| `upzhserif` | 宋体 |
| `upzhserifb` | 粗宋体 |
| `upzhserifit` | 文楷 |
| `upzhsans` | 黑体 |
| `upzhsansb` | 粗黑体 |
| `upzhmono` | 朱雀仿宋 |

在示例文件所在目录运行：

```sh
uplatex upzhyinshuifonts-test.tex
dvipdfmx upzhyinshuifonts-test.dvi
```

生成的 PDF 第一页横排，第二页竖排。使用旧版安装测试仓库源码时，请将新映射和示例放在同一目录。已安装 Fandol 的用户仍可使用 `upzhfandolfonts.tex`，两套映射任选其一。

文件与构建
----------

- `upzh*-{h,v}.tfm` 是 upTeX 使用的中文字体度量（JFM），`upzh*-{h,v}.vf` 是 dvipdfmx 使用的虚拟字体，`up*-{h,v}.tfm` 是虚拟字体对应的底层字体度量。
- `upzhyinshuifonts.tex` 和 `upzhfandolfonts.tex` 是两套独立映射。相应的 `*-test.tex` 示例可分别编译，只需安装所选字体。
- CTAN 发行包将映射放在 `tex/`、度量和虚拟字体放在 `tfm/` 和 `vf/`、生成脚本及其输入放在 `source/`、示例和变更记录放在 `doc/`。
- 在源码目录中执行 `texlua makemetrics.lua`，即可从 `upzhm-h.pl` 和 `upzhm-v.pl` 生成两套映射共用的度量和虚拟字体。需要 `uppltotf` 和 `makejvf`。
- `l3build doc` 和 `l3build ctan` 自动生成度量并编译饮水示例，无需安装 Fandol。

Contributing
------------

This font package is a part of the [ctex-kit](https://github.com/CTeX-org/ctex-kit) project.

Issues and pull requests are welcome.

Copyright and Licence
---------------------

Copyright (C) 2016 by Leo Liu <leoliu.pku@gmail.com>

This work may be distributed and/or modified under the conditions of the LaTeX Project Public License, either version 1.3 of this license or (at your option) any later version. The latest version of this license is in
  http://www.latex-project.org/lppl.txt
and version 1.3 or later is part of all distributions of LaTeX version 2005/12/01 or later.

This work has the LPPL maintenance status `maintained'.

The Current Maintainer of this work is Leo Liu.

This work consists of the files
        makemetrics.lua
        upzhm-{h,v}.pl
        upzhfandolfonts.tex
        upzhfandolfonts-test.tex
        upzhyinshuifonts.tex
        upzhyinshuifonts-test.tex
        README.md
        CHANGELOG.md
and the derived files
        upzhyinshuifonts-test.pdf
        upzhserif-{h,v}.tfm
        upzhserifit-{h,v}.tfm
        upzhserifb-{h,v}.tfm
        upzhsans-{h,v}.tfm
        upzhsansb-{h,v}.tfm
        upzhmono-{h,v}.tfm
        upzhserif-{h,v}.vf
        upzhserifit-{h,v}.vf
        upzhserifb-{h,v}.vf
        upzhsans-{h,v}.vf
        upzhsansb-{h,v}.vf
        upzhmono-{h,v}.vf
        upserif-{h,v}.tfm
        upserifit-{h,v}.tfm
        upserifb-{h,v}.tfm
        upsans-{h,v}.tfm
        upsansb-{h,v}.tfm
        upmono-{h,v}.tfm

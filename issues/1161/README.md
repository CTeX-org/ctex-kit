# CJKpunct 饮水标点对照（PR #1161）

每张图的上半部是修改前，下半部是修改后。两行文字按相同比例渲染，所有字体共用同一个裁切框，灰线仅用来分隔两次输出。图片中的字形均来自饮水字体。

## 复现方法

在装有 `CJKutf8`、`CJKpunct`、`zhmetrics`、`yinshui` 和 `geometry` 的 TeX Live 中，将 `sample.tex` 及要比较的两份 SPA 放到空目录。把要测试的 `before.spa` 或 `after.spa` 复制为 `CJKpunct.spa`，另将对应的 `face-*.tex` 复制为 `face.tex`，运行 `pdflatex -halt-on-error sample.tex`。两次只更换 SPA 文件。用 `pdffonts sample.pdf` 核对实际嵌入字体，用日志里的 `SAMPLE WIDTH` 核对两个盒子的宽度。

使用 `quanjiao`，字号 24.88 pt。示例通过 `unisong` 度量和 `pdfmapline` 指定真实字体，再通过 `CJKpunctmapfamily` 选用标点记录。这里用的 `ys` 是示例自行声明的 CJK 字族。

| 字体 | 配置 | 第一行原宽（pt） | 第一行现宽（pt） | 第二行原宽（pt） | 第二行现宽（pt） |
|---|---|---:|---:|---:|
| 宋体 | `face-song.tex` | 301.54631 | 302.54095 | 278.90506 | 280.14912 |
| 粗宋体 | `face-song-bold.tex` | 301.54631 | 304.53104 | 278.90506 | 279.65067 |
| 黑体 | `face-hei.tex` | 301.54631 | 300.05283 | 278.90506 | 279.65068 |
| 粗黑体 | `face-hei-bold.tex` | 301.54631 | 301.04822 | 278.90506 | 280.39816 |
| 文楷 | `face-kai.tex` | 301.54631 | 323.44006 | 278.90506 | 280.14912 |
| 朱雀仿宋 | `face-fang.tex` | 301.54631 | 323.44008 | 278.90506 | 282.38864 |

修改前：`49e89be1ff015f62b4685b460d20684d4406b7c6`。修改后：`53d07bfbaad1fb310918ba9971600d0250335c69`。

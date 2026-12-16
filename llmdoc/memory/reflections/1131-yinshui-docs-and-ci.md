# #1131：换用饮水字体后，如何验证标点测试和文档构建

## 标点测试要能区分新旧算法

同一款饮水宋体分别设置 `Language=Chinese Traditional` 和 `Language=Japanese`，优化算法和旧算法都测得 25 pt。`\XeTeXcharglyph` 与 `\XeTeXglyphbounds` 的测量结果不反映 `locl` 的地区字形替换，不能靠切换语言构造对照。

换字体时应先比较优化值与旧值，再更新基线。文鼎 `bsmi00lp.ttf` 分别为 31.43555 pt 和 25.08789 pt，原之味 `HaranoAjiMincho-Regular.otf` 分别为 27.19 pt 和 25.0 pt，两组都能区分新旧算法。

## 文档构建要检查实际输出

`l3build doc` 成功后，仍要查日志中的缺字记录，并用 `pdffonts` 核对 PDF 实际使用的字体。`jiazhu` 中朱雀仿宋缺少㈠至㈨，指定文楷作为后备字体后，缺字记录清零。`xeCJK` 的 `loading01` 显式指定饮水，避免隐式使用 Fandol。

CI 应逐份检查预期的 PDF。`zhmetrics` 只验证一份时会漏掉另一份的转换失败；两份都检查，才能发现 `dvipdfmx` 失败。

## 在构建目录检查字体映射

排查 `zhmetrics` 的字体度量文件缺失时，先看 `build/doc/`。生成脚本用 `os.execute` 调用 `pltotf`，没有检查它的返回值。即使 `texlua zhmCJK.lua map` 成功退出，也要确认 `zhmCJK.tfm` 已生成，并检查同目录的 `texfonts.map` 是否包含 `include zhmCJK.map`。在 CI 中预先安装这些文件会掩盖本地构建缺少依赖的问题。

---
name: 1130-luatex-cjk-script
description: '记录 #1130 给 LuaLaTeX 下的中文字体默认加 Script=CJK；过程上的教训：llmdoc 要在开 PR 之前更新并随代码一起推送（维护者更正）、`\changes` 正文里的 `=` 只有排版手册才会报错、Fandol 对依赖字体特性的缺陷没有判别力'
metadata:
  type: feedback
---

# 反思：#1130 LuaLaTeX 下中文字体默认设置 Script=CJK

## Task

现象：LuaLaTeX 下用思源或 Noto CJK 时，“……”排成西文省略号，六个点落在基线上并分成两组，
从 PDF 复制出来中间多一个空格。XeLaTeX 正常。

根因：fontspec 没有指定 `Script` 时用 `latn`，这两族字体的 `locl` 在 `latn` 下把 U+2026 换成
西文字形。ctex 在 LuaLaTeX 下自己实现 `\setCJKmainfont` 等命令，默认选项只有 `NFSSEncoding` 和
`JFM`，没有 luatexja-fontspec 默认带的 `Script=CJK`。

修法（PR #1132）：`\@@_use_global_options:N` 的默认选项加 `Script = CJK`，一行。机制和选项顺序
见 `llmdoc/architecture/ctex-architecture.md` 的「LuaTeX 下中文字体的默认选项」，测试见
`llmdoc/reference/build-and-test.md` 的「LuaTeX 下字体 script 的回归」。

## 教训

### llmdoc 在开 PR 之前更新

当时的规则写的是“CI 全绿且审查意见清零后运行 `llmdoc:update`”。照做的结果是：PR 开出来、CI 和
bot 审查都过了，才准备补文档；文档提交推上去又要重新走一轮 CI 和 agentic review。维护者明确指出
这一轮是白跑的。

更正后的做法：本地验证通过、准备提交时就更新 llmdoc，文档和代码一起提交、一起推送。审查中出现
的新发现随修复提交一起补。`CLAUDE.md`、`llmdoc/guides/push-and-pr-review-workflow.md` 和
`llmdoc/memory/decisions/repo-push-hook-discipline.md` 已同步改写。

当时可以怎样发现：开 PR 前问一句“这次 push 之后还有没有已知要推的提交”。有，就应该先做完。

### `\changes` 里的 `=` 只有排版手册才会报错

第一版 `\changes` 写了 `\texttt{Script=CJK}`。`make check-ctex` 四个引擎全部通过，
`make changelog-ctex` 生成的 CHANGELOG 也正常，只有 `make doc-ctex` 失败：makeindex 把 `=` 当作
排序键与实际输出的分隔符，`.gls` 里这一条只剩 `CJK}，…`，排版时报 `Extra }`。

这条约定早已写在 `llmdoc/reference/coding-conventions.md` 的「`\changes` 与索引条目里的
makeindex 特殊字符」。当时只看了该文档的标题列表，没有读这一节。

两条检查：

- 写 `\changes` 之前读那一节，正文避开 `=`、`!`、`>`、`|`。这次改写为“默认把 `Script` 设为
  `CJK`”。
- 只要改了 `.dtx` 的文档注释或 `\changes`，提交前运行 `make doc-<pkg>`。回归测试和 CHANGELOG
  生成都不经过 makeindex，替代不了它。这次是在提交前跑了 `make doc-ctex` 才拦住的。

### Fandol 对依赖字体特性的缺陷没有判别力

在 #1130 修复时，`ctex` 的测试默认用 `fontset=fandol`，以免依赖系统字体。Fandol 在 `latn` 和 `hani` 下字形完全
相同，所以修复前 LuaTeX 的回归测试全部通过，基线里的 `script=latn` 也一直被当作正常回显。

缺陷只在特定字体上出现时，测试要分两层：用 Fandol 固定“传给字体的属性”，再在装有目标字体的机器上
实际排出字形并断言。第二层要确认 CI 上确实执行了，这次由 bot 审查在 runner 日志里看到
`Noto Serif CJK SC is installed` 得到确认。

### 量出来的数字要写明相对什么

PR 里点的高度是相对基线量的（每页放一条短横线当基线和标尺），与 issue 正文的数字差约 0.1 em。
两边各自内部一致，但不能直接对比。测量表要写明基准、字号和分辨率。

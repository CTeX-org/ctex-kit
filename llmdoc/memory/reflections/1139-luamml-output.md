# 反思：#1139 检查 luamml 的实际输出

## 任务与偏差

`ctex/test/testfiles/luamml01.lvt` 要验证 MathML 表格的单元格内容。本地用 `\END` 结束测试却出现 `already written content discarded`。

## 原因与做法

`regression-test.tex` 的 `\END` 会提前退出。若带标记的 PDF 已写入对象，提前退出可能丢弃这些内容。输出断言后用 `\OMIT` 排除后续日志，再用 `\end{document}` 正常结束文档。

## 后续

编译成功、日志无错都不能证明单元格内容正确。关闭 `.mml` 后读回生成的 XML，按行提取各单元格文本，用 `|` 分隔后与 `.tlg` 比对。提取方法留在本例；带标记 PDF 的测试结束方式可补入构建与测试参考。

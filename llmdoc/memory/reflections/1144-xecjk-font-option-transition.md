---
name: 1144-xecjk-font-option-transition
description: '独立发包时删除选项的交叉版本验证，以及默认字体的测试条件。'
metadata:
  type: feedback
---

# 反思：xeCJK 字体选项过渡（#1144）

## 交叉版本与更新顺序

`ctex` 和 `xeCJK` 独立发包。`ctex` 2.6.7 固定传入 `LoadFandol=false`，搭配删除该键的 `xeCJK` 会遇到未知选项。应先更新配套的 `ctex`，使其按 `xeCJK` 支持的选项选择 `LoadFandol` 或 `LoadYinshui`，再更新 `xeCJK`。

## 验证范围

- 同一工作树的测试不能代替交叉版本验证。删键前应分别检查旧调用方配新依赖、新调用方配旧依赖，以及两者都更新的情况。
- `loading01` 显式调用 `\setCJKmainfont`，不能验证默认字体。应另用未声明任何 CJK 字体族的文档，核对实际加载的字体。

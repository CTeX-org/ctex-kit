---
name: 1144-xecjk-font-option-transition
description: '独立发包时删除选项的交叉版本验证，以及默认字体的测试条件。'
metadata:
  type: feedback
---

# 反思：xeCJK 字体选项过渡（#1144）

## 交叉版本与更新顺序

`ctex` 2.6.7 固定传入 `LoadFandol=false`，搭配删除该键的 `xeCJK` 会遇到未知选项。`ctex` 2.6.8 改用 `LoadYinshui=false`，搭配旧 `xeCJK` 则提示升级。两边都不保留旧键分支，因此要同步发布，并让用户同时更新这两个包。

## 验证范围

- 同一工作树的测试不能代替交叉版本验证。删键前应分别检查旧调用方配新依赖、新调用方配旧依赖，以及两者都更新的情况。
- `loading01` 显式调用 `\setCJKmainfont`，不能验证默认字体。应另用未声明任何 CJK 字体族的文档，核对实际加载的字体。
- 检查全局字体选项是否干扰默认字体时，像 `load-yinshui01` 那样先设置 `\defaultfontfeatures{Extension=.otf}`，再分别核对正文、无衬线、等宽及其指定字形实际加载的文件名。只检查字体族数量，发现不了某个字体族继承了错误的扩展名。

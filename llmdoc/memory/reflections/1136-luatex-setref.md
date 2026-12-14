---
name: 1136-luatex-setref
description: 'ctex #1136：验证 LuaTeX 引用补丁时的命名和 hyperref 加载顺序'
type: reflection
---

# #1136：验证 LuaTeX 引用后的间距

## 临时补丁要用最终实现的名字

临时补丁能编译，不代表改用 expl3 内部名后仍能工作。`ctex/ctex-auxpkg.dtx` 中的 `\ctex_patch_cmd:Nnn` 按 `\ExplSyntaxOff` 重新分词，并把 `@` 设为字母。含 `:` 或 `_` 的内部名不能直接写进替换文本。验证时就用最终的 `\CTEX@setref@end`。

## 分开验证引用路径

分别在 `ctex` 前、后加载 `hyperref`，覆盖补丁作用于 `\real@setref` 和 `\@setref` 的两种情况。每种顺序都测 `\ref` 和 `\ref*`，沿用 #556 的 `\showbox` 方法，检查引用与后续汉字之间的 `xkanjiskip`。

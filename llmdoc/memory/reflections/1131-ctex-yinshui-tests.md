# #1131：将 ctex 测试字库改为饮水

## 不要把未执行的测试保存为基线

`thuthesis` 自行校验 `fontset`，不接受 `yinshui`。初次运行时，`thuthesis.xetex.log` 为零行，原始 `thuthesis.log` 报 `Invalid value`。在文档类选项中指定 `fontset=none,cjk-font=none`，再执行 `\ctexset{fontset=yinshui}`，模板就能用饮水排出完整的 14 页。

批量换字库时，先检查原始编译错误和归一化日志是否截断，再比较换字库前后的页数、断言数量和缺字情况。确认测试完整执行后，才从实际 LaTeX 输出生成基线。

## 字体属性和实际字形分别检查

LuaTeX 下饮水朱雀仿宋的脚本标识回退到 `dflt`，不适合验证 `Script` 的优先级。用饮水宋体区分 `hani` 与 `latn`，另用饮水宋体和黑体检查 U+2026 的码位和字宽。见 `llmdoc/reference/build-and-test.md` 的「LuaTeX 下字体 script 的回归」。

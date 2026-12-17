# zhmetrics-uptex 发布反思

## 任务
为没有 `.dtx` 的 `zhmetrics-uptex` 同步版本并生成发布说明。

## 预期与实际
`README.md`、`makemetrics.lua` 和 `build-legacy.lua` 须与 `build.lua` 同版。手写 `CHANGELOG.md` 的对应版本条目同时用于 tag 触发的 GitHub Release 和 CTAN 公告。

## 问题与原因
版本标记覆盖检查若按第一个连字符拆分包名，就会把 `zhmetrics-uptex` 误认成 `zhmetrics`。检查通过不代表目标包已被检查。

## 缺少的信号
检查应列出完整包名和命中的文件，不能只报告成功。

## 文档取舍
包名含连字符的案例留在反思中。发布指南可补充如何区分离线验证与正式投递。

## 下次验证
在临时副本中改版，逐一核对三个文件，再故意漏改一处，确认检查失败。用模拟传输核对公告内容，只记录验证结果，不视为已向 CTAN 投递。

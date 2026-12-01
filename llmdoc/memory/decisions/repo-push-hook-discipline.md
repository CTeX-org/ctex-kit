# Decision: pre-push 与 PR 审查闭环纪律

## 决策

本仓库所有常规 push 必须经过 `.githooks/pre-push` 的 self-wrapper，并以 hook 的完整输出而非外层 git 结果判断远端更新和任务终态。

## 约束

- 用 `make hooks` 安装仓库 hooks。
- push 命令固定为 `git push 2>&1` 或其显式 remote/refspec 变体，后面不接管道。
- 内层 push 才实际更新远端；外层 push 的失败是 self-wrapper 的预期副作用，必须从中间输出确认内层结果。
- 共享分支 push 前先 fetch 并整合远端；非快进默认拒绝，只有显式 `CTEX_PREPUSH_ALLOW_FORCE=1` 才允许 exact-lease force。
- 有对应 PR 时，等待 hook 检查 CI、尚未确认的 bot 评论和未解决 thread；不得在远端更新成功后提前中断，也不得只用 CI watcher 替代。
- 对评论中的阻塞问题、重要建议和小问题逐项核实；成立的全部修复、验证、commit、push，不保留已知技术债。
- 审查意见涉及 PR 描述等元数据时同样修正；判定为误报必须给出可复核的不变量、官方文档或实验依据。若无需代码改动，由 OWNER/MEMBER/COLLABORATOR 在 bot 评论之后回复该依据，再运行 `make check-pr-ci`，不得用空 commit 触发重复 agentic review。
- 开 PR 之前运行 `llmdoc:update`，文档与代码一起提交和推送；审查中的新发现随修复提交一起补。不在 CI 全绿后单独补文档提交，因为每次 push 都会重新触发全部 CI 和 agentic review（2026-11-30 由维护者更正，此前的写法是“CI 全绿且审查意见清零后运行”）。
- 新分支首次 push 若无 PR，创建 PR 后立即运行 `make check-pr-ci 2>&1`，再按相同规则处理结果。

## 理由

pre-push 同时承担真实 push、CI 等待和 review 活动检测。只看外层 rc 会把成功的内层 push 误判为失败；只看 `gh pr checks` 又会漏掉 push 后新增的 Bot 评论或未解决 thread。agentic workflow 每次 synchronize 都新增 issue comment；若所有评论都永久触发 rc 75，则即使 review APPROVE 且 finding 已用证据回复，也会因下一次 push 再生成评论而无法终止。hook 因此只阻断尚无 OWNER/MEMBER/COLLABORATOR 后续回复的 bot 评论，同时保留逐项核实要求。

pre-push stdin 只描述待更新与远端 ref，不携带 outer 命令是否显式要求 force。因而“检测到非快进就自动加 force-with-lease”会把普通 push 错误升级为强推，并可能覆盖 hook 等待期间的协作者提交；force 必须另有显式授权信号。

## 实现依据

`.githooks/pre-push` (`GIT_POSTPUSH` self-wrapper): 执行内层 push 并调用评论检查。

`.githooks/check-pr-ci.sh` (terminal status): 以 rc 0/1/2/75 区分成功、CI 失败、无 PR 与待处理 review 活动。

`Makefile` (`hooks`, `check-pr-ci`): 提供安装与首次 PR 后补跑入口。

# Push 与 PR 审查闭环

## 安装 hook

首次进入仓库后运行 `make hooks`，它会把 `core.hooksPath` 设置为 `.githooks`。除紧急情况外，不使用 `git push --no-verify` 绕过 pre-push。

## 推送命令

始终单独执行 `git push 2>&1`，或带显式 remote/refspec 的等价形式；命令后不得连接管道。调用方必须同时取得完整 stdout/stderr 和真实 rc，不能用 `tail`、`tee`、`grep` 等管道截断或改写结果。

pre-push 是 self-wrapper：外层 push 进入 hook 后，hook 用 `GIT_POSTPUSH=1` 发起真正更新远端的内层 push；控制流返回后，外层 push 会因远端引用已更新或连接关闭而报告失败。这是预期现象。实际是否推送成功，以输出中的内层 push 结果和 `post-push: ✔ push succeeded` 为准，不能只看外层 rc 或最后一行。

共享分支 push 前先 fetch 并整合远端最新提交。若 refspec 已非快进，hook 默认拒绝，不能把普通 push 自动升级成 force；先合并或 rebase 协作者改动。只有明确需要覆写历史时才运行 `CTEX_PREPUSH_ALLOW_FORCE=1 git push --force-with-lease 2>&1`，内层 push 会使用从 pre-push stdin 取得的远端 SHA 作为精确 lease。

## 等待 CI 与评论

内层 push 成功后，hook 调用 `.githooks/check-pr-ci.sh`：等待当前分支对应 PR 的 CI 进入终态，按 workflow 名只保留最新 run，并检查 push 后的新 formal review、尚未由维护者确认的 Bot issue comment 与未解决 review thread。

必须让 hook 自己运行到终止报告，不得在看到远端更新成功后提前中断。单独运行 `gh pr checks --watch` 只能看 CI，不能替代 hook 的评论和 thread 检查。

终止结果按输出理解：rc 0 表示 CI 全绿且 push 后无未确认 review 活动或未解决 thread；rc 1 表示 CI 失败；rc 75 表示 CI 已过但出现未确认 review 活动或未解决 thread；rc 2 表示未找到 PR 或 `gh` 不可用，pre-push 将其视为非致命，但操作者仍需完成后续检查。

## 处理审查意见

push 输出会给出下一步指示和相关链接，必须完整阅读。PR 评论可能列出阻塞问题、重要建议和小问题；逐项回到代码、测试或官方接口证据核实，不因评论来自 Bot 而直接接受，也不因标为“小问题”而跳过。

正式的本地代码审查必须由上下文隔离的子代理（sub-agent）完成。这里的“上下文隔离”是指启动一个不继承主代理设计与实现对话的新子代理，例如使用 `fork_turns=none` 或等效的新会话。主代理只能向审查者提供仓库规则、任务或 PR 的公开目标、固定的完整 base/head SHA、审查范围和必要的公开证据；不能提供自己的实现推理、预期结论或审查答案。增量审查可以读取上一份正式报告，以取得审查截止点并避免重复，但仍不能继承主对话。审查报告必须记录采用的隔离方式、允许输入和固定提交范围，使维护者能够复核这三个条件。

主代理可以检查自己的实现、整理验证证据和核实审查意见，但这些工作属于自检，不能代替正式审查。若正式审查后代码又有变化，必须由隔离的子代理对新增范围做相应的增量审查，主代理不能自行补签审查结论。

### Agent job 在可信 checkout 或安装阶段失败时的诊断顺序

PR 审查使用 `pull_request_target`。先核对目标分支使用的调用文件、该次运行引用的上游提交和运行时提交，再查 PR 事件 `base.sha` 对应的可信文件。不要用本地 `git merge-base` 的输出代替事件字段。待审查分支的修改不会直接替换可信安装脚本。

- 安装失败时查看 `Run repository setup script` 和工具检查的日志。缓存恢复和安装是两个步骤，未命中并不表示安装失败。核对可信版本的 `.github/agentic/caches.json`、`.github/tl_packages` 和 `.github/scripts/agentic/setup-agent-tools.sh`。饮水由 TeX Live 安装；若缺少 `HanaMinB` 或 `Noto Sans Symbols 2`，检查 `.xecjk-font-cache/` 和脚本的下载步骤。
- 下载超时或服务返回错误时看具体命令及响应；确认是瞬时故障再重跑。严格安装模式下，准备失败不会触发备用模型；修复环境问题后再验证审查能否完成。
- 若配置或依赖缺失，修正相应来源并确认新运行实际选用的提交。不要仅凭审查检查通过断言新版本已生效。

审查范围包括代码、测试、文档和 PR 描述等元数据；实现参数变化后，PR 描述仍保留旧值也必须修正。确认存在的问题全部修复，不遗留已知技术债；判定问题不成立时则记录具体不变量、接口文档或最小实验，不能只写“不会发生”。成立的问题运行相称验证、commit、再次执行无管道的 `git push 2>&1`，并重新等待 hook。若全部 finding 均无需代码改动，由仓库 OWNER/MEMBER/COLLABORATOR 在 bot 评论之后回复核实依据，再运行 `make check-pr-ci`；hook 将该 bot 评论视为已确认，避免用空 commit 触发下一轮相同 agentic review。循环直到 CI 全绿、push 后无未确认评论、无未解决 thread，且所有大中小问题均已处理或以证据判定不成立。

“相称的验证”按当前增量风险判断，不按整个 PR 的累计规模机械重跑。主体改动已经通过
完整本地检查后，纯注释、措辞或不改变语义的示例命名调整，可以只运行
`git diff --check`、必要的定向 MWE，并由 PR 强制 CI 完成跨平台验证。若后续改动触及
运行时、文档解析边界、示例语义、生成物或测试基线，再升级到完整本地检查。

本地代码审查报告是独立于 GitHub review 活动的另一条输入。若本轮运行过本地 code-review 工作流，在完成审计和 merge 前必须用 `rg --files --hidden --no-ignore .code-review` 盘点报告并逐份阅读；`.code-review/.gitignore` 的 `/*` 会让这些文件不进入 git，普通 `rg --files`、PR 评论检查和 pre-push hook 都看不到它们。报告中的 commit hash 或行号若因 rebase 失效，应把每条发现重新映射到当前树并核实，不能因报告未出现在 PR 上或结论为 APPROVE 就跳过其中的小问题。最终审计必须同时覆盖 GitHub comment/review/thread 与本地 `.code-review` 报告。

复杂的可见排版修复或多阶段状态机改动，应在 PR 描述中提供便于直接核对的说明。若图片能明显展示行为差异，加入同条件的修复前后图片；若流程图能明显帮助理解控制流，加入一张简洁流程图。图片说明结果，流程图说明机制，测试清单说明覆盖范围，三者不能互相代替。

hook 等待期间也可能有协作者推进同一分支。若外层输出显示 forced update、远端 SHA 异常变化或 cannot-lock-ref 的 actual 值不是内层刚推送的提交，立即恢复被覆盖提交、保留其作者历史并重新整合；不得把“外层失败属预期”泛化成忽略所有远端引用变化。

## 首次推送新分支

新分支第一次 push 时通常还没有 PR，hook 会以 rc 2 跳过 CI 与评论检查。创建 PR 后立即执行 `make check-pr-ci 2>&1`，同样不得接管道；按上述规则读取 rc、完整输出、评论和未解决 thread，并进入相同的修复、commit、push 循环。

## 收尾链条：更新 llmdoc → 本地独立审计 → 资产归档 → 开 PR → check-pr-ci

一次完整的收尾可以复用为模板（#1008 的实例）：

0. **更新 llmdoc**：在开 PR 之前完成，和代码一起提交、一起推送，见后文「文档收尾」。
1. **本地独立审计**：运行 close-local-code-review，在固定 commit 的隔离快照里做正式审查（见前文「正式的本地代码审查」一节的隔离要求）。
2. **备份复现资产**：把 MWE、修复前后对照图、`.toc` 之类的中间产物存到 `gh-assets` 分支的 `issues/<n>/` 下，PR 正文用 `raw.githubusercontent.com` 的原始文件链接引用（不要贴 base64 或本地路径）。
3. **开 PR**：确认目标分支——不是所有 PR 都合到 `master`，例如 #1008 的 PR 当时以 zhnumber 的集成分支 `zhnumber/maintaining` 为目标（该分支后来已并入 `master`），开错目标分支会让 CI 跑在错误的基线上。
4. **`make check-pr-ci`**：进入本文件已述的等待与处理循环。

其中一点容易被忽略：**bot 审查即使是 APPROVE 且 0 条审查意见，`check-pr-ci` 仍会以 exit 75 报「Unacknowledged bot comment」**——bot 的 review/comment 本身就是一次「活动」，需要维护者显式确认，与它的结论是否为 APPROVE 无关。此时若核实后确无代码要改，按 hook 提示由 OWNER/MEMBER/COLLABORATOR **回一条带证据的评论**（写明 CI 计数与「为何无需改动」的依据），再重跑 `make check-pr-ci`，它才会转为 exit 0。这不是走过场式的形式确认——回复内容本身就是记录在案的证据，供后续复核。#1008 的实例是 38 项非 skip 检查全 SUCCESS + Codex 主审查流程 APPROVE 0/0/0，仍需按此流程回复确认才收尾。

## 文档收尾

llmdoc 的更新在**开 PR 之前**完成：本地验证通过后先运行 `llmdoc:update`，记录本轮新增的架构事实、工作流教训及落后于代码的文档，再把文档和代码一起提交、一起推送。这样 CI 和 bot 审查只需要走一轮。

不要等 CI 全绿、审查结束后再单独推一次文档提交。每次 push 都会重新触发全部 CI 和一次 agentic review，只含文档的提交也不例外。#1130（PR #1132）就是先开 PR、CI 和审查都过了才补文档，结果多走了一轮。

审查过程中如果出现新的值得记录的发现，随对应的修复提交一起补进 llmdoc，不要攒到最后。文档提交同样通过 `git push 2>&1` 推送，遵守同一 CI／评论闭环。

### CI 报失败但没有任何步骤执行

`check-pr-ci` 会把 `cancelled` 的 job 也列为失败。先看这个 job 有没有执行过步骤：

```sh
gh api repos/CTeX-org/ctex-kit/actions/jobs/<job-id> --jq '[.conclusion, (.steps|length)] | @tsv'
gh api repos/CTeX-org/ctex-kit/check-runs/<job-id>/annotations --jq '.[] | .message'
```

步骤数为 0、注解是 “The job was not acquired by Runner of type hosted even after multiple attempts” 时，是 GitHub 的 runner（多见于 macOS）没有接走这个 job，与分支改动无关。此时 `gh run view --log-failed` 没有任何输出。等整个运行结束后，用 `gh run rerun <run-id> --failed` 重跑，再运行 `make check-pr-ci 2>&1`。`test.yml` 的三个平台互不依赖，重跑只涉及缺机器的平台和两级汇总，其他平台保留原结果。先看 `linux / result` 和 `windows / result`，就能确认其他平台是否通过。

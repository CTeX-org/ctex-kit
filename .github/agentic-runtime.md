# Agent 工作流的维护边界

`.github/workflows/agentic-*.yml` 以完整提交号调用 [agentic-workflow-template](https://github.com/Lightspeed-Intelligence/agentic-workflow-template/tree/24b5f056266bcd59b25913d0a07787ff4cfae2b0)。三条入口使用同一版本，不跟随 `main`。模型、命令行工具、结果校验、评论发布和通知由上游维护；本地 `.claude/skills/` 仍供交互式使用，不替代上游检出的规范。

## 调用与权限

- PR 审查使用 `pull_request_target`，包括草稿。调用前检查来源仓库，另设 `same_repo_only: true`。不执行 fork 贡献的代码。模型可以运行仓库脚本，因此只对可信的同仓库分支使用自动审查。
- PR 和 Issue 只分别授权读取内容、写入 PR 或 Issue。只给文档更新传递创建分支和 PR 所需的额外凭据。逐项传参，不用 `secrets: inherit`。Issue 和文档使用各自的通知渠道，PR 不发飞书通知。
- 三条入口均优先运行 Claude Code，备用为 Codex（`high` 推理强度、`priority` 服务等级）。两者的服务地址均须显式配置，上游不再提供默认地址。普通模型失败或无效结果可由备用任务接手；检出、配置等基础设施故障仍可能使工作流失败。`fail_on_blocker: false` 只改变审查意见对检查状态的影响，不免除维护者处理意见的责任。见 `llmdoc/guides/push-and-pr-review-workflow.md`。
- 上游从 PR 事件的 base SHA 读取本地 `.github/scripts/pr-review/prepare-review-history.sh`。同一 head 重跑更新原审查评论。`.githooks/check-pr-ci.sh` 仍按评论更新时间和后续维护者回复判断是否需要处理。

## 工具和缓存

`.github/agentic/caches.json` 描述两组只读缓存（TeX Live 和 xeCJK 附加字体）。恢复时路径字符串与普通 CI 必须一致，TeX Live 还依赖年度、UTC 周和包清单。修改缓存或升级年度时，同步检查 `_check-doc-package.yml`、`test.yml`、`_test-platform.yml`、清单和安装脚本。不要使用来自 PR head 的安装器或包清单。

`.github/scripts/agentic/setup-agent-tools.sh` 按脚本所在目录读取 `.github/tl_packages`。饮水、文鼎明体和原之味明体由 TeX Live 安装，另行下载 HanaMinB 和 Noto Sans Symbols 2。缓存未命中时以固定提交和 SHA-256 校验的 `setup-texlive-action` 入口安装 TeX Live，关闭其内部缓存。

三条入口均开启 `fail_on_setup_error`。准备脚本缺失、非零退出或超时时，当前任务失败，模型不启动。主任务在准备阶段失败时，也不会转给备用模型。脚本限时 20 分钟，步骤另留 2 分钟清理；每个模型任务总计 60 分钟，包含安装时间。工具检查使用与上游工作流相同的运行时提交 `71be485321d8d51c4549516e188c056ca7a89bea`，不依赖提示词中的成功文案。

## 文档更新

主备任务使用同一份固定提交清单。文档发布器拒绝用新候选覆盖尚未合入的旧候选；若仅创建 PR 失败，可重试同一候选提交。旧分支已合入本轮基线时可以复用。`BLOCKED` 表示需要维护者处理，飞书通知为警告。

## 升级检查

1. 核对上游 `workflow_call` 输入、最小权限、运行时检出版本、缓存目录限制及评论格式。三个入口一起更新完整 SHA。对照这三个上游工作流的实际检出步骤和 `actions/cache/restore` 引用，同步 `check-agentic-workflows.yml`。将核对过的三个版本分别写入 `scripts/test-agentic-workflow-contract.py` 的 `TEMPLATE_REF`、`RUNTIME_REF` 和 `CACHE_RESTORE`。离线测试能发现本地引用偏离这些版本，但不会联网核对上游。
2. 安装 PyYAML、jq、ShellCheck 和 actionlint，执行 `python3 scripts/test-agentic-workflow-contract.py` 与 `check-agentic-workflows.yml` 中的静态检查。
3. 在同仓库 PR 或手动检查中验证不恢复缓存和尝试恢复缓存两种安装方式。检查日志以区分真实命中和未命中后安装。检查任务不传模型凭据。PR 自身的自动审查使用目标分支上的工作流，不能证明该 PR 中的新调用已在线执行。

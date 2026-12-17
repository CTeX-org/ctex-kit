# Release 自动化流水线

## 两阶段 release 模型

release 流程明确分为两个阶段：

1. **公测阶段（GitHub Release）** —— 推 tag 自动触发 `release.yml`，跑 `l3build ctan` 打 zip，生成中文 release notes，发布到 GitHub Release 并标 `--prerelease`。公测用户可下载 zip 自测。这一阶段**不**触达 CTAN。
2. **正式发布阶段（CTAN upload）** —— 公测无误后，在 GitHub UI **手动**触发 `release-ctan-upload.yml`（`workflow_dispatch`），把同一个 GH Release zip 投递到 CTAN。CTAN reviewer 接收后正式发布。本工作流上传成功且非 dry-run 时，自动把 GH Release `--prerelease=false --latest`。

两个工作流共享同一 zip 资产，**不重新打包**——确保公测用户拿到的 zip 与 CTAN 用户拿到的字节级一致。

**同步发布（#1144）**：`ctex` 2.6.8 和 `xeCJK` 3.11.0 需配套发布并提醒 XeTeX 用户同时更新。`ctex` 2.6.7 传入的 `LoadFandol` 在新版 `xeCJK` 中已删除，`ctex` 2.6.8 则要求新版的 `LoadYinshui`。单包版本校验不能证明两个包可以混装。

## 阶段一：`release.yml` 触发与适用范围

`.github/workflows/release.yml` 在推送以下 tag 时触发：

- `ctex-v*`
- `xeCJK-v*`
- `CJKpunct-v*`
- `zhnumber-v*`
- `xCJK2uni-v*`
- `xpinyin-v*`
- `zhmetrics-v*`
- `zhmetrics-uptex-v*`
- `zhspacing-v*`
- `zhlineskip-v*`

工作流会先解析 tag 前缀，把包名、目录、`l3build` 模块名、目标 `.dtx` 与版本号映射出来；未知格式会直接失败。release 自动化现已覆盖全部 10 个 CTAN 发布单元。`zhmetrics-uptex` 从手写的 `CHANGELOG.md` 提取发布说明。`zhspacing` 没有 `.dtx`，使用 git log 或最小占位说明。

## 流水线阶段

该工作流在 `ubuntu-latest` 上运行，稳定阶段可以分为：

1. `prepare`：解析 tag，核对远端 tag 指向和已有 Release。删除 tag 不触发构建，已有合格发布则跳过后续步骤。
2. `Verify version consistency (git tag vs build.lua vs stamp)`：比对 tag 里的版本号（先去掉 `-rc<N>` 等后缀）、`build.lua` 的 `version` 与源文件里的版本行，三者不一致就拒绝发版。`ctex` 与 `zhlineskip` 的版本行是 `\GetIdInfo $Id: ...$` 一行，其中的版本号都不带 `v`（`zhlineskip/build.lua` 的 `version` 带 `v`，比对时去掉）；`xeCJK`、`xpinyin`、`zhnumber`、`xCJK2uni`、`zhmetrics` 取 `.dtx` 里由 `l3build tag` 回写的版本行；`CJKpunct` 检查传统版本号、日期和变更记录；`zhmetrics-uptex` 检查 README、两个 Lua 文件和手写变更记录。其余包跳过这项校验。
3. `Install TeX Live`：先恢复与 `test.yml` 共用的每周 TeX Live 缓存（`TL bypass cache (restore)`）；缓存未命中或损坏时，通过 `TeX-Live/setup-texlive-action@v4` 按 `.github/tl_packages` 安装，饮水字体由 `yinshui` 包提供。
4. `Install zhmakeindex`：从 `Liam0205/zhmakeindex` 的最新 release 下载 Linux 二进制，供文档索引与 CTAN 打包使用。
5. `Install xeCJK extra fonts`：仅发布 `xeCJK` 时安装 `fonts-freefont-ttf`，下载 `HanaMinB` 和 `Noto Sans Symbols 2`，供扩展 B 区和符号表使用。发布任务不下载 Noto CJK 字体合集。
6. `Register TL opentype fonts with fontconfig`：把 TeX Live 的 `fonts/opentype`、`fonts/truetype` 目录加进 fontconfig 并重建缓存，与 `_check-doc-package.yml` 的同名步骤一致。手册按字体名加载 TL 自带字体时（如 `xpinyin.dtx` 的 `\newfontfamily{TeX Gyre Adventor}`）依赖这一步；release.yml 原先缺少它，`xpinyin-v3.2-rc1` 因此在 `l3build ctan` 排版手册时失败。PR 阶段的 doc 检查有这一步，不能发现 release.yml 缺少它；两个工作流的构建环境要同步维护。
7. `Download Unihan data (xeCJK)`：仅在 `xeCJK` release 时预先下载 `support/Unihan.zip`，避免 `xeCJK/build.lua` 在构建期再联网拉取 Unicode 数据。xpinyin release 不经过这一步：unpack 时 `xpinyin.lua` 找不到 `Unihan.zip` 会自己下载，拼音数据库因此总是用打包当时最新的 Unihan 生成。
8. `Build CTAN zip`：在目标子目录运行 `l3build ctan`。
9. `Prepare release asset`：把 `<module>-ctan.zip` 重命名为 `<module>-v<ver>-<短 SHA>.zip`，作为 GitHub Release 附件。
10. `Generate release notes`：`zhmetrics-uptex` 使用下文的手写变更记录，不回退到 git log。其他包优先从对应 `.dtx` 的 `\changes{v<ver>}{...}{...}` 条目提取发布说明，失败时再回退到 git log。
11. `Wait for full regression evidence`：确认同一提交已通过完整回归测试。
12. `Recheck before publishing`：再次检查 tag 和已有 Release。仅在该 tag 尚无 Release 时，才用 `gh release create --verify-tag --prerelease` 创建公测发布。

### 打包路径上的污染不触发任何退出码

这一条不随任何具体上游问题消失，值得单独记住。

`l3build ctan` 内部会调 `l3build check`，所以基线那一侧的问题能被发现、会让 job 变红。但它同时把
typeset 出来的 PDF 一起打进 zip，而 **PDF 正文里的污染不触发任何退出码**——编译成功、页数与体积
都正常。#1051 就是这样把 `0gray 0` 一类泄漏文本漏进本地产物的：`l3build doc` 全程 exit 0，是靠
人眼看版面才发现。

也就是说打包路径上「构建绿」不足以说明产物干净。当前唯一的自动判据是
`scripts/verify-doc-output.sh`，而它只有容器级检查（文件存在、`%PDF` 魔数、大于 1024 字节），对
正文污染没有判别力——这个缺口记在 `memory/doc-gaps.md`，与具体上游问题无关。

`release-ctan-upload.yml` 不做这类检查：它只把 `release.yml` 已经打好的 zip 原样转发，不重新排版，
没有可污染的产物（这是两阶段共享同一 zip 这个设计的直接后果）。

历史注记：#1048/#1050/#1051/#1054 期间这里有一步 `Sync l3backend to l3kernel`，用于修正 tlnet 上
l3kernel 与 l3backend 的版本错配。上游已把 l3backend 并入 l3kernel（#1074），该措施随之撤除，
详见 `reference/build-and-test.md`。

## 并发与回归结果复用

同一个运行编号（`run_id`）可能对应多次尝试（`run_attempt`）。每次尝试都单独核对结论和完整矩阵，不能拼接不同尝试的成功任务；摘要链接到通过检查的那一次。历史查询步骤失败不等于回归失败，后续推送可以补测。同一标签有多条发布记录时，无论草稿排在何处，都停止并交由维护者核实。


`release.yml` 按 tag 串行执行，`test.yml` 的 push 按提交 SHA 串行执行，两者都不取消正在运行的任务。不同 tag 可并行打包，发布前才等待测试。

`scripts/ci_status.py` 分页查询本仓库同一 SHA 的 `test.yml` 记录，只接受 `push`、`schedule` 和 `workflow_dispatch`。任一次完整成功即可：除工作流、`changes` 和 `test-result` 成功外，三个平台的预热任务、各平台七套测试任务及其实际测试步骤都必须成功。PR 和跳过测试的成功记录不能作为依据。

- 首次 push 运行可复用完整成功记录，跳过测试并在摘要中链接原始运行。没有可复用结果时自行测试，不等待排队的 push。手动重跑不复用。
- 发布时若仍有测试未完成或缺少结果，每 30 秒重查，最多等 60 分钟。若没有完整成功记录和待完成的运行，但有明确失败，两种检查都会失败；应重新运行测试工作流。

## Release notes 生成约定

### CJKpunct：保留传统版本格式

`CJKpunct/build.lua` 中的 `version`、`date` 分别使用三段式版本号和 `YYYY/MM/DD`。在包目录执行 `l3build tag` 同步 `CJKpunct.dtx` 的 `\fileversion` 和 `\filedate`，再在根目录执行 `make changelog-CJKpunct`。手册和安装文件读取同一组定义。

Git 标签使用 `CJKpunct-v<版本号>`，CTAN 包名和附件前缀使用小写 `cjkpunct`。仅正式版本标签可以进入 CTAN 投递流程；工作流还核对附件名的版本和提交摘要，防止取用同版本的旧公测包。审批环境为 `ctan-release-cjkpunct`。

### zhmetrics-uptex：手写变更记录

1. 在 `zhmetrics-uptex/build.lua` 修改 `version`，不带 `v`。在 `zhmetrics-uptex/CHANGELOG.md` 最前面增加 `## v版本号` 和本版的中文列表。该文件不由 `make changelog` 生成。
2. 在包目录运行 `l3build tag`，同步 README 和两个 Lua 文件的版本行。只有版本变化才更新 README 日期。回到仓库根目录运行 `python3 scripts/zhmetrics_uptex_release.py`，核对本版说明，再运行 `make ctan-zhmetrics-uptex` 和 `python3 zhmetrics-uptex/verify-ctan.py`。检查脚本核对最终 ZIP 的路径清单、两份 README 和本次生成的度量文件，不接受嵌套的 `.tds.zip`。PR 文档任务和发布工作流都执行这项检查。
3. 合并后，按通用流程打 `zhmetrics-uptex-v<版本号>` 标签。`release.yml` 与 CTAN 公告准备步骤都使用标签提交里的 `scripts/zhmetrics_uptex_release.py`。预发布后缀不写入变更记录。首节版本不符、标题重复、缺少条目或源文件版本不同步时，检查失败。
4. 正式投递前，在仓库设置中确认 `ctan-release-zhmetrics-uptex` 已配置所需审批人，再通过 `release-ctan-upload.yml` 先验证后上传。使用已有 GitHub Release 附件，不重新打包。CTAN 路径为 `/fonts/zhmetrics-uptex`。

### 其他包

release notes 的稳定优先级是：

1. 先从目标 `.dtx` 中匹配 `\changes{v<ver>}{...}{...}` 条目。
2. 解析连续的注释续行，把常见文档命令转换为 Markdown 近似表达，例如把 `\pkg{...}`、`\texttt{...}` 转成反引号代码样式。
3. 若没有提取到有效 `\changes` 条目，再找上一版本 tag 到当前 tag 之间、且限定到目标目录的 git log。
4. 若 git log 也为空，则退化为单行的 `Release <pkg> v<ver>`。

维护上的含义是：若希望 release notes 稳定、可读且不依赖提交历史清洗，就应优先维护各包 `.dtx` 中的 `\changes` 条目。

### `scripts/extract-changes.py` 参数语义（#961）

脚本用法：`extract-changes.py <dtx_path...> <version|all> [-o <file>]`。

- **单版本模式**（`<version>` 传具体版本号，如 `v3.10.0`）：只抽取该版本的 `\changes{v3.10.0}{...}{...}` 条目，输出与升级前字节完全一致——这是 `release.yml` / `release-ctan-upload.yml` 的既有消费路径，兼容性是硬约束，任何改造都不能引入字节级差异。
- **`all` 模式**（#961 新增）：一次性抽取 dtx 中全部版本的 `\changes`，按语义化版本从新到老分组，每版本前加 `## [pkg-vX.Y.Z](https://github.com/CTeX-org/ctex-kit/releases/tag/pkg-vX.Y.Z)` 小标题——**只有 `all` 模式才输出版本标题**，用于生成完整的 `CHANGELOG.md`（见 `llmdoc/reference/build-and-test.md` 的 `check-changelog.yml` 一节）。包名前缀由多个 `.dtx` basename 的 `os.path.commonprefix` 推断（`ctex` 6 个拆分 dtx → 前缀 `ctex`；`zhmetrics` 目录里实际 dtx 是 `zhmCJK.dtx` → 推断前缀 `zhmCJK`，与目录名/发布 tag 习惯 `zhmetrics-*` 不一致，生成的版本链接是已知死链，见 [[961-changelog-gate-no-write-perm]]）。
- **`-o <file>` 参数**（#961 新增）：脚本自己以 `encoding="utf-8"` + `newline="\n"` 写文件，不依赖 shell 重定向。生成 `CHANGELOG.md` 必须用 `-o` 而非 `python3 ... > CHANGELOG.md`——Windows PowerShell 5 的 `>` 默认产出 UTF-16LE + CRLF，会让字节级 `git diff` 检查必然失败。不传 `-o` 时行为不变（打印到 stdout），`release.yml` / `release-ctan-upload.yml` 两处既有调用点无需改动。

## 保护已有 Release

构建前和创建前都要确认远端 tag 仍指向触发工作流的提交，并检查该 tag 的所有发布（含草稿）。已有公测或正式发布时，若恰有一个 `.zip` 附件，名称为 `<module>-v<ver>-<提交 SHA 前缀>.zip`（前缀为 7～40 位），已上传且非空，则保留原发布并跳过创建。遇到草稿、附件不完整或不匹配时停止，交由维护者检查。

工作流不会删除或覆盖已有 Release。若确需重建，维护者须自行确认并处理已有发布，再重新运行工作流。

## 与 CTAN 打包入口的关系

release 自动化并不绕过包内 `l3build` 逻辑。真正的打包仍在目标目录调用 `l3build ctan`，所以：

- 共享行为仍由 `support/build-config.lua` 决定；
- 包级文档驱动、安装文件、测试目录和构建钩子仍由各自 `build.lua` 决定；
- release workflow 只是增加了 tag 触发、资产整理、说明生成和 GitHub Release 发布这层外包装。

因此，排查 release 构建失败时，先区分问题是在 workflow 编排层，还是已存在的 `l3build` / `build.lua` 打包链本身。

## 阶段二：`release-ctan-upload.yml` CTAN 投递

公测无误后，通过 GitHub UI 触发本工作流。**仅支持 `workflow_dispatch`**，无 push trigger；`if: github.repository == 'CTeX-org/ctex-kit'` fence 防 fork 上误跑。

### Inputs

| input | required | 默认 | 含义 |
|---|---|---|---|
| `tag` | yes | — | 已发布的 GH Release tag，如 `xeCJK-v3.10.0` |
| `uploader` | yes | — | CTAN 上传者真名（CTAN reviewer 回邮抬头） |
| `email` | yes | — | CTAN 上传者 email（reviewer 回邮地址） |
| `note` | no | `''` | CTAN 内部备注（≤4096 byte），写给 CTAN reviewer 看，如维护者变更说明。留空则不写 note 字段 |
| `dry_run` | yes | `true` | 默认 dry-run 防误发，真正上传前必须显式切 false |
| `announce` | yes | `true` | 是否生成 + 投递英文 announcement。minor changes（typo / 注释 / 小补丁）可设 `false` 跳过，节省 LLM 调用并避免 CTAN 邮件列表噪声 |

`announce=false` 时，`prepare-announcement` job 中所有 LLM 相关 step（Extract changes / Fetch prev announcement / Install Claude CLI / Generate announcement / Verify / Upload artifact）都用 `if: inputs.announce == true` 跳过；`upload-ctan` job 改由 `Create empty announcement.md` step 写一个空 `announcement.md` 占位。l3build `upload --file` 仍总是传 `announcement.md`（不分支），空文件被 l3build 读到空串、trim 后走 "Empty announcement: No ctan announcement will be made" 放行路径——这是因为 l3build 的 `file_contents()` 实现是 `assert(open(filename))`，文件不存在会直接抛错而非返回 nil，故必须写空文件而非让 step 缺失。

`note` 的字节上限校验在 workflow 内提前完成（见下文 `upload-ctan` job 的 `Validate note length` step），不必等 l3build POST 到 CTAN 服务端才报错。

### 权限控制（per-package environment gate）

只要对仓库有 write 权限的用户都能在 GH UI 触发 `workflow_dispatch`。为防止「任意 collaborator 把任意包发到 CTAN」，`upload-ctan` job 在 **`dry_run=false` 时**进 environment `ctan-release-<module>`（名字全小写，跟 l3build `module` 字段），由该 environment 配置的 required reviewers 在 GH UI 点 Approve 才放行。

- `dry_run=true` ⟹ 不进 environment，任意 collaborator 可跑测试
- `dry_run=false` ⟹ 进 environment，等 reviewer approve 后才实际上传到 CTAN

需先在 **Settings → Environments** 建好对应 environment（名缺失会让 job fail 在 "Environment not found"）：

| environment | 适用包 | required reviewers |
|---|---|---|
| `ctan-release-xecjk` | xeCJK | Liam0205、leo-liu、qinglee |
| `ctan-release-ctex`  | ctex   | Liam0205、leo-liu、qinglee、stone-zeng |
| `ctan-release-zhlineskip` | zhlineskip | RuixiZhang42、myhsia |
| `ctan-release-xpinyin` | xpinyin | Liam0205、qinglee |
| `ctan-release-zhmetrics-uptex` | zhmetrics-uptex | Liam0205、leo-liu（等待 5 分钟，允许自审） |
| `ctan-release-zhnumber` | zhnumber | Liam0205、qinglee（按 xpinyin 的配置建立） |

推荐 **wait timer 5 分钟** —— approve 后等 5 分钟才能启动，防止一时手快立即批准。其他包接入时按 `ctan-release-<lowercase-module>` 命名添加。

### Jobs

**Job `prepare-announcement`** —— 生成英文 announcement：

1. Checkout to `inputs.tag`（历史 ref，读取对应版本的 `.dtx` 或手写变更记录）。
2. Parse tag —— 复用 `release.yml` 中同样的 case 表（目前 `ctex` / `xeCJK` / `zhlineskip` / `xpinyin` / `zhnumber` / `zhmetrics-uptex` / `CJKpunct`）。
3. Fetch CTAN path —— `curl https://ctan.org/json/2.0/pkg/<module>` 拿 `.ctan.path`，这样 CTAN 重组结构时不必改 `build.lua`。
4. `zhmetrics-uptex` 按上文读取手写变更记录。其他包复用 `scripts/extract-changes.py`（与 `release.yml` 生成 GH Release body **共用同一脚本**）从 `.dtx` 抽出已清洗的 markdown bullet 列表，写 `release-notes.md`。提取前先 `sed` 剥离 `-rc<N>` / `-pre` / `-alpha` / `-beta` 后缀，让 RC tag 共享 base 版本的 `\changes` 条目。**两个 workflow 共用提取 + 命令清洗脚本是为了保证 CTAN announcement 与 GH Release body 的事实层字面一致**——曾出现 LLM 直接读 `\changes` 原文时凭空编造出 dtx 里不存在的条目的事故（zhlineskip-v1.0f，PR #928）。
5. Fetch prev CTAN announcement —— 从 CTAN API 拿上一版 announcement（若有）作为**风格 / 措辞参考**，不是事实源。
6. Call Claude via `anthropics/claude-code-action@v1` —— 把 `release-notes.md` 作为**唯一事实源**，要求 LLM **忠实翻译**为英文 announcement：一条中文 → 一条英文一一对应，严禁新增 / 合并 / 外推任何 release-notes.md 之外的事实，字数随条目数自适应（不强行凑长）。分 NEW FEATURES / BUG FIXES / BREAKING CHANGES / DEPRECATIONS，空类不留标题。LLM `Write` 到 `announcement.md`，用 `structured_output` 兜底校验。
7. Upload `announcement.md` 为 artifact（90 天保留）。

**Job `upload-ctan`**（needs prepare-announcement）：

1. 先恢复每周 TeX Live 缓存；未命中时装最小 TeX Live（只要 `l3build` + `luatex`，**不装字体 / Unihan / makeindex** —— 不重新打包）。
2. Download `announcement` artifact。
3. `gh release download <tag> --pattern '*.zip'` 拿 GH Release zip，改名为 `<dir>/<module>-ctan.zip`（l3build upload 期待的位置/名字）。
4. `Validate note length` —— 若提供了 `note`，用 `wc -c` 按 **byte** 数校验 ≤4096（bash `${#NOTE}` 在 `LANG=C.UTF-8` 下数的是字符数，中文会让校验偏宽，故必须按 byte 算）；超限直接 fail。note 经 env 传入而非 `${{ }}` 字符串插值，防 shell 元字符注入。
5. `cd <dir> && l3build upload --file ../announcement.md --email <email> [--dry-run] -- <ver>`。
   - `<ver>` 是 prepare-announcement 从 tag 解析出的版本号，作为位置参数覆盖 `uploadconfig.version`（`l3build-upload.lua` 用 `tagnames[1]`）。本 job 检出的是默认分支而不是 tag，`build.lua` 中的版本可能来自更新的 master；打 tag 与手动投递之间 master 若已升版，不显式传入就会把新版本号填进旧 tag 的投递表单（#1056 审查发现）。解析结果为空时直接失败。
   - `CTAN_UPLOADER` / `CTAN_EMAIL` / `CTAN_NOTE` 通过 env 注入，`support/build-config.lua` 的 `ctex_kit_uploadconfig()` 在 build.lua 加载时从 env 读。
   - `note` 走 `ctex_kit_env_or_nil("CTAN_NOTE")`：input 留空时 GH Actions 注入空串 `""`，该工具函数把 `nil` 和 `""` 一并视为未设置，从而跳过 `note` 字段（避免给 CTAN 提交空 note）。l3build CLI 不暴露 `--note`，仅认 `uploadconfig.note` / `note_file`，故只能走 env。
6. 非 dry-run + 上传成功 ⟹ `gh release edit <tag> --prerelease=false --latest` 改为正式版。
7. Step summary 输出包 / 版本 / CTAN path / 上传者 / mode / announcement（sent/skipped）/ note / 结果。

### 配置约束

共享的 CTAN 上传配置由 `support/ctan-upload.lua` 提供。使用 `support/build-config.lua` 的包通过它间接加载；`zhmetrics-uptex` 仅在 `upload` 目标加载上传配置，日常打包无需共享构建脚本。

- 各包 `build.lua` 须有 `uploadconfig = ctex_kit_uploadconfig{...}`（目前 `xeCJK` / `ctex` / `zhlineskip` / `xpinyin` / `zhnumber` / `zhmetrics-uptex` / `CJKpunct`）。xpinyin 的 `topic` 显式列出 `chinese` 与 CTAN 已登记的 `tagged-pdf-incompatible`，zhnumber 的 `topic` 显式列出 CTAN 已登记的 `numbers`、`tagged-pdf` 与 `chinese`，都与 CTAN 现有条目一致。
- 仓库 Secrets 须有 `ANTHROPIC_API_KEY`（已配）；可选 `ANTHROPIC_BASE_URL`、`PAT_TOKEN`。
- `uploader`/`email` 不写入 git —— workflow input 走 env，build.lua 通过 `os.getenv("CTAN_UPLOADER")` 读。
- 第一次发新包前，记得在 CTAN 网页填一次表（`update=false`）。本仓库当前 `uploadconfig.update=true`，即仅用于已存在的包发新版本。

### 本地手动运行（调试用）

`l3build upload --dry-run` 在 build.lua 所在目录跑，前置环境：

```bash
export CTAN_UPLOADER="Liam Huang"
export CTAN_EMAIL="liamhuang0205@gmail.com"
# 可选: 给 CTAN reviewer 的内部备注 (≤4096 byte), 不设则不写 note 字段
# export CTAN_NOTE="Maintainer changed from ... to ..."
# 把 GH Release 上下载的 zip 改名为 <module>-ctan.zip 放在包目录
cd xeCJK && l3build upload --dry-run --file ../announcement.md
```

### 失败模式

| 现象 | 原因 / 修复 |
|---|---|
| `Missing zip file '<module>-ctan.zip'` | 上一步 download/rename 没就位；检查 GH Release 有没有 `*.zip` asset |
| `CTAN API 没返回 .ctan.path` | 包名（`module`）错；或包还没在 CTAN 注册过（第一次发要手工填表） |
| LLM 生成的 announcement 为空 | claude-code-action 出错；看 `Generate English announcement` step 日志，必要时手填 `announcement.md` 再 re-run |
| `Name of uploader` 字段空 | `CTAN_UPLOADER` env 未透传；检查 `Run l3build upload` step env block |
| `CTAN note 超过 4096 byte 上限` | `note` input 过长；`Validate note length` step 提前 fail。缩短 note 后重新触发 workflow（注意中文按 byte 算，1 汉字 ≈ 3 byte） |


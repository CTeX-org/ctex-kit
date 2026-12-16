# 决策：#992 用 capture/register 统一命令边界恢复

## 背景

#491 及 #873/#880/#910/#931/#972 的修复分别为 hbox、math、verbatim、write 和 annotation 设计 save/replay、drain 或状态清空。它们能修精确场景，却没有统一观察命令的实际首尾输出类别；同一命令换成 CJK、混合内容或另一种源码空格组合时仍可能失败。#992 将语义改写为“命令包装与相同可见字符的直接输入边界等价”。

## 决策

PR #999 在基础 marker/glue 恢复链之上增加内部 capture/register 框架：

- capture 入口保存前一个由 xeCJK 写入的 marker、源码空格、词间空格、`\CJKecglue`、`\CJKglue`、`CJKspace` 与 `xCJKecglue` 状态，并清空普通恢复状态。
- interchar transition 运行时向所有活跃 capture 报告 `CJK` / `default`，分别记录实际首、尾类别；不从命令名或参数推断输出。
- capture 出口按入口前类别、实际首类别和源码空格重建左边界，再按实际末类别重放 marker 给普通右边界恢复链；重放 Default 类 marker 时同步外层列表当前的 `spacefactor`。
- 无可见输出时完整恢复入口状态。

注册按节点形状而非命令名称分五类：

| 策略 | 用途 |
| --- | --- |
| `box` | 命令结束只留下一个末尾 hbox |
| `wrapped-box` | 命令会直接输出多个节点，需要用透明盒子收集 |
| `stream` | 可见内容直接写入当前列表 |
| `transparent` | 锚点、write 等无可见输出命令 |
| `post-transparent` | 只能用 after hook 处理的零尺寸末尾盒子；以真实 marker 为证据移动 `marker` 或 `marker + 一枚 glue` |

`auto` 使用实际首尾；`default` 固定两端为 Default；`first-default` 只固定首端。前两层 capture register 预分配，更深层按需创建；`\sbox` 暂停观察并保存/恢复基础 marker 与 pending。ulem 使用 `stream-ulem`：framework 仍选择 glue，但通过 ulem 的外层、非装饰 skip 通道排出。原生 ulem 与 xeCJKfntef 线型命令嵌套时只有最外层启动 stream；`\UL@onin` 内层路径没有独立 end，重复 begin 会泄漏 capture 栈。注册表拒绝同一命令重复注册。

Boundary→Default 新增 `\@@_recover_ecglue_source_space:`。只有 `\g_@@_glue_check_pending_bool` 为 true 时才会调用它。它暂时移除自然宽度等于词间空格、finite 且带 shrink 的末尾 glue，并检查前一个节点是否是 xeCJK 写入的 CJK marker，使 Boundary→Default 与 Boundary→CJK 使用相同的源码空格处理方式。

## 实验性公开入口（#1010）

`\xeCJKsetup{experiment/boundary-register=...}` 允许专家用户直接把一个控制序列
交给上述五种注册策略。它是内部框架的受限入口，不是另一套恢复算法：`box`、
`wrapped-box`、`stream`、`transparent`、`post-transparent` 最终仍调用同一组
内部注册函数。前三种默认使用 `auto`；`box`／`wrapped-box` 还允许
`default`，`stream` 还允许 `default` 和 `first-default`；后两种不接受 `mode`。

用户声明全局收集，到导言区末尾、全部内建注册完成后统一应用；普通
`\AtBeginDocument` 代码执行完后再检查目标是否存在。接口只允许新增，不提供
反注册或覆盖。冲突判断同时查询通用注册表和专用适配器保留表，并在保存记录与
实际应用两个阶段各执行一次；否则导言区内后来加载的宏包，或 `\verb`、
`\Url@z`、ulem、listings 等不经过通用注册函数的专用入口，仍可能被错误叠加
普通命令 hook。完整生命周期和接口契约见
[[1010-boundary-register-public-api]]。

公开入口没有改变内部框架的机制边界。`auto` 只观察 capture 能看到的类别，不能
分析任意命令怎样消费参数；#1002 的行内公式支持来自各目标命令的参数适配器和
实际 math 节点确认，不是五种策略自动具备的能力。特殊扫描器也可能必须在真实
扫描入口直接适配，不能只给公开命令套一层通用 hook。

## 实现方式

- `\@@_boundary_emit_left:nnn` 用两份三元素 `\clist_if_in:nnTF` 表达“共享同一动作的语义类别集合”。这里不是逐值分派，改成 `\str_case:nn` 会复制分支或增加中间映射；函数又只在已注册命令的边界重建时执行，不在逐字符主路径，因此固定 O(3) 查找不是性能风险。
- per-layer csname 保持 `g_@@_boundary_capture_<depth>_<field>` 的显式拼写。相同字段要经过 new、clear、set、use、equality 和 box 等不同操作；当前抽 helper 需要建立多组变体并隐藏具体字段。只有未来继续增加每层状态时，才一起评估 record/helper 抽象。
- `\@@_boundary_register_makeboxes:` 包装本包最低支持内核 LaTeX2e 2026-06-01 中的内部 `\@imakebox [#1][#2]#3` 与 `\@iframebox [#1][#2]#3`，明确依赖该参数签名。`command-boundary01` 的 optional `\makebox` / `\framebox` 场景是该依赖的漂移检查；上游若改签名，补丁与测试必须同步。
- capture 入口先用 `\xeCJK_glue_to_skip:nN` 实际执行用户定义的 glue 并读入 skip 变量，随后 `\tl_gset:ce` 只序列化已求值的数值规格，不会 e-type 展开原始 `\CJKglue` / `\CJKecglue` 定义中的不可展开 token。
- `\@@_recover_ecglue_source_space_success:` 在当前调用关系中只会从 pending=true 的入口到达，但仍保留 `\bool_if:NT` 检查。这样以后增加调用点时，也不会在 pending 已失效后误清状态。命令边界上多做一次布尔检查没有可测的性能影响。
- `\@@_recover_ecglue_source_space_fallback:` 刻意不转入 `\@@_check_for_ecglue_aux:`。尚未移除候选 glue 时，它仍是末节点；移除后若验证失败，restore 又会把它原样还回。两种情况下，aux 都无法越过这枚 glue 取得下方 marker。未获验证的 glue 本身就是要保留的边界，只有 success 路径可替换为 `\CJKecglue`。
- source-space 检查在 `\unskip` 前把完整 `\lastskip` 数值快照保存到 skip 变量；restore 重放同一份 natural/stretch/shrink，不按当前 spacefactor 重新计算。TeX 不能恢复的是 glue 的源码来源，而不是它的数值规格。
- PR #1005 在 `\@@_boundary_replay_node:n` 重放 `default`、`default-space` 或 `normalspace` 时，把 `\g_@@_space_factor_int` 同步为当前外层 `\tex_spacefactor:D`。盒子内部末尾大写字母留下的 999 不会传播到外层列表，不能继续用于严格比较盒子外部以 1000 生成的源码空格。
- `\@@_boundary_post_transparent_relocate:` 先检查零尺寸盒子是否直接盖住 marker；未命中时只暂存至多一枚末尾 glue，再由 `\@@_boundary_pop_node:N` 检查其下方 marker。除 `math-space` 过期例外外，命中后按“盒子、marker、glue”重放；未命中按“glue、盒子”恢复原序。0pt glue 也必须保留，因为删除它会改变末节点类型和后续恢复证据。
- `\@@_boundary_replay_node:n` 对三种非 CJK marker 使用固定三元素 `\clist_if_in:nnT`。该函数只在已注册命令的 marker 重放处执行，不在逐字符热路径；改成重复的 `\str_case` 分支不会带来可测收益。

## 旧补丁的吸收与保留适配器

- #991 的 `\@setref` / `\real@setref` 改为 `auto` stream；一般 `\null` 由 post-transparent 处理。完整矩阵证明 command after hook 与 source-space pending 已能覆盖内核 `\fi` 后的用户空格，因此旧 wrapper、saved-node 与 replay 删除。
- hyperref annotation 使用 `auto` stream；末尾 math 在结束前报告 Default。入口 save/replay 与 `hyperref-default` marker 删除。
- 完整 `\Url@z` 使用 `default` stream；URL drain 删除。codedoc/doc meta 的参数 hbox 只保留内部排版语义，外侧使用 `default` stream；meta drain 删除。
- color/xcolor push/pop 与 l3color 后端使用 transparent，`\color@b@x` 使用 wrapped-box；颜色 saved marker、专用 pending 与 hlist/whatsit 回退删除。
- xeCJKfntef 与原生 ulem 使用 `stream-ulem`，其 group 入口和 `\ULon` 共用“仅最外层启动”协议；独立 under-symbol 使用同一 capture。fntef saved-last-node、颜色方向隔离和直接 pending 删除。外层 glue callback 只负责把 framework 已决定的 glue 放到装饰区间外。
- `\lstinline` 的分隔符和花括号入口使用 `auto` stream，并在共同 deinit 结束；listings 的 token rescan 逻辑继续独立处理 catcode 语义。
- `\verb` 的 language whatsit 主动 flush 保留，但只负责在 stream 结束前让节点实际进入列表；biblatex 仍须在 preamble 结束后注册最终 `\let` 目标；l3color/meta/listings/ulem 的薄 wrapper 仍须保持第三方签名或扫描时序。这些适配器不复制边界恢复算法。

## 机制边界

**排版语义优先于间距等价（#1091、#1114）。** 恢复间距不能改变用户内容的升降量、字号、断行能力或命令本身的执行行为。不要为了推断间距而用 `\lastbox` 取出用户已经排好的盒子：即使立刻放回，`\raise` 和 `\lower` 的位移也会丢失。这里只约束探测用户内容的做法，不禁止命令构造和排出自己管理的盒子。

线型命令保留已有的两层装饰中公式、颜色与普通文字混排的支持，不再主动扩展组合。三层及以上装饰中，公式与颜色、空盒子、全角标点等组合不保证与直接输入等距。原始盒子、显式间距和用户分组只维护常见写法，不按所有排列组合增加判断。已知差异按成因记入 [[../doc-gaps]]；这不意味着接受内容丢失或位置改变。

TeX 节点不记录 glue 的来源。已注册命令右侧如果有一枚显式 `\hskip`，而它的自然宽度和 shrink 与词间空格完全相同，恢复逻辑就无法把它和源码空格区分开。继续检查更多节点也无法找回已经丢失的来源信息。需要保留这枚显式 glue 时，可在前面加 `\kern0pt`，也可以改变自然宽度或去掉 shrink。

任意 whatsit 与任意 hbox 仍不能自动成为恢复证据。只有注册命令、已知定点 hook 和实际 marker 可参与恢复，避免重现 #803 的过度恢复。

**#1003 由 PR #1005 修复**：第一类失败中，末类别 marker 已正确识别为 Default，真正过期的是盒子内部大写字母留下的 `\g_@@_space_factor_int=999`；重放 marker 时同步外层真实 `\spacefactor=1000` 后，盒子外部的源码空格可按直接输入换成 `CJKecglue`。第二类失败的物理节点形状为“`CJK-space` marker + 7pt glue + 零尺寸 hbox”；post-transparent 只在已注册零尺寸盒子和一枚 glue 的范围内移动有 marker 证明的后缀，让既有恢复链自行决定替换或保留 glue。该能力不扫描第二枚 glue、普通 hbox 或 whatsit。

**Boundary→CJK 方向已补上相同的检查（#996，PR #1001，commit dd4c464e）**：`\@@_check_for_glue_skip:` 在 Boundary→CJK 方向也调用 `\@@_skip_if_interword:N`。只有待检查的 glue 为 finite、带 shrink，而且自然宽度等于词间空格时，才可能把它当作源码空格；其他显式 glue 不再被替换为 `CJKglue`。新增的 `\@@_glue_check_expire_stale:` 会在最外层恢复逻辑发现节点列表为空时清除过期 pending，因为空列表中不可能有相邻的 xeCJK marker；capture 活跃时不清除，以便 ulem 等 stream 把 pending 从内部盒子带到命令外的实际边界。这两处修改修复了 `\g_@@_glue_check_pending_bool` 越过 `\hbox` 或 `\setbox` 分组、误把下一个盒子中的显式 `\hskip` 当作源码词间空格的问题。回归测试 `boundary-crossbox01.lvt` 覆盖 issue MWE、`\kern0pt` 处理方法、同一盒子与不同盒子中的显式 glue，以及两个方向的源码空格处理。旧基线 `boundary-space02.tlg` 和 `fntef-space02.tlg` 的 20pt、40pt 是 pending 泄漏造成的错误输出；修复后的 23.33pt、43.33pt 才符合“显式 `\ ` 原样保留”的测试说明。如果显式 glue 与词间空格在节点列表中没有区别，TeX 仍无法判断来源；处理方法见 `llmdoc/architecture/xecjk-architecture.md`「右侧源码空格的机制边界」。

**rule 按 Default、行内公式按独立 `math` 类别重建边界（#998/#1002）**：rule 和公式都不触发 XeTeX interchar class 转换，但两者的源码空格语义不同。`\vrule` 继续由 `\@@_boundary_if_capture_box_visible:` 根据盒子尺寸和末节点类型按 Default 处理；行内公式则以直接 `$x$` 为 oracle，不能再降为普通西文字母。

公式适配器不展开任意宏。开头公式在 math-on 前报告首类别；正文尾部识别出的 `$`、`\)`、`\ensuremath{...}` 或相应外层分组一律只是语法候选。可见正文实际排完、包装尚未关闭时，适配器再检查当前列表末尾：只有真实 math 节点或 xeCJK 的 `math` marker 才能确认候选并发布 `math`。这项实际输出确认不能省略，因为未知宏不仅可能在可选参数、普通双参数或分隔参数之后消费最后的公式分组，还可能直接把 `$` 或 `\)` 当作分隔参数的终止符；这些记号没有进入实际输出时，宏仍可能只排出 CJK 内容。box/stream 结束时使用已经确认的正文末类别覆盖内部旧 marker；任意内部 math 节点本身不能证明可见正文以公式结束。内层 capture 重放的 marker 留在它实际输出的列表中，外层 capture 再逐层读取；因此 `\mbox{中\fbox{中$x$}}` 能取得正确末类别，而原语 `\setbox` 中没有输出到当前列表的公式不会直接污染外层。这里不使用全局 `\everymath`，也不扫描任意 hbox 的内部节点。

公式后有参数内源码空格时，普通 `stream` 使用 `math-space`：实际空格仍在外层列表，marker 前的两对零净宽 kern 保存它的伸长量和收缩量。边界补偿的自然宽度为 `CJKecglue` 自然宽度减入口普通词间距自然宽度，弹性部分再扣除实际 stream 空格已有的伸缩量。`box`、`wrapped-box` 和 `stream-ulem` 改用 `math-space-frozen`：内部空格不参与外层断行，外层完整保留 `CJKecglue` 的伸缩量，并把自然宽度差限制为不小于零，避免负 glue 把后续 CJK 拉进框线或装饰范围。两条路径都保留命令内部字体造成的空格自然宽度差，把它视为命令本身的固有宽度。

普通 `math-space` 的恢复以真实参数空格仍与 marker 物理相邻为前提。capture 入口保存 marker 前的实际 skip；transparent 结束时只在列表末尾仍是同值 glue 时重放 marker。颜色 special 或零尺寸 hbox 等不可见节点若已经插入二者之间，直接公式 oracle 也不会跨节点恢复间距，此时必须让 marker 过期，不能把补偿 glue 单独移到节点之后。

post-transparent 的零尺寸盒子前若还有一枚候选或显式 glue，探测会暂时取下它再读取 marker。读到 `math-space` 时必须先恢复该 glue、再恢复盒子，使 `\textnormal{$x$ }\hskip7pt\null` 保持“真实空格、7pt glue、`\null`”的直接 oracle 顺序；其他 marker 仍按 #1003 的“盒子、marker、glue”顺序后移。这个例外只保护 `math-space` 过期时的节点次序，不改变一般 post-transparent 恢复算法。

推断出的 Default 仍通过 `\@@_boundary_capture_report_first:n` 只补上外层尚未取得的 `first_tl`，不能直接覆盖所有外层 `last_tl`，否则 `\fcolorbox` 命令内部的辅助盒子会覆盖已经观察到的 CJK 末类别。宽、高、深均为零的盒子、只用于留白的盒子，以及末尾为 hlist(1) 或 glue(11) 的命令仍恢复进入命令前的状态；这覆盖 `\null`、空 `\mbox`、ctex 内核 `\[` 使用的空白 `\makebox`，以及 thuthesis 的 `\thu@pad`。`\mbox{\vrule...}` 仍按 Default 检查，公式包装的完整 oracle 和验证范围见 [[1002-inline-math-boundary-oracle]]。

## 未采用的方案

- **继续逐命令 save/replay/drain**：重复实现同一状态迁移，且不能系统覆盖输出类别、嵌套与四种源码空格。
- **按参数或命令名声明 CJK/Default**：引用、链接、盒子命令和 verbatim 都可能输出西文、CJK 或混合内容。
- **通用向后扫描任意节点**：会把无证据 whatsit/hbox 当成合法边界，也仍不能解决完全同构 glue 的来源歧义。
- **保留 #991 专用 wrapper**：最终矩阵证明 `\@setref` / `\real@setref` 的完整 stream 与通用 `\null`、source-space pending 可以共同覆盖四种源码空格；继续文本替换 `\null\fi` 只会留下第二套状态机。

## 验证与状态

`command-boundary01` 当前执行 1668 个绿色单元：100 组普通矩阵和第 28 行的直接公式 oracle 分别运行默认/可区分间距与 `xCJKecglue=false/true`，原先交给 #1002 的四个公式跳过已经改为实际断言；`CJKspace` 和分隔符扫描 `\verb` 保持独立。每个实际执行的候选单元都确认 capture/active/suspend 状态归零。覆盖范围包括五组原生 ulem 与 fntef 线型、符号命令双向嵌套、跨注册策略嵌套、math、数字、rule、空盒子，以及“已观察 CJK 前缀后接公式或 rule 后缀”的嵌套场景。`command-boundary-math01` 另执行 5504 次公式边界比较，并覆盖 box、wrapped-box、stream、stream-ulem、独立符号、整个正文的外层分组、CJK 前缀后接分组公式、参数内尾随源码空格、后接注册命令、显式 glue、嵌套命令和离线 `\setbox`；三类消费尾部分组的宏，以及分别把 `$`、`\)` 当作分隔参数终止符的两类宏，共同确认所有尾部语法候选都必须经过实际输出节点确认，尾随空格版本还在 box 与 ulem 中重复检查消费反例。`math02` 至 `04` 提供节点、加载顺序、移动参数、对齐和标准 `color` 路径证据；`math05` 进一步用带伸缩量的 glue、字体不同、嵌套 stream、嵌套 `\mbox`、ulem 和较窄且不带伸缩量的 glue，固定 `math-space` 与 `math-space-frozen` 的区别；五条 direct/box/wrapped-box/stream/stream-ulem 段落路径在自然宽度缩短 1pt 后 badness 均为 12，确认 2pt 外层收缩量确实参与段落装箱；颜色 special、零尺寸 hbox 和 `math-space + 7pt glue + \null` 三项分别留下 9／1／1 型末节点，候选相对同条件直接 oracle 的宽度差和 10pt 段宽、容差 100 下的段落高度差都为 0。`loading01` 同时跟踪两种 marker 及其 skip 和尺寸（dim）寄存器分配。#1010 新增的 `boundary-register-api01/02` 固定公开入口的行为、生命周期和诊断；#1017 增加 `fntef-actualtext01`，#1012 增加 `fntef-phase01` 后 xeCJK 标准回归为 113／113 通过（本决策写成时的数字；当前总数见 `build-and-test.md`）。`command-boundary02` 用 15 个 paragraph/node 测试覆盖普通命令的节点结构。`listings-color01` 另执行 20 个 braced/delimited direct-input 比较。

#992 的活表只代表已合并实现的状态。PR 未合并时，修复后的矩阵结果只能作为 PR 预览；合并后必须从合并提交复验再把红叉改成绿勾。

2026-07-21 从已合并的 `master` `10500b33` 扩展审计维度：每个普通命令单元分别在 `xCJKecglue=false` 和 `xCJKecglue=true` 下运行默认间距与 5pt/1pt 可区分间距。排除交由 #1002 处理的公式后，每种设置有 320 个单元；初次审计中 `false` 两轮均为 320／320 通过，`true` 分别为 318／320 和 312／320 通过，失败形成 #1003。PR #1005 合并为 `master` `8007e4df` 后，从该提交重新运行 core、links、verb、biblatex 共 16 个驱动，四种配置的普通命令均为 320／320 通过；#992 活表第 7、9、15 行及三张规范图片据此更新。稳定回归只固化绿色单元，不能把失败输出保存为通过基线。

第 28 行的行内公式以直接 `$x$` 为 oracle，不能与字母 `x` 比较。当前实现下，`xCJKecglue=false/true` 的四种源码空格都已一致；#1002 的四套外部矩阵也均为 272／272。#992 活表仍须等实现合并后从合并提交复验再更新。`xCJKecglue=<glue>` 等价于 `CJKecglue=<glue>, xCJKecglue=true`，只增加一个等价性回归，不复制第三套矩阵；`CJKspace` 保持独立。

用户报告 #995/#996/#998 的 A/B 复现（v3.10.3 发行版 vs PR #999 开发分支）已完成根因定位；#1000 是后续独立报告的 siunitx 边界丢失问题：

- **#995 已由 #999 框架顺带修复**。旧 `\set@color`/`\reset@color` 补丁曾在 `\settowidth` 等离线测量场景写 `\g_@@_last_node_tl` 并让旧 whatsit 猜测分支信任陈旧全局 tl，导致 `\settowidth{...}{甲\colorbox{yellow}{乙}}` 污染全局边界状态，使随后相同源码的 `\hbox{丙\special{audit} 丁}` 从 23.33pt 变为 20.0pt。capture/register 框架删除这两个机制（`\set@color`/`\reset@color` 改注册为 `transparent`）后 DELTA=0。回归测试 `xeCJK/testfiles/colorbox-measure01.lvt`：两组 direct-input oracle（含 `\special` whatsit 的盒子、纯文本盒子）在 `\settowidth`+`\colorbox` 测量前后逐次宽度比较（`\wd` 相等）。
- **#996 已由 PR #1001（commit dd4c464e）修复**：见上文“机制边界”一节 Boundary→CJK 方向对称校验。
- **#998 已由 PR #1001（commit aef70a1b）修复**：box/wrapped-box 的可见性后备能识别不触发 interchar 转换的 rule 和 math 节点；rule 继续按 Default 重建，公式的精确类别和源码空格语义随后由 #1002 的 `math` 类别补全。
- **#1000 已由 PR #1001（commit 7a8c939a）修复**：siunitx 的 `\unit`、`\qty` 和 `\num` 在 math 模式排版数字与单位，入口的 `\mathon` 会遮住左侧 CJK marker，情况与修复前的 `\eqref` 相同，因此注册为固定 Default 首尾的 `stream` capture（`\@@_boundary_register_siunitx:`）。v2 旧名 `\si`、`\SI` 是独立的顶层命令；注册前分别用 `\cs_if_exist:cT` 检查命令是否存在。`\ang` 会输出角度符号，目前还没有确定应与哪种直接输入比较，因此暂不注册。回归测试 `siunitx-ecglue01.lvt` 包含 9 组 `\BoundaryMatrix`，每组执行 4 种源码空格组合，共 36 个宽度比较，另检查 math 内嵌使用后的 capture 栈是否归零。
  - **#1092 更正（`f05ab3c7`，上一条保留为 #1000 时的历史记录）**：“注册为固定 Default 首尾”与“`\ang` 暂不注册”两处已不是当前实现。#1092 把同族 12 个命令（区间、列表、乘积、复数、`\duration`、`\ang`、`\SIrange`、`\SIlist`）也逐个注册，17 个命令全部改为 `auto` stream，并包装 `\siunitx_print_math:n`，在不处于数学模式时先报告 Default；v2 没有该函数则不包装。`\ang` 以首尾字符相同的文本（`30°`）为 oracle。改为 `auto` 的原因是输出首尾可配置成汉字，固定 Default 会在汉字一侧多补 `\CJKecglue`（第一版 `20b342c1` 因此被审查推翻）。当前设计见 `llmdoc/architecture/xecjk-architecture.md` 兼容补丁表，测试组成见 `llmdoc/reference/build-and-test.md`，过程见 `llmdoc/memory/reflections/1092-siunitx-range-auto-stream.md`。

四个问题均已发布确认评论；#996/#998/#1000 的 before/after 视觉对比存放在 gh-assets 固定提交 `fcff1eb3`，#995 的 MWE/截图存放在 `gh-assets:issues/995/`。#996、#998、#1000 在 #992 issue 活表上的行按既有惯例——PR #1001 未合并前只作预览，合并后须从合并提交复验再更新为已修复状态。PR #999 body 已加 `Closes #995`。

## 相关

- 架构：`llmdoc/architecture/xecjk-architecture.md`「边界恢复状态机」
- 测试：`llmdoc/reference/build-and-test.md`「xeCJK 命令边界矩阵」
- 被替代的前置决策：`llmdoc/memory/decisions/991-setref-null-marker-replay.md`
- 历史决策：`873-880-fixed-point-vs-default-narrowing.md`、`910-verb-drain-vs-drain-verb.md`、`931-biblatex-let-shadow.md`、`972-hyperref-end-annot-trusted-marker.md`
- Issues：#491、#991、#992、#995、#996、#998、#1000、#1003、#1092；PR #999、PR #1001、PR #1005

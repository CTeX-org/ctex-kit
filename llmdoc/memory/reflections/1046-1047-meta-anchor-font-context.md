---
name: 1046-1047-meta-anchor-font-context
description: '记录 #1046（l3doc \meta 左右 CJKecglue 不对称）与 #1047（hyperref 锚点前的异常间距）的机制事实与两类归因错误：「注册点的字体上下文是语义的一部分」，以及同一份文档里三次把观察到的现象推成未经验证的机制（先误判分派依据、再误判出口穷尽性、最后为包装失败编了一个隔离实验一测就倒的成因并据此放弃覆盖），均由盲审推翻；另含把既有测试全绿当成缺陷不存在证据、低位 box 寄存器被被测命令占用、本地 TeX Live 中途漂移等验证教训'
metadata:
  type: feedback
---

# 反思：#1046 / #1047 注册点的字体上下文，与四次被推翻的锚点机制陈述

## 任务

修 Issue #1046（l3doc + xeCJK 下 `\meta` 左右间距不对称）与 #1047（ctxdoc 手册里五角星前
的异常间距），两者都是 #1045「手册排版异常」的子问题。分析后确认它们同属一类：#992
capture/register 框架的**注册点**问题——不是策略选错，而是注册挂在了错误的层级（#1046）
或漏了一条实现路径（#1047）。

## 两个缺陷的机制

### #1046：capture 入口的字体决定了缓存的 glue 度量

`\@@_boundary_capture_begin:`（`xeCJK/xeCJK.dtx:5303`）在 capture **入口**处把
`\CJKecglue` 排入临时盒子并读成 skip 数值（`xeCJK.dtx:5333`），缓存的度量因此取决于
capture 开始时生效的字体。

l3doc 的 `\meta` 是 `\texttt{ \__codedoc_meta:n {#1} }`（`l3doc.cls:542-543`）。旧实现把
stream capture 包在**内层** `\__codedoc_meta:n`，capture 于是落在 `\texttt` 已切到等宽字体
之后：左边界重放等宽字体的 `\CJKecglue`（lm 下 5.25pt，**不可伸缩**），右边界在 capture
结束、字体恢复后求值，得到正文字体的 3.33pt plus 1.665 minus 1.11。两侧同源不同值。

修法：capture 上移到公开 `\meta`，用 `\@@_boundary_register_stream:nn { meta } { default }`
（与 `\eqref` 同一模式）；内层只保留 `\hbox:n` 参数包装（#920 的目标）。`meta` 相应从专用
适配器保留表移出、改由通用注册表接管：保留表的语义是「必须直接重定义内部排版入口、不能用
LaTeX 通用命令 hook 的命令」（`xeCJK.dtx:6172` 附近的注释），而 `\meta` 现在走的正是通用
hook（`cmd/meta/before|after`），留在保留表里会与该表的定义矛盾；#1010 的用户接口冲突检查
查的是两表并集，所以只落在通用表里也不会让用户注册绕过。
`\Arg`／`\marg`／`\oarg`／`\parg` 不需要这层 capture（它们在内层两侧各排出等宽的
`{`、`[`、`(` 实字符，本身就构成正常的 CJK→Default 边界，去掉内层 capture 前后宽度与可见
排版结果完全相同，节点列表上少了一对零效果的 `default` marker kern），但仍留在保留表里，防止用户接口把通用 hook 叠到共享的内部实现上。

### #1047：锚点有多个出口，按调用点区分

hyperref 的行内锚点有多个出口。**已覆盖**三处，各注册一次 `transparent`：

1. 驱动层 `\hyper@anchor`（`hxetex.def:291`）：承接经 `\hyper@@anchor`
   （`hyperref.sty:5134`）进来的锚点，直接排出**裸的** `pdf:dest` whatsit。
   `\hypertarget` 的两个分支最终都走这里——`\@hyper@@anchor`（`hyperref.sty:5135`）
   在 `\ifHy@activeanchor` 为假时统一调用 `\hyper@anchor`。
2. `\Hy@raisedlink`（`hyperref.sty:2104`）：承接需要抬升的锚点——无编号标题（含目录、
   参考文献等自动生成的无编号标题）、caption、公式编号、脚注、`\bibitem`；目录**条目**
   不走这条路——以及下游手工包裹的写法，例如 ctxdoc 的 `\exptarget`（`ctxdoc.cls:193`）定义为
   `\Hy@raisedlink{\hypertarget{expstar}{}}`。它排出 `\penalty\@M` 加 `\smash` 后的
   `hbox(0+0)x0`，用来盛放 `pdf:dest` special。

3. `\__hyp_target_raise:n`（`hyperref.sty:6458`）：`\phantomsection` 与 `\MakeLinkTarget`
   走它，编号标题的锚点也经过它。它排出同构的 `\penalty\@M` 加 `\smash` 抬升盒子，不经过
   `\Hy@raisedlink`。它不接受通用命令 hook，用带花括号转发参数的 transparent 包装变体覆盖。

**这一节的机制陈述前后写错了四次**，详见下文「四次把观察到的现象推成未经验证的机制」。

两处的不可见节点都隔在 xeCJK 的 marker 与后续字符之间，使 Boundary→{Default,CJK} 的
marker 探测失败，锚点右侧的 `\CJKecglue` 丢失。

## 机制教训（可提升为稳定规则）

### 注册点的字体上下文是语义的一部分（新规则）

框架文档到目前为止只回答两个问题：注册哪个命令、选哪种策略。它没有回答**在哪一层注册**。
而 capture 入口会现场求值 `\CJKecglue`／`\CJKglue`／`\xeCJK_space_glue:` 三个与字体相关的
量，所以把 hook 挂在字体切换命令的内侧还是外侧，输出不同：内侧得到切换后的度量，而右边界
在 capture 结束、字体已恢复时求值，两侧必然不一致。

这条不限于 `\meta`。判据是：**若被注册命令的定义体里包含字体切换（`\texttt`、`\itshape`、
`\small` 等），capture 必须包在最外层字体切换之外**，否则左右边界会用两套度量。挂在内层的
写法在纯西文和纯 CJK 文档里都看不出问题——只有边界两侧都出现时才暴露。

这条应进 `architecture/xecjk-architecture.md` 的 capture/register 一节，并在
`experiment/boundary-register` 的手册里给用户一句对应提醒（用户注册自己的命令时同样会遇到这个问题）。

### 策略选择要按实际节点次序，不能只看「有没有可见输出」（新规则，补充 #992 五策略的选择判据）

自动分析建议 #1047「注册为 transparent 或 post-transparent 其一」。实测 `post-transparent`
**无效**：它是 after-only 变体，只在命令结束后搬移末尾零尺寸盒子下方的 marker 与候选 glue，
要求 marker 与那个盒子**相邻**。而 `\Hy@raisedlink` 在盒子**之前**还排出 `\penalty`，相邻
条件不成立。`transparent` 在入口就取走 marker 与可选源码空格、节点排完再原样恢复，两种
节点次序都覆盖。

判据不是「命令有无可见输出」（两者都无），而是「命令排出的不可见节点序列长什么样、marker
与末尾盒子是否相邻」。

### 四次把观察到的现象推成未经验证的机制（本次第二至第五个归因错误）

同一类节点有多个出口，是真的：hyperref 的行内锚点要分别注册，只注册一处其余仍缺间距。
各组判别力实测互不重叠——去掉 `\Hy@raisedlink` 注册只有 TEST 1、TEST 2 退化
（41.66002 → 38.33002），去掉 `\hyper@anchor` 注册只有 TEST 3、TEST 4、TEST 5 各少一枚
3.33pt，去掉第三处包装只有 TEST 8、TEST 9 退化。

**但我据此推断出的分派依据是错的。** 我写成「非空目标走 `\Hy@raisedlink`、空目标走
`\hyper@anchor`」，理由是「Issue 的 MWE 用 `\exptarget`（带 `\Hy@raisedlink`）而我另测的
裸 `\hypertarget{t}{}` 需要第二个注册」。盲审用计数器包装两个命令实测后推翻了它：空目标、
CJK 目标、西文目标、数字目标四种 `\hypertarget` 形式的 `\Hy@raisedlink` 调用次数**均为
0**——`\hypertarget` 的两个分支都经 `\hyper@@anchor` 落到 `\hyper@anchor`
（`\@hyper@@anchor` 在 `\ifHy@activeanchor` 为假时统一调用它），`\Hy@raisedlink` 根本不在
这条链上。`\Hy@raisedlink` 的真实来源是另一批调用点：目录、脚注，以及 ctxdoc 的
`\exptarget` 那种手工包裹。我自己用 `\Hy@raisedlink{\hypertarget{...}{}}` 写测试的
`\TestTarget`，复刻的正是 ctxdoc 的手工包裹，却把它当成了「非空目标的 `\hypertarget` 分派
结果」。

**然后我在修正稿里又犯了一次同类错误。** 改对分派依据之后，我把结论写成「hyperref 的行内
锚点有两个出口」，并把「两个」这个数字写进架构文档的小节标题、兼容矩阵、决策文档与
lessons-learned。第二轮盲审用**同一个手段**推翻了它：`\phantomsection` 使
`\__hyp_target_raise:n`（`hyperref.sty:6458`）计数 +1，而 `\Hy@raisedlink` 与
`\hyper@anchor` 均为 0；实测 `带有 \phantomsection$\star$ 标` 仍是 38.33002pt，对 oracle
41.66002pt 缺同一枚 `\CJKecglue`。也就是说我第一次把「两处都必要」误读成「按某条件分派」，
第二次又把它误读成「只有这两处」。

**然后我第三次犯了同一类错误。** 我试着补注册第三个出口，两条路看起来都不通：
`\__hyp_target_raise:n` 是 expl3 私有函数，LaTeX hook 机制明确拒绝
（`Generic hooks cannot be added to ...`）；改用现成的
`\@@_boundary_wrap_transparent_onearg:NN` 后，实测把 `\spacefactor` 赋值写进了 `pdf:dest`
名字、把锚点名 `section*.1` 排成可见文本，盒子宽度由 41.66002pt 变成 84.49002pt。我把这个故障
归因为「begin 钩子里的 `\Hy@SaveSpaceFactor` 赋值被卷进了参数展开」，据此判定「需要单独
设计适配器」，回退并把缺口写成已接受限制（TEST 7 断言「缺口仍然存在」）。

第三轮盲审用**隔离实验**推翻了这个成因，三个独立证据：

1. `\@@_boundary_hmode_transparent_begin:` 的函数体里**根本没有** `\spacefactor` 赋值——
   只有 `\int_compare:nNnTF`、`\seq_gpush:Nn`、`\@@_boundary_capture_begin:` 与
   `\tl_gset:cn`。被写进 `pdf:dest` 名字的那个赋值来自 hyperref 自己的
   `\Hy@SaveSpaceFactor`。
2. 保留同一对 begin/end、只把参数写成 `#1 {##1}` 而非 `#1 ##1`，故障完全消失（41.66002pt）。
3. 反过来，**完全不挂任何 xeCJK 钩子**、仅做无花括号透传，同样复现故障（81.16002pt）。

真正的原因是参数转发丢了花括号：`\__hyp_target_raise:n` 会把参数再次用作 `\hbox:n` 的
内容，分组消失后紧随其后的 `\Hy@SaveSpaceFactor` 被吸进 `\hyper@anchorstart` 的参数。
于是新增 `\@@_boundary_wrap_transparent_onearg_braced:NN`（与既有变体唯一区别就是那对
花括号），第三个出口正常覆盖，`\phantomsection` 回到 41.66002pt。原先断言「缺口仍在」的
那一项改成了正向断言（最终编号为 TEST 8、TEST 9）。

**这一次错得最重**：前两次是把事实之间的联系说错，这一次是为一个真实故障编了一个成因，
并据此放弃了一个本可立刻关闭的缺口——错误的机制解释直接改变了技术决策，而不只是文档措辞。

**然后是第四次。** 覆盖第三个出口之后，我写下「三个出口全部注册」，并把这个数字写进 dtx
实现注释、CHANGELOG、架构文档、决策文档、`index.md` 与测试注释。第四轮全范围复核用同一支
计数器探针推翻了它：`\pdfbookmark` 直接写 `\hyper@anchorstart{...}\hyper@anchorend`，四个
候选函数里只有 `\hyper@anchorstart` 计数为 1，`\pdfbookmark` 右侧仍缺 3.33pt
（38.33002pt 对 oracle 41.66002pt）。同类裸调用在 hyperref 与各驱动里还有若干处。

我试了两种顺手的补法，都不行：注册 `\@pdfm@dest`（`\hyper@anchor` 与 `\hyper@anchorstart`
的共同下游）让盒子宽度涨到 166.49002pt 并报出十余处错误，因为它的参数含待展开内容；注册
`\hyper@anchorstart` 本身不报错，但也不生效——`\pdfbookmark` 仍 38.33002pt，而已覆盖的
三处不受影响。为什么 transparent 在这个入口上无效尚未查明。

于是按「已知未覆盖」处理：TEST 10 断言缺口仍在，另立议题跟踪。**更重要的是改掉写法本身**
——文档从此只维护「已覆盖」与「已知未覆盖」两份清单，不再给出出口总数。理由很直接：这个
总数连错四次，而清单里的每一条都能被单条探针核查，总数不能。要给上游包的内部出口计数，
需要的是穷举式审计（grep 全部 `\hyper@anchorstart`／`\@pdfm@dest` 调用点并逐一实测），
不是从「修好了报告的现象」倒推。

**教训**：「A 缺了会坏、B 缺了也会坏」只证明「A 和 B 都在路径上」。它既不证明「按某个条件
在 A 与 B 之间分派」，也不证明「只有 A 和 B」；而观察到一个故障也不证明你对成因的解释。
这些是彼此独立的命题：

- 分派依据是关于控制流的命题，探针是给候选函数各加计数器；
- 穷尽性是关于「还有没有下一个」的命题，需要能说明用什么手段排除了它——我两次都没有做
  这一步，只是从「报告的现象消失了」倒推；
- 成因是关于「去掉这个因素故障还在不在」的命题，探针是隔离实验。我把包装失败归因给
  xeCJK 的钩子，而只要「不挂钩子也复现」一条就能推翻——一次编译的成本。

这与 #1043 确立的「事实、原因、后果是三个独立命题，各自都要单独验证」同源，本次多出两层：
**事实之间的联系、以及事实的穷尽性，也各自是需要验证的命题**。判据仍然是读分派函数的分支
并实测，而不是看公开命令的参数形式或「注册之后好了」。这也与 #1037「根因是代码事实，写成
可 grep 的模式穷举全部出现位置」同源——那次穷举的是「同一件事在代码里做了几遍」，这次要
穷举的是「同一类节点有几个出口」，而我恰恰跳过了穷举。

写「全部」「两个」「只有」这类词之前，先自问：我用什么手段排除了下一种可能？一条
`\newcount` 探针的成本，远低于把错误数字写进六处文档再逐处更正两轮。

## 验证与探针教训

### 既有测试全绿不构成「缺陷不存在」的证据（本次最严重的判断错误）

#1046 的自动 issue 分析结论是：「未发现左右使用不同间距的代码路径，截图中的不对称更像是
数学尖括号、斜体字形边界及字体变化造成的视觉差异」，并跑了既有的
`codedoc-meta-ecglue01.lvt` 全绿作为支持。

这条结论把一个可 grep 的代码事实归因成了视觉错觉。而它引用的证据是空的：那个测试自己
`\cs_new_protected:Npn \__codedoc_meta:n` 模拟内层函数，**没有 `\texttt` 外层**
（`codedoc-meta-ecglue01.lvt:13,33,69`），而 `\texttt` 正是本缺陷的必要条件——它对这个缺陷
没有判别力。维护者当时的判断（「这个听起来是在推脱责任」）是对的。

**教训**：把「既有测试全绿」当作「缺陷不存在」的证据之前，必须先核对那些测试的**构造**是否
真的覆盖了报告的场景。这里的核对成本极低：打开 `.lvt` 看它有没有 `\texttt`。更一般地，
「未发现代码路径」这种否定性结论，需要说明搜索的是什么模式、以及为什么该模式能穷尽；否则
它只是「我没找到」，不是「不存在」。

这与 #1038「既有 `tabular01` 因每行 `\\` 前有空格而没有判别力」是同一条规则第二次出现：
**测试模拟被测对象时，简化掉的那一层可能正是缺陷所在**。#1038 简化掉的是空白，这次简化掉
的是外层字体切换命令。

### 测试用低位 box 寄存器会被被测命令自己占用（新规则）

`l3doc` 的 `\meta` 内部经 `\ensuremath` 排尖括号，会用掉 `\box10`、`\box11` 等低位 scratch
寄存器。我最初用 `\setbox10`／`\setbox11` 存测量结果，读到 `0.0pt` 和被污染的
`108.87561pt`，一度以为是实现缺陷。改用 `\newbox` 具名寄存器后读数正确。

这与 #1029「每项测试用独立的盒子／寄存器」是同一类，但成因不同：那次是自己的用例之间互相
覆盖，这次是**被测命令**覆盖了测试的寄存器。所以规则要加强为：测量类用例一律用 `\newbox`
具名寄存器，不要用 `\setbox0`--`\setbox15`——被测命令用掉哪个 scratch 寄存器不在你的控制
范围内，而失败表现是一个看起来像实现缺陷的错误读数。

### 字体预热的触发点包括「被测命令自己切换字形」（已有规则的补充）

`lessons-learned.md` 已有「字体度量回归要隔离 shaping 与首次初始化」（预热所有 lazy
family）。本次是再次印证，但新增一个具体触发点：`\meta` 的参数用 `\meta@font@select`
（`\itshape`）排版，CJK 斜体还要经过自动伪斜。不预热时 `左\meta{中文}右` 实测在
54.4378 / 76.23781 / 135.92561 之间跳。

**要预热的不只是测试正文显式用到的字体，还有被测命令自己会切换到的字形。** 判断方法是读
被测命令的定义体，把它切换的每一种字形都在 `\START` 前排一遍。

### `l3build` 只编译一遍，`\ref` 排出的是 `??`（新规则）

我最初用 `\hbox{参见 \ref{sec} 节}` 对比 `\hbox{参见 1 节}`，差 5.86pt，误以为是 `\ref`
路径也受影响。实际是首轮 `.aux` 未就绪，`\ref` 排出两字符的 `??`，宽度与最终编号不同。
改用 `\hyperref[...]{1}` 直接给出链接文字，绕开 `.aux` 依赖。

**规则**：`.lvt` 里不要用依赖 `.aux` 的量（`\ref`、`\pageref`、`\cite`、`\nameref`）做
宽度比较——它们在单遍编译里取到的是占位符。需要测「引用命令周围的间距」时，用不依赖
`.aux` 的等价入口（`\hyperref[...]{显式文字}`）。

### 本地环境中途漂移：判断「测试失败是否由本次改动引起」的可靠方法

会话进行中 TeX Live 正在更新，11 项既有测试失败与本次改动无关：`xelatex.fmt` 在我某次运行
后 32 秒被重建；`l3kernel` 已到 79868 而 `l3backend` 停在 78544，而 expl3 2026-07-20 把
后端接口从 `\__color_backend_select_<model>:n` 改成了 `:nN`，本地 l3backend 只有 `:n` 版本，
`\use:c` 找不到就把颜色参数当文本排了出来（`\special{pdf:bc [1.0 0.0 0.0]}` 变成可见的
`1.0 0.0 0.0` 文本）。

我用 `git stash` 切到 master 跑同一组测试、逐字节 `diff` 两边的 `.diff` 文件，确认全部
IDENTICAL，才排除嫌疑。

**规则**：判断一批测试失败是否由本次改动引起，可靠方法是**在同一环境下跑 master 并逐字节
比对 diff 文件**，而不是看 diff 内容像不像自己改的地方——颜色 special 变成可见文本，看起来
就很像间距类改动的后果。另外：**`tlmgr update` 报 "no updates available" 不等于本地各包
之间自洽**，TLnet 上游包之间也可能处于不一致状态（这里是 l3kernel 与 l3backend 差了
一千余个 revision）。

## 实现过程中被拒绝和走偏的两次尝试

### 公开实验性接口正确拒绝了注册，反而确认了内部修复的必要性

我先试 `\xeCJKsetup{experiment/boundary-register={command=\meta,strategy=stream,mode=default}}`，
被冲突检查以 `The command '\meta' already has an xeCJK boundary` 拒绝——`\meta` 当时在专用
适配器保留表里。这说明两件事：#1010 的双表并集检查按设计工作；这类问题**必须在 xeCJK 内部
改注册点**，不能让下游（ctxdoc）自己注册绕过。

值得记的是这次「被拒绝」是有信息量的诊断结果，而不是障碍：它直接告诉我该命令已被专用适配器
接管，修复要落在那张表上（把 `meta` 从保留表移出、改由通用注册表接管），而不是在外面叠一层。

### 想手写 `\cs_gset_protected:Npn \meta` 保存并重定义公开命令

一度想保存 `\meta` 再重定义。这会破坏 `\DeclareDocumentCommand` 的参数语义，还要另起一个
内部保存名。改用框架既有的 `\@@_boundary_register_stream:nn`（走 `cmd/meta/before|after`
通用 hook）后干净得多。

**教训**：框架已经提供注册函数时，不要手写 hook 或重定义公开命令。这与 #1029 的判据互为
两面——#1029 是「命令本体即赋值语句时通用 hook 不适用，要用专用适配器」，这次是「命令是
普通排版命令时不要绕过通用注册函数」。判据仍然是命令本体做什么，而不是修哪个包更方便。

## 元教训：我批评了自动分析的归因错误，然后连着犯了四次同类错误

本次反思一开始就把「自动 issue 分析把可 grep 的代码事实归因成视觉错觉」列为最严重的判断
错误，还写下「否定性结论要说明搜索了什么模式、为什么能穷尽」这条规则。然后：

1. 我在同一份文档里写下「非空目标的 `\hypertarget` 走 `\Hy@raisedlink`、空目标走
   `\hyper@anchor`」——未经实测的机制解释，写进了架构文档和跨任务规则，由盲审一次计数器
   探针推翻。
2. 改对之后我又写下「行内锚点有两个出口」——同样未经实测的穷尽性断言，同样写进架构文档
   小节标题、兼容矩阵和跨任务规则，被第二轮盲审用**同一个手段**推翻（`\phantomsection`
   走未覆盖的 `\__hyp_target_raise:n`）。
3. 承认第三个出口之后，我又为「它套不上现成包装」编了一个成因（begin 钩子的赋值被卷进
   参数展开），并据此放弃覆盖、把缺口写成已接受限制。第三轮盲审的隔离实验推翻了它：那个
   钩子体内没有该赋值，不挂钩子也复现，改成花括号转发即修复。**这次错误改变了技术决策**，
   不只是措辞。

五次错误的结构完全一致：**手里有一个真实现象，为它编了一个听起来合理的解释，没有为那个
解释单独设计探针。**

| | 现象（真） | 编的解释（假） |
| --- | --- | --- |
| 自动分析 | 既有测试全绿 | 所以不对称是视觉差异 |
| 我，第一次 | 两处注册都必要 | 所以按目标是否为空分派 |
| 我，第二次 | 注册两处后现象消失 | 所以只有两个出口 |
| 我，第三次 | 套现成包装后锚点名被排出 | 所以是 begin 钩子的赋值被卷进参数，需要新适配器 |
| 我，第四次 | 覆盖三处后 issue 的现象全消失 | 所以出口只有三个 |

可推广的部分：

- 修复奏效、判别力互不重叠、报告的现象消失，都只是**现象**。把现象叙述成机制时，那句机制
  陈述是需要独立证据的新命题。#1043 已确立「事实、原因、后果是三个独立命题」，本次说明还有
  两层：**「事实之间的联系」与「事实的穷尽性」也各自是独立命题**。
- 探针成本往往极低。两次都只需给候选函数各包一个 `\newcount` 计数器，一次编译即可定论；
  成本远低于把错误写进四到六份文档、再由盲审发现并逐处更正两轮。**写下「A 走这条、B 走
  那条」或「只有两个」之前，先问「我实测过吗、我排除过下一种吗」。**
- 我在多份文档里重复了这些陈述，其中 `architecture` 与 `lessons-learned` 还把它们提升成了
  跨任务判据。**重复陈述不增加可信度，只增加错误的传播面**；提升为通用规则前，应当对该规则
  本身再要一次证据。第二次错误尤其说明：**刚刚被纠正过的段落，是最容易再次出错的地方**——
  修正时注意力全在「上一句错在哪」，新写的那一句反而没走同样的验证流程。
- 第二轮盲审还发现「`\Hy@raisedlink` 承接目录条目」也是错的（`\contentsline` 走
  `\hyper@linkstart`，计数为 0；`\tableofcontents` 那一次来自目录标题这个无编号标题锚点）。
  同一类型：`\tableofcontents` 附近确实触发了一次，我把它归到了错误的构件上。
- 盲审的价值正在这里：它不接受我的叙述，直接去读 `\@hyper@@anchor` 与 `\contentsline` 的
  分支并动手实测。两轮各抓出一个我自己复核时漏掉的机制错误，这是「独立审查须在无父上下文
  的新会话中进行」这条流程规则的具体回报。

## Promotion Candidates

按落点分三档。

**应进稳定文档（`architecture/xecjk-architecture.md` 与 `experiment/boundary-register`
手册）：**

- **注册点的字体上下文是语义的一部分。** capture 入口现场求值三个字体相关的 glue，注册
  必须包在被注册命令最外层字体切换之外；挂在内侧会让左右边界用两套度量。
- **策略选择按实际节点次序，不只看有无可见输出。** `post-transparent` 是 after-only 变体，
  要求 marker 与末尾零尺寸盒子相邻；命令在盒子前还排 `\penalty` 时不成立，须用
  `transparent`。
- **同一类节点可能有多个出口，判据是读分派函数的分支并用计数器实测。** hyperref 的行内
  锚点已覆盖三处：`\hyper@anchor`（承接全部 `\hypertarget`）、`\Hy@raisedlink`（无编号
  标题、caption、公式编号、脚注、`\bibitem` 与下游手工包裹）、`\__hyp_target_raise:n`
  （`\phantomsection`、`\MakeLinkTarget`、编号标题）；`\hyper@anchorstart` 的裸调用
  （`\pdfbookmark`）为已知未覆盖。「A 缺了会坏、B 缺了也会坏」只证明这些处都在路径上，
  既不能推出按什么条件分派、也不能推出只有这些处——各需单独探针。**反复出错的穷尽性
  断言应改为维护「已覆盖／已知未覆盖」两份清单，不写总数。**

**应进 `reference/build-and-test.md`（测试设计约束）：**

- **测量类 `.lvt` 一律用 `\newbox` 具名寄存器**，不要用 `\setbox0`--`\setbox15`：被测命令
  会占用低位 scratch 寄存器，失败表现是一个看起来像实现缺陷的错误读数。
- **`.lvt` 不要用依赖 `.aux` 的量做宽度比较**（`l3build` 只编译一遍，`\ref` 排出 `??`）。
- **字体预热要覆盖被测命令自己切换到的字形**，不只是测试正文显式用到的字体。
- **判断测试失败是否由本次改动引起，在同一环境跑 master 并逐字节比对 diff 文件**；
  `tlmgr` 报无更新不等于本地各包自洽。

**应进 `memory/lessons-learned.md`（跨任务判断规则）：**

- **既有测试全绿只说明「测试覆盖的场景没问题」。** 把它当作「缺陷不存在」的证据之前，必须
  核对测试构造是否真的覆盖了报告的场景——尤其当测试用简化替身模拟被测对象时，简化掉的那
  一层可能正是缺陷所在（#1038 简化掉空白，#1046 简化掉外层 `\texttt`）。
- **「未发现相关代码路径」这类否定性结论要说明搜索了什么模式、为什么该模式能穷尽**，否则
  它只是「我没找到」。把代码事实归因成视觉错觉是这条失效的典型后果。
- **联系、穷尽性、成因都是独立于现象的命题。** 「A 缺了会坏、B 缺了也会坏」既不证明「按某
  条件在 A 与 B 之间分派」，也不证明「只有 A 和 B」；观察到一个故障也不证明你对成因的解释。
  控制流用计数器，穷尽性要说明如何排除下一种，成因用隔离实验（去掉你认定的因素，看故障
  是否仍在）。写「全部」「只有」「因为 X 所以坏」之前先问「我实测过吗」，尤其在准备把它
  提升为跨任务判据、或据它放弃一项修复时。
- **某类断言反复出错时，换掉断言的形式，而不只是修正它的内容。** 前三次我都是「改对这一句」
  然后继续写下一个同类断言，于是错了第四次。第四次改的是写法：不写总数，只维护「已覆盖」
  与「已知未覆盖」两份清单。清单的每一条对应一次可重跑的探针，总数不对应任何单次实验——
  它只能由穷举审计支撑，而我从来没做过那个审计。**当同一形式的错误出现第三次，要问的不是
  「这次怎么写对」，而是「这种句式我有没有能力保证它对」。**
- **「实测过」要说清实测的是什么，并检查探针本身够不够用。** 我写过「去掉内层 capture 前后
  节点列表完全相同（实测）」，而当时做的是宽度比对。补做 `\showbox` 比对时我又用了不足的
  探针（单入口 + 含 `\meta` 的预热行），得到「无差异」并把它写进五处；换成同一 `\hbox` 里
  放两个入口（`\Arg` 加 `\oarg`）就看到 base 每入口多一对 `default` marker kern。宽度确实
  不变，但断言得改成「宽度与可见排版结果相同；节点列表少一对零效果 marker kern」。标注
  「实测」反而让错误结论更容易被当成已验证。

**留在本反思即可**：两次被拒绝／走偏的尝试记录，以及 l3kernel/l3backend 版本错配的具体
症状（时效性内容）。

## Follow-up

- recorder 同步 `architecture/xecjk-architecture.md`：capture/register 一节增加「注册点的
  层级与字体上下文」，并把 `post-transparent` 的相邻性前置条件写进策略选择判据；`meta` 从
  保留表移到通用注册表这一变化也要在双表并集不变量的描述里体现。
- recorder 同步 `reference/build-and-test.md`：登记
  `codedoc-meta-symmetry01.lvt/.tlg`（9 个 `\TEST` 块共 12 项断言）与
  `hyperref-anchor-ecglue01.lvt/.tlg`（12 项断言），xeCJK 标准回归总数从 120 增至 122；
  并记录既有 `codedoc-meta-ecglue01` 对 #1046 没有判别力这一事实，避免后来者以为已覆盖。
- `experiment/boundary-register` 的用户手册补一句：注册自己的命令时，若命令定义体里有字体
  切换，hook 要挂在最外层。这与 #1029 已补的「命令本体即赋值语句」提醒同属「哪些命令模式
  需要特殊处理」清单。
- #1045 下还有其他手册排版异常子问题，排查时先按本次的两条判据过一遍：注册点是否在字体
  切换外侧、该命令是否还有别的实现出口。

## 相关

- Issue：#1046、#1047；父 issue #1045（手册排版异常）。
- 实现：`xeCJK/xeCJK.dtx` 中 `\@@_boundary_register_stream:nn { meta } { default }`
  （替代内层 `\__codedoc_meta:n` 上的 inline stream）、
  `\@@_boundary_register_transparent:n { Hy@raisedlink }` 与
  `\@@_boundary_register_transparent:n { hyper@anchor }`（后者带 `\cs_if_exist:NT` 守卫，
  因为它由驱动定义）。
- 上游参考位置：`l3doc.cls:542-543`、`hyperref.sty:2104`、`hyperref.sty:5134`、
  `hxetex.def:291`；capture 入口求值处 `xeCJK/xeCJK.dtx:5303` 与 `:5333`。
- 测试：`xeCJK/testfiles/codedoc-meta-symmetry01.lvt/.tlg`、
  `xeCJK/testfiles/hyperref-anchor-ecglue01.lvt/.tlg`。
- 相关决策：[[992-command-boundary-capture-register]]、[[1010-boundary-register-public-api]]、
  [[1029-sbox-adapter]]（通用 hook 与专用适配器的选择边界，本次是同一判据的另一面）、
  [[873-880-fixed-point-vs-default-narrowing]]（`\HD@target` 同为无可见输出的 transparent
  注册，是 #1047 的先例）。
- 相关反思：[[1038-tabular-cr-group-peek]]（既有测试因简化掉一层而没有判别力）、
  [[1037-ulem-word-front-ecglue]]（根因是代码事实，须穷举全部位置）、
  [[1029-sbox-global-prefix]]（测试寄存器独立性、报告者／分析者给出的结论须核实）、
  [[1043-halign-alignment-tab-in-boundary-args]]（探针与归因须分别验证）。

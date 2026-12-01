---
title: "1124：显示公式上方的间距"
type: reflection
---

# 1124：显示公式上方的间距

## 问题

`ctexart` + `zhlineskip` 下，`equation` 里放 `split` 时上方的间距明显窄于单行公式。
报告者给的像素比：单行 65/54、多行 31/42（上/下），最大最小比 210%。报告者后来补充：
「不只是 `split`，`aligned` 也一样，我用 `split` 只是个人习惯」——这是对的，机制在
公式盒子的高度上，与具体环境无关。

## 根因（实测）

公式周围的可见间距 = display skip + TeX 自己插入的行间 glue，后者等于
`\baselineskip − 上一行深度 − 公式盒子高度`，一旦小于 `\lineskiplimit` 就退回固定的
`\lineskip`。用 `\showbox` 读垂直列表（pdfTeX 2026，本机，报告者 MWE 形状）：

| 配置 | 单行 上/下 | `split` 上/下 |
|---|---|---|
| `ctexart` | 10+7.48 / 10+5.38 | 10+`\lineskip` 4.0 / 10+1.0 |
| `ctexart`+`zhlineskip` | 10+6.85 / 10+4.74 | 10+`\lineskip` **1.0** / 10+1.0 |

- 通用部分：TeX 的双重间距机制本身让高公式退回固定 `\lineskip`，`ctex` 的
  1.5 倍行距只是把这个差异放大（报告者表里「只用 ctex」也有 156%）。
- 本包特有的 3pt：`\spread@equation` 里的 `\openup\jot` 被 #735 的修复搬进了
  `\vcenter` 组，外层 `\lineskip` 因此停在 1pt（把选项换成
  `restoremathleading=false` 实测回到 4.0）。

## 走过的死路（都实测无效，不要再试）

1. `\everydisplay` 里 `\prevdepth=-1000pt`：glue 值完全不变。TeX 在 display 收尾时
   自己重设 `\prevdepth`。
2. `\aftergroup` 里设 `\prevdepth`：同样无效；而且实测 `\aftergroup` 代码运行时
   `\prevdepth`/`\lastskip` 都是 0，说明它在公式盒子加入垂直列表之前就执行了。
3. `env/equation/before|after` hook 里设 `\prevdepth`：hook 自带分组，赋值被丢弃。
4. `\everydisplay` 里设 `\lineskip`：能改到外层 glue（`split` 上方确实变宽），但
   `\vcenter` 内部的行间 glue 也继承了它，`split` 的盒子高度从 15.96pt 涨到 18.89pt。
5. `\dollardollar@end`（所有 display 的收尾点）里设 `\lineskip`：只对 `split`
   有效，对 `equation`/`aligned`/`pmatrix`/`frac` 无效——那些 display 的分组比
   `split`（`\gather@split` 开头 `\endxp\endgroup` 提前收组）深一层，赋值在公式盒子加入
   垂直列表之前就被弹出。
6. 给 `\belowdisplayskip` 加固定补偿（目标：多行公式下方也等于单行公式）：在默认
   行距下能把下方间距补到与单行公式一致，但公式不高时会多补——1 行 `split` 在
   1.5 倍行距下多 4.1pt，2.0 倍行距下多约 10pt。固定补偿量的错误方向随行距与公式
   高度翻转，因此没有采用。

## 第一版的做法（已被后两版取代）

最终合入的做法见后面「最终合入的做法」一节。第一版只改上侧，在 `\gather@split` 的
外层组里：

```latex
\dim_set_eq:NN \l_@@_savedlineskip_dim \tex_lineskip:D
\dim_set_eq:NN \tex_lineskip:D \g_@@_displaygapabove_dim
\vcenter\bgroup
\dim_set_eq:NN \tex_lineskip:D \l_@@_savedlineskip_dim   % 组内复原，行间 glue不受影响
\linespread{...}\selectfont \spread@equation
```

标定值是 `\baselineskip − 0.1 quad − \ht(参考公式盒子)`，参考公式盒子取
`$\displaystyle (x)=y$`（高 7.90pt，与报告者的公式盒子一致；最初用 `x=y` 只有
4.54pt，标定结果偏大 3.4pt），`0.1 quad` 是中文正文行的典型深度
（fandol/10.539pt 实测 1.05pt）。

第一版把标定放在 `begindocument/end` 只算一次，code review 指出脚注、表格等处的
字号与行距不同，一次性标定在那些地方会失准（实测 `\footnotesize` 里单行公式上方
是 5.875pt，而 `split` 仍用正文字号的 6.5pt）。现在每次 `\@@_setdisplaygap:` 按当时
的 `\baselineskip` 与当前字体的 quad 现算，代价是每个 `split` 多排一个 hbox。
改成现算时遇到一个问题：`\dim_eval:n { 0.1 \f@size pt }` 会把 `\f@size` 的数字接到
`0.1` 后面变成 `0.110pt`（TeX 先发 Illegal unit of measure 再把后面的项吃掉，读数
是 0），正确写法是 `0.1 \tex_fontdimen:D 6 \tex_font:D`（factor 乘内部 dimen）或者
显式加 `*`。

效果（默认行距，pdfTeX）：单行 16.85/14.74、`split` 上方 16.85/11.0。

## 扩展到所有显示公式（第二版）

第一版只改 `\gather@split`，因为那是 zhlineskip 原本就打的补丁点。报告者追问 `aligned`
之后重新找挂点，实测两条关键事实：

1. **`\everydisplay` 里的赋值才活得到公式盒子加入垂直列表那一刻**；`\dollardollar@end` 里改
   `\lineskip` 只对 `split` 有效（`split` 的 `\@xp\endgroup` 让公式盒子加入列表时的分组浅一层），
   对 `equation`／`aligned`／`pmatrix` 全无效果。
2. 只设 `\lineskip` 不够：比参考公式高、但自然 glue 仍为正的公式（例如裸 `$$` 里放
   `\dfrac`，自然 glue `0.306pt`）走的是 `\baselineskip` 那条路径，间距照旧偏紧。所以
   必须把 `\lineskiplimit` 也抬到同一个值，做成真正的下限。

于是把标定与赋值挪进 `\everydisplay`，覆盖 `aligned`、`pmatrix`、`\[...\]`、裸
`$$...$$`；赋值随显示组消失，不外泄。

这一版把 `\lineskiplimit` 设成参考值本身。它在审查中被发现会连普通单行公式一起抬高，
第三版改成参考值的一半，见「最终合入的做法」。

两个必须配套的例外：

- **公式内部**：`aligned`／`matrix`／`cases`／`gathered`／`array` 等内层容器的行距也
  由 `\lineskip` 决定，实测不还原时 `aligned` 的盒子高度从 `17.46+12.19` 涨到
  `20.21+14.94`（行间 glue `4.0`→`9.5`）。所以 `\RestoreMathEnvironmentLeading` 的 hook
  里同时复原 `\lineskip` 与 `\lineskiplimit`，`split` 的 vcenter 组同样复原。
- **逐行加入垂直列表的显示环境**：`eqnarray`、`align`、`gather`、`multline` 的行间 glue 也读
  `\lineskip`，抬下限会把行距一起改掉（两行 `align` 的行间 glue 会从 `3.0pt` 抬到
  下限）。判断方式试了四次，第 4 条才是最终做法：
  1. `env/.../before|after` 钩子里的**全局**布尔能用，但用户用 `\newenvironment`
     包一层时钩子不执行（实测包装后的 `gather` 两行减一行从 `24.57pt` 涨到
     `30.07pt`）。
  2. 把标记改到 `\start@gather`／`\start@align`／`\start@multline`／`\eqnarray`
     这些真正启动环境的代码路径上：**不行**。实测 `\everydisplay` 有的在它之前、
     有的在它之后触发（`gather` 的测量趟与真实趟夹着 `\endgather`），标记在公式行
     加入垂直列表那一刻总是 0。用全局计数器也一样。
  3. 试过 `\everydisplay` 里读 `\@currenvir` 再比对名单：能用（`\clist_if_in`
     对它 catcode 敏感，改用 `\str_if_eq` 逐个比），但名单要覆盖用户给包装环境起
     的名字，等于把责任推给用户登记。
  4. 最终做法（code review 给出的）：把标记放在环境启动宏的**最开头**，
     `\pretocmd \start@gather {\bool_set_true:N \l_..._bool}{}{}`，对
     `\start@align`／`\start@multline`／`\eqnarray` 同样处理，`\everydisplay`
     检查这个局部布尔。关键在于 `\start@gather` 里的 `\dollardollar@begin` 在
     `\collect@body` 之前就跑，`\everydisplay` 也在那里触发；标记插在
     `\collect@body` 前后都来不及被读到（这正是第 2 条失败的原因）。宏开头时环境
     组还在栈上，局部布尔就够，包装环境也照样走到，无需登记：实测未登记的
     `mygather` 两行减一行 `30.06897pt` → `24.56903pt`（与 base 相同）。
  `eqnarray` 是 code review 补的：漏掉它时两行减一行的盒子高度实测 `18.0pt` →
  `19.5pt`。
- **没有钩子的结构**：plain `\TeX` 的 `\displaylines`、`\eqalignno`（`$$\halign`
  显示对齐）与公式里手写的 `\vbox` 挂不上任何钩子，行距仍会被下限影响（实测
  `\displaylines` 两行减一行 `23.87pt` → `29.37pt`）。手册里写成已知差异，不再声称
  「公式内部的行距保持原样」。

复原函数的守卫是另一个容易出错的地方：一开始把原值存成**全局**变量，结果
`env/aligned/begin` 之类的钩子在**行内公式**里也会跑。第一个显示公式之前全局值还是
`\dim_new:N` 的 `0pt`；出现过显示公式之后，行内环境拿到的其实是上一个显示公式
保存的值。code review 用它自己的构造量到行内 `aligned` 盒子高度 `22.43pt` → `21.93pt`；
本仓库的复现用例（`article` 10pt、两行 `\dfrac`，见 `display-gap.lvt` TEST 7）在
修前是 `24.56903pt`、修后 `25.06903pt`，与 base 一致。改成显示组内的局部变量 +
局部布尔守卫（不在显示公式里就什么都不做）后两个测量点相等。

`\changes` 里不能写 `$$` 或 `\[...\]`：`scripts/extract-changes.py` 会把 `$...$` 当
数学处理，`$$` 出来是 `$0$`；ctxdoc 的改动列表里 `\[` 会当行间公式开始，报
`\@newline was complete` 一类的错。

## 第二版的副作用：普通单行公式也被抬高（审查发现）

第二版把 `\lineskiplimit` 设成参考值。TeX 的规则是「算出的行间 glue 小于
`\lineskiplimit` 就换成 `\lineskip`」，而参考值是按「上一行深度 0.1 quad、公式盒子高度
等于 `(x)=y`」算的。于是只要上一行比 0.1 quad 深（行里有括号、下标、西文的
g／j／p／q／y），或者公式比 `(x)=y` 高一点（带上标），普通单行公式也被抬到参考值。

实测（`ctexart`、`fontset=fandol`、默认行距，公式紧接在一整行正文后面）：一段含 12 个
普通单行公式的文字，总高度增加 15.3–19.5 pt（XeLaTeX、LuaLaTeX、pdfTeX），约一行
正文，现有文档会重新分页。XeLaTeX 和 LuaLaTeX 下连 `(x)=y` 接在纯汉字行后面也变，
因为 Fandol 汉字的深度大于 0.1 quad。

同一轮还发现两件事：

- 跳过名单只有 `\start@gather`、`\start@align`、`\start@multline`、`\eqnarray`，
  第三方宏包的逐行环境不在其中。`IEEEtrantools` 的 `IEEEeqnarray` 三行，总高度由
  99.02 pt 变为 102.98 pt。
- 公式里没有自己重设 `\lineskip` 的多行内容都会变，不只是手写的 `\vbox`。TikZ 的多行
  节点（`\node[align=center]{甲乙\\丙丁\\戊己}`）放在 `equation` 里，盒子由
  24.79+24.79 pt 变为 26.37+26.37 pt。`\parbox`、`tabular`、`tikzcd`、`pNiceMatrix`、
  `\substack` 自己重设了 `\lineskip`，不受影响。

## 最终合入的做法（第三版，PR #1125）

相对第二版改了三处：

1. **`\lineskiplimit` 设成参考值的一半**，`\lineskip` 仍是参考值。只有原本的行间 glue
   不足参考值一半的公式才被抬到参考值。
2. **新增 `\DeclareRowwiseDisplayEnvironment`**，供用户登记第三方宏包的逐行显示环境。
   它在 `env/<名字>/before` 里把全局布尔 `\g_@@_rowwiseenv_bool` 置真、在
   `env/<名字>/after` 里置假，`\everydisplay` 看到就不改两个寄存器。登记
   `IEEEeqnarray` 后三行公式回到 99.02 pt，紧接着的 `aligned` 仍被抬高。这里可以用
   环境钩子，是因为名字由用户给出，包装环境登记包装后的名字即可；内置的四个环境
   仍用 `\pretocmd` 的局部布尔，不需要登记。
3. **手册按公式高度描述影响范围**，不再说「单行公式不受影响」。

### 哪些公式会变（实测）

判据看的是公式上方原本的行间 glue，它只由上一行深度和公式盒子高度决定，分不开「多行」
和「很高的单行」。`ctexart`（`fontset=fandol`）默认行距，XeLaTeX，公式紧接在一整行
正文后面，总高度相对修改前的变化（pt）：

| 公式 | 参考值的一半（合入的取法） | 固定 1.0 pt | 固定 0.6 pt |
|---|---|---|---|
| 多行：`split`、`aligned`、`pmatrix`、`cases` | +5.85 | +5.85 | +5.85 |
| `E=mc^2`、`(x)=y`、`x_i^2+y_i^2=r^2` | 0.00 | 0.00 | 0.00 |
| `\sqrt{x^2+y^2}=r` | +3.75 至 +3.84 | 0.00 | 0.00 |
| `\frac{a}{b}=\frac{c}{d}` | +4.65 至 +4.74 | 0.00 | 0.00 |
| `\frac{dy}{dx}=ky`、求根公式、`\sum`、`\int`、`\binom`、裸 `$$` 里的分式 | +5.85 | +5.85 | +5.85 |

- 多行公式在三种取法下都修好了。
- 降低阈值只能让带根号和矮分式的两类单行公式回到原样。0.6 pt 与 1.0 pt 效果相同。
- 带 `\frac{dy}{dx}`、`\sum`、`\int` 的单行公式在修改前就已经退回到固定的 1 pt，与
  `split` 走同一条路径，任何阈值都分不开。想让它们保持原样要换判据（例如只在登记过
  的多行环境里启用），调阈值做不到。

维护者据此决定维持「参考值的一半」。代价写在手册里：带分式、根号、求和号或积分号的
单行公式上方会变宽约 4–6 pt，含这类公式的文档升级后可能重新分页（一段含 12 个这类
公式的文字，总高度增加 57.6–61.1 pt）。

## 下方：实测走不通的四条路

- `\belowdisplayskip` 想在公式之后补：**太晚**。实测在 `$$` 之后 `\advance\belowdisplayskip`
  确实改了寄存器，但列表里插入的仍是旧值——这个 skip 在公式结束时就已经加入垂直列表。
- `\prevdepth` 想抑制下一行的行间 glue：**水平模式里不许赋值**（`$$` 之后接着排正文时
  就是水平模式，TeX 直接报 `You can't use \prevdepth in horizontal mode`）。ctex
  #1100 能用这招，是因为标题后是竖直模式。
- 固定补偿：矮公式会补多（默认行距下一行 `split` 多 4.1pt，2.0 倍行距下约 10pt）。
- 幻影深度 + 负 skip：幻影深度会把可见间距变成 `δ − d`，`d` 仍然未知，换汤不换药。

结论：下侧维持 TeX 的规则，手册记作已知差异。

## 各环境的实测值（默认行距，pdfTeX，第二版时量的）

单行 `equation` 16.85／14.74；`split`、`aligned`、`pmatrix`、`\[...\]`、裸 `$$` 的
上方都等于 16.85（下方仍是 11 左右，见上一节）；`gather`／`align`／`multline` 保持
5.74／3.58 不动；`aligned` 的盒子高度 `17.46+12.19` 与内层行间 glue `4.0` 都不变。

这组数字在第三版下对多行公式和逐行环境仍然成立：阈值只决定「哪些公式被抬」，被抬的
公式落在同一个参考值上。

## 教训

- 「可见间距」与「基线距离」是两件事：TeX 保证后者，前者随公式盒子的高度和深度变化。整个盒子的
  高度和深度看起来不变（改动前后 `split-leading` 的总高完全一样）正说明它测不到间距。
- 回归用例必须让机制真的发生：本例要求默认 1.5 倍行距且公式够高，否则改动按设计
  不生效而测试照样绿。判别力要用「把改动换成 `\relax`」验证，实测只有新加的
  `display-gap.lvt` 会红。
- 标定用的参考盒子必须与被测对象同形：`x=y` 与 `(x)=y` 的高度差 3.4pt 直接变成
  补偿量的系统误差。
- **测试里的公式要紧接在文字后面写，前面不能有 `\par`**。`display-gap.lvt` 早期的
  用例写成 `Xg \par \begin{equation}…`，公式开在一个空段落里，上面是一行高度为零的
  空行，行间 glue 很大，任何阈值都不触发。于是三件事同时被掩盖：
  - 「带分式的单行公式不受影响」的用例通过了，而正文里它被抬高 4.5 pt
    （`article`、`latex`：带 `\par` 时 57.83 → 57.83 pt，紧接文字时 42.83 → 47.35 pt）；
  - 一行的 `split` 读起来没变，实际由 56.83 pt 变为 60.24 pt；
  - 「矮的单行公式不变」被误判为在 `article` 10pt 下量不出来而删掉了用例。
  改成紧接文字之后，现有用例对阈值就有判别力：阈值取参考值本身时 TEST 1 由 42.83 变为
  43.78 pt，取 1.0 pt 或 0.6 pt 时 TEST 5 由 60.24 变为 56.83 pt。
- **「不该变的东西」要用现实的输入测**。第二版的回归测试上一行是 `Xg`，量不出普通公式
  被抬高。副作用是换成带括号、下标的中文正文行，并在 XeLaTeX、LuaLaTeX、pdfTeX 三种
  引擎下各量一遍才发现的；三种引擎下汉字的深度不同，结论也不同。
- **对「调一个参数就能避开」的说法要实测**。讨论阈值时有一个判断是「降到 0.6 pt 后
  `\sum`、`\int` 不再变」。按 0.6 pt 和 1.0 pt 各改一份 `zhlineskip.sty` 量出来并非
  如此（见上表）。做法是直接改解包出的 `.sty` 里那一个数，再跑同一份源文件。
- **提交只改文档时，先比对解包产物**。#1125 后几个提交只改手册和测试；用 `diff` 确认
  解包出的 `zhlineskip.sty` 与上一个 head 逐字节相同，之前量的数据就都还能用，不必
  重新量。

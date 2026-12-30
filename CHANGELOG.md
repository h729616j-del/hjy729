# Changelog

本项目的所有重要变更都记录在此文件。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [v3.0.0] - 2026-12-30

正式大版本定版：版本号由 `2.4.1` 直接升为 **`3.0.0`**（不再沿用 2.4.x），把经过端到端压测验证的开口身份硬阻断与提示词精度硬阻断固化为 3.0 基线。

### 变更

- `SKILL.md`：`version: 3.0.0`，标题改为 `Continuity Guard v3.0.0`；工作流 B 第 6 步、判定总则第 15/16 条的版本标注改为 v3.0；16 条总则、5 个工作流与自检报错协议不变。
- `references/seedance-2x.md` §5、`references/checklist.md` 第 10 关、`scripts/seedance_prompt_lint.py`、`scripts/continuity_lint.py`：版本标注统一为 v3.0；错误码与阻断逻辑不变（`SD_HANDLE_ON_WINDOW` P0 / `SD_LIGHT_SHADOW_SAME_SIDE` P0 / `PROMPT_LIGHT_SHADOW_SAME_SIDE` P0 等全部保留）。
- `README.md`：当前版本、更新摘要、版本表、安装命令全部指向 `v3.0.0`；旧 tag `v2.4.1` 及更早版本继续保留可安装。

### 校验

- v2.4.1 基线：30/30 端到端测试全通过（安装反推 3 / 合法回归 5 / 历史真实穿帮 3 / 造错矩阵 15 / CLI 行为 4）。
- v3.0.0 定版：复用同一 30 项套件，安装反推改为校验 GitHub tag `v3.0.0` 与本地 16 文件 SHA256 一致，全部通过；报告见 `continuity/stress/v3.0.0_test_report.md`。

## [v2.4.1] - 2026-12-30

端到端测试套件（30 项：安装反推 / 合法回归 / 历史穿帮 / 造错矩阵 / CLI 行为）发现并修复 `seedance_prompt_lint.py` 两处确定性缺陷：

- `SD_LIGHT_SWITCH_NO_TRIGGER`（P2）几乎不触发：时间段标签 `3-6s` 里的 `6s` 被触发正则 `\d+s\b` 误当成光变触发锚点。改为 `(?<![\d\-–—~～至到])\d+(?:\.\d+)?s\b`，排除时间段标签。
- `SD_CHANGE_BUDGET_OVERLOAD` 误计否定式约束：合规锁里的「不反打、不越轴」被「反打/换轴」高风险模式计入变化预算，导致严谨提示词被误报 P1。变化预算计数新增否定上下文过滤（前 6 字符含「不/无/非/别/勿/避免/禁止/没有/never/no」的匹配不计）。

无新增错误码；合法样例回归与历史穿帮阻断结果不变。

## [v2.4.0] - 2026-12-30

针对「提示词说得不准确、镜头还是穿帮」的问题做精度升级：v2.3.0 只堵住开口身份，格式全对、时间轴闭合、锚点齐全的提示词仍可能因**光影方向自相矛盾、单单元塞太多高难变化、切镜丢状态、手持物脱手**而生成穿帮片。v2.4.0 把这 7 类问题做成脚本级 P0/P1 硬阻断。

### 新增（脚本硬阻断）

- `scripts/seedance_prompt_lint.py` 新增**提示词精度与镜头可执行性审计**：
  - `SD_LIGHT_SHADOW_SAME_SIDE`（**P0**）：同句主光与影向同侧。
  - `SD_CHANGE_BUDGET_OVERLOAD`（**P1**）：单单元高难变化 >2 项（换空间 / 主光切换 / 影向翻转 / 动态开门 / 服装干湿 / 手持变化 / 时段 / 反打换轴）。
  - `SD_LIGHT_SWITCH_NO_SHADOW_TARGET`（**P1**）/ `SD_LIGHT_SWITCH_NO_TRIGGER`（P2）：光变句没写清新影向或触发时机。
  - `SD_SEGMENT_OVERDENSE`（**P1**）/ `SD_CUT_NO_REANCHOR`（**P1**）/ `SD_CUT_TOO_FREQUENT`（P2）：单段 <2s 含高难动作、切镜段没重申锚点、切镜过密。
  - `SD_HANDHELD_UNLOCKED`（**P1**）：手持物操作段没逐段锁「始终在左手/右手」。
  - `SD_AXIS_FLIP_UNLOCKED`（**P1**）/ `SD_TIME_OF_DAY_CONFLICT`（**P1**）/ `SD_ASSET_NO_SCOPE`（P2）：反打未锁镜像、夜昼词互斥、资产绑定缺「只参考/不参考」。
- `scripts/continuity_lint.py` 补齐中文 prompt 审计与变化预算：
  - `PROMPT_LIGHT_SHADOW_SAME_SIDE`（**P0**）：中文提示词同句主光与影向同侧（原英文启发式漏检）。
  - `LIGHT_CHANGE_UNDECLARED_IN_TEXT`（**P1**）：提示词写了主光切换 / 影向翻转，本镜未声明 `lighting_change`。
  - `CHANGE_BUDGET_OVERLOAD`（**P1**）：单镜高难变化 >2 项（同源伴生字段合并计一次，避免误伤反打镜）。

### 变更

- `SKILL.md` 升 **2.4.0**：工作流 B 新增第 6 步精度硬约束；判定总则 14 → **16 条**（新增「单单元变化预算 ≤2」「提示词要可执行」）；两个 lint 用法同步新错误码。
- `references/seedance-2x.md` 新增 §5「提示词精度与镜头可执行性」与拆镜配方。
- `references/blooper-taxonomy.md` 新增 `SD17–SD22`；`references/self-check-errors.md` 补齐 3 条 CL 与 11 条 SD 新码；`references/checklist.md` 第 10 关补精度硬阻断核查。
- `assets/example_seedance_prompt.md` 资产绑定补「只参考…、不参考…」，作为 v2.4 规范示范。

### 校验

- 真实穿帮压测提示词（10s 雨夜咖啡馆→街道）：v2.3.0 `P0×0 P1×3` → v2.4.0 **`P0×0 P1×4 · 不通过`**（新增 `SD_CHANGE_BUDGET_OVERLOAD`，7 项高难变化）；对应 case **`P0×1 P1×2 · 不通过`**（新增 `CHANGE_BUDGET_OVERLOAD`，4 项）。
- 造错验证：光影同侧报 `P0 SD_LIGHT_SHADOW_SAME_SIDE` / `P0 PROMPT_LIGHT_SHADOW_SAME_SIDE`；手持未锁手、切镜无锚点、光变无新影向、反打未锁镜像、夜混白天、未登记光变均按预期报 P1。
- 回归：`assets/example_seedance_prompt.md`、`T02_seedance_prompt_v2.md`、S03 终稿、T02 case 均 `P0×0 P1×0 P2×0`；`assets/example_case.json` 保持 `P0×1 P1×8 P2×2`；版本/引用完整性校验通过。

## [v2.3.0] - 2026-12-25

修复真实压测暴露的 **「明明是窗户，怎么就变成门了」** 严重穿帮（窗框长出黄铜门把手、人物伸手拧窗上的把手、随后穿窗而出）：上一版只补了文档软约束、两个 lint 仍报 0 报错放行，本版把开口身份升级为**脚本级 P0/P1 硬阻断**，并补齐反推工作流对该穿帮的审计。

### 新增（脚本硬阻断）

- `scripts/seedance_prompt_lint.py` 新增**开口身份审计**，交付前直接拦住穿帮提示词：
  - `SD_HANDLE_ON_WINDOW`（**P0**）：「把手」紧贴「窗」且未归属到门 → 窗框长门把手。
  - `SD_WINDOW_DOOR_SIDE_COLLISION`（**P1**）：窗与门都写在同侧且含开门/门把手动作 → 模型把窗当门开。
  - `SD_OPENING_IDENTITY_UNLOCKED`（**P1**）：窗、门、开门动作同单元但未锁「窗固定不可开启、窗框无把手、唯一出口是木门」。
  - `SD_DYNAMIC_DOOR_OPEN`（**P1**）：同单元从「门关闭」演到「推开门」→ 动态开门导致铰链/把手换边。
- `scripts/continuity_lint.py` 新增 `scene.openings` / `scene.opening_identity_lock` 结构化审计：
  - `HANDLE_ON_WINDOW`（**P0**）：窗被标 `operable: true` 或 `handle: true`。
  - `WINDOW_DOOR_ADJACENCY_BLOCKED`（**P0**）：窗与门同侧 / 相邻且含开门或跨场动作，未拆镜。
  - `DYNAMIC_DOOR_OPEN_BLOCKED`（**P1**）：`doorway_reveal` 同镜从门关闭演到推开门，未拆镜。
  - `OPENING_IDENTITY_UNLOCKED`（**P1**）：窗门同侧 / 相邻但未声明开口身份锁。

### 新增（反推与模板）

- 工作流 E 强制新增 **§3.5 开口身份逐帧审计**（`references/reverse-prompting.md`、`assets/reverse-prompt-template.md`）：逐帧登记每个开口的类型 / 屏幕侧 / 是否可开启 / 把手侧 / 铰链侧 / 开向；窗上有把手、穿窗而出、铰链换边一律判 P0 并默认修正为「窗固定不可开启、窗框无把手、唯一出口是木门」；窗门同侧 / 相邻且含开门动作的反推交付**强制拆出口镜 + 入口镜**，禁止输出 doorway_reveal 单单元；原片自带该穿帮不照抄，列入修正清单。
- `assets/continuity-bible-template.md` 新增「开口身份锁」与 `scene.openings` 登记表。

### 变更

- `SKILL.md` 升 **2.3.0**：工作流 D 与 E 写入硬阻断；判定总则 13 → **14 条**（新增「开口身份锁」）；自检报错协议与两个 lint 用法同步新错误码。
- `references/blooper-taxonomy.md`：`X13` 扩展为「开口身份混淆（窗门互变 / 窗框长把手 / 穿窗而出）」并升为 P0 硬阻断；新增 `SD13–SD16`。
- `references/self-check-errors.md`：CL 与 SD 错误码表补齐 8 个新码与修复动作。
- `references/transition-handoff.md`：§5.7 / §5.8 升级为脚本硬阻断，§9 补 `scene.openings` 字段示例。
- `references/checklist.md`：第 8 关「开口身份逐帧审计」、第 10 关「开口身份硬阻断全过」。

### 校验

- 真实穿帮压测提示词（10s 雨夜咖啡馆→街道）：旧版 `P0×0 P1×0 P2×0` 放行 → 新版 **`P0×0 P1×3 · 不通过（退出码 1）`**（`SD_WINDOW_DOOR_SIDE_COLLISION` / `SD_OPENING_IDENTITY_UNLOCKED` / `SD_DYNAMIC_DOOR_OPEN`）；对应 case 新版 **`P0×1 P1×1 · 不通过（退出码 1）`**（`WINDOW_DOOR_ADJACENCY_BLOCKED` / `DYNAMIC_DOOR_OPEN_BLOCKED`）。
- 「窗框上的黄铜把手」造错样例 → `P0 SD_HANDLE_ON_WINDOW`；合规拆镜出口镜（窗在画外 + 开口身份锁 + 手搭门把、门仍关闭）→ **0 个 P0/P1**。
- 回归：`assets/example_seedance_prompt.md` 保持 `P0×0 P1×0 P2×0`；`assets/example_case.json` 保持 `P0×1 P1×8 P2×2`；`quick_validate` 通过。

## [v2.0.0] - 2026-12-24

大更新：目标模型改为 **Seedance 2.6 / 2.5 主用**（H3 兼容保留），新增**反推提示词**工作流与**自检报错**机制。

### 新增

- **工作流 E 反推提示词（Reverse Prompt）**：参考视频 / 成片 / 关键帧 → 探针与抽帧 → 逐镜 16 项连戏拆解（含原片穿帮标注）→ 反推圣经与状态台账 → 资产包（`@图片N` 绑定）→ Seedance 2.5/2.6 投喂版反推提示词 → 自检报告。看不清标 `(推断)`，默认修正原片穿帮，不搬运原片真人脸 / 台词 / 音乐 / 字幕水印。
- `references/reverse-prompting.md`（反推完整手册）与 `assets/reverse-prompt-template.md`（交付模板）。
- `references/seedance-2x.md`：Seedance 2.5/2.6 规格速查、四段式 / 投喂版结构、连续性锁前置、时间轴闭合、资产绑定、字符预算、声音标记、禁止项、自检命令。
- `scripts/seedance_prompt_lint.py`（纯标准库确定性自检）：检查时间轴（`SD_TIME_*`、`SD_NO_TIME_SEGMENTS`、`SD_DURATION_MISMATCH`）、时长（`SD_UNIT_TOO_LONG`）、字符预算（`SD_CHAR_OVER_HARD` >4000 为 P1、`SD_CHAR_OVER_BUDGET` / `SD_CHAR_UNDER_DENSITY` P2）、占位符（`SD_PLACEHOLDER_LEFT`）、禁止项（`SD_SUBTITLE_RULE_MISSING` P1、`SD_BGM_RULE_MISSING`、`SD_WATERMARK_RULE_MISSING`）、声音（`SD_SOUND_MISSING`）、连戏锚点（`SD_LIGHT_ANCHOR_MISSING` P1、`SD_SHADOW_ANCHOR_MISSING`、`SD_STATE_ANCHOR_MISSING`）、资产绑定对账（`SD_ASSET_UNKNOWN` P1、`SD_ASSET_UNUSED`、`SD_ASSET_TABLE_MISSING`、`SD_ASSET_NOT_BOUND`、`SD_ASSET_NO_BINDING`）。支持单文件或多单元 Markdown、`--duration`、`--max-chars`、`--json`；退出码 0/1/2。
- `references/self-check-errors.md`：**强制自检与报错协议**——回复必须带 `自检结果：P0×_ P1×_ P2×_ · 通过/不通过（退出码 _）`；P0/P1 未清零不得声称通过；P2 逐条交代；脚本退出码 2 与手工流程错误（`E01–E09`：输入缺失、事实未定、参考媒体冲突、素材探测失败、图文矛盾、超硬约束、变化未登记、自检未运行、反推上限声明）都要主动报出；含全部 CL / SD 错误码表与交付闸门。
- `assets/example_seedance_prompt.md`：6 秒 Seedance 2.6 投喂版通过样例（706 字符，P0×0 P1×0 P2×0）。

### 变更

- 目标模型主次调整：**Seedance 2.6 / Seedance 2.5 为默认**（中文提示词、投喂版结构、`@图片N/@视频N/@音频N` 绑定、时间轴分段、声音标记、禁止项）；MiniMax H3 保留兼容（英文锚点句、`integrated_multimodal_description` 嵌入）。
- `references/prompt-injection.md` 重写：中文 Seedance 三句式锚点为主、英文 H3 锚点兼容；新增中文反打对照、中文换场交接句、Seedance 修复补丁模板；更新 Seedance 2.5/2.6 嵌入规则（锁前置、时间轴闭合、字符预算、双脚本自检）。
- `references/transition-handoff.md` 新增 Seedance 中文字段交接句（出口镜 / 入口镜 / 门洞揭示镜）。
- `references/blooper-taxonomy.md` 新增 7.5 节 SD1–SD12「Seedance 提示词层穿帮」（生成前自检项）。
- `references/checklist.md` 审片清单 9 → 10 关：新增第 10 关「Seedance 2.5/2.6 提示词层自检」。
- `SKILL.md` 升 v2.0.0：入口 4 → 5 个；判定总则 10 → 13 条（新增「反推先证据后文字」「锁前置、时间轴闭合」「自检不过不交付」）；新增强制自检报错协议置前；参考与工具表、lint 用法同步。
- `README.md` 同步 v2.0.0：Seedance 主用、反推示例用法、两个 lint 脚本、仓库结构、13 条总则、版本记录。

### 校验

- `quick_validate` 通过。
- `seedance_prompt_lint.py assets/example_seedance_prompt.md --duration 6` → P0×0 · P1×0 · P2×0（退出码 0）。
- 故意造错（无时间轴 / 残留占位符 / 缺字幕后 / 时间空档 / 重叠 / 超 4000 字符 / 资产引用未登记）均能带码报出并返回退出码 1；空文件、缺失文件、未闭合代码块返回退出码 2。
- `continuity_lint.py` 结果保持：`assets/example_case.json` P0×1 P1×8 P2×2；`examples/.../S03_living_room_night.json` P0×0 P1×0 P2×0。

## [v1.5.0] - 2026-12-24

在上一版本 **v1.0.0** 基础上迭代：新增「换场交接」全链路，把角色出门 / 换房间 / 进入走廊的跨空间连戏纳入技能与 lint。

### 新增

- **工作流 D 换场交接**：角色出门、换房间、进入走廊或街道时的交接表、世界 ↔ 屏幕坐标换算、门 / 通道几何锁，以及出口镜、入口镜、门洞揭示镜写法。
- `references/transition-handoff.md`：换场交接完整手册（含跨场穿帮 X1–X12）。
- `assets/continuity-bible-template.md` 新增 5.5 换场交接表。
- lint 新检查：`CHARACTER_POSITION_JUMP`（跨镜站位瞬移，P1）；`SPACE_CHANGE_UNDECLARED`、`CHARACTER_REENTRY_UNDECLARED`、`DOOR_ACTION_UNTRACKED`、`SPACE_CHANGE_HINT`（P2）。新增 `space` / `transition` / `positions` 字段支持。

### 变更

- 判定总则由 8 条增至 10 条（新增换场两条：出画入画交接、门是两空间镜像轴）。
- 审片清单由 7 关增至 9 关（新增第 8 关换场交接，AI 片段级检查顺延为第 9 关）。
- `references/blooper-taxonomy.md` 增补跨场穿帮 X1–X12 与定级示例。
- `references/prompt-injection.md` 增补换场交接句模板。
- `examples/S03_night_living_room/`：S03 扩为 5 镜（新增 S03-05 开门出门到门外走廊 E04），修正起点站位，连戏圣经升至 v4，终稿 case 补 `positions` / `transition`。
- `SKILL.md` frontmatter 增加 `version: 1.5.0`；README 补更新内容与版本安装方式。

### 说明

- 首个公开 GitHub 发布即 v1.5.0；上一版本 v1.0.0 已在 git 历史中打 tag `v1.0.0`。

## [v1.0.0] - 2026-12-20

初始版本：把「防穿帮 · 连戏监制」整理为可安装的 Agent Skill，含 3 个工作流、8 条判定总则、4 份 references、3 份 assets 与确定性 lint 脚本。

### 新增

- **工作流 A 写前建锁**：从剧本 / 场景描述 / 参考图建立连戏圣经（场景、光影锁、轴线与反打换算、道具与角色状态）。
- **工作流 B 逐镜注入**：按三句式（光源句 + 影子句 + 状态句）逐镜写提示词，给出 MiniMax H3（T2VA / I2VA / FL2VA / L2VA / Ref2VA）与 Seedance 2.5 的嵌入位置。
- **工作流 C 审片查穿帮**：7 关顺序排查，P0 / P1 / P2 定级与修复优先级，附 QC 报告模板。
- `references/lighting-logic.md`：色温表、太阳高度与影长、主光方向面部特征、13 种场景默认灯光方案。
- `references/blooper-taxonomy.md`：穿帮图鉴（灯光 / 空间 / 道具 / 角色 / 天气 / AI 生成特有），症状 → 根因 → 修复。
- `references/prompt-injection.md`：三句式模板、反打对照表、H3 与 Seedance 嵌入位置、补丁模板。
- `references/checklist.md`：7 关审片清单与定级口径。
- `assets/continuity-bible-template.md`：连戏圣经模板。
- `assets/qc-report-template.md`：审片报告模板。
- `assets/example_case.json`：故意埋错的示例 case（lint 自测期望 P0×1 · P1×8 · P2×2）。
- `scripts/continuity_lint.py`：纯 Python 标准库确定性检查器。检查同镜主光/影子同侧（P0）、反打未镜像（P1）、未声明的色温/时段/道具/角色状态漂移（P1）、运动方向翻转跳轴（P1），以及提示词自由文本的启发式冲突提示（P2）。
- `examples/S03_night_living_room/`：4 镜 × 6 秒夜戏客厅实测案例，含圣经 v3、H3 T2VA 提示词、终稿 case（lint 为 P0×0 · P1×0 · P2×0）。
- 开源配套：`README.md`、`LICENSE`（MIT）、`.gitignore`。

### 说明

- lint 只做结构化确定性核对；提示词自由文本用词检查只给 P2 启发式提示，需人工复核。
- 退出码：`0` 无 P0/P1，`1` 存在 P0 或 P1，`2` 文件或格式错误。

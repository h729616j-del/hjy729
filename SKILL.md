---
name: continuity-guard
description: 防穿帮 · 连戏监制（主用 Seedance 2.6 / 2.5）：为 AI 视频与影视分镜建立场景/灯光/道具/角色的连戏圣经，把光影方向、色温、时间、轴线锁进 Seedance 2.5 / 2.6（兼容 MiniMax H3）提示词；支持参考视频/关键帧反推提示词（reverse prompt），并在写提示词、反推、审片时强制执行脚本自检，哪里出问题就带错误码直接报错说出来，不静默通过。当用户提到穿帮、连戏、continuity、场景不一致、灯光不一致、光影跳变、色温漂移、越轴、跳轴、道具跳位、服装漂移、影子方向反了、角色出门/换房间/进走廊/一镜跨场、转场/换场/交接镜头/人物瞬移/站位对不上、反推提示词/参考视频反推/提示词还原、Seedance 2.5/2.6 提示词、即梦提示词或要求检查多个镜头/关键帧/生成片段是否一致时使用。
version: 2.4.1
agent_created: true
---

# Continuity Guard v2.4.1（防穿帮 · 连戏监制 · Seedance 2.5/2.6 主控）

管两件事：

1. **连戏**：让同一场戏的每一镜，光从同一个方向来、场景长同一个样、道具和角色只发生「应该发生」的变化。
2. **反推 + 自检**：能从参考视频 / 成片 / 关键帧反推 Seedance 2.5/2.6 提示词；任何交付前都先自检，**有错就带错误码报出来**，不静默通过。

**目标模型**：默认 **Seedance 2.6 / Seedance 2.5**（即梦 / Dreamina，中文提示词、时间轴分段、`@图片N` 资产绑定）；MiniMax H3（T2VA/I2VA/FL2VA/L2VA/Ref2VA）保留兼容。Seedance 的完整导演法（题材、资产包、表演、声音、剪辑、低端模型防御）以 `seedance-ai-film-yhy` 技能为准；本技能负责它的**连戏锁、反推拆解和自检报错**。H3 的字段格式以 `h3-prompt-writing` 为准。

## 强制协议：自检与报错（先看这一节）

**哪里出问题，就自己报错说出来。** 细则与全部错误码见 `references/self-check-errors.md`。

1. 有提示词文件 → 必跑 `python scripts/seedance_prompt_lint.py <prompt.md> [--duration N] [--json]`；有结构化 `case.json` → 必跑 `python scripts/continuity_lint.py <case.json>`。
2. 回复里必须带一行 `自检结果：<脚本> P0×_ P1×_ P2×_ · 通过/不通过（退出码 _）`。**P0/P1 未清零只能写「未通过自检，阻断交付」**，不得写「已完成 / 已通过 / 可直接投喂」。
3. 每条问题按 `[错误码 · 级别] 单元/镜头 · 问题 → 修复` 列出；P2 逐条说明采纳还是保留，不许静默忽略。
4. 脚本退出码 `2`（文件不存在 / 空文件 / 代码块未闭合 / JSON 解析失败）本身就是报错：转述错误，不假装成功。
5. 没有文件可跑、没有 Python、或只在对话里口述时：写 `【自检未运行】原因：…；已按 checklist 第 10 关人工核对：…`（`E08`）。
6. 输入缺失、事实不清、参考图冲突、要求超硬约束 → 先报 `E01–E09` 错误码与影响，再给可行方案；看不清的反推项标 `(推断)`，不编造。

## 五个入口

| 用户要什么 | 走哪个工作流 | 主要产出 |
|---|---|---|
| 写多镜头脚本/提示词，只有剧本或参考图 | **A 写前建锁** | 连戏圣经 + 每镜锚点句（Seedance 中文 / H3 英文） |
| 已有分镜/提示词，要逐镜写或改 Seedance 提示词 | **B 逐镜注入** | 投喂版提示词 + 结构化 case + 自检报错结果 |
| 已有生成视频/关键帧，问「哪里穿帮」 | **C 审片查穿帮** | 穿帮审查报告 + 修复动作 + 定级 |
| 角色出门 / 换房间 / 进走廊街道 / 一镜跨空间 | **D 换场交接** | 交接表 + 门/通道几何锁 + 出口/入口/门洞揭示镜提示词 |
| 给参考视频 / 成片 / 关键帧，要反推提示词 | **E 反推提示词** | 逐镜连戏拆解 + 反推圣经 + Seedance 投喂版反推提示词 + 自检报错结果 |

判断不清时：涉及「下一镜怎么写/怎么保持」→ A+B；只给成品问「哪里穿帮」→ C；跨空间 → 先 D 再按需接 B/C；给参考片/图要提示词 → E（反推后再按 D 检查跨场、按 B 的规范注入锁）。

## 核心：三把锁

连戏不是「感觉一致」，而是三组可核对的锁。任何一镜都要能回答：

1. **空间锁（光在哪里、东西在哪里）**
   - 世界坐标：门窗、家具、角色站位、轴线在哪（`case.json` 的 `props.location`、`positions` 世界侧）。
   - 屏幕坐标：光向按世界坐标记录，写提示词时按当前机位换算成屏幕左右。机位反打，屏幕左右镜像；「朝镜头/背向镜头」不变。
2. **光影锁（光是什么样）**
   - 主光来源与位置、色温（K）、软硬、影子方向与长短、环境光/辅光、实用光源清单及开关状态。
3. **状态锁（什么东西正在变）**
   - 角色：服装、发型、干湿、伤痕/污渍、手持物。
   - 道具：位置 + 可数状态（满/半/空、开/关、亮/灭、干/湿）。
   - 变化只允许有「因」：被使用、被脱下、被打开、时间流逝。无因之变 = 穿帮。

## 工作流 A：写前建锁（Pre-lock）

1. 通读素材（剧本、场景描述、参考图、已有分镜），只提取**事实**，不脑补剧情。缺的项按 `references/lighting-logic.md` 的默认设定表补齐并标 `(默认)`。
2. 用 `assets/continuity-bible-template.md` 填**连戏圣经**，每个场景一份。至少填满：场景事实、光影锁、轴线站位、道具状态、角色状态。
3. 给每场戏写死两句锚点（Seedance 用中文，H3 用英文，两套都要能互换）：
   - 主光句（Seedance）：`暖 3000K 台灯主光自画左来，软影自画左落向画右；画右窗外冷蓝月光 7000K 只作环境辅光。`
   - 空间句（Seedance）：`画右墙是窗，后墙画左是浅色木门，矮茶几在中前景。`
   - H3 英文等价：`Warm 3000K tungsten key from a table lamp at frame-left; soft shadows fall toward frame-right; dim cool moonlight through the window at frame-right.`
4. 最多向用户确认 2 个高影响选择（时段/主光基调、角色站位）。没意见就按默认定稿，不反复追问；定了就在回复里写明。
5. 落盘：有项目目录就写 `continuity/<scene_id>.md`（圣经）与 `continuity/<scene_id>.json`（lint 用）；没有就在对话里交付。

## 工作流 B：逐镜注入（Per-shot injection）

1. 每镜标 `camera_setup`：`master`（主机位）/ `reverse`（反打）/ `other`。
   - `master`：光向、影向、人物站位照抄圣经。
   - `reverse`：屏幕 left/right 全部镜像，人物左右站位对调；朝镜头/背镜头不变。
2. 每镜至少写进 3 句锚点（模板与正反例见 `references/prompt-injection.md`）：
   - **光源句**：什么在发光、画面哪侧、多少 K、软硬、打在谁身上。
   - **影子句**：影子朝哪、软硬、长短。
   - **状态句**：这一镜最容易漂的道具/服装当前状态（只写入画或被碰的）。
3. 参考图/首帧已锁光向时，文本只写「与 @图片2 的光向、色温和陈设一致」（H3 写 `as in <Picture 1>`），**不重复写可能矛盾的描述**；图文打架时模型随机选一个。
4. 按目标模型嵌入，**Seedance 2.5/2.6 为主**（详见 `references/seedance-2x.md`）：
   - **Seedance 2.5/2.6**：中文投喂版。开头写 `@图片1 锁定…；@图片2 锁定…` → **连续性锁前置到时间轴之前**（光向+K+影向+站位+道具状态+「全程不变」）→ 时间轴 `0-2s：…` 从 0 闭合到单元结束、相邻段首尾相接 → 每段首句重申当段光影锚点 → 声音标记 `{台词}` `<音效>` `(音乐)` + 环境声 → 段末/收口 `不要字幕，不要 BGM，不要水印，不要随机切镜`。单单元 ≤15s（30s 拆两段），≤10s 700–2600 字符、11–15s 1000–3800 字符，**>4000 字符会报 `SD_CHAR_OVER_HARD`**；不堆时长/画幅参数，不改 Seedance 的时间轴/资产结构。
   - **H3（T2VA/I2VA/FL2VA/L2VA/Ref2VA）**：把英文锚点句写进 `integrated_multimodal_description` 对应 `[Shot N]` 或时间段的场景/环境描述里；多时间段镜头每段开头重申光向；首/末帧模式以图为准。
5. 剧情需要变化（关灯、天亮、换装、道具被用掉）：不改前面镜头，在圣经末尾 `变更记录` 加一行（版本 +1、生效镜头、字段、旧→新、原因），从生效镜头起用新状态；未登记会报 `PROP_STATE_DRIFT` / `COLOR_TEMP_DRIFT` 等。
6. **提示词精度硬约束（v2.4）**：单单元最多承载 2 项高难变化（换空间 / 主光切换 / 影向翻转 / 动态开门 / 服装干湿变化 / 手持物状态变化 / 时段变化 / 反打换轴），超了必须拆镜；同句主光与影子不得同侧；光变句必须写清新影向与触发时机；切镜段首句必须复述光向/状态；手持物操作逐段锁「始终在左手/右手」；反打/换轴必须写镜像或轴线同侧；`@图片N` 必写「只参考…、不参考…」。脚本硬阻断：`SD_LIGHT_SHADOW_SAME_SIDE` / `SD_CHANGE_BUDGET_OVERLOAD` / `SD_LIGHT_SWITCH_NO_SHADOW_TARGET` / `SD_SEGMENT_OVERDENSE` / `SD_CUT_NO_REANCHOR` / `SD_HANDHELD_UNLOCKED` / `SD_AXIS_FLIP_UNLOCKED` / `SD_TIME_OF_DAY_CONFLICT`。
7. 产出结构化 `case.json` 后跑 `continuity_lint.py`，把 P0/P1 改到清零；再对提示词文件跑 `seedance_prompt_lint.py`，同样 P1 清零；P2 逐条说明。把两次自检结果写进回复。

## 工作流 C：审片查穿帮（QC）

1. 备齐三样：画面（视频/关键帧/首尾帧）、提示词原文、该场连戏圣经（没有就先补一份再查）。
2. 按 `references/checklist.md` 的 10 关顺序过，**顺序不可换**：① 主光方向 → ② 影子 → ③ 色温与时间 → ④ 实用光源 → ⑤ 空间布局与道具 → ⑥ 人物状态 → ⑦ 轴线与视线 → ⑧ 换场/跨场交接 → ⑨ AI 片段级检查 → ⑩ Seedance 2.5/2.6 提示词层自检。
3. 每条问题写清 7 项：镜头 / 画面位置或时间码 / 现象 / 违反的圣经条目 / 根因（查 `references/blooper-taxonomy.md`）/ 定级 / 修复动作。
   - **P0 一眼出戏**：光向反了、影子与主光同侧、夜戏出现日光、道具瞬移、正反打没镜像 → 必须改关键帧或重生成。
   - **P1 明显但可局部修**：色温漂 >约 1000K、灯无故开关、服装/道具状态倒退、越轴 → 局部重绘、调色、换关键帧。
   - **P2 细看才发现**：影长略变、辅光弱差异、可被忽略的小物 → 记录即可，不强制返工。
4. 修复优先级（不要只丢「重新生成」）：改/换关键帧 > 改提示词锚点句 > 局部重绘/填补 > 调色统一 > 剪辑遮挡或动作顺接。
5. 用 `assets/qc-report-template.md` 出报告；修复引入的剧情性变化回写圣经并升版本；有结构化数据时补跑两个 lint 并列出结果。

## 工作流 D：换场交接（Cross-scene handoff）

角色从 A 空间进入 B 空间（出门、走廊、街道、隔壁房间、上下楼）**必须走这一套**，细则见 `references/transition-handoff.md`：

1. **拆镜**：优先拆 **出口镜**（A 场，走向门/开门/出画）与 **入口镜**（B 场，从门入画），各自 5–6 秒独立生成；一镜到底标 **门洞揭示镜**（机位算 A 场，门外只写 2–4 个标志物）。**v2.3 硬阻断**：窗与门同侧 / 相邻且含开门动作 → 禁用 doorway_reveal，必须拆镜；单镜从「门关闭」演到「推开门」→ 禁用动态开门，出口镜停在「手搭门把、门仍关闭」，入口镜用「门已向外敞开」首帧锁门板。
2. **填交接表**（每个跨场角色一行）：世界坐标站位 → 本机位屏幕位置（反打先镜像）、出/入画方向、服装鞋外套、发型干湿、手持与随身物、门状态、情绪步态。出口镜结束值 = 入口镜起始值。
3. **世界 ↔ 屏幕**：`positions` 永远填本机位屏幕左右；反打结束画右 = 世界左侧 = 主机位画左，下一镜切回主机位写画左。出画方向只在同一机位方向下保持同侧。
4. **双场景圣经**：新空间另写场景事实 + 光影锁；角色状态/服装/随身物沿用同一张表；门板/门框/墙色与 A 场衔接一致。
5. **门/通道几何锁 7 项**：门在哪面墙、铰链侧、内开/外开、门板门框外观、门外第一眼 2–4 个标志物、门两侧互为反打的三视角表、门外声音。AI 默认会把门开向和把手侧画反。
6. **一镜跨场硬约束**：门开前只写 A 场光与动作；门开后一句写清门外标志物 + 新光色温 + 光从哪侧灌入 + 影向改哪侧；全镜只允许一次主光切换且由开门动作触发；只揭示一次空间。
7. **状态登记**：`props.door.state` 从 `closed` 改为 `open...`（`changed: true`）并延续；`transition`（`exit` / `entry` / `doorway_reveal`，注明 from/to）；真正换了空间的镜加 `space`；`positions` 写各人 start/end（出画 `off-screen`）。Seedance 投喂版把门开向与门状态写进连续性锁，出口/入口单元各自重申。
8. **审片先查交接**：起点是否接上一镜终点、有无凭空换装/丢随身物、门把手与开向、两侧镜像、溢光方向与色温、出画后 A 场是否残留人物或影子，**窗是否固定不可开、窗框是否无把手（X13）**。lint：`CHARACTER_POSITION_JUMP`（P1）、`HANDLE_ON_WINDOW` / `WINDOW_DOOR_ADJACENCY_BLOCKED`（P0）、`DYNAMIC_DOOR_OPEN_BLOCKED` / `OPENING_IDENTITY_UNLOCKED`（P1）、`SPACE_CHANGE_UNDECLARED` / `CHARACTER_REENTRY_UNDECLARED` / `DOOR_ACTION_UNTRACKED` / `SPACE_CHANGE_HINT`（P2）；提示词层 `SD_HANDLE_ON_WINDOW`（P0）、`SD_WINDOW_DOOR_SIDE_COLLISION` / `SD_OPENING_IDENTITY_UNLOCKED` / `SD_DYNAMIC_DOOR_OPEN`（P1）。

## 工作流 E：反推提示词（Reverse Prompt，Seedance 2.5/2.6）

输入参考视频 / 成片 / 关键帧 / 参考图，反推可投喂的 Seedance 2.5/2.6 提示词。完整手册 `references/reverse-prompting.md`，交付模板 `assets/reverse-prompt-template.md`。

1. **先声明上限**（`E09`）：反推拿不到原作者提示词，只能从画面挖细；看不清的标 `(推断)`，不承诺「一模一样」。
2. **先探针后看图**：视频用 `ffprobe` / `ffmpeg`（或 `seedance-ai-film-yhy` 的 `scripts/reverse_probe.py`）拿时长/分辨率/帧率/切镜点/每镜首中尾帧；探测失败报 `E04`，改手动抽帧并标「切点为推断」。动作密集段、表情转折段、台词段按每秒补帧——只看三联帧写不出逐秒动作。
3. **逐镜连戏拆解（16 项）**：时间 / 景别机位 / 焦段运镜 / 构图站位 / 光线 / 影子 / 道具位置与状态 / 人物状态 / 空间锚点 / 轴线 / 动作分解 / 表演信号 / 色彩 / 声音分层 / 转场 / **穿帮标注**；同时建反推圣经与状态台账。原片自带穿帮（影子反、杯子瞬移、左右手互换、换装）逐条记位置与秒数；**改编/默认模式按物理合理修正并列出修正清单**，用户要求复刻瑕疵才保留。
3.5 **开口身份逐帧审计（v2.3 强制）**：逐帧登记每个开口的类型（窗/门/通道）、屏幕侧、是否可开启、把手侧、铰链侧、开向；「窗框长门把手 / 手拧窗上的把手 / 穿窗而出 / 铰链把手换边」一律判 P0 并默认修正为「窗固定不可开启、窗框无把手、唯一出口是木门」；窗门同侧 / 相邻且含开门动作的反推交付**强制拆出口镜 + 入口镜**，禁止输出 doorway_reveal 单单元。模板见 `assets/reverse-prompt-template.md` §3.5。
4. **反推提示词**：先出资产绑定表（`@图片1…`；按主体计数：每人物 1、每场景 1、关键道具 1；15s ≤4 张、30s ≤6 张）→ 按生成单元（≤15s）写 Seedance 中文投喂版：资产绑定 → 连续性锁前置 → 时间轴对齐原片切镜节奏（单元内秒数从 0 起）→ 声音分层 → 禁止项；原片字幕/水印/真人长相/受保护台词音乐**不迁移**（换原创，标 `(改编)`）。
5. **自检并报错**：把反推提示词写入文件跑 `seedance_prompt_lint.py --duration <单元秒数>`；有结构化 `case.json` 再跑 `continuity_lint.py`。P1 未清零先修再报；回复带自检结果与阻断项清单。人工补查：反推穿帮是否修正、推断项是否标注、人物是否换锁、台词时长是否装得下。
6. **交付**：上限声明 → 节奏摘要 → 逐镜拆解表 → 反推圣经 + 原片穿帮清单 → 资产包 → 投喂版提示词 → 自检报错结果 → 风险与替代拍法。

## 判定总则（没时间看参考时，只记这 16 条）

1. **一镜一主光**：主光来自某侧，影子必落向相反侧（左→右、右→左、正前→身后、背后→朝镜头、顶→脚底）。
2. **有影必有源，硬影必直射**：画面里找不到任何光源能解释的硬影子是穿帮；阴天/柔光下的锐利影子也是穿帮。
3. **实用光源入画或有动机**：台灯亮着就该看得到灯，或上一镜已建立它的存在。
4. **时间锁死**：同一场戏里窗外天光、太阳高度、影长不变；变必须有剧情过渡并更新圣经。
5. **色温不无故漂移**：主光色温前后差 >约 1000K 且无动机（开灯、天亮、进入新空间）即穿帮。
6. **反打必镜像**：反打里窗、灯、门、家具屏幕左右必须与主机位相反；照抄主机位描述 = 反打拍成同一方向。
7. **轴线不越**：非反打镜头里，角色左右站位、运动方向、视线方向不得翻转。
8. **状态只进不退**：杯子不会自己变满、门不会自己关上、干头发不会自己变湿。
9. **换场先交接**：上一镜终点（世界坐标）= 下一镜起点；随身物、服装、门状态、出画方向一并交接。
10. **门是两空间的镜像轴**：门内看门外与门外看门内互为反打，左右镜像；铰链侧、开向、门后所见写死，门开/关状态跨镜延续。
11. **反推先证据后文字**：先看帧、光、影、道具和声音，再写提示词；看不清标 `(推断)`，不编原片没发生的事，不把原片崩坏当风格学。
12. **锁前置、时间轴闭合**：Seedance 投喂版先写连续性锁再写时间轴；时间轴从 0 连到单元结束，不留空档/重叠；超 4000 字符先拆单元，删复述不删锁。
13. **自检不过不交付**：脚本报 P0/P1 就把错误码说出来并先修；P2 逐条交代；没跑自检要明说，不许口头「已通过」。
14. **开口身份锁（v2.3）**：窗固定不可开启、窗框无把手，门是唯一出口；窗与门同侧 / 相邻且含开门动作时禁用 doorway_reveal，必须拆出口镜 + 入口镜；动态开门禁用单镜从关演到开，铰链与把手只写一次。脚本硬阻断：`SD_HANDLE_ON_WINDOW` / `SD_WINDOW_DOOR_SIDE_COLLISION` / `SD_OPENING_IDENTITY_UNLOCKED` / `SD_DYNAMIC_DOOR_OPEN`、`HANDLE_ON_WINDOW` / `WINDOW_DOOR_ADJACENCY_BLOCKED` / `DYNAMIC_DOOR_OPEN_BLOCKED`。
15. **单单元变化预算 ≤2（v2.4）**：一个生成单元最多同时承载 2 项高难变化（换空间 / 主光切换 / 影向翻转 / 动态开门 / 换装淋湿 / 手持物状态变化 / 时段变化 / 反打换轴）；超了直接拆独立单元，别靠加字硬扛。脚本硬阻断：`SD_CHANGE_BUDGET_OVERLOAD` / `CHANGE_BUDGET_OVERLOAD`。
16. **提示词要可执行（v2.4）**：同句主光与影子方向必相反；光变句写清「第几秒 + 触发动作 + 新影向」；切镜段首句复述光向/状态；手持物操作逐段锁「始终在左手/右手」；反打换轴必写镜像或轴线同侧；`@图片N` 必写「只参考…、不参考…」。脚本硬阻断：`SD_LIGHT_SHADOW_SAME_SIDE`（P0）、`SD_LIGHT_SWITCH_NO_SHADOW_TARGET` / `SD_SEGMENT_OVERDENSE` / `SD_CUT_NO_REANCHOR` / `SD_HANDHELD_UNLOCKED` / `SD_AXIS_FLIP_UNLOCKED` / `SD_TIME_OF_DAY_CONFLICT`、`PROMPT_LIGHT_SHADOW_SAME_SIDE`（P0）、`LIGHT_CHANGE_UNDECLARED_IN_TEXT`（P1）。

## 参考与工具（按需读，不要全量塞进上下文）

| 文件 | 什么时候读 |
|---|---|
| `references/seedance-2x.md` | 写 / 改 Seedance 2.5 / 2.6 提示词、查时间轴 / 资产绑定 / 字符预算 / 禁止项规则时 |
| `references/reverse-prompting.md` | 参考视频、成片、关键帧反推提示词；要逐镜拆解表、反推圣经、资产表、投喂版反推模板时 |
| `references/self-check-errors.md` | 任何自检报错、要错误码（E / CL / SD 类）、写「自检结果」与交付闸门时 |
| `references/prompt-injection.md` | 要三句式锚点、中文/英文锚点句、反打对照、Seedance 与 H3 嵌入位置、补丁模板时 |
| `references/lighting-logic.md` | 定色温 / 太阳高度 / 影长 / 光质，或剧本没写时段要选默认灯光时 |
| `references/blooper-taxonomy.md` | 审片定根因、不确定现象算不算穿帮、查修复手法时 |
| `references/transition-handoff.md` | 角色出门 / 换空间 / 一镜跨场，要交接表、门/通道几何锁、模板或跨场穿帮速查时 |
| `references/checklist.md` | 审片逐项过、判断「这算不算 P0」、交付前人工过第 10 关时 |
| `assets/continuity-bible-template.md` | 建连戏圣经 / 反推圣经时复制填写 |
| `assets/reverse-prompt-template.md` | 反推交付时复制填写（逐镜表 + 圣经 + 资产 + 投喂版 + 自检结果） |
| `assets/qc-report-template.md` | 出审片报告时复制填写 |
| `scripts/seedance_prompt_lint.py` | **每次交付 Seedance 提示词前必跑**：时间轴 / 字符 / 资产绑定 / 禁止项 / 连戏锚点 / 占位符 |
| `scripts/continuity_lint.py` | 有结构化 `case.json` 时跑：光向、色温、时段、道具/角色状态、轴线、换场站位 |
| `assets/example_seedance_prompt.md` | 不确定 Seedance 投喂版格式时看；也是 `seedance_prompt_lint.py` 的通过样例（6s，706 字符） |
| `assets/example_case.json` | 不确定 `case.json` 格式时看；也用于 `continuity_lint.py` 自测（应 P0×1 P1×8 P2×2） |

## Lint 脚本用法

```bash
# 1) Seedance 2.5/2.6 提示词自检（写前 / 反推 / 改写后都跑）
python scripts/seedance_prompt_lint.py <prompt.md> [--duration 6] [--max-chars N] [--json]
# 2) 连戏结构化冲突检查（有 case.json 时）
python scripts/continuity_lint.py <case.json> [--json]
```

- `seedance_prompt_lint.py`：退出码 `0` 无 P0/P1；`1` 有 P0/P1（阻断）；`2` 文件/格式错误。它读取：单文件纯提示词（整个文件 = 1 个生成单元），或 Markdown（提示词围栏各为 1 单元，标题作单元名；标题含「资产」的章节作资产清单，与正文 `@图片N/@视频N/@音频N` 对账）。检查：时间轴（`SD_TIME_*`、`SD_NO_TIME_SEGMENTS`、`SD_DURATION_MISMATCH`）、时长（`SD_UNIT_TOO_LONG`）、字符（`SD_CHAR_OVER_HARD` / `SD_CHAR_OVER_MAX` / `SD_CHAR_OVER_BUDGET` / `SD_CHAR_UNDER_DENSITY`）、占位符（`SD_PLACEHOLDER_LEFT`）、禁止项（`SD_SUBTITLE_RULE_MISSING` / `SD_BGM_RULE_MISSING` / `SD_WATERMARK_RULE_MISSING`）、声音（`SD_SOUND_MISSING`）、连戏锚点（`SD_LIGHT_ANCHOR_MISSING` / `SD_SHADOW_ANCHOR_MISSING` / `SD_STATE_ANCHOR_MISSING`）、**开口身份硬阻断（`SD_HANDLE_ON_WINDOW` P0、`SD_WINDOW_DOOR_SIDE_COLLISION` / `SD_OPENING_IDENTITY_UNLOCKED` / `SD_DYNAMIC_DOOR_OPEN` P1）**、**提示词精度与镜头可执行性硬阻断（`SD_LIGHT_SHADOW_SAME_SIDE` P0、`SD_CHANGE_BUDGET_OVERLOAD` / `SD_LIGHT_SWITCH_NO_SHADOW_TARGET` / `SD_SEGMENT_OVERDENSE` / `SD_CUT_NO_REANCHOR` / `SD_HANDHELD_UNLOCKED` / `SD_AXIS_FLIP_UNLOCKED` / `SD_TIME_OF_DAY_CONFLICT` P1）**、资产绑定（`SD_ASSET_UNKNOWN` / `SD_ASSET_UNUSED` / `SD_ASSET_TABLE_MISSING` / `SD_ASSET_NOT_BOUND` / `SD_ASSET_NO_BINDING`）。全部错误码解释与回复模板见 `references/self-check-errors.md`。
- `continuity_lint.py`：退出码 `0` 无 P0/P1；`1` 有 P0/P1；`2` 文件/格式错误。字段以 `assets/example_case.json` 为准：`scene`（圣经）+ `shots[]`（每镜）。方向类用 `left/right/front/back/top/below`；影子用 `left/right/front/back/down/top`。`props.location` 按主机位视角登记；`positions` 按当前机位屏幕左右（反打自动换算世界坐标）；变化用 `overrides` / `changed: true` / `crossed_axis: true` / `lighting_change: true` 显式声明；跨场用 `space` / `transition` / `positions`；**开口身份用 `scene.openings`（`type` / `screen_side` / `operable` / `handle` / `adjacent_to`）+ `scene.opening_identity_lock`**，窗门同侧且含开门动作报 `WINDOW_DOOR_ADJACENCY_BLOCKED`（P0）、窗标可开或有把手报 `HANDLE_ON_WINDOW`（P0）、单镜动态开门报 `DYNAMIC_DOOR_OPEN_BLOCKED`（P1）、单镜高难变化 >2 项报 `CHANGE_BUDGET_OVERLOAD`（P1）；中文提示词同句主光与影向同侧报 `PROMPT_LIGHT_SHADOW_SAME_SIDE`（P0）、写了光变却未声明 `lighting_change` 报 `LIGHT_CHANGE_UNDECLARED_IN_TEXT`（P1）。未声明偏离报 P0/P1；脚本对英文提示词自由文本的方向/色温/时间给 P2 启发式，但**开口身份、中文光影同侧、变化预算、未登记光变是确定性 P0/P1 硬阻断**。
- **两个脚本都只做确定性核对**：脚本不覆盖的（表演是否自然、镜头是否好看、原片版权）由人工负责，但不能因此跳过脚本。

## 边界

- 不编造素材里没有的设定；缺信息按默认表填并标 `(默认)`；反推看不清标 `(推断)`，不伪装成事实。
- 用户只给文字没有画面时，不评价「画面看起来」如何，只检查提示词文本之间、提示词与圣经之间的矛盾。
- 视觉上无法同时成立的两镜（同一画面既有夕阳又有月亮直射）先报 P0，再给二选一，不替用户做剧情决定。
- 反推/改编不搬运受版权保护的原片真人长相、台词、音乐、字幕/水印；默认换成用户资产或原创元素并注明。
- 技能本身不生成图像或视频，不代替视频模型；只产出圣经、反推拆解、提示词、自检报错与审片结论。

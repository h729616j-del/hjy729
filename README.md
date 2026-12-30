# continuity-guard · 防穿帮 · 连戏监制

**当前版本：v3.0.0**（2026-12-30）· 上一版本 **v2.4.1**（2026-12-30）· 更早 **v2.4.0 / v2.3.0 / v2.0.0 / v1.5.0 / v1.0.0** · [更新记录](CHANGELOG.md)

> 一个给 AI 视频与影视分镜用的 Agent Skill：把「光从哪来、影往哪落、门和窗在哪、什么只该变一次」写死，注入 **Seedance 2.6 / 2.5**（兼容 MiniMax H3）提示词；能从参考视频 / 成片反推提示词，并在交付前强制自检——**哪里出问题，就带错误码直接报错说出来**。

v2 起主用 **Seedance 2.6 / Seedance 2.5**（即梦 / Dreamina，中文提示词、时间轴分段、`@图片N` 资产绑定）；MiniMax H3（T2VA / I2VA / FL2VA / L2VA / Ref2VA）保留兼容。Seedance 的完整导演法与 H3 的字段格式仍分别以 `seedance-ai-film-yhy`、`h3-prompt-writing` 技能为准，本技能只负责**连戏锁、反推拆解、自检报错**。

## 它解决什么

多镜头 AI 视频最常见的翻车，不是单镜不好看，而是**同一个空间在不同镜头里对不上**：反打镜头灯跑到另一边、关灯后窗外还是亮的、半杯咖啡又满了、手机从手里瞬移到桌上。提示词交付前同样常见：时间轴断档、超 4000 字符被静默截断、资产图传了但没绑定、没写「不要字幕」。

`continuity-guard` 不靠「注意保持一致」这种空话，而是把连戏拆成**三把锁**，用 **5 个工作流**串起来，并强制**脚本自检 + 报错**：

| 工作流 | 什么时候用 | 产出 |
|---|---|---|
| **A 写前建锁** | 只有剧本 / 场景描述 / 参考图，要写多镜头 | 连戏圣经（场景、光影、轴线、站位、道具、角色状态）+ 每场中/英文锚点句 |
| **B 逐镜注入** | 已有分镜，要逐镜写或改 Seedance 提示词 | Seedance 投喂版提示词（锁前置 + 时间轴 + 资产绑定）+ 结构化 case + 自检结果 |
| **C 审片查穿帮** | 已有视频 / 关键帧，问哪里穿帮 | 10 关顺序排查、P0/P1/P2 定级、修复优先级与 QC 报告 |
| **D 换场交接** | 角色出门、换房间、进走廊/街道，或一镜跨场 | 交接表 + 门/通道几何锁 + 出口镜 / 入口镜 / 门洞揭示镜提示词 |
| **E 反推提示词** | 给参考视频 / 成片 / 关键帧，要反推提示词 | 逐镜 16 项连戏拆解 + 反推圣经 + 资产包 + Seedance 投喂版反推提示词 + 自检报错结果 |

### 三把锁

1. **空间锁**——门窗、家具、角色站位、轴线在哪；反打时屏幕左右镜像，朝向镜头 / 背向镜头不变；跨镜按世界坐标交接。
2. **光影锁**——主光来源与位置、色温（K）、软硬、影子方向与长短、辅光、实用光源开关状态、时段。
3. **状态锁**——角色的服装/发型/干湿、道具的位置与可数状态（满→半→空、开→关、亮→灭）。变化必须有「因」，无因之变就是穿帮。

## v3.0.0 更新了什么

v3.0.0 是继 v2.4.1 30/30 端到端测试全通过后的**正式大版本定版**，版本号由 2.4.1 直接升为 **3.0.0**（不再沿用 2.4.x）：

- **版本与规范统一**：`SKILL.md` frontmatter `version: 3.0.0`；工作流 B、判定总则（16 条）、审片清单第 10 关与 `references/seedance-2x.md`、`references/checklist.md`、两个 lint 脚本里的版本标注全部统一为 **v3.0**，历史规则引入轨迹保留在 CHANGELOG。
- **完整继承 v2.4.1 的硬阻断能力**：开口身份硬阻断（v2.3）+ 提示词精度与镜头可执行性硬阻断（v2.4）+ 两处正则/变化预算误判修复（v2.4.1），共 30 项端到端测试（安装反推 / 合法回归 / 历史真实穿帮 / 造错矩阵 / CLI 行为）全部通过。
- **更新安装入口与版本表**：tag `v3.0.0` 与 Release `v3.0.0` 同步发布，旧 tag `v2.4.1` 及更早版本继续可安装。

## v2.4.1 更新了什么

端到端测试发现并修复两处确定性缺陷：`SD_LIGHT_SWITCH_NO_TRIGGER` 不再把时间段标签 `3-6s` 的 `6s` 误当光变触发锚点；`SD_CHANGE_BUDGET_OVERLOAD` 不再把「不反打、不越轴」等否定式约束计入变化预算。30/30 测试通过。

## v2.4.0 更新了什么

针对「提示词说得不准确、镜头还是穿帮」：v2.3.0 只堵住开口身份，格式全对、时间轴闭合、锚点齐全的提示词仍可能因**光影同侧、单单元变化超载、切镜丢状态、手持物脱手**而生成穿帮片。v2.4.0 把这些做成脚本级 P0/P1 硬阻断。

- **提示词精度硬阻断（`seedance_prompt_lint.py`）**：`SD_LIGHT_SHADOW_SAME_SIDE`（P0，同句主光与影向同侧）；`SD_CHANGE_BUDGET_OVERLOAD`（P1，单单元高难变化 >2 项）；`SD_LIGHT_SWITCH_NO_SHADOW_TARGET` / `SD_SEGMENT_OVERDENSE` / `SD_CUT_NO_REANCHOR` / `SD_HANDHELD_UNLOCKED` / `SD_AXIS_FLIP_UNLOCKED` / `SD_TIME_OF_DAY_CONFLICT`（P1）；`SD_LIGHT_SWITCH_NO_TRIGGER` / `SD_CUT_TOO_FREQUENT` / `SD_ASSET_NO_SCOPE`（P2）。
- **结构化与中文 prompt 审计（`continuity_lint.py`）**：`PROMPT_LIGHT_SHADOW_SAME_SIDE`（P0，中文同句光影同侧）、`LIGHT_CHANGE_UNDECLARED_IN_TEXT`（P1，写了光变却未声明 `lighting_change`）、`CHANGE_BUDGET_OVERLOAD`（P1，单镜高难变化 >2 项，同源字段合并计数）。
- **规范同步**：`SKILL.md` 升 2.4.0，判定总则 14 → **16 条**（新增「单单元变化预算 ≤2」「提示词要可执行」）；`seedance-2x.md` 新增 §5 精度规则与拆镜配方；穿帮图鉴新增 `SD17–SD22`；错误码表与第 10 关核查同步；`example_seedance_prompt.md` 补「只参考…、不参考…」示范。
- **实测**：真实穿帮压测提示词从 v2.3.0 `P0×0 P1×3` 变为 v2.4.0 `P0×0 P1×4`（新增 `SD_CHANGE_BUDGET_OVERLOAD`，拦下 7 项高难变化）；对应 case 从 `P0×1 P1×1` 变为 `P0×1 P1×2`；造错样例全部命中；已有通过样例保持 0/0/0。

## v2.3.0 更新了什么

针对真实压测中 **「明明是窗户，怎么就变成门了」**（窗框长出黄铜门把手、人物伸手拧窗上的把手、随后穿窗而出）的严重穿帮：v2.0.0 只补了文档软约束、两个 lint 仍报 0 报错放行，v2.3.0 把它做成**脚本级 P0/P1 硬阻断**，并补上反推环节的开口身份审计。

- **开口身份硬阻断（两个脚本）**：`seedance_prompt_lint.py` 新增 `SD_HANDLE_ON_WINDOW`（P0，把手紧贴窗）、`SD_WINDOW_DOOR_SIDE_COLLISION` / `SD_OPENING_IDENTITY_UNLOCKED` / `SD_DYNAMIC_DOOR_OPEN`（P1，窗门同侧开门 / 缺开口身份锁 / 单镜动态开门）；`continuity_lint.py` 支持 `scene.openings` + `scene.opening_identity_lock`，新增 `HANDLE_ON_WINDOW` / `WINDOW_DOOR_ADJACENCY_BLOCKED`（P0）、`DYNAMIC_DOOR_OPEN_BLOCKED` / `OPENING_IDENTITY_UNLOCKED`（P1）。命中即退出码 1，**阻断交付**。
- **反推工作流 E 补开口身份逐帧审计**：逐帧登记窗 / 门的类型、屏幕侧、可开启性、把手与铰链侧、开向；「窗上有把手 / 穿窗而出 / 铰链换边」判 P0 并默认修正为「窗固定不可开启、窗框无把手、唯一出口是木门」；窗门同侧 / 相邻且含开门动作的反推交付强制拆出口镜 + 入口镜，禁止 doorway_reveal 单单元。模板见 `assets/reverse-prompt-template.md` §3.5。
- **规则升级**：`X13` 扩展为「开口身份混淆（窗门互变 / 窗框长把手 / 穿窗而出）」并升为 P0；新增 `SD13–SD16`；判定总则 13 → 14 条（新增「开口身份锁」）；第 8 关与第 10 关各补硬阻断核查；圣经模板新增开口登记表。
- **实测**：同一份穿帮提示词 v2.0.0 为 `P0×0 P1×0 P2×0` 放行，v2.3.0 为 `P0×0 P1×3 · 不通过（退出码 1）`；「窗框上的黄铜把手」造错样例报 `P0 SD_HANDLE_ON_WINDOW`；合规拆镜出口镜 0 个 P0/P1；已有样例回归结果不变。

## v2.0.0 更新了什么

这是一次大更新，围绕「Seedance 2.5/2.6 主用 + 反推提示词 + 自检报错」：

- **模型主次切换**：Seedance 2.6 / 2.5 成为默认目标——中文锚点句、四段式 / 投喂版结构、`@图片N/@视频N/@音频N` 资产绑定、时间轴分段、声音标记、禁止项、字符预算；H3 改为兼容保留（英文锚点仍可用）。新增 `references/seedance-2x.md`。
- **新增工作流 E 反推提示词**：参考视频 / 成片 / 关键帧 → 探针抽帧 → 逐镜 16 项连戏拆解（含原片穿帮标注）→ 反推圣经与台账 → 资产包 → Seedance 投喂版反推提示词 → 自检报告。新增 `references/reverse-prompting.md` 与交付模板 `assets/reverse-prompt-template.md`；不搬原片真人脸/台词/音乐/字幕水印，看不清标 `(推断)`，先声明「拿不到原作者提示词」。
- **强制自检与报错协议**：任何交付前跑脚本；回复必须带 `自检结果：P0×_ P1×_ P2×_ · 通过/不通过（退出码 _）`；P0/P1 未清零不得写「已完成 / 可投喂」；脚本退出码 2、输入缺失、图文矛盾、超出硬约束等都要按 `E01–E09` 主动报出来。新增 `references/self-check-errors.md`（全部 E / CL / SD 错误码与回复模板）。
- **新增 `scripts/seedance_prompt_lint.py`**（纯标准库）：检查时间轴（不从 0 开始 / 空档 / 重叠 / 顺序乱 / 结束≠时长 / >30s）、字符预算（>4000 字符 P1 截断风险；低于下限 P2 锁没写全）、残留占位符、禁止项（不要字幕 P1 / 不要 BGM / 不要水印）、声音层、连戏锚点（主光 P1 / 影向 / 状态站位）、资产绑定对账（未登记引用 P1、未使用资产 P2、无绑定/无清单 P2）。单元化 Markdown 支持多生成单元逐块检查，`--json` 可机读。
- **换场交接补中文 Seedance 交接句**：出口镜 / 入口镜 / 门洞揭示镜各一套，锁前置、门状态与随身物跨单元续接。
- **文档扩充**：判定总则 10 → 13 条（反推先证据后文字、锁前置时间轴闭合、自检不过不交付）；审片清单 9 → 10 关（新增第 10 关 Seedance 提示词层自检）；穿帮图鉴新增 SD1–SD12 提示词层穿帮；新增通过样例 `assets/example_seedance_prompt.md`。

更早记录：v1.5.0 新增工作流 D 换场交接与 `CHARACTER_POSITION_JUMP` 等检查；v1.0.0 为首个版本（工作流 A/B/C、8 条总则、7 关清单、基础 lint）。完整见 [CHANGELOG.md](CHANGELOG.md)。

## 快速开始

### 安装

```bash
# WorkBuddy（用户级技能）
git clone https://github.com/h729616j-del/hjy729.git ~/.workbuddy/skills/continuity-guard

# Claude Code
git clone https://github.com/h729616j-del/hjy729.git ~/.claude/skills/continuity-guard
```

环境支持上传 Skill 时，直接导入 `SKILL.md` 所在整个目录即可；Seedance 完整导演法建议同时安装 `seedance-ai-film-yhy`。

### 用法示例

对话里出现「穿帮 / 连戏 / 灯光不一致 / 色温漂移 / 反打 / 越轴 / 道具跳位 / 反推提示词 / 参考视频反推 / 换场 / 瞬移」等词会自动触发，也可直接点名：

- `把这段夜戏写成 Seedance 2.6 投喂版提示词，锁好光影和站位`
- `反推这个参考视频的 Seedance 2.5 提示词，标出原片穿帮`
- `这组 6 个镜头有没有灯光穿帮，按 P0/P1 给修复方案`
- `用 continuity-guard 自检这个提示词文件，哪里不对报出来`
- `按反打规则重写这一镜，别把灯写反；出门那镜走换场交接`

## 两个 Lint 脚本

### 1. Seedance 提示词自检（交付前必跑）

```bash
python scripts/seedance_prompt_lint.py assets/example_seedance_prompt.md --duration 6
python scripts/seedance_prompt_lint.py my_prompt.md --json
```

- 输入：纯文本提示词（整文件 = 1 个生成单元）或 Markdown（每个提示词代码块 = 1 个生成单元，标题作单元名；标题含「资产」的章节作资产清单，与正文 `@图片N/@视频N/@音频N` 对账）。
- 退出码：`0` 无 P0/P1（可能仍有 P2）；`1` 存在 P0/P1（阻断）；`2` 文件或格式错误（空文件、代码块未闭合等，脚本自己报错）。
- 样例：`assets/example_seedance_prompt.md`（6 秒，706 字符）→ **P0×0 P1×0 P2×0 通过**。

### 2. 连戏结构化检查

```bash
python scripts/continuity_lint.py assets/example_case.json
python scripts/continuity_lint.py assets/example_case.json --json
```

- 输入 `case.json`（`scene` 连戏圣经 + `shots[]` 每镜声明）；退出码同上。
- 自带带错示例 `assets/example_case.json` → **P0×1（主光与影子同侧）、P1×8（色温漂移、杯子状态倒退、反打未镜像等）、P2×2**。
- 覆盖：同镜主光/影子同侧（P0）、反打未镜像（P1）、未声明色温/时段/道具/角色状态漂移（P1）、运动方向翻转跳轴（P1）、跨镜站位瞬移 `CHARACTER_POSITION_JUMP`（P1），**开口身份硬阻断（`HANDLE_ON_WINDOW` / `WINDOW_DOOR_ADJACENCY_BLOCKED` P0，`DYNAMIC_DOOR_OPEN_BLOCKED` / `OPENING_IDENTITY_UNLOCKED` P1）**，以及空间切换未声明、出画后再入画、开门未登记、新空间词、提示词自由文本矛盾等 P2 启发式提示。
- `seedance_prompt_lint.py` 同样新增开口身份硬阻断：`SD_HANDLE_ON_WINDOW`（P0）、`SD_WINDOW_DOOR_SIDE_COLLISION` / `SD_OPENING_IDENTITY_UNLOCKED` / `SD_DYNAMIC_DOOR_OPEN`（P1）。窗门同侧且含开门动作时，必须拆成「出口镜（窗在画外）+ 入口镜（B 场独立首帧）」，并在锁里写「窗固定不可开启、窗框无把手、唯一出口是木门」。

全部错误码的级别、含义、修复与回报模板见 `references/self-check-errors.md`。

## 示例

| 路径 | 内容 |
|---|---|
| `assets/example_seedance_prompt.md` | Seedance 2.6 投喂版通过样例：资产包 + 锁前置 + 0-2/2-4/4-6s 时间轴 + 声音 + 禁止项（P0×0 P1×0 P2×0） |
| `assets/example_case.json` | 故意埋错的 `case.json`（P0×1 P1×8 P2×2），用于 `continuity_lint.py` 自测 |
| `examples/S03_night_living_room/S03_living_room_night.md` | 连戏圣经 v4：光影锁、轴线反打换算、道具/角色状态、变更记录、门外走廊 E04 |
| `examples/S03_night_living_room/S03_prompts.md` | 5 镜 × 6 秒 H3 T2VA 实测提示词（兼容历史示例；Seedance 写法见 `seedance-2x.md`） |
| `examples/S03_night_living_room/S03_living_room_night.json` | 终稿 case：`continuity_lint` P0×0 P1×0 P2×0 |

示例演示了三类连戏处理：反打镜像；剧情性变化登记（咖啡满→半、手机放下、关灯暖光→月光）；角色出门换场（S03-05 开门进入 4300K 冷白走廊，用 `transition` + `positions` 交接 反打画右 = 主机位画左）。

## 仓库结构

```text
continuity-guard/
├── SKILL.md                         # 主技能 v2：5 个工作流、三把锁、自检报错协议、13 条总则、两个 lint 用法
├── references/
│   ├── seedance-2x.md               # Seedance 2.5/2.6 规格、四段式/投喂版结构、资产绑定、时间轴、字符预算、自检
│   ├── reverse-prompting.md         # 工作流 E 反推提示词：探针 → 16 项拆解 → 反推圣经 → 资产包 → 投喂版 → 自检
│   ├── self-check-errors.md         # 自检报错协议 + E/CL/SD 全错误码 + 报错输出格式 + 交付闸门
│   ├── prompt-injection.md          # 中文/英文三句式锚点、反打对照、锁定/变化句、Seedance/H3 嵌入、补丁模板
│   ├── lighting-logic.md            # 色温表、太阳高度与影长、主光方向面部特征、13 种场景默认灯光
│   ├── blooper-taxonomy.md          # 穿帮图鉴（L/S/P/C/T/A/X + SD1–SD12 提示词层）+ 定级口径
│   ├── transition-handoff.md        # 换场交接：交接表、坐标换算、门几何锁、中文/英文模板、跨场 X1–X12
│   └── checklist.md                 # 10 关审片清单（含第 10 关 Seedance 提示词自检）+ P0/P1/P2 定级
├── assets/
│   ├── continuity-bible-template.md # 连戏圣经模板（含 5.5 换场交接表）
│   ├── reverse-prompt-template.md   # 反推提示词交付模板
│   ├── qc-report-template.md        # 审片报告模板
│   ├── example_seedance_prompt.md   # Seedance 2.6 投喂版通过样例
│   └── example_case.json            # 带错示例 case（seedance 无关，供 continuity_lint 自测）
├── scripts/
│   ├── seedance_prompt_lint.py      # Seedance 2.5/2.6 提示词自检（纯标准库）
│   └── continuity_lint.py           # 结构化连戏检查（纯标准库）
└── examples/
    └── S03_night_living_room/       # 5 镜实测案例：圣经 v4 + 提示词 + 终稿 case
```

## 十六条判定总则

没时间看参考文档时，记住这 16 条：

1. **一镜一主光**：主光来自某侧，影子必落向相反侧。
2. **有影必有源，硬影必直射**：画面里找不到光源解释的硬影子，是穿帮。
3. **实用光源入画或有动机**：台灯亮着就该看得到灯，或上一镜已建立它的存在。
4. **时间锁死**：同一场戏里窗外天光、太阳高度、影长不变；变必须有剧情过渡并更新圣经。
5. **色温不无故漂移**：主光色温前后差超过约 1000K 且无动机即穿帮。
6. **反打必镜像**：反打里窗、灯、门、家具的屏幕左右与主机位相反；照抄主机位描述 = 反打拍成同一方向。
7. **轴线不越**：非反打镜头里，角色左右站位、运动方向、视线方向不得翻转。
8. **状态只进不退**：杯子不会自己变满、门不会自己关上、干头发不会自己变湿。
9. **换场先交接**：上一镜终点（世界坐标）= 下一镜起点；随身物、服装、门状态、出画方向一并交接。
10. **门是两空间的镜像轴**：门内看门外与门外看门内互为反打，左右镜像；铰链侧、开向、状态跨镜延续。
11. **反推先证据后文字**：先看帧、光、影、道具和声音再写提示词；看不清标 `(推断)`，不把原片崩坏当风格学。
12. **锁前置、时间轴闭合**：Seedance 投喂版先写连续性锁再写时间轴；时间轴从 0 到单元结束，不留空档/重叠；>4000 字符先拆单元，删复述不删锁。
13. **自检不过不交付**：脚本报 P0/P1 就把错误码说出来并先修；P2 逐条交代；没跑自检要明说，不许口头「已通过」。
14. **开口身份锁（v2.3）**：窗固定不可开启、窗框无把手，门是唯一出口；窗门同侧 / 相邻且含开门动作时禁用 doorway_reveal，必须拆出口镜 + 入口镜；动态开门禁用单镜从关演到开，铰链与把手只写一次。
15. **单单元变化预算 ≤2（v3.0）**：一个生成单元最多同时承载 2 项高难变化（换空间 / 主光切换 / 影向翻转 / 动态开门 / 换装淋湿 / 手持物状态变化 / 时段变化 / 反打换轴）；超了拆独立单元，别靠加字硬扛。
16. **提示词要可执行（v3.0）**：同句主光与影子必反向；光变句写清「第几秒 + 触发动作 + 新影向」；切镜段首句复述光向/状态；手持物操作逐段锁「始终在左手/右手」；反打换轴必写镜像或轴线同侧；`@图片N` 必写「只参考…、不参考…」。

## 边界

- 不编造素材里没有的设定；缺信息按默认表补齐并标 `(默认)`；反推看不清标 `(推断)`。
- 两个脚本只做确定性核对；开口身份、中文光影同侧、单单元变化预算、未登记光变已是 P0/P1 硬阻断，英文自由文本的方向/色温/时间线索仍只给 P2 启发式提示；表演自然度、镜头审美、版权判断由人工负责。
- 反推不搬运受版权保护的原片真人长相、台词、音乐、字幕水印；默认换用户资产或原创元素。
- 技能本身不生成图像或视频，只产出圣经、反推拆解、提示词、自检报错与审片结论。

## 版本与更新

当前版本 **v3.0.0**（2026-12-30），对应 git tag `v3.0.0`。完整记录见 [CHANGELOG.md](CHANGELOG.md)。

| 版本 | 日期 | 内容 |
|---|---|---|
| v3.0.0 | 2026-12-30 | 正式大版本定版：版本号由 2.4.1 升为 3.0.0，规范/脚本/文档版本标注统一；完整继承开口身份 + 提示词精度硬阻断与 30/30 端到端测试 |
| v2.4.1 | 2026-12-30 | 测试修复：光变无触发锚点正则排除时间段标签、变化预算排除「不反打/不越轴」否定式误计 |
| v2.4.0 | 2026-12-30 | 提示词精度与镜头可执行性硬阻断（光影同侧 / 变化预算 ≤2 / 光变新影向 / 切镜复述 / 手持锁手 / 反打镜像）；总则 16 条 |
| v2.3.0 | 2026-12-25 | 开口身份硬阻断（窗框长把手 / 窗门同侧开门 / 动态开门 P0/P1）；反推补开口身份逐帧审计；总则 14 条 |
| v2.0.0 | 2026-12-24 | Seedance 2.5/2.6 主用；新增工作流 E 反推提示词；自检报错协议 + `seedance_prompt_lint.py`；总则 13 条、清单 10 关；SD 类穿帮 |
| v1.5.0 | 2026-12-24 | 新增工作流 D 换场交接；lint 增跨镜站位 / 空间切换检查；总则 10 条、清单 9 关 |
| v1.0.0 | 2026-12-20 | 首个版本：工作流 A/B/C、8 条总则、7 关清单、基础 lint、4 镜示例 |

```bash
# 安装当前版本 v3.0.0
git clone --branch v3.0.0 https://github.com/h729616j-del/hjy729.git ~/.workbuddy/skills/continuity-guard

# 安装上一版本 v2.4.1 / v2.4.0 / v2.3.0 / v2.0.0 / v1.5.0 / v1.0.0
git clone --branch v2.4.1 https://github.com/h729616j-del/hjy729.git ~/.workbuddy/skills/continuity-guard
git clone --branch v2.4.0 https://github.com/h729616j-del/hjy729.git ~/.workbuddy/skills/continuity-guard
git clone --branch v2.3.0 https://github.com/h729616j-del/hjy729.git ~/.workbuddy/skills/continuity-guard
git clone --branch v2.0.0 https://github.com/h729616j-del/hjy729.git ~/.workbuddy/skills/continuity-guard
git clone --branch v1.5.0 https://github.com/h729616j-del/hjy729.git ~/.workbuddy/skills/continuity-guard
git clone --branch v1.0.0 https://github.com/h729616j-del/hjy729.git ~/.workbuddy/skills/continuity-guard
```

## License

[MIT](LICENSE)

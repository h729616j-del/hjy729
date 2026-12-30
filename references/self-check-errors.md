# 自检与报错协议（写提示词 / 反推 / 审片都适用）

> 核心：**哪里出问题，就带错误码把问题说出来；不许静默通过，不许把没跑自检说成通过。**
> 本技能所有工作流（A 建锁、B 逐镜注入、C 审片、D 换场交接、E 反推提示词）在交付前都受本协议约束。

## 1. 铁律

1. **有脚本就跑**：手里有提示词文件 / 结构化 `case.json` 时，必须运行 `seedance_prompt_lint.py` / `continuity_lint.py`，把输出的 `结果：…` 原文（可精简重复）写进回复。
2. **P0/P1 未清零 ≠ 通过**：存在任何 P0 或 P1，只能写「**未通过自检，阻断项如下**」，不得写「已完成 / 已通过 / 可以直接投喂」。
3. **P2 也要露出来**：逐条给「采纳修复 / 保留理由」，不许静默忽略。
4. **脚本自己报错也要转述**：退出码 `2`（文件不存在、空文件、代码块未闭合、JSON 解析失败等）时，原样报告错误并停下，不假装成功；不能自行修复的写明缺什么。
5. **没跑自检必须声明**：只给口述提示词、没有文件或环境没有 Python 时，回复里必须写 `【自检未运行】原因：…；已人工按 checklist 第 10 关核对：…`。
6. **先报错，再给成品**：发现输入/素材/要求本身有冲突时，先列错误码与影响，再给可行方案（二选一或降级方案），不替用户硬编。

## 2. 报错输出格式

回复中用下面固定格式（可以放在正文末尾「自检报错」小节）：

```text
【自检结果】seedance_prompt_lint：P0×0  P1×1  P2×2 · 不通过
[S-SD-05 · P1] 单元 S03-02 · SD_CHAR_OVER_HARD
  问题：字符数 4321 超过 4000（2.6 有静默截断风险，尾部禁止项会被切掉）
  修复：把第 2 单元拆成 2 段 ≤15s，锁前置，删环境复述（不删锁）
状态：阻断交付，待修
```

- 第一行给「脚本名 + 计数 + 通过/不通过 + 退出码」。
- 每条带：`[编号 · 级别] 单元/镜头 · 错误码` + 问题 + 修复。
- 结尾给 `状态：阻断交付 / 可交付（P2 已确认）`。

## 3. 手工流程错误（E 类，模型自己触发时报）

| 编号 | 什么时候报 | 回复里怎么写 |
|---|---|---|
| `E01 输入缺失` | 缺少必需素材（无画面/无提示词/无圣经/无剧本），或反推视频无法读取 | 「缺 X，无法做 Y；需要你补 X，或我按默认补齐并标 `(默认)`」 |
| `E02 事实无法确定` | 主光方向、时段、人物站位、道具状态在素材里没有写清楚 | 「X 未写，按默认表取 Y（标记 `(默认)`）；如不对请纠正」并写入圣经 |
| `E03 参考媒体冲突` | 首帧/末帧/参考图之间光向、色温、服装、道具互相矛盾 | 「`<图A>` 与 `<图B>` 光向相反（A 画左 / B 画右），先换图或二选一；不改图的话生成必漂」 |
| `E04 素材探测失败` | ffprobe/ffmpeg 不可用、视频损坏、抽帧或切镜探测失败 | 「探测失败：<原因>；改用手动抽帧，反推结果标注『未探测切点，切镜为推断』」 |
| `E05 图文矛盾` | 提示词描述与首帧/参考图锁定的光向、陈设矛盾 | 「文本写光自画右、图是画左光，模型会二选一；已把文本改为与图一致」 |
| `E06 要求超出硬约束` | 时长超 30s 未拆、台词装不下、15s 装不下节拍、>4000 字符不愿删锁、用户要求逐帧复刻受版权保护片段 | 「超硬约束：…；可行方案 A 拆单元 / B 砍节拍 / C 换原创元素」 |
| `E07 剧情性变化未登记` | 用户要求改关灯/换装/换场/道具消失，但旧圣经或前一镜未登记变化 | 「这属于剧情性变化：已加变更记录（版本 +1、生效镜、旧→新、原因）；未登记的话就是穿帮」 |
| `E08 自检未运行` | 没有文件可跑脚本 / Python 不可用 / 用户只要口述建议 | 「结构化自检未运行（原因）；已人工核对清单第 10 关」 |
| `E09 反推上限` | 反推参考视频/成片时 | 先声明：「反推只能从画面挖细，拿不到原作者提示词，不保证 100% 一致；看不清的标『推断』」 |

## 4. 连戏结构化检查（CL 类，`continuity_lint.py` 报）

脚本退出码：`0` 无 P0/P1；`1` 有 P0/P1；`2` 文件/格式错误。错误码原样使用，不翻译。

| 错误码 | 默认级别 | 含义 |
|---|---|---|
| `BIBLE_LIGHT_SHADOW_CONTRADICTION` | P0 | 圣经自身主光与影子同侧 |
| `LIGHT_SHADOW_CONTRADICTION` | P0 | 本镜主光与影子方向同侧 / 矛盾 |
| `REVERSE_NOT_MIRRORED` | P1 | 反打镜头没有镜像光向 |
| `SHADOW_DIRECTION_MISMATCH` | P1 | 影子方向与主光不对应 |
| `REVERSE_SIDES_NOT_SWAPPED` | P1 | 反打镜头角色左右站位没对调 |
| `COLOR_TEMP_DRIFT` | P1 | 未声明的主光色温漂移（>约 1000K） |
| `TIME_OF_DAY_DRIFT` | P0 | 未声明的时段变化（夜→昼等） |
| `PROP_STATE_DRIFT` | P1 | 道具可数状态无因倒退（半杯→满、灭→亮等） |
| `PROP_LOCATION_DRIFT` | P1 | 道具位置漂移（按主机位坐标） |
| `CHARACTER_STATE_DRIFT` | P1 | 角色服装/发型/干湿/手持物倒退 |
| `AXIS_SIDES_SWAPPED` | P1 | 非反打镜左右站位翻转（越轴） |
| `SCREEN_DIRECTION_FLIP` | P1 / P2 | 运动方向跨镜翻转（跳轴） |
| `CHARACTER_POSITION_JUMP` | P1 | 跨镜起点接不上上一镜终点（站位瞬移） |
| `KEY_SIDE_DIFFERS_FROM_MASTER` | P2 | 反打主光侧与主机位不符（可能是有意，但需确认） |
| `SPACE_CHANGE_UNDECLARED` | P2 | 切到新空间但未声明 `transition` |
| `CHARACTER_REENTRY_UNDECLARED` | P2 | 出画后再入画未声明入画/换场 |
| `DOOR_ACTION_UNTRACKED` | P2 | 写了开门/出门但门状态未登记 |
| `SPACE_CHANGE_HINT` | P2 | 提示词出现新空间词但无 `transition` / `space` 声明 |
| `HANDLE_ON_WINDOW` | P0 | `scene.openings` 中窗被标为 `operable: true` 或 `handle: true`：窗框会长门把手或被推开 |
| `WINDOW_DOOR_ADJACENCY_BLOCKED` | P0 | 窗与门同侧 / 相邻且本镜含开门或跨场动作，未拆镜：会把窗当门开（X13） |
| `DYNAMIC_DOOR_OPEN_BLOCKED` | P1 | `doorway_reveal` 同镜从门关闭演到推开门，未拆镜：铰链与把手动态换边（X14） |
| `OPENING_IDENTITY_UNLOCKED` | P1 | 窗门同侧 / 相邻但未声明开口身份锁（窗不可开、门为唯一出口） |
| `PRACTICALS_MISSING` / `NEW_PRACTICAL_NOT_IN_BIBLE` | P2 | 实用光源列表与圣经不一致 |
| `PROP_NOT_IN_BIBLE` / `CHARACTER_NOT_IN_BIBLE` | P2 | 出现圣经没登记的道具 / 角色 |
| `PROMPT_LIGHT_SHADOW_SAME_SIDE` | P0 | 中文提示词同一句内主光与影子落向同侧（物理不成立） |
| `LIGHT_CHANGE_UNDECLARED_IN_TEXT` | P1 | 中文提示词写了主光切换/影向翻转，本镜未声明 `lighting_change` 或 `overrides` |
| `CHANGE_BUDGET_OVERLOAD` | P1 | 单镜高难变化 >2 项（换空间/光影变更/开门/时段/角色服装手持/道具变化），须拆镜 |
| `PROMPT_SIDE_CONFLICT` / `PROMPT_SIDE_HINT_CONFLICT` / `PROMPT_SHADOW_CONFLICT` / `PROMPT_COLOR_HINT` / `PROMPT_TIME_CUE` | P2 | 英文提示词自由文本的方向/色温/时间线索与字段或圣经可能矛盾（启发式，需人工复核） |

## 5. Seedance 提示词检查（SD 类，`seedance_prompt_lint.py` 报）

脚本退出码：`0` 无 P0/P1；`1` 有 P0/P1；`2` 文件/格式错误。

| 错误码 | 级别 | 抓什么 / 怎么修 |
|---|---|---|
| `SD_TIME_INVALID` | P1 | 时间段终点 ≤ 起点或起点为负。改成合法「起点-终点s：」 |
| `SD_TIME_START_NOT_ZERO` | P1 | 第一段不从 0s 开始（开头无指令）。补 0s 开场或改起点 |
| `SD_TIME_ORDER` | P1 | 时间段顺序错乱。按时间先后排 |
| `SD_TIME_OVERLAP` | P1 | 两段时间重叠，指令冲突。后段起点改为前段终点 |
| `SD_TIME_GAP` | P1 | 两段之间有空档，空档无动作/光影指令。接上或补段 |
| `SD_DURATION_MISMATCH` | P1 | 最后一段结束 ≠ `--duration`。改末段或改参数 |
| `SD_UNIT_TOO_LONG` | P1 | 单元 >30s（2.5/2.6 单次上限）。拆 ≤15s 单元 |
| `SD_UNIT_TOO_SHORT` | P2 | 单元 <4s。补到 ≥4s 或确认入口支持 |
| `SD_NO_TIME_SEGMENTS` | P1 | 没有时间轴分段。按「0-3s：…」覆盖整个单元 |
| `SD_CHAR_OVER_HARD` | P1 | 单单元 >4000 字符（2.6 有静默截断风险）。拆单元 / 删复述留锁 / 锁前置 |
| `SD_CHAR_OVER_MAX` | P1 | 超过 `--max-chars` 自定义上限。压缩或拆单元 |
| `SD_CHAR_OVER_BUDGET` | P2 | 超过该时长段建议预算（≤10s 2600 / 11–15s 3800）。接近截断线，建议压缩 |
| `SD_CHAR_UNDER_DENSITY` | P2 | 低于建议下限（≤10s 700 / 11–15s 1000）。锁可能没写全，补机位/光/位/状态/声音 |
| `SD_PLACEHOLDER_LEFT` | P1 | 残留 `<人物>`/`<地点>`/TODO/待填/XXX 等占位符。替换成最终值 |
| `SD_SUBTITLE_RULE_MISSING` | P1 | 没有「不要字幕」类禁止句（台词字幕高发 D01）。段末与收口各写一次 |
| `SD_BGM_RULE_MISSING` | P2 | 没有「不要 BGM」类禁止句，模型可能自铺配乐 |
| `SD_WATERMARK_RULE_MISSING` | P2 | 没有「不要水印/角标」类禁止句 |
| `SD_SOUND_MISSING` | P2 | 没有台词/音效/环境声/音乐层。补声音分层与动作绑定音效 |
| `SD_LIGHT_ANCHOR_MISSING` | P1 | 没有主光/光源/色温锚点，每段会随机打光。时间轴前加连续性锁，每段首句重申 |
| `SD_SHADOW_ANCHOR_MISSING` | P2 | 没有影子/逆光/侧光方向描述。补影子句且与主光相反 |
| `SD_STATE_ANCHOR_MISSING` | P2 | 没有站位/左右/位置/保持/锁定类状态锚点。补站位与道具状态锁 |
| `SD_ASSET_UNKNOWN` | P1 | 正文引用了 `@图片N` 但资产清单没登记（编号错位风险）。补清单或改编号 |
| `SD_ASSET_UNUSED` | P2 | 资产清单登记了但正文没引用（资产不生效）。删掉或正文补绑定 |
| `SD_ASSET_TABLE_MISSING` | P2 | 用了 `@图片N` 但文档没有「资产」章节可对账。加「## 资产包」 |
| `SD_ASSET_NOT_BOUND` | P2 | 有资产清单但正文没有任何 `@` 绑定，资产白传 |
| `SD_ASSET_NO_BINDING` | P2 | 全文无任何 `@` 资产绑定；纯文生只适合试方向 |
| `SD_HANDLE_ON_WINDOW` | P0 | 「把手」紧贴「窗」且未归属到门，模型会把门把手画在窗框上（X13） | 写「深绿木门的黄铜把手」+「窗框固定、无把手、不可开启」；必要时拆镜 |
| `SD_WINDOW_DOOR_SIDE_COLLISION` | P1 | 窗与门都写在同侧且含开门/门把手动作，窗会被当成门开（X13） | 拆出口镜（窗在画外）+ 入口镜（B 场独立首帧）；或改构图分离窗门 + 补开口身份锁 |
| `SD_OPENING_IDENTITY_UNLOCKED` | P1 | 窗、门与开门动作同单元，但锁里没写「窗固定不可开启、窗框无把手、唯一出口是木门」 | 把开口身份锁前置到连续性锁；同侧时先按上条拆镜，不靠加字硬扛 |
| `SD_DYNAMIC_DOOR_OPEN` | P1 | 同单元从「门关闭」演到「推开门」，动态开门会重画门板导致铰链/把手换边（X14） | 出口镜停在「手搭门把、门仍关闭」，入口镜用「门已向外敞开」首帧锁门板 |
| `SD_LIGHT_SHADOW_SAME_SIDE` | P0 | 同一句里主光自画左/右来、影子也落向同侧。把影向改为相反侧 |
| `SD_CHANGE_BUDGET_OVERLOAD` | P1 | 单单元高难变化 >2 项（换空间/主光切换/影向翻转/动态开门/服装干湿/手持变化/时段/反打）。拆独立单元，每段 ≤2 项 |
| `SD_LIGHT_SWITCH_NO_SHADOW_TARGET` | P1 | 光变句没写变化后的影子落向。补「影子随即改落向画右」 |
| `SD_LIGHT_SWITCH_NO_TRIGGER` | P2 | 光变句没有秒数或触发动作锚点。补「第 3 秒门开瞬间」 |
| `SD_SEGMENT_OVERDENSE` | P1 | 单段 <2s 却含切镜/开门/光变等动作。拉长到 ≥2s 或拆单元 |
| `SD_CUT_NO_REANCHOR` | P1 | 以切镜开头的段没有重申光向/影向/站位/道具状态。段首补锚点句 |
| `SD_CUT_TOO_FREQUENT` | P2 | 切镜段数超过时长 ÷3（且 >3 段）。合并连续动作或拆单元 |
| `SD_HANDHELD_UNLOCKED` | P1 | 手持物操作段没有锁「始终在左手/右手」。逐段补锁手句 |
| `SD_ASSET_NO_SCOPE` | P2 | `@图片N` 绑定句没写「只参考…、不参考…」。补范围限定防误抄光线/背景 |
| `SD_AXIS_FLIP_UNLOCKED` | P1 | 出现反打/换轴但未写镜像或轴线同侧。补约束 |
| `SD_TIME_OF_DAY_CONFLICT` | P1 | 同单元同时出现未否定的夜戏词与白昼词。统一时段或拆单元 |
| `SD_DURATION_ARG_IGNORED` | P2 | 多单元文档传了 `--duration` 被忽略（按各单元末段时间推断） |

## 6. 交付前闸门（Gate）

```text
种子检查：脚本存在且可运行？ —— 否 → E08，人工过 checklist 第 9/10 关
提示词自检：seedance_prompt_lint —— 退出码 0？ —— 否 → 先报错、修 P1、重跑
连戏自检：有 case.json 就跑 continuity_lint —— 退出码 0？ —— 否 → 先报错、修 P0/P1、重跑
人工 P2：逐条说明采纳或保留理由
最终回复第一段：给「自检结果 / 阻断项 / 是否可投喂」
```

## 7. 回话样例

**通过时：**

```text
自检结果：seedance_prompt_lint P0×0 P1×0 P2×0 · 通过（退出码 0）
continuity_lint：P0×0 P1×0 P2×0 · 通过（退出码 0）
可投喂；3 条 P2 已确认保留（理由：…）。
```

**不通过时：**

```text
自检结果：seedance_prompt_lint P0×0 P1×2 P2×1 · 不通过（退出码 1）→ 阻断交付
- [S-SD-04 · P1] S03-02 · SD_TIME_GAP：2–4s 与 5–8s 之间缺 4–5s。修复：第二段起点改为 4s。
- [S-SD-09 · P1] S03-02 · SD_CHAR_OVER_HARD：4120 字符 >4000。修复：拆成两单元或删复述。
- [S-SD-14 · P2] S03-02 · SD_SHADOW_ANCHOR_MISSING：补「软影自画右落向画左」。
先修完两条 P1 重跑，再交付；不要按当前文本直接投喂。
```

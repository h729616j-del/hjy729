# 换场交接：角色从 A 空间走到 B 空间

**适用**：角色出门、穿过走廊、走进另一个房间、下楼到街道、从 A 场切到 B 场；以及"一个镜头里从客厅跟出门到走廊"的门洞揭示镜。

换场是 AI 视频穿帮的重灾区。原因很具体：**A 场和 B 场是两次独立生成，模型不会记得角色上一镜站在哪、手里拿着什么、门朝哪开、门外长什么样。** 如果提示词不把这些写成可核对的句子，它每次都会重新想象一遍。

> 铁律：**上一镜终点（世界坐标）= 下一镜起点（世界坐标）。** 不成立就是瞬移（P0/P1），不是"剪辑节奏"。

---

## 1. 先拆三类镜

| 类型 | 例子 | 写法 | 要点 |
|---|---|---|---|
| **出口镜 exit** | 客厅里 LIN 起身、走向门、开门、出画 | 仍留在 A 场的空间/光/陈设，只加"门打开"和"人出画" | 人物**终点**要明确：在画内某侧，或 `off-screen` |
| **入口镜 entry** | 走廊里 LIN 从门里走出来，带上门 | 完整的 B 场圣经（光源、陈设、材质、色温） | 人物**起点**必须接出口镜的世界坐标；门在 B 场的哪一侧也要镜像 |
| **门洞揭示镜 doorway reveal** | 一个镜头内：人走到门边开门，镜头留在室内看门外 | 前段 A 场光/陈设 → 开门动作 → 门外只露 B 场的 1–2 个标志物 + 溢光 | 机位没动，**仍是 A 场机位**；门外信息要克制，别让 B 场陈设蔓延进 A 场 |

**AI 生成优先拆成 出口镜 + 入口镜 两镜**（各自独立 5–6 秒最稳）。非要一镜到底时，遵守 §5 的硬约束。

---

## 2. 交接表（写任何跨场镜前先填）

对每个跨场角色填一行，出口镜和入口镜两边都要照此写进提示词：

| 项目 | 出口镜结束时的值 | 入口镜开始时的值 | 备注 |
|---|---|---|---|
| 角色 | LIN | LIN | 同名、同参考图 |
| 世界坐标站位 | 门边（主机位画左） | 从画左画外入画 / 在门内 | 两边换算后必须一致 |
| 本机位屏幕位置 | 左（或 off-screen） | 右（反打入画时） | 反打左右镜像 |
| 出画 / 入画方向 | 朝画左出画 / 朝门口走 | 从画右入画 | 方向在**世界坐标**上连续 |
| 服装 / 鞋 / 外套穿脱 | 灰针织开衫、深色长裤 | 同左，未变 | 换场最容易"换装" |
| 发型 / 干湿 / 妆 | 深色披肩发，干爽 | 同左 | 淋雨后到室内仍是湿的 |
| 手持 / 随身物 | 无 | 无 | 包、伞、手机、钥匙容易凭空消失 |
| 门的状态 | 开 → 半掩 | 已开着一道缝 | `props.door` 跨镜延续 |
| 情绪 / 呼吸 / 步态 | 疲惫、慢步 | 停顿一下、轻呼气 | 可选，但能减少"换了个人" |

**状态句模板（入口镜开头）：**
`LIN, still in the grey knit cardigan with loose dark hair, steps in through the door at frame-right from the corridor, her hands empty, her hair still dry.`
—— 把「still in / still dry / hands empty」写出来，模型才会继承。

---

## 3. 世界坐标 ↔ 屏幕坐标

`positions` 在 JSON 里永远填**当前机位屏幕上的左右**，lint 会自动换算成世界坐标再比对：

| 机位 | 字段填 `left` | lint 换算世界坐标 |
|---|---|---|
| master（主机位） | 画面左 | left |
| reverse（反打） | 画面左 | **right**（镜像） |

所以最常见错误是：**反打镜结束时人站画右，下一镜切回主机位，写"人从画右走向画左的门"**——反打画右 = 世界左侧 = 主机位画左，正确写法是起点 `frame-left`。
写提示词时把上一镜的站位先换算到世界坐标，再换算回本镜屏幕坐标，别直接抄上一镜的 `frame-left / frame-right`。

**出画 / 入画**：同一世界方向连续即可。人物从画面左侧出画，下一镜若机位方向相同，从画面左侧以外入画/已在画内左侧；只有切到反打才镜像成画右。相反方向必须有动机（掉头走回来）。

---

## 4. 门 / 通道几何锁

写进圣经（或过渡镜说明）的 7 项，缺一项模型就会自由发挥：

1. **门的位置**：哪面墙、主机位画左还是画右（如：后墙画左）。
2. **铰链侧**：从室内看铰链在左还是右（决定门往哪边转、门把手在哪只手）。
3. **开向**：内开（往客厅）还是外开（往走廊）；AI 默认经常画反。
4. **门板与门框外观**：颜色、材质、是否有门镜 / 门牌 / 猫眼。
5. **门外第一眼**：走廊还是街道、墙面颜色、地面材质、顶灯 / 壁灯、电梯门 / 楼梯 / EXIT 灯——只列 2–4 个标志物，多了模型会糊。
6. **门两侧互为反打**：室内朝门看（主机位）门在画左，则门外朝室内看（门外机位）门框在画右、室内陈设在画左；室内反打看门则门在画右。三张表互相对齐。
7. **门后声音与空气**：走廊荧光灯嗡鸣 / 电梯声 / 电梯口冷风，提示词里写 1 句能帮模型把门外空间"当真"。

示例（S03 夜戏 · E04 走廊）：

| 视角 | 门的位置 | 门内可见 | 门外可见 | 光从哪来 / 影向哪 |
|---|---|---|---|---|
| 室内主机位 | 后墙画左 | 客厅、暗台灯、茶几 | 透过门洞：走廊 | 开门后走廊 4300K 自画左灌入，影向画右 |
| 室内反打 | 后墙画右 | 客厅镜像 | 门洞另一侧 | 镜像：光自画右来，影向画左 |
| 门外走廊机位 | 走廊一侧（与室内左右相反） | 透过门洞看客厅 | 走廊 | 走廊顶灯 4300K 为主光，室内月光 7000K 为辅 |

---

## 5. 一镜到底穿门（doorway reveal）硬约束

如果确实要用单个 6 秒 prompt 拍"从 A 场走出门到 B 场"：

1. **机位不动就仍是 A 场机位**：宣布的主光、陈设、左右方位全按 A 场写；B 场只是"门洞里看到的东西"。
2. **门打开前不要描述 B 场**：先写 A 场的光、人、动作，再写 `as she turns the handle and swings the door open, revealing ...`。
3. **门外只写 2–4 个标志物 + 光线色温**，别把 B 场整段圣经塞进来。
4. **开门即换光**：写明"暖光/月光死掉 → 新光色温从哪侧灌入 → 影子改向哪"，一镜只允许一次主光切换，并给动机（开灯/开门/进新空间）。
5. **人物终点**必须可推算：走门 → 在画内门口或出画；人物起点必须接上一镜世界坐标。
6. **只能做一次空间揭示**。想让人走到走廊深处再回头关灯，拆成入口镜，别塞进同一段。

---

## 6. 光溢出与曝光过渡

- 开门瞬间：门内原有光（如月光 7000K）不消失，但**退为环境辅光**；走廊荧光 4300K 成为新主光，写在门洞同句里：`Cold fluorescent light (4300K) from the corridor floods in through the doorway at frame-left, casting long soft shadows toward frame-right.`
- 影向必须与溢出光相反；旧光方向别同时保留两个主光。
- 切到走廊内的入口镜：主光换成顶灯（直射偏硬、在脚底与眼窝留暗影），色温与出口镜的溢出光一致（±1000K 内）；窗外月光只能作辅光。
- 关门 = 反方向的光消失：先写 `the cold sliver narrows and vanishes` 再回到旧主光，不能直接跳。

---

## 7. 提示词模板（英文，直接改写）

### 出口镜（留在客厅，走向门）

`LIN, still in the grey knit cardigan with loose dark hair, stands at frame-left beside the dark side table... She turns toward the closed pale wooden door on the back wall at frame-left, takes a few short steps to it, turns the handle and swings the door open. Cold pale green-white fluorescent light (4300K) from the corridor floods in through the doorway at frame-left, casting long soft shadows toward frame-right... She steps over the threshold and disappears from view into the corridor.`

### 入口镜（走廊里，从门入画）

`A narrow apartment corridor at night, lit by a cold pale green-white ceiling tube (4300K) at frame-left... The pale wooden door to the flat sits at frame-right; it opens and LIN, still in the grey knit cardigan with loose dark hair, steps out from the doorway at frame-right into the corridor, her hands empty... Hard-ish overhead shadows sit under her feet and fall toward frame-left.`

### 门洞揭示镜（一镜到底）

`A medium-wide shot from the master side of the living room at night... LIN stands at frame-left beside the dark side table where the previous shot left her. She turns toward the closed pale wooden door at frame-left, swings it open; beyond the doorway a narrow corridor of pale green-grey walls, a metal elevator door and a red EXIT sign appears, washed in cold fluorescent light (4300K) from a ceiling tube. The cold light spills through the doorway at frame-left, shadows now stretched toward frame-right...`

### Seedance 2.5/2.6 中文交接句（默认模型用这套，写进各生成单元）

- **出口镜（客厅 → 门口）**：连续性锁先写 `夜戏客厅，画左台灯暖 3000K 主光、软影向画右；LIN 在画左暗台灯边几旁，后墙画左浅色木门关闭`；时间段写 `2-4s：LIN 向右短步走到画左木门前，转动把手向内拉开门；门外是灰绿墙面窄走廊，4300K 冷白荧光顶灯，金属电梯门与红色 EXIT 灯；走廊冷光从画左门口灌入，长软影自画左落向画右。4-6s：她跨过门槛从画左门口出画，带上门至虚掩；画左门缝剩一道竖直冷光，客厅只剩画右月光 7000K。`
- **入口镜（走廊里，从门入画）**：连续性锁 `夜走廊，4300K 冷白顶灯偏硬、脚下短影向画左；浅色木门在画右，虚掩状态承接上一镜；LIN 仍穿灰色针织开衫、深色及肩发、双手空着`；时间段写 `0-2s：浅色木门在画右被推开，LIN 从门内跨进走廊入画，先看向画左电梯方向。`（`仍穿…` `双手空着` `承接上一镜` 是状态连续关键词）
- **门洞揭示镜（一镜跨场，≤6 秒）**：`连续性锁：客厅夜戏，画左暖 3000K 主光、软影向画右；LIN 在画左暗台灯边几旁；画左木门关闭。0-2s：她走到画左木门、拉开门；门外露出窄走廊，灰绿墙、水泥地、金属电梯门、红色 EXIT 灯，4300K 冷白荧光从画左门口灌入，长软影自画左落向画右。2-6s：她跨过门槛走进走廊、回头看一眼，把门带到虚掩；门缝竖直冷光留在客厅画左，暖灯保持熄灭。`
- **检查**：出口镜/入口镜/门洞揭示镜各自是独立生成单元时，下一单元开头必须逐字复述上一单元结束状态；门状态从 `关闭` → `虚掩/打开` 要写进连续性锁并跨单元保持，不能下一镜又自动关上。反打换算与门几何锁仍按 §3–§4。

---

## 8. 跨场常见穿帮速查（X1–X12）

| 编号 | 现象 | 根因 | 修复 |
|---|---|---|---|
| X1 | 上镜在画右，下镜起点却在画左（或反向），像瞬移 | 没做反打→主机位的屏幕↔世界换算 | 算世界坐标；lint `CHARACTER_POSITION_JUMP` |
| X2 | 角色在反打里出门，下一镜回到主机位时从沙发一侧冒出来 | 直接抄了上一镜屏幕方向 | 起点改到对应世界坐标侧；重写起点句 |
| X3 | 出门前穿外套，走廊里变单衣 / 围巾消失 | 跨场没重申服装 | 入口镜写 `still wearing...`；用同一角色参考图 |
| X4 | 手里拿的手机/钥匙/包出门后消失 | 随身物没写进交接 | 交接表列出手持物；两镜各写一次 |
| X5 | 门外走廊/街道和门内不是同一栋楼（墙色、门板材质对不上） | B 场没建圣经或和门框描述冲突 | 建门外场景圣经；门板颜色材质写死；核对门口衔接 |
| X6 | 门把手左右换了、铰链换边、门往反方向开 | 没写铰链侧与开向 | 圣经写死铰链侧/内开外开；两镜同句 |
| X7 | 室内看门外在左，门外看室内也在左（没镜像） | 门外机位当成主机位照抄 | 门外机位按反打镜像；查 §4 三视角表 |
| X8 | 门开着，下一镜门又自己关上 | 门状态没跨镜延续 | `props.door` 写状态；入口镜写门已开/虚掩 |
| X9 | 走廊光范围变了：只在门洞里有光，出门后全暗或全暖 | 没写溢光 + 新场景主光 | 出口镜写 spill 方向；入口镜建 B 场主光句 |
| X10 | 镜头从 A 到 B 一镜完成，但房间被拉长/结构变成第三个空间 | 一段 prompt 塞两个空间，模型糊了 | 拆出口镜 + 入口镜；或门外只留 2–3 个标志物 |
| X11 | 人已经出画，客厅里仍留着她的影子/包/杯子换了位置 | 出画后状态未冻结 | 出口镜尾写 `the room is empty...`；出门带走的道具别再出现在茶几上 |
| X12 | 上一场是夜，下一场出门变成白天街道 | 新场景没继承时段 | 新场景圣经写死 `night`；时段变化须有剧情过渡并登记 |

---

## 9. Lint 字段（写进 case.json）

```json
{
  "id": "S03-05",
  "transition": { "type": "doorway_reveal", "from": "S03_living_room_night", "to": "E04_corridor_night" },
  "positions": {
    "LIN": { "start": "left", "end": "left" },
    "ZHOU": "right"
  },
  "props": { "door": { "state": "open, nearly closed after LIN exits", "changed": true } }
}
```

- `positions.*` 是**本机位屏幕位置**，lint 按 `camera_setup` 换算世界坐标；`start` 缺失时用该值兼作起止。
- `off-screen` 表示本镜结束时人物已出画；下一镜若又在画内起点出现，需要 `transition` 或 `positions.*.changed: true`，否则 `CHARACTER_REENTRY_UNDECLARED`（P2）。
- 如果镜头真的进入另一空间（如走廊里拍入口镜），在镜头加 `"space": "corridor_exterior"` 并写 `transition`；没写会报 `SPACE_CHANGE_UNDECLARED`（P2）。
- 提示词写了开门/出门动作但 `door` 没登记为 `open / ajar` → `DOOR_ACTION_UNTRACKED`（P2）；提示词出现 corridor / hallway / street 等新空间词但既没改 `space` 也没 `transition` → `SPACE_CHANGE_HINT`（P2）。
- 跨镜站位瞬移 → `CHARACTER_POSITION_JUMP`（P1）。修法是改起点句或补 `space` + `transition`，不是忽略 lint。

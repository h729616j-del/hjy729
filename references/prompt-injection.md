# 提示词注入：把连戏锁写进每一镜

原则：**具体光源 + 屏幕方位 + 色温数值 + 影子方向**，四个要素至少写三个；不写抽象词。
写完后逐句自问："这句话和上一镜、和参考图有没有任何一处能互相矛盾？"

---

## 1. 三句式锚点

每个镜头（或 H3/Seedance 的每个时间段）至少写三句，通常放在场景/环境描述里、动作描述之前。

### ① 光源句

模板：`[光源 + 位置 + 色温 + 软硬] + [方向/落在谁身上]`

- `A single warm tungsten table lamp (3000K) on the side table at frame-left lights her face from the left.`
- `Late-afternoon sun (3400K) enters through the window on frame-right, raking across the room from right to left.`
- `The only light is a cold white ceiling tube (5000K) directly overhead, casting deep shadows into his eye sockets.`

### ② 影子句

模板：`[软/硬] shadows + [方向] + [落在哪]`

- `Soft shadows fall from left to right across the wall behind her.`
- `Her shadow stretches long toward frame-right across the floor.`
- `Hard, short shadows sit directly under the table and chairs.`
- `Backlit by the window, his shadow reaches toward the camera.`

### ③ 状态句

只写这一镜会入画或会被碰的道具/服装，用可核对的状态词（位置 + 可数状态）：

- `The white ceramic cup sits on the left of the script stack on the coffee table, still full and steaming.`
- `The door at frame-left stays closed; the floor lamp at frame-right stays on.`
- `She is still wearing the grey knit cardigan, hair down and damp from the rain.`

---

## 2. 反打镜句（reverse angle）

反打 = 屏幕左右全部镜像，前后关系不变。

| 主机位锚点 | 反打锚点 |
|---|---|
| `warm lamp glow from frame-left` | `warm lamp glow from frame-right` |
| `shadows fall toward frame-right` | `shadows fall toward frame-left` |
| `window on frame-right, doorway on frame-left` | `window on frame-left, doorway on frame-right` |
| `cup on the left of the script stack` | `cup on the right of the script stack`（从反打看；JSON 的 `props.location` 仍填主机位视角，不重写） |
| A 在画左、B 在画右 | A 在画右、B 在画左 |
| 逆光（光在主体后方） | 仍是逆光（不镜像成顺光） |
| 顶光 | 仍是顶光 |

反打句示例：
`Reverse angle from the opposite side of the room: the warm 3000K lamp is now off-screen at frame-right; the window is at frame-left with dim cool moonlight; soft shadows fall toward frame-left. She is now on frame-right, he on frame-left, eyelines still meeting.`

---

## 3. 锁定句与变化句

**锁定（跨镜/跨段重申）**
- `Lighting, wardrobe and prop positions remain exactly as in the previous shot: warm 3000K key from frame-left, soft shadows to frame-right.`
- `No change in lighting direction, color temperature, or set dressing.`

**有动机的变化（必须带时间点和旧→新）**
- 开关灯：`At 0.00–1.20s the room is lit only by the dim cool window light (7500K); at 1.20s she clicks the table lamp on and a warm 2800K key rises from frame-left, shadows now falling to frame-right.`
- 时间过渡：`Match cut: the same window, now at dawn; the warm lamp is off, cold blue morning light (8000K) comes from frame-right, shadows soft and long.`

**变化后，后续所有镜都用新状态，直到再次变化。**

---

## 3.5 换场交接句（角色出门 / 换空间，必写）

跨场不能只靠"承接上一镜"——模型没有上一镜记忆。出口镜与入口镜各写一组**交接句**：起点/终点位置 + 随身物 + 服装延续 + 门状态。完整模板与 X1–X12 穿帮见 `transition-handoff.md`。

- **出口镜终点句**：`She steps over the threshold and disappears from view into the corridor at frame-left.`
- **入口镜起点句**：`LIN, still in the grey knit cardigan with loose dark hair, steps out through the doorway at frame-right from the corridor, her hands empty.`（`still in` / `hands empty` 是把状态接上的关键词）
- **门状态延续句**：`The pale wooden door stands ajar at frame-right, still open from the previous shot.`
- **反打切回主机位**：上一镜反打人在画右 = 世界左侧 = 主机位画左 → 本镜起点写 `stands at frame-left beside the dark side table where the previous shot left her`，**不能写 `walks from frame-right`**。
- **一镜跨场（门洞揭示）**：先写 A 场光/陈设/起点，再写 `as she turns the handle and swings the door open, revealing ...`，最后一句只写门外 2–4 个标志物 + 新光色温 + 光从门口哪侧灌入 + 影向改哪侧。

---

---

## 4. 正例 / 反例

| 反例 | 问题 | 改写成正例 |
|---|---|---|
| `cinematic lighting, moody` | 空词，模型回退默认光效，每镜都不一样 | `Warm 3000K lamp light from frame-left, dim cool ambient fill, soft shadows toward frame-right` |
| `same lighting as before` | 模型没有上一镜记忆 | 重写完整锚点句，或用 I2VA 把上一镜末帧当首帧 |
| `warm atmosphere` | 没有方向、没有源 | `A candle (1900K) on the table at frame-left; shadows fan out around it` |
| `sunlight and moonlight fill the room` | 同一画面两个矛盾主光 | 二选一，另一个降为环境微弱补光并写明 |
| `dramatic shadow on the wall` | 无源之影 | `The lamp on frame-left throws a hard shadow of her profile onto the wall at frame-right` |
| `backlit by the window, her face brightly lit` | 逆光与正面亮脸矛盾 | `Backlit by the window on frame-right, her face in soft shadow with a faint wall-bounce fill from frame-left` |
| `beautiful golden hour` 放在夜戏 | 时段矛盾 | 删除，改 `cool blue night light` |
| 首帧图是左光，文本写 `light from the right` | 图文打架 | 文本改成与图一致：`The warm key light from frame-left (as in Picture 1) stays unchanged` |

---

## 5. 按模型嵌入

### MiniMax H3（T2VA / I2VA / FL2VA / L2VA / Ref2VA）

先按 `h3-prompt-writing` 读对应指南，保持字段名、章节顺序、时长标注不变；本技能只负责把锚点句放进正确位置。

- **T2VA**：在 `integrated_multimodal_description` 的 `[Shot N]` 描述里，紧随场景/环境之后写光源句 + 影子句；有多个 `[Shot N]` 时每镜各写各的屏幕方位（反打按镜像）。
- **I2VA**：`<Picture 1>` 作为 0.00s 首帧，光向以色温、方向以图为准。文本写 `The warm lamp light from frame-left, the cool window light from frame-right and all prop positions stay exactly as in <Picture 1>.`，不要写与图相反的描述。
- **FL2VA**：先核对首帧与末帧光向/色温是否一致（不一致直接判 A6，先改图）。文本在首帧状态处写锚点句，在中间路径写 `the lighting stays consistent as she crosses the room`，末帧处写 `ending on the exact light and set of <Picture 2>`。
- **L2VA**：`<Picture 1>` 是末帧，锚点句按末帧的光位写，并在开头状态就写死同一光向，让整段向它收敛。
- **Ref2VA**：用 `<Subject N>` / `<Picture N>` 锁角色服装、道具外观与场景；`detailed_description` 中每个 `[Shot N]` 的环境/灯光描述保持同一光向与色温；`retention_analysis` 可写明"场景布局与主光方向按 `<Picture N>` 保留"。
- **多时间段镜头**（如 0–3s / 3–6s）：每个时间段开头重申同一句光影锚点，防止段间光跳。

### Seedance 2.5

先按 `seedance-ai-film-yhy` 的结构（四段式 / 时间轴分段 / 长 prompt 总则 + 分段）写，本技能只做注入：

- 开头总则块加一行"光影总则"：`整场保持：暖 3000K 台灯主光自画左来，软影落向画右；窗外冷月光在画右，不变。`
- 每个时间段第一句放当段光影锚点（机位变了就换算屏幕左右）。
- 参考图/首帧图已定的光向不重复矛盾描述，用"与参考图光向、色温一致"。
- 多段/超长 prompt：每段简短重申（不复制整段），关键变化点写清时间点与旧→新。

### 通用注意

- 否定词（`no sunlight, no overhead light`）模型执行不稳定，只能做兜底；**主要靠正向具体描写**。
- 锚点句要短、具体、可核对；不要堆形容词。
- 一镜里同一要素只写一次方向；不要一句写"from left"另一句写"from the right"。

---

## 6. 修复补丁模板（改词不改段）

审片后修提示词时，不要整段重写，按下面格式改：

```
镜头：S03-02（P0 · L1 影子与主光同侧）
保留：人物动作、镜头运动、构图描述
删除：`her shadow falls to the left across the wall`
新增：`soft shadows fall from left to right across the wall behind her`
追加兜底：`No shadow on the left side of the wall.`
复检：影子方向与主光句相反；与 S03-01 影子方向一致
```

**三条修补原则**
1. 只改出错的那一句；其它已正确的锚点句原样保留。
2. 错误来自关键帧/首帧图时，改提示词无效——先换图或重绘该帧。
3. 补丁后把该镜的字段同步进 `case.json`，重跑 `continuity_lint.py`，P0/P1 清零再交付。

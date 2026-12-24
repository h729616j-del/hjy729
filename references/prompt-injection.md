# 提示词注入：把连戏锁写进每一镜（Seedance 2.5/2.6 中文为主，H3 英文兼容）

**语言口径**：目标模型是 **Seedance 2.6 / 2.5** → 写**中文**锚点句（结构见 `seedance-2x.md`）；目标模型是 MiniMax H3 → 写**英文**锚点句（格式见 `h3-prompt-writing`）。同一场戏两套锚点可以互换，信息必须一一对应。

原则：**具体光源 + 屏幕方位 + 色温数值 + 影子方向**，四个要素至少写三个；不写抽象词。
写完逐句自问：「这句话和上一镜、和参考图/首帧有没有任何一处互相矛盾？」

---

## 1. 三句式锚点

每个镜头（或 Seedance 的每个时间段 / H3 的 `[Shot N]`）至少写三句，通常放在环境描述之后、动作描述之前。

### ① 光源句

- 中文（Seedance）：`[光源] + 在画[左/右/顶] + [色温 K] + [软/硬] + 打在谁身上`
  - `画左茶几上的暖 3000K 台灯亮着，暖光自画左来，落在她左脸。`
  - `暖 3000K 台灯主光自画左来，软影自画左落向画右；画右窗外冷蓝月光 7000K 只作环境辅光。`
  - `画右窗的冷蓝月光 7000K 自画右照进来，从右向左扫过地板。`
  - `唯一的顶光是一盏冷白 5000K 吸顶灯，正上方直下，眼窝压出深影。`
- 英文（H3）：
  - `A single warm tungsten table lamp (3000K) on the side table at frame-left lights her face from the left.`
  - `Dim cool blue moonlight (7000K) comes through the window at frame-right.`

### ② 影子句

- 中文（Seedance）：`[软/硬]影 + 自[画左/右]落向画[右/左] + 落在哪`
  - `两人软影自画左落向画右，铺在身后墙面和木地板上。`
  - `她的影子自画左拉长投向画右，横跨整个地板。`
  - `硬而短的影子压在桌椅正下方。`
  - `被画右窗逆光打出轮廓，他的影子朝镜头方向拉长。`
- 英文（H3）：
  - `Soft shadows fall from left to right across the wall behind her.`
  - `Backlit by the window, his shadow reaches toward the camera.`

### ③ 状态句

只写这一镜会入画或会被碰的道具/服装，用可核对的状态词（位置 + 可数状态）：

- 中文（Seedance）：`白瓷杯在剧本堆左侧，半杯、冒着细热气；后墙画左浅色木门保持关闭，台灯亮着。LIN 仍穿灰色针织开衫，深色长发垂在肩侧。`
- 英文（H3）：`The white ceramic cup sits on the left of the script stack on the coffee table, still full and steaming. She is still wearing the grey knit cardigan, hair down and damp from the rain.`

---

## 2. 反打镜句（reverse angle）

反打 = 屏幕左右全部镜像，前后关系不变。

| 主机位锚点（中） | 反打锚点（中） |
|---|---|
| 暖台灯光自画左来、软影向画右 | 暖台灯光自画右来、软影向画左 |
| 窗在画右、门在画左 | 窗在画左、门在画右 |
| 杯子在剧本堆左侧 | 杯子在剧本堆右侧（从反打看；JSON 的 `props.location` 仍按主机位填，不重写） |
| A 在画左、B 在画右 | A 在画右、B 在画左 |
| 逆光（光在主体后方） | 仍是逆光（不镜像成顺光） |
| 顶光 | 仍是顶光 |

| 主机位（英） | 反打（英） |
|---|---|
| `warm lamp glow from frame-left` | `warm lamp glow from frame-right` |
| `shadows fall toward frame-right` | `shadows fall toward frame-left` |
| `window on frame-right, doorway on frame-left` | `window on frame-left, doorway on frame-right` |

反打句示例（中文，Seedance）：
`反打机位，从房间对面看向她：暖 3000K 灯光现在自画右来，软影自画右落向画左；画左窗透进冷蓝月光 7000K。她在画右，他在画左，视线仍相接，暖光落在她右脸。`

英文（H3）：
`Reverse angle from the opposite side of the room: the warm 3000K lamp is now off-screen at frame-right; the window is at frame-left with dim cool moonlight; soft shadows fall toward frame-left.`

---

## 3. 锁定句与变化句

**锁定（跨镜 / 跨时间段重申）**

- 中文：`光线方向、色温、站位与道具位置全程保持：暖 3000K 台灯主光自画左来，软影自画左落向画右，不变。`
- 中文：`服装、发型与陈设同前：LIN 灰色针织开衫，白瓷杯在剧本堆左侧，后墙画左木门关闭。`
- 英文：`Lighting, wardrobe and prop positions remain exactly as in the previous shot: warm 3000K key from frame-left, soft shadows to frame-right.`

**有动机的变化（必须带秒数和旧→新）**

- 中文开关灯：`第 3.8 秒她按下画左台灯开关，暖光熄灭；画右窗外冷蓝月光 7000K 随即成为唯一主光，软影改自画右落向画左。`
- 英文：`At 3.8s she clicks the table lamp at frame-left off; the room falls into dim cool blue moonlight (7000K) from frame-right, shadows now falling toward frame-left.`

**变化后，后续所有镜 / 所有段都用新状态，直到再次变化。** Seedance 投喂版：变化前放「连续性锁」，变化点写进对应时间段；下一生成单元开头复述新状态。

---

## 3.5 换场交接句（角色出门 / 换空间，必写）

Seedance 没有上一层镜的记忆，出口镜与入口镜各写一组**交接句**（中文；完整模板与 X1–X12 见 `transition-handoff.md`）：

- **出口镜终点句**：`她跨过门槛、从画左门口走出画面，进入走廊；客厅只剩画右冷蓝月光 7000K，暖灯已灭。`
- **入口镜起点句**：`LIN 仍穿灰色针织开衫、深色及肩发，双手空着，从画右门口跨进走廊（接上一镜出门状态）。`（`仍穿` / `双手空着` / `接上一镜` 是把状态接上的关键词）
- **门状态延续句**：`后墙画右的浅色木门虚掩着，保持上一镜被带上的状态；门缝透出一道竖直冷光。`
- **反打切回主机位**：上一镜反打人在画右 = 世界左侧 = 主机位画左 → 本镜起点写 `LIN 站在画左暗台灯边几旁，承接上一镜站位`，**不能写「从画右走向门口」**。
- **一镜跨场（门洞揭示）**：先写 A 场光/陈设/起点，再写 `她转动把手拉开门，门外是一条灰绿墙面的窄走廊，顶灯管是 4300K 冷白荧光，能看到金属电梯门和红色 EXIT 灯`；最后一句写 `走廊冷光从画左门口灌入客厅，长软影自画左落向画右，客厅月光退为环境光`。
- H3 英文（保留给 H3 模式）：`She steps over the threshold and disappears from view into the corridor at frame-left.` / `LIN, still in the grey knit cardigan with dark shoulder-length hair, steps out through the doorway at frame-right from the corridor, her hands empty.`

---

## 4. 正例 / 反例

| 反例 | 问题 | 改写成正例（Seedance 中文） |
|---|---|---|
| `电影感光效，氛围感` | 空词，模型回退默认光效，每镜不一样 | `暖 3000K 台灯主光自画左来，画右冷蓝月光 7000K 作环境辅光，软影自画左落向画右` |
| `光线和上一镜一样` | 模型没有上一镜记忆 | 重写完整锚点句，或把上一镜末帧当首帧 / 参考图 |
| `温暖的氛围` | 没有方向、没有源 | `桌上 1900K 蜡烛在画左，烛光向四周散开，影子绕烛台向外铺开` |
| `客厅同时有阳光和月光` | 同一画面两个矛盾主光 | 二选一，另一个降为微弱环境光并写明 |
| `墙上投着戏剧性的影子` | 无源之影 | `画左台灯把她侧脸的硬影投到画右墙面` |
| `窗外逆光，但她脸很亮` | 逆光与正面大亮矛盾 | `画右窗逆光，她脸部处在柔和阴影里，仅有画左墙面微弱反光补亮` |
| 夜戏里写 `金色黄昏光线` | 时段矛盾 | 删掉，改 `冷蓝夜色月光 7000K 自画右窗来` |
| 首帧图是左光，文本写 `光从画右来` | 图文打架 | 改成与图一致：`暖光自画左来（与 @图片2 一致），全程不变` |
| `0-2s：她读剧本。2-4s：她喝咖啡。` | 没锁、没光影、没声音、时间轴无状态交接 | 补连续性锁前置 + 每段首句光影锚点 + 首尾状态（全满→半杯）+ 声音层 + 禁止项 |

---

## 5. 按模型嵌入

### Seedance 2.6 / 2.5（默认，中文，投喂版）

详细规格见 `seedance-2x.md`；本技能只负责把锁放对位置：

1. **开头资产绑定**：`@图片1 锁定<人物>的面孔、发型和服装；@图片2 锁定<场景>的布局、主光方向与陈设；@视频1 只参考<运镜/节奏>，不参考人物长相。`
2. **连续性锁前置（时间轴之前，最重要）**：一行写死 场景/时段 + 主光源（画左/右 + K + 软硬）+ 影向 + 辅光 + 人物站位左右 + 关键道具位置与状态 + 服装 + 「全程光向、色温、站位、服装与道具位置不变」。**Seedance 2.6 尾部可能静默截断，锁写末尾等于没写。**
3. **时间轴分段**：`0-2s：` / `2-4s：` / `4-6s：` 行首写，从 0 到单元结束首尾相接、无空档无重叠；每段第一句放当段光影锚点（机位变了按反打换算），再写景别/运镜/动作/状态/声音。
4. **参考图已定光向**：写「与 @图片2 的光向、色温和陈设一致」，不重复可能矛盾的描述；图文冲突先报 `E05`。
5. **声音与禁止项**：`台词：<说话人，情绪，语速>{台词}`、`音效：<…>`、`环境声：…`、`(音乐)`；段末与收口 `不要字幕，不要 BGM，不要水印，不要随机切镜，不要可读文字`；台词段加 `画面底部干净无文字叠加`。
6. **长度**：≤10s 700–2600 字符、11–15s 1000–3800 字符；>4000 字符报 `SD_CHAR_OVER_HARD`，先删环境复述与形容词、不删锁；还超就拆 ≤15s 单元，衔接点选声音延续处，下一单元开头复述上一单元结束状态。
7. **交付前自检**：`python scripts/seedance_prompt_lint.py <prompt.md> --duration <单元秒数>`；有 `case.json` 再跑 `continuity_lint.py`。报错带码写进回复。

### MiniMax H3（兼容，英文）

先按 `h3-prompt-writing` 读对应指南，保持字段名、章节顺序、时长标注不变；本技能只负责把英文锚点句放进正确位置。

- **T2VA**：在 `integrated_multimodal_description` 的 `[Shot N]` 描述里，紧随场景/环境之后写光源句 + 影子句 + 状态句；多个 `[Shot N]` 各写各的屏幕方位（反打镜像）。
- **I2VA**：`<Picture 1>` 作为 0.00s 首帧；文本写 `The warm lamp light from frame-left, the cool window light from frame-right and all prop positions stay exactly as in <Picture 1>.`，不写与图相反的描述。
- **FL2VA**：先核对首/末帧光向、色温是否一致（不一致先判 A6 改图）；路径中写 `the lighting stays consistent as she crosses the room`，末帧 `ending on the exact light and set of <Picture 2>`。
- **L2VA**：`<Picture 1>` 是末帧，锚点按末帧写，开头就写死同一光向。
- **Ref2VA**：`<Subject N>` / `<Picture N>` 锁角色、道具与场景；`detailed_description` 各 `[Shot N]` 保持同一光向与色温；`retention_analysis` 写「场景布局与主光方向按 `<Picture N>` 保留」。
- **多时间段镜头**（0–3s / 3–6s）：每段开头重申同一光影锚点。

### 通用注意

- 否定词（`不要阳光、不要顶光`）模型执行不稳定，只能兜底；**主要靠正向具体描写**。
- 锚点句要短、具体、可核对；不堆形容词。
- 一镜里同一要素只写一次方向；不要一句写「自画左来」另一句写「自画右来」。
- 同一场戏的中文锚点与英文锚点信息必须一致（做双语交付时逐项对）。

---

## 6. 修复补丁模板（改词不改段）

审片/自检后修提示词时，不要整段重写，按下面格式改。

**Seedance 中文补丁：**

```text
单元：S03-02（SD_TIME_GAP / SD_CHAR_OVER_HARD 等）
保留：连续性锁中的光向、人物站位、道具状态，以及已通过检查的时间段
删除：`2-4s：她放下手机，看向他。` 之后的空档（4-5s 无指令）
新增：`2-4s：…` `4-5s：她把手机扣在沙发扶手上，屏幕熄灭，抬眼看他，暖光仍自画右来。`
追加兜底：段末补 `不要字幕，不要 BGM，不要水印`；如删减超字数，只删环境形容词，不删光影/状态锁
复检：python scripts/seedance_prompt_lint.py <file> --duration 6 → P1×0 后再交付
```

**H3 英文补丁：**

```text
镜头：S03-02（P0 · L1 影子与主光同侧）
保留：人物动作、镜头运动、构图描述
删除：`her shadow falls to the left across the wall`
新增：`soft shadows fall from left to right across the wall behind her`
复检：影子方向与主光句相反、与 S03-01 一致；重跑 continuity_lint.py
```

**三条修补原则**

1. 只改出错的那一句；其它已正确的锚点句原样保留。
2. 错误来自关键帧/首帧图时，改提示词无效——先换图或重绘该帧。
3. 补丁后同步 `case.json` 字段，重跑 `continuity_lint.py` 与 `seedance_prompt_lint.py`，P0/P1 清零再交付；回复里写清自检结果。

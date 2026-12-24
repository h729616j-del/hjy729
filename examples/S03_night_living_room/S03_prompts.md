# S03 夜戏客厅 · H3 T2VA 逐镜提示词（5 镜 × 6 秒）

> 模式：T2VA（无参考图、无对齐指令行，直接从 `integrated_multimodal_description` 开始）
> 每段是一个独立 6 秒视频的完整提示词；字段名、顺序、格式按 `h3-prompt-writing/references/base-en.txt`。
> 连戏依据：`S03_living_room_night.md`（v4）；结构化自检见 `S03_living_room_night.json`。

| 镜号 | 时长 | 机位 | 主光 | 本镜变化（须在下镜延续） |
|---|---|---|---|---|
| S03-01 | 6s | 主机位 · 中全景 · 慢推 | 暖灯 3000K 自画左来，软影向画右 | LIN 喝一口 → 杯子 `full, steaming` → `half, faint steam` |
| S03-02 | 6s | 反打 · 中景 · 固定 | 镜像：暖灯 3000K 自画右来，软影向画左 | ZHOU 放下手机 → `face-down, screen off` 于画左扶手；`ZHOU.held` → `none` |
| S03-03 | 6s | 主机位 · 中景 · 慢推 | 前段暖灯 3000K 自画左；约 3.8s 关灯 → 月光 7000K 自画右，软影向画左 | 台灯 `on` → `off`（v3 生效）；杯子、手机状态沿用 |
| S03-04 | 6s | 反打 · 中全景 · 固定 | 仅月光 7000K 自画左来，软影向画右 | 无新状态变化；LIN 朝门口迈一步 |
| S03-05 | 6s | 主机位 · 中全景 · 固定 | 前段仅月光 7000K 自画右来；开门后走廊荧光 4300K 自画左门口灌入，影向画右 | 门 `closed` → 打开后半掩；LIN 出门进入走廊（场景切换：客厅 → 门外走廊 E04） |

**对白说明**：示例场景原无台词，为 H3 的有声段落补了两句最短对白（S2 在 S03-02、S1 在 S03-03），S03-05 无对白。不想要对白就删掉 `<d>…</d>` 所在分句及说话人描述，其余不动。

---

## S03-01 · 建立镜头（master · medium-wide · 6s）

- 锚点：暖灯在画左且入画；软影向画右；窗与冷月光在画右；门在后墙画左、关着；LIN 左、ZHOU 右；杯子满杯冒热气在剧本堆左侧。
- 变化：LIN 喝一口，放回原位，杯变半杯微冒气。

```text
integrated_multimodal_description: [Shot 1] Live-action, cinematic, a medium-wide shot frames a small apartment living room at night from the master angle. A warm table lamp with a cream shade (3000K) stands on the side table at frame-left, lighting the room from the left and casting soft shadows toward frame-right. Dim cool blue moonlight (7000K) comes through the window at frame-right, and the door on the back wall at frame-left stays closed. LIN, a woman in her late twenties with loose dark shoulder-length hair and a grey knit cardigan, sits on a chair behind the low coffee table at frame-left, reading a neat stack of script pages; ZHOU, a man in his late twenties with short dark hair and a navy hoodie, lounges on the couch at frame-right, scrolling on his phone, its dim screen faintly lighting his fingers. On the coffee table, a white ceramic cup sits to the left of the script stack, full and steaming. The camera pushes in with small amplitude at slow speed as LIN lifts the cup with both hands, takes a slow sip, and sets it back on the same spot to the left of the script stack, now half full with faint steam. She returns her eyes to the script while ZHOU glances up from his phone toward her across the room.

overall_soundscape: A low refrigerator hum and the slow tick of a wall clock sit beneath distant city traffic. Script pages rustle, the ceramic cup clicks softly back onto the table, and the couch cushion creaks faintly as ZHOU shifts.

non_diegetic_music: A sparse low piano motif at a slow tempo with one sustained cello note underneath, fading out at the end.
```

---

## S03-02 · 反打（reverse · medium · 6s）

- 锚点：所有左右按 v3 反打换算——暖灯在画右、影向画左、窗与月光在画左、门在后墙画右、ZHOU 在画左、LIN 在右前景；杯子在剧本堆右侧、半杯微冒气。
- 变化：ZHOU 按灭手机、面朝下放在画左扶手；对白 `<d>[Chinese] 灯还开着。</d>`（S2）。

```text
integrated_multimodal_description: [Shot 1] Live-action, cinematic, a reverse-angle medium shot from the opposite side of the same living room at night. The warm 3000K table lamp glow now comes from frame-right, casting soft shadows toward frame-left; the window with dim cool blue moonlight (7000K) is at frame-left, and the closed door sits on the back wall at frame-right. ZHOU, a man in his late twenties with short dark hair and a navy hoodie, sits at frame-left facing frame-right toward LIN, his dim phone in hand, while LIN's grey knit cardigan and loose dark hair frame the right foreground. On the low coffee table between them, the white ceramic cup sits to the right of the script stack, half full with faint steam. The camera holds a static shot as ZHOU taps his phone dark and sets it face-down on the couch armrest at frame-left, its screen off. He leans forward with his forearms on his knees, looks at LIN, and says in a low, tired voice (S2): <d>[Chinese] 灯还开着。</d> LIN lifts her eyes from the script toward him, her face softly lit warm from frame-right.

overall_soundscape: The low refrigerator hum and slow wall-clock tick continue beneath distant city traffic. A fingertip taps the phone screen, the phone lands softly face-down on the couch cushion, and fabric creaks as ZHOU leans forward.

non_diegetic_music: A sparse low piano motif at a slow tempo with one sustained cello note underneath, fading out at the end.
```

---

## S03-03 · 状态变化（master · medium · 6s）

- 锚点：主机位，暖灯 3000K 自画左来、软影向画右；杯子在剧本堆左侧半杯微冒气；手机面朝下在画右扶手。
- 变化：LIN 对白 `<d>[Chinese] 我关。</d>`（S1）→ 起身 → 约 3.8s 按灭画左台灯 → 只剩画右月光 7000K，软影改向画左（v3，下镜沿用）。

```text
integrated_multimodal_description: [Shot 1] Live-action, cinematic, a medium shot from the master side frames LIN at frame-left behind the low coffee table, with ZHOU soft in the background at frame-right on the couch. The warm 3000K table lamp with the cream shade sits on the side table at frame-left, lighting the room from the left and casting soft shadows toward frame-right; the window at frame-right holds dim cool blue moonlight (7000K). On the coffee table, the white ceramic cup sits to the left of the script stack, half full with faint steam, and ZHOU's phone lies face-down on the couch armrest at frame-right, its screen off. LIN sets her script page down, looks up toward frame-right, and says in a soft, tired voice (S1): <d>[Chinese] 我关。</d> The camera pushes in with small amplitude at slow speed as she rises from her chair, reaches to the table lamp at frame-left, and clicks its switch off. The warm light dies at once; the room falls into dim cool blue moonlight (7000K) from the window at frame-right, and faint soft shadows now fall toward frame-left. LIN stands in the blue dark beside the unlit lamp, her grey knit cardigan falling into cool shadow.

overall_soundscape: The slow wall-clock tick and low refrigerator hum stay audible beneath distant city traffic. A script page settles on the table, the chair creaks as LIN rises, and a crisp lamp switch clicks off, leaving the room quieter.

non_diegetic_music: A sparse low piano motif at a slow tempo with one sustained cello note underneath, fading out at the end.
```

---

## S03-04 · 收尾反打（reverse · medium-wide · 6s）

- 锚点：反打 + v3 光照——月光 7000K 自画左（窗）来，淡软影向画右；台灯在画右、已灭成暗色剪影；门在后墙画右；杯子在剧本堆右侧、半杯微冒气；手机在画左扶手面朝下；ZHOU 画左、LIN 画右。
- 变化：无新状态变化；LIN 向画右门口迈一步收尾。无对白。

```text
integrated_multimodal_description: [Shot 1] Live-action, cinematic, a reverse-angle medium-wide shot from the opposite side of the same living room at night, lit only by dim cool blue moonlight (7000K) coming through the window at frame-left, with faint soft shadows falling toward frame-right. The table lamp with the cream shade stands unlit and dark on the side table at frame-right, the closed door sits on the back wall at frame-right, and on the low coffee table the white ceramic cup rests to the right of the script stack, half full with faint steam. LIN, in the grey knit cardigan with loose dark hair, stands at frame-right beside the dark side table, her face half lit cool blue from frame-left; ZHOU, in the navy hoodie, sits on the couch at frame-left with his phone lying face-down on the armrest beside him, screen off. The camera holds a static shot as ZHOU watches LIN and leans back into the couch with a quiet sigh, while LIN turns her head toward him, then glances toward the doorway at frame-right and takes one slow step into the deeper blue dark.

overall_soundscape: The slow wall-clock tick and low refrigerator hum continue beneath distant city traffic. The couch cushions compress softly as ZHOU leans back, and one slow footstep sounds on the wooden floor.

non_diegetic_music: A sparse low piano motif at a slow tempo with one sustained cello note underneath, fading out at the end.
```

---

## S03-05 · 出门开门 · 走廊场景切换（master · medium-wide · 固定 · 6s）

- 锚点：主机位，月光 7000K 自画右窗来；台灯画左已灭成暗色剪影；门在后墙画左、浅色木门；杯子在剧本堆左侧半杯微冒气；手机面朝下在画右扶手；ZHOU 在画右沙发。
- 交接（上一镜 → 本镜）：S03-04 反打里 LIN 站在画右（反打画右 = 主机位**画左**）；本镜为同侧主机位，LIN 起点必须在主机位画左、暗台灯边几旁，再短距离走向后墙画左的门。**不能写成"从画右走向门"**——那等于原地瞬移到沙发一侧。
- 场景切换：门开后露出 **门外走廊 E04**——冷白荧光 4300K 顶灯、灰绿墙面、水泥地、金属电梯门、红色 EXIT 灯；走廊光自画左门口灌入客厅，长软影落向画右（`transition: doorway_reveal`，`positions.LIN` 左→左）。
- 变化：门 `closed` → 打开后半掩；LIN 走出门进入走廊（离开客厅）。
- 无对白；音乐沿用同一句描述。

```text
integrated_multimodal_description: [Shot 1] Live-action, cinematic, a medium-wide shot from the master side of the same small apartment living room at night. The room is lit only by dim cool blue moonlight (7000K) from the window at frame-right; the table lamp on the side table at frame-left is off and dark, the white ceramic cup sits half full to the left of the script stack on the low coffee table, and the phone lies face-down on the couch armrest at frame-right, its screen off. LIN, a woman in her late twenties with loose dark shoulder-length hair and a grey knit cardigan, stands at frame-left beside the dark side table where the previous shot left her; ZHOU, a man in his late twenties with short dark hair and a navy hoodie, sits on the couch at frame-right, watching quietly. The camera holds a static shot as LIN turns toward the closed pale wooden door on the back wall at frame-left, takes a few short steps to it, turns the handle and swings the door open, revealing a narrow apartment corridor outside: pale green-grey walls, a concrete floor, a metal elevator door, a red EXIT sign, all washed in cold pale green-white fluorescent light (4300K) from a ceiling tube. The cold corridor light floods in through the doorway at frame-left, casting long soft-edged shadows toward frame-right across the wooden floor and over the coffee table. LIN steps over the threshold into the corridor, looks back once at ZHOU from the doorway, and pulls the door until it is almost closed, leaving a bright vertical sliver of cold light across the dark living room floor. ZHOU stays on the couch in the dim blue moonlight, his face faintly lit from frame-left by the cold sliver.

overall_soundscape: Soft footsteps cross the wooden floor, a door handle clicks and the hinge creaks quietly as the door opens; a low fluorescent hum and a distant elevator rumble drift in from the corridor; the latch clicks as the door is pulled nearly shut, the hum muffled, and the wall clock ticks on.

non_diegetic_music: A sparse low piano motif at a slow tempo with one sustained cello note underneath, fading out at the end.
```

---

## 生成与复核备注

- 每段独立提交，时长设 6 秒；五段都用 `[Shot 1]`，单镜内不写切点时间码。
- 五段用同一句 `non_diegetic_music`，让配器与速度描述一致；若平台每段随机配乐差异大，可改为每段 `N/A` 后期统一铺曲。
- 反打两镜千万别把主机位的 `frame-left / frame-right` 照抄过来：灯、窗、影、门、站位、杯子左右都要翻面。
- 跨场镜（S03-05）先填交接表：上一镜人物终点（世界坐标）→ 本镜起点；门内/门外互为反打；`props.door` 状态与 `transition` / `positions` 要同步进 case.json，再跑 lint。
- 生成后按 `references/checklist.md` 审片，重点核：影子方向、关灯后光向切换是否干净、杯子状态与手机位置是否跨镜延续。

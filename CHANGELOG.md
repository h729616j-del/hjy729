# Changelog

本项目的所有重要变更都记录在此文件。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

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

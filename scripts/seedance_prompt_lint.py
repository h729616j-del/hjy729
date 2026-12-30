#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""seedance_prompt_lint.py — Seedance 2.5 / 2.6 提示词交付自检（仅 Python 标准库）。

用途：
    在把 Seedance 2.5 / 2.6 提示词（写前注入、反推、改写）交付给用户之前做确定性自检；
    把「时间轴、字符预算、资产绑定、禁止项、连戏锚点、残留占位符」问题以带错误码的
    【自检报错】形式报出来，不许静默通过。

用法:
    python seedance_prompt_lint.py <prompt.md|prompt.txt>
    python seedance_prompt_lint.py <prompt.md> --duration 6 --max-chars 3800 --json

输入格式:
    - 纯提示词文本（整个文件视为 1 个生成单元）；或
    - Markdown 文档：以 ```text / ```txt / ``` 围栏的代码块各视为 1 个生成单元，
      单元名取围栏前最近的 Markdown 标题；可带一个标题含「资产」的章节（资产包/资产表），
      每行写 @图片N / @视频N / @音频N 的绑定用途，脚本会用它与正文实际引用的编号对账。

退出码:
    0  无 P0 / P1（可能仍有 P2 提示）
    1  存在 P0 或 P1（不得声称「通过」）
    2  文件读取或格式错误（脚本自己报错，不静默）
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

SEV_RANK = {"P0": 0, "P1": 1, "P2": 2}

# Seedance 2.6 第三方实测的静默截断阈值（字符）
HARD_CHAR_LIMIT = 4000
# 生成单元预算：<=10s 建议 700-2600 字符；11-15s 建议 1000-3800 字符
UNIT_BUDGETS = {
    "short": {"max_duration": 10.0, "min_chars": 700, "max_chars": 2600},
    "medium": {"max_duration": 15.0, "min_chars": 1000, "max_chars": 3800},
}
PROMPT_FENCE_LANGS = {"", "text", "txt", "prompt", "md", "markdown", "plain"}
_FENCE_OPEN_RE = re.compile(r"^```[ \t]*([A-Za-z0-9_+\-]*)[ \t]*$")
_FENCE_CLOSE_RE = re.compile(r"^```[ \t]*$")
_HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*$")

# 时间段：行首，或紧跟在句号/分号之后（如「@图片1 锁定人物。0-3s：…」）
_TIME_RE = re.compile(
    r"(?:^|(?<=[。；;]))[ \t]*(?:[-*•][ \t]*)?(\d+(?:\.\d+)?)[ \t]*(?:s|秒)?[ \t]*[-–—~～至到][ \t]*"
    r"(\d+(?:\.\d+)?)[ \t]*(?:s|秒)?[ \t]*[：:]",
    re.M,
)

_ASSET_REF_RE = re.compile(r"@(图片|视频|音频)[ \t]*(\d+)")

_PLACEHOLDER_RE = re.compile(
    r"<[ \t]*(?:人物|角色|地点|场景|事件|题材|风格|时长|秒数|景别|构图|动作|台词|说话人|"
    r"情绪|语速|音效|音乐|运镜|转场|画面|内容|变化|细则|特征|产品名|品牌|编号)[ \t]*>"
    r"|TODO|FIXME|XXX|xxx|待填|待补|____|<[ \t]*>"
)

_SUBTITLE_RE = re.compile(
    r"(?:不要|禁止|不可|不得|无|不出现|别|勿|不含|没有)[^，。；！？\n]{0,8}字幕"
    r"|字幕[^，。；！？\n]{0,6}(?:不要|禁止|无|不出现|不可|关闭)"
)
_BGM_RE = re.compile(
    r"(?:不要|禁止|无|别|勿|不可|不得|不放|不出现)[^，。；！？\n]{0,8}(?:BGM|bgm|Bgm|背景音乐|配乐|音乐)"
    r"|(?:BGM|背景音乐|配乐)[^，。；！？\n]{0,6}(?:不要|禁止|无|静音)"
)
_WATERMARK_RE = re.compile(
    r"(?:不要|禁止|无|不出现|别|勿)[^，。；！？\n]{0,6}水印"
    r"|水印[^，。；！？\n]{0,4}(?:不要|禁止|无|不出现)"
)
_SOUND_RE = re.compile(
    r"台词[：:]|音效[：:]?|环境声|环境音|音乐[：:]?|静音|\{[^}\n]+\}|<[^>\n]+>"
)
_LIGHT_RE = re.compile(
    r"色温|[0-9]+[ \t]*K\b|暖光|冷光|暖黄|冷白|暖白|台灯|吊灯|路灯|灯光|烛光|月光|阳光|"
    r"日光|夕照|窗光|逆光|侧光|顶光|主光|辅光|光源|光线|光影|光向|受光|光照|光从|亮着|熄灭"
)
_SHADOW_RE = re.compile(r"影|逆光|背光|顶光|侧光|顺光|轮廓光")
_STATE_RE = re.compile(
    r"左|右|站位|位置|保持|一致|延续|继承|锁定|不变|同前|同上|@图片|@视频|@音频"
)


@dataclass
class Issue:
    severity: str
    code: str
    unit: str
    message: str
    fix: str
    line: int = 0

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "severity": self.severity,
            "code": self.code,
            "unit": self.unit,
            "message": self.message,
            "fix": self.fix,
        }
        if self.line:
            d["line"] = self.line
        return d


@dataclass
class Unit:
    label: str
    body: str
    start_line: int = 1
    duration_s: Optional[float] = None
    chars: int = 0
    chars_note: str = ""


@dataclass
class Parsed:
    units: List[Unit] = field(default_factory=list)
    manifest_refs: Optional[Set[str]] = None
    manifest_empty: bool = False


def _asset_refs(text: str) -> Set[str]:
    return {f"@{kind}{num}" for kind, num in _ASSET_REF_RE.findall(text)}


def _extract_units(text: str, name: str) -> Tuple[List[Unit], Optional[str]]:
    """返回 (units, 错误信息)。代码块按围栏提取；无提示词围栏时整文件视作一个单元。"""
    lines = text.splitlines()
    units: List[Unit] = []
    heading = name
    i = 0
    while i < len(lines):
        line = lines[i]
        hm = _HEADING_RE.match(line)
        if hm:
            heading = hm.group(2).strip()
            i += 1
            continue
        fm = _FENCE_OPEN_RE.match(line.strip())
        if fm:
            lang = fm.group(1).lower()
            j = i + 1
            buf: List[str] = []
            while j < len(lines) and not _FENCE_CLOSE_RE.match(lines[j].strip()):
                buf.append(lines[j])
                j += 1
            if j >= len(lines):
                return [], f"代码块 ``` 未闭合（起始于第 {i + 1} 行）"
            body = "\n".join(buf).strip()
            if lang in PROMPT_FENCE_LANGS and body:
                units.append(Unit(label=heading, body=body, start_line=i + 1))
            i = j + 1
            continue
        i += 1
    if not units:
        body = text.strip()
        if body:
            units.append(Unit(label=name, body=body, start_line=1))
    return units, None


def _strip_fences(text: str) -> List[Tuple[int, str]]:
    """只保留围栏外的行，用于找资产清单章节。返回 [(行号, 行文本)]。"""
    out: List[Tuple[int, str]] = []
    lines = text.splitlines()
    in_fence = False
    for idx, line in enumerate(lines, 1):
        if in_fence:
            if _FENCE_CLOSE_RE.match(line.strip()):
                in_fence = False
            continue
        if _FENCE_OPEN_RE.match(line.strip()):
            in_fence = True
            continue
        out.append((idx, line))
    return out


def _extract_manifest(text: str) -> Tuple[Optional[Set[str]], bool]:
    """找标题含「资产」的章节，返回 (refs, 是否找到资产章节)。"""
    lines = _strip_fences(text)
    refs: Set[str] = set()
    found = False
    collecting = False
    start_level = 0
    for _, line in lines:
        hm = _HEADING_RE.match(line)
        if hm:
            level = len(hm.group(1))
            title = hm.group(2)
            if collecting and level <= start_level:
                collecting = False
            if "资产" in title:
                found = True
                collecting = True
                start_level = level
            continue
        if collecting:
            m = _ASSET_REF_RE.search(line)
            if m:
                refs.add(f"@{m.group(1)}{m.group(2)}")
    if not found:
        return None, False
    return refs, True


def _fmt_num(v: float) -> str:
    return f"{v:g}"


# --------------------------------------------------------------------------- #
# 开口身份审计（v2.3）：窗不可开、门只此一扇；窗门同侧禁单镜动态开门
# 依据：真实压测中「画左雨窗 + 后墙画左木门」同侧，模型让窗口长出黄铜门把手并
#       让人物从窗户出门；纯文本 lint 当时给出 0 报错，因此升为确定性 P0/P1 阻断。
# --------------------------------------------------------------------------- #

_SIDE_TOKEN = (r"(?:后墙画左|后墙画右|画左|画右|左侧|右侧|左墙|右墙|"
               r"frame[-\s]?(?:left|right)|(?:camera|screen)[-\s]?(?:left|right)|左|右)")
_OPENING_RE = re.compile(
    r"(?P<side>" + _SIDE_TOKEN + r")[^。；;\n，,]{0,10}?"
    r"(?P<kind>玻璃窗|落地窗|窗户|窗框|窗|木门|房门|门框|门)"
)
_DOOR_ACTION_RE = re.compile(
    r"(?:推开|拉开|把门|打开门|拧开|握住|手搭上|跨过门槛|走出门|出门|门把(?:手)?|"
    r"合页|铰链|向外开|向内开|opens? the door|swings? the door|pushes? the door|"
    r"pulls? the door|door handle|hinge)"
)
_DOOR_OPEN_STATE_RE = re.compile(
    r"(?:门(?:保持|仍)?关闭|关闭的(?:木)?门|closed door|door (?:stays |remains )?closed)"
)
_HANDLE_WORD_RE = re.compile(r"(?:把手|门把|合页|铰链|handle|hinge)")
_OPENING_LOCK_RE = re.compile(
    r"(?:窗(?:框)?(?:固定|不可开|不开启|无把手|只作|只做|不打主光)|唯一出口|只从(?:木)?门|"
    r"开口身份锁|出口镜|入口镜|拆镜|拆成|"
    r"window[^。\n]{0,14}(?:not operable|fixed|no handle|closed)|"
    r"split(?: into)? (?:exit|entry) shot)"
)
_SPLIT_DECL_RE = re.compile(r"(?:出口镜|入口镜|拆镜|拆成|split|exit shot|entry shot)")


def _norm_opening_side(tok: Optional[str]) -> Optional[str]:
    if not tok:
        return None
    low = tok.lower()
    if "右" in tok or "right" in low:
        return "right"
    if "左" in tok or "left" in low:
        return "left"
    return None


def _check_opening_identity(body: str, unit: Unit, add) -> None:
    """窗门身份硬阻断：窗门同侧 + 开门动作 / 窗上长把手 / 动态开门 / 缺开口身份锁。"""
    windows: Set[str] = set()
    doors: Set[str] = set()
    for m in _OPENING_RE.finditer(body):
        side = _norm_opening_side(m.group("side"))
        if side is None:
            continue
        if "窗" in m.group("kind"):
            windows.add(side)
        else:
            doors.add(side)

    has_window = bool(re.search(r"(?:窗|window)", body, re.I))
    has_door = bool(re.search(r"(?:门|door)", body, re.I))
    door_action = bool(_DOOR_ACTION_RE.search(body))
    handle_word = bool(_HANDLE_WORD_RE.search(body))
    lock_decl = bool(_OPENING_LOCK_RE.search(body))
    split_decl = bool(_SPLIT_DECL_RE.search(body))

    # 1) 直白错误：同一句里窗与把手绑定（窗框长门把手，截图中的 P0）
    for raw in re.split(r"(?<=[.!?。！？；;\n])\s*", body):
        if not (re.search(r"(?:窗|window)", raw, re.I) and _HANDLE_WORD_RE.search(raw)):
            continue
        handle_at_window = re.search(
            r"(?:窗|window)[^。；;\n]{0,8}?(?:把手|门把|handle)", raw, re.I)
        handle_on_door = re.search(
            r"(?:门把手|门把|door handle|handle of the door|门[^。；;\n]{0,14}?把手)", raw, re.I)
        neg_window_handle = re.search(r"(?:窗框无把手|窗无把手|窗没有把手|no handle)", raw, re.I)
        if handle_at_window and not (handle_on_door or neg_window_handle):
            add("P0", "SD_HANDLE_ON_WINDOW", unit,
                f"「把手」紧贴「窗」且未明确归属到门，模型会把门把手画在窗框上：{raw[:70]}",
                "把把手明确归属到「深绿木门的黄铜把手」，并写「窗框固定、无把手、不可开启」；必要时拆镜。")

    # 2) 窗与门同侧 + 开门/把手动作 → 开口身份混淆高危（P1 阻断）
    same_side = windows & doors
    if same_side and door_action:
        add("P1", "SD_WINDOW_DOOR_SIDE_COLLISION", unit,
            f"窗与门都写在「{'/'.join(sorted(same_side))}」侧，且本单元含开门/门把手动作；"
            "模型会把窗当成门来开（窗框长把手、穿窗而出）。",
            "拆成出口镜（机位转向门、窗在画外）+ 入口镜（B 场独立首帧）；"
            "或改构图把窗移出画面，并在锁里写「窗固定不可开启，唯一出口是木门」。")
    elif same_side:
        add("P2", "SD_WINDOW_DOOR_SIDE_COLLISION", unit,
            f"窗与门都写在「{'/'.join(sorted(same_side))}」侧，虽无开门动作，仍有开口身份混淆风险。",
            "明确写「窗固定不可开启、门为唯一出口」，或拉开机位/构图距离。")

    # 3) 窗门同框 + 开门动作但没写开口身份锁 → 阻断
    if has_window and has_door and door_action and not lock_decl:
        add("P1", "SD_OPENING_IDENTITY_UNLOCKED", unit,
            "同单元出现窗、门与开门/门把手动作，但连续性锁没有写「窗固定不可开启、窗框无把手、唯一出口是木门」。",
            "在连续性锁前置这句；若窗与门同侧，先按 SD_WINDOW_DOOR_SIDE_COLLISION 拆镜，不要试图靠加字硬扛。")

    # 4) 单镜从「门关闭」演到「把门推开」→ 动态开门会重画门板、铰链与把手换边（P1 阻断）
    if _DOOR_OPEN_STATE_RE.search(body) and door_action and not split_decl:
        add("P1", "SD_DYNAMIC_DOOR_OPEN", unit,
            "同一生成单元内让模型从「门关闭」演到「推开门」，动态开门时模型会重画门板导致铰链/把手换边、开门方向反。",
            "出口镜停在「手搭上门把、门仍关闭」，入口镜用「门已向外敞开」的首帧锁门板；两段独立生成。")


# --------------------------------------------------------------------------- #
# 提示词精度与镜头可执行性审计（v3.0）
# 依据：真实压测中「提示词层 0 报错、成片 4 个 P0」——脚本只查格式与锚点是否存在，
#       不查光影方向是否自相矛盾、单单元高难变化是否超载、切镜是否复述锚点、
#       手持物是否逐段锁手、光变是否写清新影向。以下改为确定性 P0/P1 阻断。
# --------------------------------------------------------------------------- #

_CN_LIGHT_FROM_RE = re.compile(
    r"(?:主光|光源|暖[金黄白]?光|冷[青白蓝]?光|暖\s*\d{3,5}\s*K|冷\s*\d{3,5}\s*K|"
    r"逆光|夕阳|路灯|台灯|吊灯|壁灯|日光|阳光|月光)[^。；;\n]{0,22}?"
    r"(?:自|从|由|在)\s*(画左|画右|左侧|右侧)"
)
_CN_SHADOW_TOWARD_RE = re.compile(
    r"(?:软影|影子|长影|投影|暗影)[^。；;\n]{0,18}?"
    r"(?:落向|朝向|朝|投向|倒向|往)\s*(画左|画右|左侧|右侧)"
)

_HIGH_RISK_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("换空间", re.compile(
        r"走出门|走进|出门|跨过门槛|从室内到室外|进入(?:房间|走廊|街道)|换场|新空间|门外|街道|走廊")),
    ("主光切换", re.compile(
        r"主光切换|主光改|成为新主光|新主光|暖光退为|主光从.{0,16}变为|"
        r"(?:冷|暖)[^。；;\n]{0,10}灌入")),
    ("影向翻转", re.compile(r"影向改|影子(?:随即)?改|影子翻|软影改|影子朝[反向]")),
    ("动态开门", re.compile(r"推开.{0,6}门|把门推开|打开门|门向外推开|拧开.{0,6}门")),
    ("服装/干湿变化", re.compile(r"换装|脱下|淋湿|打湿|湿透|变湿|头发湿|衣角湿")),
    ("手持物状态变化", re.compile(r"撑开.{0,4}伞|拿起.{0,6}(?:伞|杯|手机|包)|放下.{0,6}(?:伞|杯|手机|包)|握紧折叠")),
    ("时段变化", re.compile(r"天亮|入夜|黄昏转|从夜到|变成白天|天色渐亮")),
    ("反打/换轴", re.compile(r"反打|切到对面|越轴|另一侧机位")),
]
_NIGHT_WORD_RE = re.compile(r"深夜|夜里|夜晚|夜间|午夜|夜色|夜戏|\bnight\b|\bmidnight\b", re.I)
_DAY_WORD_RE = re.compile(r"白天|正午|中午|烈日|日光直射|清晨|上午|\bdaytime\b|\bnoon\b|\bmidday\b", re.I)
_NEG_WORD_RE = re.compile(r"不|无|非|别|勿|避免|禁止|没有|never|no\b", re.I)
_HANDHELD_OBJ_RE = re.compile(r"黑伞|雨伞|折叠伞|伞|咖啡杯|白瓷杯|手机|手提包|公文包|钥匙|相机")
_HANDHELD_ACTION_RE = re.compile(r"拿起|撑开|收起|放下|递给|握住|握紧|脱手|手持|拿着|提着|搭在")
_HAND_LOCK_RE = re.compile(r"始终在(?:左|右)手|(?:左|右)手(?:始终)?(?:握|拿|持|撑|搭)|(?:左|右)手空着|双手")
_CUT_HEAD_RE = re.compile(r"^\s*(?:[-*•]\s*)?(?:切|切到|切回|切为|反打|镜头切|转场|切近景|切中景|切全景|特写切)")
_SHADOW_TARGET_RE = re.compile(r"(?:影(?:子)?(?:随即)?(?:改|仍|落向|朝)|软影(?:改|仍|落向))[^。；;\n]{0,10}(画左|画右|左侧|右侧|画前|镜头方向)")
# 排除时间段标签（如 "3-6s：" 中的 "6s"）被误当成触发锚点
_TRIGGER_RE = re.compile(r"第\s*\d+(?:\.\d+)?\s*秒|(?<![\d\-–—~～至到])\d+(?:\.\d+)?s\b|瞬间|那一刻|与此同时|随后|之后|打开时|推门时")


def _cn_side(tok: str) -> Optional[str]:
    if tok in ("画左", "左侧", "左"):
        return "left"
    if tok in ("画右", "右侧", "右"):
        return "right"
    return None


def _check_prompt_precision(body: str, unit: Unit, segs: List[Tuple[float, float]], add) -> None:
    """提示词精度与镜头可执行性硬阻断。"""
    sentences = [s.strip() for s in re.split(r"(?<=[。；;\n])\s*", body) if s.strip()]

    # 1) 同句内主光与影子同侧（P0，光影物理矛盾）
    for raw in sentences:
        light_sides = {_cn_side(m.group(1)) for m in _CN_LIGHT_FROM_RE.finditer(raw)}
        shadow_sides = {_cn_side(m.group(1)) for m in _CN_SHADOW_TOWARD_RE.finditer(raw)}
        light_sides.discard(None)
        shadow_sides.discard(None)
        if light_sides and shadow_sides and light_sides == shadow_sides:
            side = next(iter(light_sides))
            cn_side = "画左" if side == "left" else "画右"
            opposite = "画右" if side == "left" else "画左"
            add("P0", "SD_LIGHT_SHADOW_SAME_SIDE", unit,
                f"同一句里主光自{cn_side}来、影子也落向{cn_side}（主光与影子同侧，物理不成立）：{raw[:70]}",
                f"把影子落向改为{opposite}，或改主光方向；先核对与 @图片 母版是否一致。")

    # 2) 单单元高难变化预算（>2 项 → P1，模型无法在一段内重建）
    hits: List[str] = []
    for label, rx in _HIGH_RISK_PATTERNS:
        # 排除「不反打 / 不越轴 / 不要开门」这类否定式约束被误算成高难变化
        if any(not _NEG_WORD_RE.search(body[max(0, m.start() - 6):m.start()])
               for m in rx.finditer(body)):
            hits.append(label)
    if len(hits) > 2:
        add("P1", "SD_CHANGE_BUDGET_OVERLOAD", unit,
            f"单单元同时承载 {len(hits)} 项高难变化（{'、'.join(hits)}），超过上限 2 项；"
            "模型会漏执行或把空间/光影混叠，导致成片穿帮。",
            "拆成独立生成单元（出口镜 / 入口镜 / 光变镜），每段最多 2 项高难变化；"
            "变化拆开后逐段复述上一段结束状态。")

    # 3) 光变/影向翻转必须在同一句里写清新影向与触发时机
    switch_rx = [rx for label, rx in _HIGH_RISK_PATTERNS if label in ("主光切换", "影向翻转")]
    switch_sentences = [raw for raw in sentences if any(rx.search(raw) for rx in switch_rx)]
    if switch_sentences:
        if not any(_SHADOW_TARGET_RE.search(raw) for raw in switch_sentences):
            add("P1", "SD_LIGHT_SWITCH_NO_SHADOW_TARGET", unit,
                "本单元有主光切换或影向翻转，但光变句中没有写清变化后的影子落向（画左/画右/画前）。",
                "在光变句补「影子随即改落向画右」这类明确新影向；若影向不变，删掉「影向翻转」措辞。")
        if not any(_TRIGGER_RE.search(raw) for raw in switch_sentences):
            add("P2", "SD_LIGHT_SWITCH_NO_TRIGGER", unit,
                "光变句没有秒数或触发动作锚点，光变时机不可控。",
                "写「第 3 秒门开瞬间」或「她按下开关时」，并写明旧色温→新色温。")

    # 4) 切镜过密 / 过短段含高难动作 / 切镜后无锚点复述
    seg_times: List[Tuple[float, float, str]] = []
    for m in _TIME_RE.finditer(body):
        s, e = float(m.group(1)), float(m.group(2))
        line_end = body.find("\n", m.end())
        seg_text = body[m.end():line_end if line_end != -1 else len(body)]
        seg_times.append((s, e, seg_text))
    for s, e, seg_text in seg_times:
        if e - s < 2.0 and re.search(r"切|推门|打开门|主光切换|撑开|走出", seg_text):
            add("P1", "SD_SEGMENT_OVERDENSE", unit,
                f"{_fmt_num(s)}-{_fmt_num(e)}s 仅 {_fmt_num(round(e - s, 2))}s 却含切镜或高难动作，"
                "模型来不及完成状态重建，极易丢道具/换光向。",
                "把该段拉长到 ≥2s，或把动作拆到独立单元。")
        if _CUT_HEAD_RE.match(seg_text) and not (_LIGHT_RE.search(seg_text) or _SHADOW_RE.search(seg_text)
                                                  or _STATE_RE.search(seg_text)):
            add("P1", "SD_CUT_NO_REANCHOR", unit,
                f"{_fmt_num(s)}-{_fmt_num(e)}s 以切镜开头，但该段没有重申光向/影向/站位或道具状态，切后易漂移。",
                "段首补「与 @图片1 的光向/色温/陈设一致」或当段光影+状态锚点。")
    if segs and len(segs) > max(3, int(segs[-1][1] // 3)):
        add("P2", "SD_CUT_TOO_FREQUENT", unit,
            f"单元 {_fmt_num(segs[-1][1])}s 分了 {len(segs)} 段（平均 {_fmt_num(round(segs[-1][1] / len(segs), 2))}s/段），"
            "切镜过密会放大首尾状态衔接误差。",
            "减少切镜，把连续动作合并在一段内；必须快切时拆成独立单元分别锁首尾。")

    # 5) 手持物逐段锁手（T01 黑伞脱手悬浮）
    for s, e, seg_text in seg_times:
        if _HANDHELD_OBJ_RE.search(seg_text) and _HANDHELD_ACTION_RE.search(seg_text) \
                and not _HAND_LOCK_RE.search(seg_text):
            add("P1", "SD_HANDHELD_UNLOCKED", unit,
                f"{_fmt_num(s)}-{_fmt_num(e)}s 出现手持物操作（伞/杯/手机/包等），但该段没有写明始终在哪只手；"
                "模型会让道具脱手悬浮或换手瞬移。",
                "在该段补「黑伞始终在右手」或「左手空着，右手握紧…」，跨段逐段继承。")

    # 6) 资产绑定范围限定（只参考 / 不参考）
    asset_sentences = [s for s in sentences if re.search(r"@(?:图片|视频|音频)\s*\d+\s*(?:锁定|只参考|参考)", s)]
    if asset_sentences and not re.search(r"只参考|不参考|仅参考", body):
        add("P2", "SD_ASSET_NO_SCOPE", unit,
            "资产绑定句没有写「只参考…、不参考…」，模型可能把定妆图的光线/背景或场景图的人物一并抄进来（E05）。",
            "每个 @图片N 后补「只参考…，不参考…」，如「只参考面孔服装，不参考光线背景」。")

    # 7) 反打/换轴未锁镜像
    if re.search(r"反打|切到对面|另一侧机位|越轴", body) \
            and not re.search(r"镜像|左右(?:对调|互换|相反)|轴线同侧|不反打|不越轴|同侧不越轴", body):
        add("P1", "SD_AXIS_FLIP_UNLOCKED", unit,
            "单元内出现反打/换轴，但没有写左右镜像或轴线同侧约束，场景左右与人物站位会翻。",
            "补「机位仍在轴线同侧，不反打、不越轴」；确需反打则写「屏幕左右镜像，朝向不变」。")

    # 8) 互斥时段词（夜 vs 昼）
    night_hits = [m for m in _NIGHT_WORD_RE.finditer(body)
                  if not _NEG_WORD_RE.search(body[max(0, m.start() - 6):m.start()])]
    day_hits = [m for m in _DAY_WORD_RE.finditer(body)
                if not _NEG_WORD_RE.search(body[max(0, m.start() - 6):m.start()])]
    if night_hits and day_hits:
        add("P1", "SD_TIME_OF_DAY_CONFLICT", unit,
            f"同一单元同时出现夜戏词「{night_hits[0].group(0)}」与白昼词「{day_hits[0].group(0)}」，"
            "且未被否定，模型会混入日光/夜色。",
            "统一时段；若确有昼夜过渡，拆成两个单元并在变更记录登记。")


def lint_text(text: str, name: str, duration: Optional[float], max_chars: Optional[int]) -> Tuple[Parsed, List[Issue], Dict[str, Any]]:
    issues: List[Issue] = []

    def add(severity: str, code: str, unit: Unit, message: str, fix: str) -> None:
        issues.append(Issue(severity=severity, code=code, unit=unit.label,
                            message=message, fix=fix, line=unit.start_line))

    units, err = _extract_units(text, name)
    if err:
        raise ValueError(err)
    if not units:
        raise ValueError("未找到任何提示词文本（文件为空或没有有效文本/代码块）")

    manifest_refs, manifest_found = _extract_manifest(text)
    all_usage_refs: Set[str] = set()
    multi = len(units) > 1
    if multi and duration is not None:
        issues.append(Issue(
            severity="P2", code="SD_DURATION_ARG_IGNORED", unit=f"（全文件 · {len(units)} 个单元）",
            message=f"文档含 {len(units)} 个生成单元，--duration {_fmt_num(duration)}s 只对单单元文档生效，已忽略；"
                    "各单元的时长按各自最后一段时间段推断。",
            fix="逐单元用独立的单单元文件跑 --duration，或省略 --duration 改用推断时长。",
        ))

    for u in units:
        body = u.body
        chars = len(body)
        u.chars = chars

        # ---- 1) 时间段 ----
        segs: List[Tuple[float, float]] = []
        for m in _TIME_RE.finditer(body):
            s, e = float(m.group(1)), float(m.group(2))
            segs.append((s, e))

        if not segs:
            add("P1", "SD_NO_TIME_SEGMENTS", u,
                "未找到任何时间轴分段（形如「0-3s：…」的行首时间段）。Seedance 2.5/2.6 投喂版按时间段执行动作与光变，"
                "没有时间轴时动作时机、切镜点与光变点都不可控。",
                "把该单元改成从 0 开始、覆盖到单元结束的连续时间段，如「0-2s：…」「2-4s：…」「4-6s：…」，"
                "每段写景别/动作/光影锚点/声音。")
        else:
            for s, e in segs:
                if s < 0 or e <= s:
                    add("P1", "SD_TIME_INVALID", u,
                        f"时间段 {_fmt_num(s)}-{_fmt_num(e)}s 不合法（结束必须大于起点且起点 ≥ 0）。",
                        "改为「起点-终点s：」且终点 > 起点 ≥ 0。")
            first_s = segs[0][0]
            if first_s > 0.05:
                add("P1", "SD_TIME_START_NOT_ZERO", u,
                    f"第一段从 {_fmt_num(first_s)}s 开始，未从 0s 开始，0–{_fmt_num(first_s)}s 无提示词覆盖，开头会自由发挥。",
                    "第一段起点改为 0（如「0-2s：…」），或补一段 0 秒到第一段起点的开场。")
            prev_end = segs[0][1]
            prev_start = segs[0][0]
            for s, e in segs[1:]:
                if s < prev_start:
                    add("P1", "SD_TIME_ORDER", u,
                        f"时间段顺序错乱：{_fmt_num(s)}-{_fmt_num(e)}s 写在 {_fmt_num(prev_start)}s 开始的段之后。",
                        "按时间先后排列各时间段。")
                if s < prev_end - 0.05:
                    add("P1", "SD_TIME_OVERLAP", u,
                        f"时间段 {_fmt_num(prev_start)}-{_fmt_num(prev_end)}s 与 {_fmt_num(s)}-{_fmt_num(e)}s 重叠 "
                        f"{_fmt_num(round(prev_end - s, 2))}s，模型会收到互相冲突的动作/光影指令。",
                        "把后一段起点改为前一段终点，或合并为一段。")
                elif s > prev_end + 0.05:
                    add("P1", "SD_TIME_GAP", u,
                        f"时间段 {_fmt_num(prev_start)}-{_fmt_num(prev_end)}s 与 {_fmt_num(s)}-{_fmt_num(e)}s 之间缺 "
                        f"{_fmt_num(prev_end)}-{_fmt_num(s)}s（空档 {_fmt_num(round(s - prev_end, 2))}s），该区间没有动作/光影指令。",
                        "把后一段起点改为前一段终点，或补一段覆盖空档。")
                prev_start, prev_end = s, e

            # 单元时长：单单元且给了 --duration 用它校验；否则用推断值
            inferred = segs[-1][1]
            if not multi and duration is not None:
                u.duration_s = duration
                if abs(inferred - duration) > 0.05:
                    add("P1", "SD_DURATION_MISMATCH", u,
                        f"最后时间段结束于 {_fmt_num(inferred)}s，但 --duration 指定 {_fmt_num(duration)}s，"
                        f"差 {_fmt_num(round(abs(inferred - duration), 2))}s，结尾会被截断或空转。",
                        f"把最后一段结束改为 {_fmt_num(duration)}s，或把 --duration 改为 {_fmt_num(inferred)}。")
            else:
                u.duration_s = inferred

        dur = u.duration_s
        if dur is not None:
            if dur > 30.0 + 0.05:
                add("P1", "SD_UNIT_TOO_LONG", u,
                    f"单元时长 {_fmt_num(dur)}s 超过 Seedance 单次生成上限 30s（2.5/2.6 常规 4-30s），直接投喂会失败或被截断。",
                    "拆成 ≤15s 的多个生成单元（30s 拆两段约 15s），衔接点选声音延续处，下一单元开头复述上一单元结束状态。")
            elif dur < 4.0 - 0.05:
                add("P2", "SD_UNIT_TOO_SHORT", u,
                    f"单元时长 {_fmt_num(dur)}s 短于常规单次生成下限 4s（Seedance 2.5/2.6 为 4-30s）。",
                    "补表演/镜头到 ≥4s，或确认所用入口支持更短时长并注明。")

            if dur <= UNIT_BUDGETS["short"]["max_duration"]:
                budget = UNIT_BUDGETS["short"]
            else:
                budget = UNIT_BUDGETS["medium"]
            if max_chars is not None and chars > max_chars:
                add("P1", "SD_CHAR_OVER_MAX", u,
                    f"字符数 {chars} 超过 --max-chars {max_chars}，有截断/丢细节风险。",
                    f"删复述、保留锁，压到 {max_chars} 字符内；或拆生成单元。")
            elif chars > HARD_CHAR_LIMIT:
                add("P1", "SD_CHAR_OVER_HARD", u,
                    f"字符数 {chars} 超过 {HARD_CHAR_LIMIT} 字符（Seedance 2.6 第三方实测有静默截断风险，且可能切掉尾部的禁止项/状态句）。",
                    "拆成 ≤15s 的生成单元（单单元 ≤3800 字符），把光影/站位/状态锁前置到时间轴之前，尾句禁止项保留在 3800 内。")
            elif chars > budget["max_chars"]:
                add("P2", "SD_CHAR_OVER_BUDGET", u,
                    f"字符数 {chars} 超过该时长段的建议预算 {budget['max_chars']}（时长 {_fmt_num(dur)}s），"
                    "可能吞细节或逼近截断线。",
                    "压缩环境复述与形容词，保留时间轴、光影锚点、状态锁和声音；必要时拆单元。")
            elif chars < budget["min_chars"]:
                add("P2", "SD_CHAR_UNDER_DENSITY", u,
                    f"字符数 {chars} 低于该时长段的建议下限 {budget['min_chars']}（时长 {_fmt_num(dur)}s），"
                    "可能锁没写全（机位/光线/站位/状态/声音缺失）。",
                    "补机位、光影方向与色温、左右站位、道具与服装状态、声音层，不要靠堆形容词凑字数。")

        # ---- 2) 残留占位符 ----
        m = _PLACEHOLDER_RE.search(body)
        if m:
            add("P1", "SD_PLACEHOLDER_LEFT", u,
                f"提示词残留占位符「{m.group(0)}」，会被原样投喂给模型。",
                "把所有 <人物>/<地点>/TODO/待填/XXX 等占位符替换为最终值。")

        # ---- 3) 禁止项 ----
        if not _SUBTITLE_RE.search(body):
            add("P1", "SD_SUBTITLE_RULE_MISSING", u,
                "没有「不要字幕 / 禁止字幕」类禁止句。Seedance 在台词段/结尾高发把台词生成成字幕（缺陷 D01）。",
                "在段末与全局收口各写一次「不要字幕」，台词段补「画面底部干净无文字叠加」。")
        if not _BGM_RE.search(body):
            add("P2", "SD_BGM_RULE_MISSING", u,
                "没有「不要 BGM / 禁止背景音乐」类禁止句，模型可能自行铺随机配乐。",
                "段末写「不要 BGM」；确实需要配乐时改为明确写音乐进出点，并在自检说明里注明。")
        if not _WATERMARK_RE.search(body):
            add("P2", "SD_WATERMARK_RULE_MISSING", u,
                "没有「不要水印 / 无角标」类禁止句，平台标识/水印可能被生成进画面（缺陷 D02）。",
                "禁止项补「不要水印、不要角标、不要可读文字」。")

        # ---- 4) 声音层 ----
        if not _SOUND_RE.search(body):
            add("P2", "SD_SOUND_MISSING", u,
                "没有可识别的台词/音效/环境声/音乐标记，声音层缺失（动作没有声音绑定，节奏会散）。",
                "补声音分层：环境声、与动作绑定的音效（<…>）、台词（{…}）、音乐进出点；静音段写明「静音 X 秒」。")

        # ---- 5) 连戏锚点 ----
        if not _LIGHT_RE.search(body):
            add("P1", "SD_LIGHT_ANCHOR_MISSING", u,
                "没有主光/光源/色温/明暗类的光影锚点句，模型会每段随机打光，镜头间光向漂移。",
                "在时间轴之前加一行连续性锁（光源 + 屏幕方位 + 色温K + 软硬），每段首句重申当段光向；"
                "格式见 references/seedance-2x.md。")
        if not _SHADOW_RE.search(body):
            add("P2", "SD_SHADOW_ANCHOR_MISSING", u,
                "没有影子/逆光/侧光等影向描述，影子方向可能与主光同侧或每段乱跳。",
                "补影子句：「软影自画左落向画右」等，方向必须与主光相反。")
        if not _STATE_RE.search(body):
            add("P2", "SD_STATE_ANCHOR_MISSING", u,
                "没有站位/左右/位置/保持/延续/锁定等状态锚点，道具与人物左右位置可能漂移。",
                "补状态锁：人物在画左/画右、关键道具在哪、初始状态（满/半、开/关、亮/灭），并写「全程保持」。")

        # ---- 5.5) 开口身份审计（v2.3 硬阻断） ----
        _check_opening_identity(body, u, add)

        # ---- 5.6) 提示词精度与镜头可执行性审计（v3.0 硬阻断） ----
        _check_prompt_precision(body, u, segs, add)

        all_usage_refs |= _asset_refs(body)

    # ---- 6) 资产绑定对账 ----
    if manifest_found:
        mrefs = manifest_refs or set()
        if not all_usage_refs:
            if mrefs:
                issues.append(Issue(
                    severity="P2", code="SD_ASSET_NOT_BOUND", unit="（全文件）",
                    message=f"文档有资产清单（{len(mrefs)} 项）但提示词正文没有引用任何 @图片N/@视频N/@音频N，上传资产等于没绑定。",
                    fix="在提示词开头逐项写「@图片1 锁定…；@图片2 锁定…」，编号与上传顺序、资产清单一一对应。",
                ))
        else:
            for ref in sorted(all_usage_refs - mrefs, key=_ref_sort_key):
                issues.append(Issue(
                    severity="P1", code="SD_ASSET_UNKNOWN", unit="（全文件）",
                    message=f"提示词引用了 {ref}，但资产清单里没有登记它，绑定编号可能对不上上传顺序。",
                    fix=f"在「资产」章节补上 {ref} 一格并写清只参考/不参考什么，或把提示词里的编号改成已登记的编号。",
                ))
            for ref in sorted(mrefs - all_usage_refs, key=_ref_sort_key):
                issues.append(Issue(
                    severity="P2", code="SD_ASSET_UNUSED", unit="（全文件）",
                    message=f"资产清单登记了 {ref}，但提示词正文从未引用，资产不会被使用（浪费额度且不生效）。",
                    fix=f"删除 {ref}，或在正文补「{ref} 锁定…」。",
                ))
    else:
        if all_usage_refs:
            issues.append(Issue(
                severity="P2", code="SD_ASSET_TABLE_MISSING", unit="（全文件）",
                message="提示词引用了 @图片N/@视频N/@音频N，但文档里没有标题含「资产」的资产清单章节，无法对账编号与用途。",
                fix="加一个「## 资产包」章节，逐行写编号 / 内容 / 用途绑定（@图片1 锁定…，不参考…），编号与上传顺序一致。",
            ))
        else:
            issues.append(Issue(
                severity="P2", code="SD_ASSET_NO_BINDING", unit="（全文件）",
                message="提示词没有任何 @图片N/@视频N/@音频N 资产绑定；纯文生只适合试方向，人物/场景/光影一致性会漂。",
                fix="补齐人物定妆、场景母版、关键道具资产图，并在提示词开头用 @图片N 绑定用途（只参考什么、不参考什么）。",
            ))

    issues.sort(key=lambda it: (SEV_RANK.get(it.severity, 9), it.unit, it.line))
    parsed = Parsed(units=units, manifest_refs=manifest_refs, manifest_empty=manifest_found and not manifest_refs)
    payload_units = [{"label": u.label, "duration_s": u.duration_s, "chars": u.chars} for u in units]
    return parsed, issues, {"units": payload_units}


def _ref_sort_key(ref: str) -> Tuple[str, int]:
    m = re.match(r"@(.+?)(\d+)$", ref)
    return (m.group(1), int(m.group(2))) if m else (ref, 0)


def format_text(name: str, parsed: Parsed, issues: List[Issue]) -> str:
    counts = {"P0": 0, "P1": 0, "P2": 0}
    for it in issues:
        counts[it.severity] = counts.get(it.severity, 0) + 1
    lines = ["Seedance 提示词自检 · " + " / ".join(f"{u.label}（{u.chars} 字符"
                                                   + (f"，{_fmt_num(u.duration_s)}s" if u.duration_s is not None else "")
                                                   + "）" for u in parsed.units)]
    lines.append("")
    if not issues:
        lines.append("✔ 未发现结构化提示词问题（0 报错）。")
    for it in issues:
        lines.append(f"[{it.severity}] {it.unit} · {it.code}")
        lines.append(f"    问题：{it.message}")
        lines.append(f"    修复：{it.fix}")
        lines.append("")
    passed = counts["P0"] == 0 and counts["P1"] == 0
    tail = "· 通过" if passed else "· 不通过（存在阻断项，不得声称通过）"
    if counts["P2"]:
        tail += "（P2 为提示，需人工复核）"
    lines.append(f"结果：P0×{counts['P0']}  P1×{counts['P1']}  P2×{counts['P2']} {tail}")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="Seedance 2.5 / 2.6 提示词交付自检")
    ap.add_argument("prompt_file", help="提示词文件（.md / .txt）")
    ap.add_argument("--duration", type=float, default=None,
                    help="单单元目标时长（秒）；只在文档恰好 1 个生成单元时生效，用于校验时间轴闭合")
    ap.add_argument("--max-chars", type=int, default=None,
                    help="自定义单单元字符硬上限（默认 4000，超过即 P1）")
    ap.add_argument("--json", action="store_true", help="输出 JSON 而非文本报告")
    args = ap.parse_args(argv)

    path = Path(args.prompt_file)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        print(f"错误：找不到文件 {path}", file=sys.stderr)
        return 2
    except (UnicodeDecodeError, OSError) as exc:
        print(f"错误：无法读取提示词文件（{exc}）", file=sys.stderr)
        return 2
    if not text.strip():
        print("错误：提示词文件为空", file=sys.stderr)
        return 2

    try:
        parsed, issues, meta = lint_text(text, path.stem, args.duration, args.max_chars)
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2

    counts = {"P0": 0, "P1": 0, "P2": 0}
    for it in issues:
        counts[it.severity] = counts.get(it.severity, 0) + 1
    passed = counts["P0"] == 0 and counts["P1"] == 0

    if args.json:
        payload = {"file": str(path), "passed": passed, "counts": counts,
                   "units": meta["units"], "issues": [it.to_dict() for it in issues]}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(format_text(str(path.name), parsed, issues))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

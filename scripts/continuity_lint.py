#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""continuity_lint.py — 连戏 / 防穿帮结构化冲突检查（仅依赖 Python 标准库）。

用法:
    python continuity_lint.py <case.json> [--json]

输入 JSON: {"scene": {...连戏圣经...}, "shots": [...每镜...]}
字段说明见 assets/example_case.json 与 SKILL.md。

退出码:
    0  无 P0/P1（可能有 P2 提示）
    1  存在 P0 或 P1
    2  文件读取或格式错误
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SEV_RANK = {"P0": 0, "P1": 1, "P2": 2}
COLOR_TEMP_TOLERANCE_K = 1000

# --------------------------------------------------------------------------- #
# 规范化
# --------------------------------------------------------------------------- #

_SIDE_VALUES = {
    "left": ["left", "camera-left", "camera left", "screen-left", "screen left",
             "frame-left", "frame left", "画左", "画面左侧", "左"],
    "right": ["right", "camera-right", "camera right", "screen-right", "screen right",
              "frame-right", "frame right", "画右", "画面右侧", "右"],
    "front": ["front", "toward camera", "towards camera", "toward the camera",
              "facing camera", "camera-front", "camera front", "朝镜头", "面向镜头", "正面"],
    "back": ["back", "away from camera", "away from the camera", "away", "behind",
             "rear", "背向镜头", "背镜头", "背面"],
    "top": ["top", "overhead", "above", "顶", "顶光", "上方"],
    "below": ["below", "under", "bottom", "down", "downward", "downwards", "ground",
              "脚底", "底光", "底部", "下方"],
}
SIDE_MAP: Dict[str, str] = {}
for _canon, _aliases in _SIDE_VALUES.items():
    for _a in _aliases:
        SIDE_MAP[_a] = _canon

OPPOSITE = {"left": "right", "right": "left", "front": "back", "back": "front",
            "top": "below", "below": "top"}

_MIRROR_LR = {"left": "right", "right": "left", "front": "front", "back": "back",
              "top": "top", "below": "below"}

_POS_EXTRA = {
    "center": ["center", "centre", "middle", "画面中央", "中央", "中间", "中"],
    "off-screen": ["off-screen", "off screen", "offscreen", "out of frame", "out of shot",
                   "画外", "出画", "不在画内"],
}
POS_MAP: Dict[str, str] = dict(SIDE_MAP)
for _canon, _aliases in _POS_EXTRA.items():
    for _a in _aliases:
        POS_MAP[_a] = _canon


def norm_pos(v: Any) -> Optional[str]:
    if v is None:
        return None
    return POS_MAP.get(_clean(v))


def screen_to_world(side: Optional[str], setup: str) -> Optional[str]:
    """把某机位下的屏幕位置换算到世界坐标：master 不变，reverse 左右互换。"""
    if side is None:
        return None
    if setup == "reverse":
        return _MIRROR_LR.get(side, side)
    return side

_TIME_VALUES = {
    "night": ["night", "midnight", "nighttime", "night time", "夜", "夜晚", "夜里", "深夜"],
    "golden": ["golden", "golden_hour", "golden hour", "sunset", "sunrise", "dawn", "dusk",
               "golden-hour", "黄昏", "日落", "日出", "黎明", "清晨", "傍晚"],
    "blue": ["blue", "blue_hour", "blue hour", "twilight", "蓝调", "暮色", "蓝调时刻"],
    "day": ["day", "daytime", "day time", "morning", "afternoon", "noon", "midday",
            "白天", "上午", "下午", "正午", "日间"],
}
TIME_MAP: Dict[str, str] = {}
for _canon, _aliases in _TIME_VALUES.items():
    for _a in _aliases:
        TIME_MAP[_a] = _canon

_MOVEMENT_VALUES = {
    "ltr": ["left-to-right", "left_to_right", "left to right", "l2r", "左到右", "从左到右"],
    "rtl": ["right-to-left", "right_to_left", "right to left", "r2l", "右到左", "从右到左"],
    "toward": ["toward", "towards", "toward_camera", "toward camera", "towards camera", "朝镜头"],
    "away": ["away", "away_from_camera", "away from camera", "背向镜头"],
    "static": ["static", "still", "none", "静止"],
}
MOVEMENT_MAP: Dict[str, str] = {}
for _canon, _aliases in _MOVEMENT_VALUES.items():
    for _a in _aliases:
        MOVEMENT_MAP[_a] = _canon

_SETUP_MAP = {
    "master": "master", "主机位": "master", "主机": "master", "正打": "master",
    "reverse": "reverse", "反打": "reverse", "reverse_angle": "reverse", "reverse angle": "reverse",
    "other": "other", "其他": "other",
}


def _clean(v: Any) -> str:
    return " ".join(str(v).strip().lower().split())


def norm_side(v: Any) -> Optional[str]:
    if v is None:
        return None
    return SIDE_MAP.get(_clean(v))


def norm_time(v: Any) -> Optional[str]:
    if v is None:
        return None
    return TIME_MAP.get(_clean(v))


def norm_setup(v: Any) -> str:
    if v is None:
        return "master"
    return _SETUP_MAP.get(_clean(v), "other")


def norm_k(v: Any) -> Optional[float]:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"(\d{3,5})", str(v))
    return float(m.group(1)) if m else None


def norm_movement(v: Any) -> Optional[str]:
    if v is None:
        return None
    return MOVEMENT_MAP.get(_clean(v))


def same_text(a: Any, b: Any) -> bool:
    def _f(x: Any) -> str:
        return " ".join(str(x).lower().split()).strip(" .;；。")
    return _f(a) == _f(b)


def overridden(shot: Dict[str, Any], *keys: str) -> bool:
    ov = shot.get("overrides") or []
    if isinstance(ov, str):
        ov = [ov]
    texts = [str(o).strip().lower() for o in ov]
    if any(t in ("*", "all", "全部") for t in texts):
        return True
    for k in keys:
        kl = str(k).lower()
        if any(kl in t for t in texts):
            return True
    return False


# --------------------------------------------------------------------------- #
# 问题记录
# --------------------------------------------------------------------------- #

@dataclass
class Issue:
    code: str
    severity: str
    shot: str
    field: str
    message: str
    fix: str
    order: int = 0

    def to_dict(self) -> Dict[str, str]:
        return {"code": self.code, "severity": self.severity, "shot": self.shot,
                "field": self.field, "message": self.message, "fix": self.fix}


# --------------------------------------------------------------------------- #
# 提示词启发式（仅 P2 / 明显矛盾时 P1）
# --------------------------------------------------------------------------- #

_LIGHTISH_RE = re.compile(
    r"\b(?:light|lights|lighting|lit|glow|lamp|lamps|sun|sunlight|moonlight|illuminat\w*|"
    r"backlight|spotlight|key|chandelier|candle\w*|firelight|neon|flashlight)\b|"
    r"\bscreen\s+(?:glow|light)\b",
    re.I)
_SHADOW_WORD_RE = re.compile(r"\bshadows?\b", re.I)
_STRONG_SIDE_FROM_RE = re.compile(
    r"(?:light(?:ing)?|glow|lamp(?:light)?|sunlight|moonlight|key|backlight|spotlight|"
    r"illuminat\w*)[^.!?\n]{0,50}?\bfrom\s+(?:the\s+|her\s+|his\s+)?"
    r"(?:(?:camera|screen|frame)[-\s])?(left|right)\b", re.I)
_STRONG_SCREEN_SIDE_RE = re.compile(r"\b(?:camera|screen|frame)[-\s](left|right)\b", re.I)
_WEAK_SIDE_RE = re.compile(r"\b(left|right)\b", re.I)
_SHADOW_DIR_RE = re.compile(
    r"\bshadows?\b[^.!?\n]{0,40}?\b(?:toward|towards|to|onto)\s+(?:the\s+)?"
    r"(?:(?:camera|screen|frame)[-\s])?(left|right|front|back|down)\b", re.I)
_WARM_KEY_RE = re.compile(
    r"\b(?:warm|amber|golden|orange|tungsten|candlelit|candle-lit|firelit)[\s-]+"
    r"(?:white\s+)?(?:light|lighting|key|glow|tone|tones)\b", re.I)
_COOL_KEY_RE = re.compile(
    r"\b(?:cool|cold|bluish|blue|icy)[\s-]+(?:white\s+)?(?:light|lighting|key|glow|tone|tones)\b",
    re.I)
_NEGATION_RE = re.compile(r"\b(?:no|not|never|without|free of)\b(?:\s+[\w-]+){0,3}", re.I)
_DOORWAY_ACTION_RE = re.compile(
    r"\b(?:swings?|opens?|pushes?|pulls?|turns?)\s+(?:the\s+|his\s+|her\s+)?door\b|"
    r"\bsteps?\s+(?:out|through)\b|\bwalks?\s+out\b|\bleaves?\s+the\s+(?:room|living room)\b|"
    r"\bheads?\s+out\b", re.I)
_NEW_SPACE_RE = re.compile(
    r"\b(?:corridor|hallway|stairwell|landing|street|sidewalk|outdoors?|alley|courtyard|"
    r"balcony|exterior)\b", re.I)

_TIME_CUES: List[Tuple[str, re.Pattern]] = [
    ("night", re.compile(
        r"\b(?:moonlight|moonlit|midnight|nighttime|at night|by night|night sky|starry|"
        r"streetlights?|street lamps?)\b", re.I)),
    ("low_sun", re.compile(
        r"\b(?:golden hour|sunset|sunrise|low sun|low-angle sun|low angle sun|last light|"
        r"setting sun|rising sun|dusk)\b", re.I)),
    ("sun_generic", re.compile(
        r"\b(?:sunlight|sunlit|sunshine|sunbeams?|sun rays?|morning light|morning sun|"
        r"afternoon sun)\b", re.I)),
    ("day_high", re.compile(
        r"\b(?:daylight|midday|noon|high sun|bright day|blue sky|harsh midday)\b", re.I)),
    ("blue", re.compile(r"\b(?:blue hour|twilight)\b", re.I)),
]
_TIME_COMPAT = {
    "night": {"night"},
    "golden": {"low_sun", "sun_generic"},
    "day": {"day_high", "sun_generic"},
    "blue": {"blue", "low_sun"},
}


def _prompt_sentences(prompt: str) -> List[str]:
    parts = re.split(r"(?<=[.!?。！？\n])\s*", prompt)
    return [p.strip() for p in parts if p and p.strip()]


def _check_prompt(shot: Dict[str, Any], prompt: str, declared_side: Optional[str],
                  declared_shadow: Optional[str], declared_k: Optional[float],
                  expected_time: Optional[str], shot_id: str, order: int,
                  add) -> None:
    if overridden(shot, "time_of_day", "time", "时段"):
        expected_time = None
    raw_sentences = _prompt_sentences(prompt)

    strong_sides: List[str] = []
    weak_sides: List[str] = []
    shadow_sides: List[str] = []
    for raw in raw_sentences:
        s = _NEGATION_RE.sub(" ", raw)
        if not _LIGHTISH_RE.search(s):
            continue
        if not _SHADOW_WORD_RE.search(s):
            for rx, bucket in ((_STRONG_SIDE_FROM_RE, strong_sides),
                               (_STRONG_SCREEN_SIDE_RE, strong_sides)):
                for m in rx.finditer(s):
                    bucket.append(m.group(1).lower())
            if not _STRONG_SCREEN_SIDE_RE.search(s):
                found = {m.group(1).lower() for m in _WEAK_SIDE_RE.finditer(s)}
                if len(found) == 1:
                    weak_sides.append(next(iter(found)))
        for m in _SHADOW_DIR_RE.finditer(s):
            shadow_sides.append(m.group(1).lower())

    if declared_side and strong_sides:
        votes = set(strong_sides)
        if len(votes) == 1 and next(iter(votes)) != declared_side:
            got = next(iter(votes))
            add("PROMPT_SIDE_CONFLICT", "P2", shot_id,
                f"（启发式）提示词提到的主光方向是 {got}，但字段 key_screen_side={declared_side}，两者不一致。",
                f"统一其一：把提示词里的方向改成 {declared_side}，或把字段改为 {got}（并确认与圣经一致）。",
                field="prompt", order=order)
    elif declared_side and weak_sides:
        votes = set(weak_sides)
        if len(votes) == 1 and next(iter(votes)) != declared_side:
            got = next(iter(votes))
            add("PROMPT_SIDE_HINT_CONFLICT", "P2", shot_id,
                f"（启发式）提示词含光源的句子只提到 {got} 侧，与 key_screen_side={declared_side} 不一致，需人工确认。",
                "人工复核该句；若是构图/手部等无关词可忽略，否则统一方向。",
                field="prompt", order=order)

    if declared_shadow and shadow_sides:
        votes = set(shadow_sides)
        if len(votes) == 1 and next(iter(votes)) != declared_shadow:
            got = next(iter(votes))
            add("PROMPT_SHADOW_CONFLICT", "P2", shot_id,
                f"（启发式）提示词写的影子方向是 {got}，但字段 shadow_toward={declared_shadow}，两者不一致。",
                f"把影子句改为 toward {declared_shadow}，并检查是否应与主光方向相反。",
                field="prompt", order=order)

    if declared_k is not None:
        joined = " ".join(_NEGATION_RE.sub(" ", s) for s in raw_sentences)
        if declared_k <= 4200 and _COOL_KEY_RE.search(joined) and not _WARM_KEY_RE.search(joined):
            add("PROMPT_COLOR_HINT", "P2", shot_id,
                f"（启发式）声明主光 {declared_k:.0f}K 偏暖，提示词却出现冷色主光措辞。",
                "核对提示词是否把主光写成了冷光；若是环境冷光，请写成 ambient/window/fill 以免被当成主光。",
                field="prompt", order=order)
        if declared_k >= 5600 and _WARM_KEY_RE.search(joined) and not _COOL_KEY_RE.search(joined):
            add("PROMPT_COLOR_HINT", "P2", shot_id,
                f"（启发式）声明主光 {declared_k:.0f}K 偏冷，提示词却出现暖色主光措辞。",
                "核对提示词主光色温措辞；若是暖色实用灯作辅光，请标明为 fill/practical。",
                field="prompt", order=order)

    allowed = _TIME_COMPAT.get(expected_time or "")
    if allowed:
        joined = " ".join(_NEGATION_RE.sub(" ", s) for s in raw_sentences)
        bad = []
        for group, rx in _TIME_CUES:
            if group in allowed:
                continue
            m = rx.search(joined)
            if m:
                bad.append(m.group(0))
        if bad:
            add("PROMPT_TIME_CUE", "P2", shot_id,
                f"（启发式）场景时段为 {expected_time}，提示词却出现其他时段用词：{', '.join(bad)}。",
                "人工确认这些词是否被否定或指代别的东西；若确实写了别的时段，删除或改成当前时段的描写。",
                field="prompt", order=order)


def _check_transition_prompt(shot: Dict[str, Any], prompt: str, space_switched: bool,
                             shot_id: str, order: int, add) -> None:
    """换场 / 出门相关提示词的启发式检查（仅 P2）。"""
    if _DOORWAY_ACTION_RE.search(prompt):
        door_open = False
        props = shot.get("props")
        if isinstance(props, dict) and "door" in props:
            d = props["door"]
            if isinstance(d, dict):
                st = str(d.get("state") or "").lower()
            else:
                st = str(d or "").lower()
            if any(w in st for w in ("open", "ajar", "half", "unlock")):
                door_open = True
        if not door_open:
            add("DOOR_ACTION_UNTRACKED", "P2", shot_id,
                "提示词写了开门 / 出门动作，但本镜没有把 door 状态登记为打开（props.door.state 含 open / ajar），后续镜头可能继续把门写成关着。",
                "在本镜 props.door 写 state（如 \"open, nearly closed\"）并加 changed: true；后续镜头沿用新状态，直到门再次关上。",
                field="props.door", order=order)

    if _NEW_SPACE_RE.search(prompt) and not space_switched and not shot.get("transition") \
            and not shot.get("scene_change"):
        m = _NEW_SPACE_RE.search(prompt)
        add("SPACE_CHANGE_HINT", "P2", shot_id,
            f"提示词出现了新空间词「{m.group(0)}」，但本镜 space 未变更、也没有 transition 声明。",
            "若镜头只是在旧空间里看到门外（门洞揭示），写 transition（如 {\"type\": \"doorway_reveal\", \"to\": \"corridor\"}）；"
            "若镜头已进入新空间，写 space 并同步新场景圣经。",
            field="space", order=order)


# --------------------------------------------------------------------------- #
# 中文提示词精度检查（v3.0）：原启发式只覆盖英文，中文光向/影向同侧漏检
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
_CN_LIGHT_SWITCH_RE = re.compile(
    r"主光切换|主光改|成为新主光|新主光|暖光退为|影向改|影子(?:随即)?改落向|软影改"
)


def _cn_side(tok: str) -> Optional[str]:
    return {"画左": "left", "左侧": "left", "左": "left",
            "画右": "right", "右侧": "right", "右": "right"}.get(tok)


def _check_cn_prompt_precision(shot: Dict[str, Any], prompt: str, shot_id: str,
                               order: int, add) -> None:
    """中文 prompt 里的光影同侧与未登记光变（确定性 P0/P1）。"""
    for raw in [s.strip() for s in re.split(r"(?<=[。；;\n])\s*", prompt) if s.strip()]:
        light_sides = {_cn_side(m.group(1)) for m in _CN_LIGHT_FROM_RE.finditer(raw)}
        shadow_sides = {_cn_side(m.group(1)) for m in _CN_SHADOW_TOWARD_RE.finditer(raw)}
        light_sides.discard(None)
        shadow_sides.discard(None)
        if light_sides and shadow_sides and light_sides == shadow_sides:
            side = next(iter(light_sides))
            add("PROMPT_LIGHT_SHADOW_SAME_SIDE", "P0", shot_id,
                f"提示词同一句内主光自{'画左' if side == 'left' else '画右'}来、影子也落向同侧，物理不成立：{raw[:70]}",
                f"把影子落向改为{'画右' if side == 'left' else '画左'}，并同步修正 shadow_toward 字段。",
                field="prompt", order=order)
    if _CN_LIGHT_SWITCH_RE.search(prompt) and not shot.get("lighting_change") \
            and not overridden(shot, "lighting", "light", "色温", "光影", "key_screen_side"):
        add("LIGHT_CHANGE_UNDECLARED_IN_TEXT", "P1", shot_id,
            "提示词写了主光切换 / 影向翻转，但本镜未声明 lighting_change 或 overrides，后续镜头会继续沿用旧光向。",
            "在本镜写 lighting_change: true 并在 overrides 登记旧→新色温与影向，同时更新圣经变更记录。",
            field="lighting_change", order=order)


# --------------------------------------------------------------------------- #
# 主检查
# --------------------------------------------------------------------------- #

def lint(case: Dict[str, Any]) -> Tuple[str, List[Issue], List[str]]:
    issues: List[Issue] = []
    warnings: List[str] = []

    scene = case.get("scene")
    shots = case.get("shots")
    if not isinstance(scene, dict):
        raise ValueError("缺少 scene 对象")
    if not isinstance(shots, list):
        raise ValueError("缺少 shots 数组")

    scene_id = str(scene.get("scene_id") or "scene")

    def add(code: str, sev: str, shot: str, message: str, fix: str,
            field: str = "", order: int = -1) -> None:
        issues.append(Issue(code, sev, shot, field, message, fix, order))

    light = scene.get("light") or {}
    if not isinstance(light, dict):
        raise ValueError("scene.light 应为对象")
    master_side = norm_side(light.get("key_screen_side"))
    master_shadow = norm_side(light.get("shadow_toward"))
    master_k = norm_k(light.get("key_color_temp_k"))
    scene_time = norm_time(scene.get("time_of_day"))

    if master_side and master_shadow and OPPOSITE.get(master_side) != master_shadow:
        add("BIBLE_LIGHT_SHADOW_CONTRADICTION", "P0", scene_id,
            f"圣经自身矛盾：主光来自 {master_side}，影子却写为 {master_shadow}（应为 {OPPOSITE[master_side]}）。",
            f"把 shadow_toward 改为 {OPPOSITE[master_side]}，或修正主光方向。",
            field="scene.light", order=-1)

    # ---- 运行状态 ---------------------------------------------------------- #
    def scene_prop(v: Any) -> Tuple[Optional[str], Optional[str]]:
        if isinstance(v, dict):
            st = v.get("state")
            lo = v.get("location")
            return (None if st is None else str(st), None if lo is None else str(lo))
        if v is None:
            return (None, None)
        return (str(v), None)

    run_props: Dict[str, Dict[str, Optional[str]]] = {}
    for k, v in (scene.get("props") or {}).items():
        st, lo = scene_prop(v)
        run_props[str(k)] = {"state": st, "location": lo}

    def scene_char(v: Any) -> Dict[str, str]:
        if isinstance(v, dict):
            out: Dict[str, str] = {}
            for f, fv in v.items():
                if isinstance(fv, dict):
                    val = fv.get("state", fv.get("value"))
                    if val is not None:
                        out[str(f)] = str(val)
                elif fv is not None:
                    out[str(f)] = str(fv)
            return out
        if v is None:
            return {}
        return {"state": str(v)}

    run_chars: Dict[str, Dict[str, str]] = {}
    for k, v in (scene.get("characters") or {}).items():
        run_chars[str(k)] = scene_char(v)

    axis = scene.get("axis") or {}
    master_sides: Dict[str, str] = {}
    if isinstance(axis, dict):
        for k, v in (axis.get("sides") or {}).items():
            ns = norm_side(v)
            if ns:
                master_sides[str(k)] = ns

    master_practicals: Dict[str, str] = {}
    for p in (light.get("practicals") or []):
        if isinstance(p, dict):
            src = p.get("source") or p.get("name")
            if src is not None:
                master_practicals[str(src)] = _clean(p.get("state") or "on")
        elif p is not None:
            master_practicals[str(p)] = "on"

    # ---- 开口身份登记（v2.3）----
    # scene.openings: [{"id":"win","type":"window","screen_side":"left","operable":false,"handle":false},
    #                  {"id":"door","type":"door","screen_side":"left-center","hinge":"right","handle":"left","swing":"outward"}]
    openings = scene.get("openings") or []
    if isinstance(openings, dict):
        openings = [dict(v, **{"id": k}) if isinstance(v, dict) else {"id": k, "type": str(v)}
                    for k, v in openings.items()]
    if not isinstance(openings, list):
        openings = []
    win_openings = [o for o in openings if isinstance(o, dict)
                    and str(o.get("type") or "").lower().startswith("window")]
    door_openings = [o for o in openings if isinstance(o, dict)
                     and str(o.get("type") or "").lower().startswith("door")]
    win_sides = {norm_side(o.get("screen_side")) for o in win_openings}
    door_sides = {norm_side(o.get("screen_side")) for o in door_openings}
    adjacent_openings = bool((win_sides & door_sides) and None not in (win_sides | door_sides)) \
        or any(o.get("adjacent_to") for o in win_openings if isinstance(o, dict))
    scene_opening_lock = bool(scene.get("opening_identity_lock")) or any(
        o.get("identity_lock") for o in openings if isinstance(o, dict))

    run_movement: Dict[str, str] = {}
    run_positions: Dict[str, str] = {}          # 角色上一镜结束时在世界坐标中的位置
    current_space = str(scene.get("space") or scene_id)

    # ---- 逐镜 -------------------------------------------------------------- #
    for i, shot in enumerate(shots):
        if not isinstance(shot, dict):
            raise ValueError(f"shots[{i}] 应为对象")
        shot_id = str(shot.get("id") or f"#{i + 1}")
        setup = norm_setup(shot.get("camera_setup"))

        # 0) 换场声明：space 变更必须显式登记（transition / scene_change）
        declared_space = shot.get("space")
        space_switched = bool(declared_space is not None and str(declared_space) != current_space)
        has_transition_decl = bool(shot.get("transition") or shot.get("scene_change")) \
            or overridden(shot, "space", "scene", "换场")
        if space_switched:
            if not has_transition_decl:
                add("SPACE_CHANGE_UNDECLARED", "P2", shot_id,
                    f"镜头空间从「{current_space}」变为「{declared_space}」，但没有 transition / scene_change 声明。",
                    "写 transition（如 {\"type\": \"exit|entry|doorway\", \"from\": ..., \"to\": ...}）或加 scene_change: true，并在圣经登记新场景。",
                    field="space", order=i)
            current_space = str(declared_space)

        # 0.5) 开口身份审计（v2.3 硬阻断：窗不可开、门只此一扇、窗门并排禁单镜动态开门）
        for wo in win_openings:
            operable = str(wo.get("operable", "false")).strip().lower() in ("true", "yes", "1", "可开")
            has_handle = str(wo.get("handle", "false")).strip().lower() in ("true", "yes", "1", "有")
            if operable or has_handle:
                add("HANDLE_ON_WINDOW", "P0", shot_id,
                    f"开口「{wo.get('id') or 'window'}」登记为窗，却标了可开启或有门把手；窗框会长出门把手或被人推开。",
                    "把窗设为 operable=false、handle=false；门把手归属到唯一可开启的木门，并写「窗固定不可开启、窗框无把手」。",
                    field="scene.openings", order=i)

        tr = shot.get("transition") if isinstance(shot.get("transition"), dict) else {}
        tr_type = str(tr.get("type") or "").lower()
        door_field = (shot.get("props") or {}).get("door") if isinstance(shot.get("props"), dict) else None
        door_state = str((door_field.get("state") if isinstance(door_field, dict) else door_field) or "").lower()
        door_became_open = bool(door_state and "open" in door_state and "closed" not in door_state)
        door_action_shot = door_became_open or tr_type == "doorway_reveal" \
            or bool(_DOORWAY_ACTION_RE.search(str(shot.get("prompt") or "")))
        split_decl = bool(shot.get("split_shots") or shot.get("opening_identity_lock"))
        if adjacent_openings and door_action_shot and not split_decl:
            add("WINDOW_DOOR_ADJACENCY_BLOCKED", "P0", shot_id,
                "窗与门在同一屏幕侧（或相邻），本镜却含开门/跨场动作；模型会把窗当成门来开（窗框长把手、穿窗而出）。",
                "拆成出口镜（机位转向门、窗在画外）+ 入口镜（B 场独立首帧）；改构图让窗门不同侧；"
                "两镜各写「窗固定不可开启、窗框无把手、唯一出口是木门」。",
                field="scene.openings", order=i)
        elif adjacent_openings and not scene_opening_lock and not split_decl:
            add("OPENING_IDENTITY_UNLOCKED", "P1", shot_id,
                "窗与门同侧/相邻，但场景未声明开口身份锁（窗不可开、门为唯一出口）。",
                "在 scene.opening_identity_lock 写「窗固定不可开启、窗框无把手、唯一出口是木门」，或改构图分离窗门。",
                field="scene.openings", order=i)
        if tr_type == "doorway_reveal" and door_became_open and not split_decl:
            add("DYNAMIC_DOOR_OPEN_BLOCKED", "P1", shot_id,
                "同一生成单元从「门关闭」演到「推开门」；动态开门会让模型重画门板，铰链与把手换边、开门方向反。",
                "出口镜停在「手搭门把、门仍关闭」，入口镜用「门已向外敞开」的首帧锁门板；两段独立生成。",
                field="transition", order=i)

        s_side = norm_side(shot.get("key_screen_side"))
        s_shadow = norm_side(shot.get("shadow_toward"))
        s_k = norm_k(shot.get("key_color_temp_k", shot.get("color_temp_k")))
        lighting_change = bool(shot.get("lighting_change"))

        # 本镜按机位换算后的"应然"光向 / 影向
        exp_side = master_side
        exp_shadow = master_shadow
        if setup == "reverse":
            if master_side:
                exp_side = _MIRROR_LR[master_side]
            if master_shadow:
                exp_shadow = _MIRROR_LR[master_shadow]

        # 1) 镜内自相矛盾：主光与影子同侧
        if s_side and s_shadow and OPPOSITE.get(s_side) != s_shadow:
            add("LIGHT_SHADOW_CONTRADICTION", "P0", shot_id,
                f"同镜主光来自 {s_side}，影子却落向 {s_shadow}（应为 {OPPOSITE[s_side]}）。",
                f"把影子句/字段改为 {OPPOSITE[s_side]}，或检查主光方向是否写反。",
                field="shadow_toward", order=i)

        # 2) 按键位核对光向
        if setup in ("master", "reverse") and s_side and exp_side and s_side != exp_side:
            if setup == "reverse" and not overridden(shot, "key_screen_side", "light_side") and not lighting_change:
                add("REVERSE_NOT_MIRRORED", "P1", shot_id,
                    f"反打镜头主光方位应与主机位镜像（应为 {exp_side}），却写成 {s_side}，像把主机位描述照抄进了反打。",
                    f"把该镜光向改为 {exp_side}，并同步镜像影子、门窗、道具左右位置。",
                    field="key_screen_side", order=i)
            elif setup == "master" and not overridden(shot, "key_screen_side", "light_side") and not lighting_change:
                add("KEY_SIDE_DIFFERS_FROM_MASTER", "P2", shot_id,
                    f"主机位镜头主光方位为 {s_side}，与圣经记录的 {exp_side} 不同。",
                    "若机位确实发生了转动，请把 camera_setup 标为 other 并在圣经更新主机位方位；否则改回一致。",
                    field="key_screen_side", order=i)

        # 3) 按键位核对影向
        if setup in ("master", "reverse") and s_shadow and exp_shadow and s_shadow != exp_shadow:
            if not overridden(shot, "shadow_toward", "shadow") and not lighting_change:
                add("SHADOW_DIRECTION_MISMATCH", "P1", shot_id,
                    f"影子方向 {s_shadow} 与该机位应然方向 {exp_shadow} 不一致。",
                    f"把影子方向改为 {exp_shadow}，并确认与主光方向相反。",
                    field="shadow_toward", order=i)

        # 4) 反打时站位应镜像
        if setup == "reverse" and master_sides and isinstance(shot.get("sides"), dict):
            got_sides = {str(k): norm_side(v) for k, v in shot["sides"].items()}
            got_sides = {k: v for k, v in got_sides.items() if v}
            common = [k for k in master_sides if k in got_sides]
            if common and not shot.get("crossed_axis") and not overridden(shot, "sides", "站位"):
                same = [k for k in common if got_sides[k] == master_sides[k]
                        and master_sides[k] in ("left", "right")]
                if same:
                    add("REVERSE_SIDES_NOT_SWAPPED", "P1", shot_id,
                        f"反打镜头中 {', '.join(same)} 的站位与主机位相同（未左右对调）。",
                        "反打中人物左右站位应对调，同时保持视线相接。",
                        field="sides", order=i)

        # 5) 色温漂移
        if s_k is not None and master_k is not None and not lighting_change \
                and not overridden(shot, "color_temp_k", "color_temp", "key_color_temp_k", "色温", "lighting"):
            diff = abs(s_k - master_k)
            if diff > COLOR_TEMP_TOLERANCE_K:
                add("COLOR_TEMP_DRIFT", "P1", shot_id,
                    f"镜头主光色温 {s_k:.0f}K 与圣经 {master_k:.0f}K 相差 {diff:.0f}K，未声明变化。",
                    "改回同一色温锚点，或在 overrides 写入色温变化并说明动机（开灯/天亮/换空间）；后期可匹配。",
                    field="key_color_temp_k", order=i)

        # 6) 时段漂移
        s_time = norm_time(shot.get("time_of_day"))
        if scene_time and s_time and scene_time != s_time \
                and not overridden(shot, "time_of_day", "time", "时段"):
            add("TIME_OF_DAY_DRIFT", "P0", shot_id,
                f"镜头时段 {s_time} 与场景时段 {scene_time} 不一致，未声明变化。",
                "改回同一时段；若剧情推进到新时段，需在圣经变更记录与 overrides 中登记并配过渡。",
                field="time_of_day", order=i)

        # 7) 实用光源
        if "practicals" in shot and isinstance(shot["practicals"], list):
            listed: List[str] = []
            added_ok: List[str] = []
            for p in shot["practicals"]:
                if isinstance(p, dict):
                    src = p.get("source") or p.get("name")
                    if src is None:
                        continue
                    if p.get("added"):
                        added_ok.append(str(src))
                    else:
                        listed.append(str(src))
                elif p is not None:
                    listed.append(str(p))
            if master_practicals and not listed and not added_ok:
                def _norm_name(s: str) -> str:
                    return re.sub(r"[^a-z0-9]+", "", str(s).lower())

                def _practical_off(src: str) -> bool:
                    ns = _norm_name(src)
                    if not ns:
                        return False
                    for pk, pv in run_props.items():
                        if ns in _norm_name(pk):
                            st = str((pv or {}).get("state") or "").lower()
                            if st == "off" or st.startswith("off") or st in ("unlit", "dark"):
                                return True
                    return False

                lit = [k for k, v in master_practicals.items() if v != "off" and not _practical_off(k)]
                if lit:
                    add("PRACTICALS_MISSING", "P2", shot_id,
                        f"圣经中亮着的实用光源（{', '.join(lit)}）在本镜列表里全部缺席，且未登记为熄灭。",
                        "若灯确实已熄灭，请把该光源状态标为 off 并更新圣经；否则补回列表与画面/提示词。",
                        field="practicals", order=i)
            for src in listed:
                if src not in master_practicals:
                    add("NEW_PRACTICAL_NOT_IN_BIBLE", "P2", shot_id,
                        f"新实用光源「{src}」不在圣经清单中。",
                        "若为剧情新增光源，登记进圣经并升版本；否则删除或改为已有光源。",
                        field="practicals", order=i)

        # 8) 道具状态
        if isinstance(shot.get("props"), dict):
            for k, v in shot["props"].items():
                k = str(k)
                if isinstance(v, dict):
                    st = v.get("state")
                    lo = v.get("location")
                    changed = bool(v.get("changed"))
                    st = None if st is None else str(st)
                    lo = None if lo is None else str(lo)
                else:
                    st, lo, changed = (None if v is None else str(v)), None, False
                if k not in run_props:
                    add("PROP_NOT_IN_BIBLE", "P2", shot_id,
                        f"道具「{k}」未在圣经登记。",
                        "补进圣经道具状态表，或从镜头中移除。",
                        field=f"props.{k}", order=i)
                    continue
                cur = run_props[k]
                declared_change = changed or overridden(shot, f"props.{k}", f"prop:{k}", k)
                if st is not None and cur.get("state") is not None and not same_text(st, cur["state"]):
                    if declared_change:
                        cur["state"] = st
                    else:
                        add("PROP_STATE_DRIFT", "P1", shot_id,
                            f"道具「{k}」状态为「{st}」，但此前一直是「{cur['state']}」，未声明变化。",
                            f"改回「{cur['state']}」，或若剧情确实改变（被使用/被打开），在该道具对象写 changed=true 并在圣经记变更。",
                            field=f"props.{k}", order=i)
                elif st is not None and cur.get("state") is None:
                    cur["state"] = st
                if lo is not None and cur.get("location") is not None and not same_text(lo, cur["location"]):
                    if declared_change:
                        cur["location"] = lo
                    else:
                        add("PROP_LOCATION_DRIFT", "P1", shot_id,
                            f"道具「{k}」位置为「{lo}」，与此前「{cur['location']}」不一致（非反打时可能跳位）。",
                            "保持原位；反打镜头需按镜像换算左右后填写，若被移动请写 changed=true。",
                            field=f"props.{k}.location", order=i)
                elif lo is not None and cur.get("location") is None:
                    cur["location"] = lo

        # 9) 角色状态
        if isinstance(shot.get("characters"), dict):
            for ch, fields in shot["characters"].items():
                ch = str(ch)
                if not isinstance(fields, dict):
                    fields = {"state": fields}
                if ch not in run_chars:
                    add("CHARACTER_NOT_IN_BIBLE", "P2", shot_id,
                        f"角色「{ch}」未在圣经登记。",
                        "补进圣经角色状态表，或核对是否写错名字。",
                        field=f"characters.{ch}", order=i)
                    continue
                cur = run_chars[ch]
                for f, fv in fields.items():
                    f = str(f)
                    if isinstance(fv, dict):
                        val = fv.get("state", fv.get("value"))
                        changed = bool(fv.get("changed"))
                    else:
                        val, changed = fv, False
                    if val is None:
                        continue
                    val = str(val)
                    if f not in cur:
                        cur[f] = val
                        continue
                    if same_text(val, cur[f]):
                        continue
                    declared_change = changed or overridden(
                        shot, f"characters.{ch}.{f}", f"{ch}.{f}", f"characters.{ch}", ch)
                    if declared_change:
                        cur[f] = val
                    else:
                        add("CHARACTER_STATE_DRIFT", "P1", shot_id,
                            f"角色「{ch}」的 {f} 为「{val}」，此前为「{cur[f]}」，未声明变化。",
                            f"改回「{cur[f]}」，或写 changed=true 并在圣经记变更（换装/淋湿/受伤等）。",
                            field=f"characters.{ch}.{f}", order=i)

        # 10) 轴线：站位互换 / 运动方向翻转
        crossed = bool(shot.get("crossed_axis"))
        if setup == "master" and master_sides and isinstance(shot.get("sides"), dict) and not crossed:
            got_sides = {str(k): norm_side(v) for k, v in shot["sides"].items()}
            got_sides = {k: v for k, v in got_sides.items() if v}
            common = [k for k in master_sides if k in got_sides and master_sides[k] in ("left", "right")]
            if len(common) >= 2:
                swapped = [k for k in common if got_sides[k] == _MIRROR_LR[master_sides[k]]]
                if len(swapped) == len(common) and not overridden(shot, "sides", "站位"):
                    add("AXIS_SIDES_SWAPPED", "P1", shot_id,
                        f"主机位镜头里 {', '.join(common)} 的左右站位整体对调（疑似越轴）。",
                        "恢复圣经站位；若确需越轴，插入中性镜头并在本镜标 crossed_axis=true。",
                        field="sides", order=i)

        if isinstance(shot.get("movement"), dict) and not crossed:
            for ch, mv in shot["movement"].items():
                ch = str(ch)
                cur_mv = norm_movement(mv)
                if not cur_mv or cur_mv == "static":
                    continue
                prev = run_movement.get(ch)
                if prev and prev != cur_mv and not overridden(shot, "movement", f"movement.{ch}", ch):
                    if {prev, cur_mv} == {"ltr", "rtl"}:
                        add("SCREEN_DIRECTION_FLIP", "P1", shot_id,
                            f"角色「{ch}」运动方向从 {prev} 反转为 {cur_mv}（跳轴）。",
                            "保持同一运动方向；必须掉头时用越轴过渡镜并标 crossed_axis=true。",
                            field=f"movement.{ch}", order=i)
                    elif {prev, cur_mv} == {"toward", "away"}:
                        add("SCREEN_DIRECTION_FLIP", "P2", shot_id,
                            f"（提示）角色「{ch}」运动方向从 {prev} 变为 {cur_mv}，确认是否有动作动机。",
                            "若无动机，保持方向一致或标 crossed_axis=true。",
                            field=f"movement.{ch}", order=i)
                run_movement[ch] = cur_mv

        # 10.5) 跨镜 / 跨场站位交接：上一镜终点（世界坐标）= 本镜起点（世界坐标）
        if setup in ("master", "reverse") and isinstance(shot.get("positions"), dict):
            for ch, spec in shot["positions"].items():
                ch = str(ch)
                if isinstance(spec, dict):
                    st_raw, ed_raw = spec.get("start"), spec.get("end")
                    ch_declared = bool(spec.get("changed"))
                else:
                    st_raw, ed_raw, ch_declared = spec, spec, False
                st_pos = norm_pos(st_raw)
                ed_pos = norm_pos(ed_raw)
                if st_pos is None and ed_pos is None:
                    continue
                w_start = screen_to_world(st_pos, setup) if st_pos else None
                w_end = screen_to_world(ed_pos, setup) if ed_pos else None
                prev = run_positions.get(ch)
                # 同一空间内换机位也必须接上世界坐标；只有声明换场 (space 变更) 或显式改起点才豁免
                declared = space_switched or ch_declared or overridden(
                    shot, f"positions.{ch}", f"position:{ch}", "positions", "position", "站位")
                if w_start is not None and prev is not None and not declared:
                    if prev == "off-screen" and w_start != "off-screen":
                        if not (has_transition_decl or ch_declared
                                or overridden(shot, f"positions.{ch}", "positions", "站位")):
                            add("CHARACTER_REENTRY_UNDECLARED", "P2", shot_id,
                                f"角色「{ch}」上一镜结束时已出画（off-screen），本镜起点却在画内 {st_pos}，未声明入画 / 换场。",
                                "若为下一场入画，写 transition（type: entry）；若同场重新入画，写 transition 或 positions.*.changed 并确认上一镜有退出动作。",
                                field=f"positions.{ch}", order=i)
                    elif prev != "off-screen" and w_start != "off-screen" and w_start != prev:
                        add("CHARACTER_POSITION_JUMP", "P1", shot_id,
                            f"角色「{ch}」本镜起点按 {setup} 机位换算到世界坐标是 {w_start}，但上一镜结束时在 {prev}，疑似站位瞬移 / 起点接错。",
                            f"把本镜起点接到上一镜终点（字段填本机位屏幕左右；反打需镜像后填写），或若角色确实在镜内走位，请用 movement 交代；确需跳切换场时写 space + transition。",
                            field=f"positions.{ch}", order=i)
                if w_end is not None:
                    run_positions[ch] = w_end
                elif w_start is not None:
                    run_positions[ch] = w_start

        # 11) 提示词启发式
        prompt = shot.get("prompt")
        if isinstance(prompt, str) and prompt.strip():
            _check_prompt(
                shot, prompt,
                declared_side=s_side or (exp_side if setup in ("master", "reverse") else None),
                declared_shadow=s_shadow or (exp_shadow if setup in ("master", "reverse") else None),
                declared_k=s_k if s_k is not None else None,
                expected_time=scene_time,
                shot_id=shot_id, order=i, add=add,
            )
            _check_transition_prompt(shot, prompt, space_switched, shot_id, i, add)
            _check_cn_prompt_precision(shot, prompt, shot_id, i, add)

        # 11.5) 单镜高难变化预算（v3.0）：>2 项高难变化须拆镜，否则成片必丢状态
        changes: List[str] = []
        if space_switched:
            changes.append("换空间")
        # lighting_change 已涵盖同一次光影变更的色温/光向伴生字段，只计 1 项
        if lighting_change:
            changes.append("光影变更")
        else:
            if s_k is not None and master_k is not None and abs(s_k - master_k) > COLOR_TEMP_TOLERANCE_K \
                    and not overridden(shot, "color_temp_k", "color_temp", "key_color_temp_k", "色温", "lighting"):
                changes.append("色温偏离")
            if s_side and exp_side and s_side != exp_side \
                    and not overridden(shot, "key_screen_side", "light_side"):
                changes.append("光向偏离")
        if door_became_open:
            changes.append("动态开门")
        if s_time and scene_time and s_time != scene_time \
                and not overridden(shot, "time_of_day", "time", "时段"):
            changes.append("时段变化")
        for ch, fields in (shot.get("characters") or {}).items():
            if isinstance(fields, dict):
                for f, fv in fields.items():
                    if isinstance(fv, dict) and fv.get("changed") \
                            and str(f).lower() in ("wardrobe", "wet", "held", "hair", "state"):
                        changes.append(f"角色{ch}.{f}")
        for k, v in (shot.get("props") or {}).items():
            # 门的状态变化与 door_became_open 是同一件事，不重复计
            if isinstance(v, dict) and v.get("changed") and not (str(k).lower() == "door" and door_became_open):
                changes.append(f"道具{k}")
        if len(changes) > 2:
            add("CHANGE_BUDGET_OVERLOAD", "P1", shot_id,
                f"单镜同时承载 {len(changes)} 项高难变化（{'、'.join(changes)}），超过上限 2 项；"
                "模型无法在一段内同时重建空间、光向与状态，极易穿帮。",
                "拆成独立镜头（出口镜 / 入口镜 / 光变镜），每段最多 2 项变化，逐镜交接起止状态。",
                field="shots", order=i)

    issues.sort(key=lambda it: (it.order, SEV_RANK.get(it.severity, 9)))
    return scene_id, issues, warnings


# --------------------------------------------------------------------------- #
# 输出
# --------------------------------------------------------------------------- #

def format_text(scene_id: str, shots_count: int, issues: List[Issue]) -> str:
    counts = {"P0": 0, "P1": 0, "P2": 0}
    for it in issues:
        counts[it.severity] = counts.get(it.severity, 0) + 1
    lines = [f"连戏 Lint · {scene_id} · {shots_count} 个镜头", ""]
    if not issues:
        lines.append("✔ 未发现结构化冲突。")
    for it in issues:
        lines.append(f"[{it.severity}] {it.shot} · {it.code}")
        lines.append(f"    问题：{it.message}")
        lines.append(f"    修复：{it.fix}")
        lines.append("")
    passed = counts["P0"] == 0 and counts["P1"] == 0
    lines.append(f"结果：P0×{counts['P0']}  P1×{counts['P1']}  P2×{counts['P2']} · "
                 + ("通过" if passed else "不通过") + "（P2 为启发式提示，需人工复核）")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="连戏 / 防穿帮结构化冲突检查")
    ap.add_argument("case_file", help="case.json 路径")
    ap.add_argument("--json", action="store_true", help="输出 JSON 而非文本报告")
    args = ap.parse_args(argv)

    path = Path(args.case_file)
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        print(f"错误：找不到文件 {path}", file=sys.stderr)
        return 2
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"错误：无法解析 JSON（{exc}）", file=sys.stderr)
        return 2
    if not isinstance(data, dict):
        print("错误：JSON 顶层应为对象 {\"scene\": ..., \"shots\": [...]}", file=sys.stderr)
        return 2

    try:
        scene_id, issues, _ = lint(data)
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2

    counts = {"P0": 0, "P1": 0, "P2": 0}
    for it in issues:
        counts[it.severity] = counts.get(it.severity, 0) + 1
    passed = counts["P0"] == 0 and counts["P1"] == 0

    if args.json:
        payload = {"scene_id": scene_id, "passed": passed, "counts": counts,
                   "issues": [it.to_dict() for it in issues]}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(format_text(scene_id, len(data.get("shots") or []), issues))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

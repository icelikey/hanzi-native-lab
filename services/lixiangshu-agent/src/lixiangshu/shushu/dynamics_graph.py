"""Coupled Five-Element & Relation Dynamical Graph compiler (数 -> 动力学图)."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any

from .calendar_math import (
    BRANCH_ELEMENT,
    CONTROLS,
    ELEMENTS,
    GENERATES,
    STEM_ELEMENT,
    month_ganzhi,
    year_ganzhi,
)

# 地支六冲、六合、相害
BRANCH_CLASHES = {frozenset(p) for p in (("子", "午"), ("丑", "未"), ("寅", "申"), ("卯", "酉"), ("辰", "戌"), ("巳", "亥"))}
BRANCH_COMBINES = {
    frozenset(("子", "丑")): "土", frozenset(("寅", "亥")): "木", frozenset(("卯", "戌")): "火",
    frozenset(("辰", "酉")): "金", frozenset(("巳", "申")): "水", frozenset(("午", "未")): "土",
}
BRANCH_HARMS = {frozenset(p) for p in (("子", "未"), ("丑", "午"), ("寅", "巳"), ("卯", "辰"), ("申", "亥"), ("酉", "戌"))}

# 天干五合
STEM_COMBINES = {
    frozenset(("甲", "己")): "土", frozenset(("乙", "庚")): "金", frozenset(("丙", "辛")): "水",
    frozenset(("丁", "壬")): "木", frozenset(("戊", "癸")): "火",
}

# 八门五行 (用于门迫判定)
DOOR_ELEMENT = {
    "休门": "水", "生门": "土", "伤门": "木", "杜门": "木",
    "景门": "火", "死门": "土", "惊门": "金", "开门": "金",
}

# 洛书九宫对冲对
OPPOSITE_PALACES = ((1, 9), (2, 8), (3, 7), (4, 6))


def _shannon_entropy(weights: dict[str, float]) -> float:
    total = sum(weights.values()) or 1.0
    ent = 0.0
    for v in weights.values():
        p = v / total
        if p > 1e-9:
            ent -= p * math.log2(p)
    return round(ent, 4)


def _bazi_dynamics(chart: dict[str, Any], target_time_iso: str | None = None) -> dict[str, Any]:
    pillars = chart["pillars"]
    order = ("year", "month", "day", "hour")
    # 权重: 月支(月令)最高, 其余地支次之, 天干再次之
    weights = {el: 0.0 for el in ELEMENTS}
    nodes: list[dict[str, Any]] = []

    for name in order:
        p = pillars[name]
        s_w = 1.2 if name == "day" else 1.0
        b_w = 2.4 if name == "month" else 1.5
        weights[p["stem_element"]] += s_w
        weights[p["branch_element"]] += b_w
        nodes.append({"id": f"{name}_stem", "label": p["stem"], "element": p["stem_element"], "weight": s_w})
        nodes.append({"id": f"{name}_branch", "label": p["branch"], "element": p["branch_element"], "weight": b_w})

    # 识别内部关系边 (冲、合、害、强克)
    tension_edges: list[dict[str, Any]] = []
    synergy_edges: list[dict[str, Any]] = []
    for i in range(len(order)):
        for j in range(i + 1, len(order)):
            p1, p2 = pillars[order[i]], pillars[order[j]]
            s_pair = frozenset((p1["stem"], p2["stem"]))
            b_pair = frozenset((p1["branch"], p2["branch"]))
            if s_pair in STEM_COMBINES:
                synergy_edges.append({
                    "from": f"{order[i]}({p1['stem']})", "to": f"{order[j]}({p2['stem']})",
                    "type": f"天干五合化{STEM_COMBINES[s_pair]}", "strength": 0.75,
                })
            if b_pair in BRANCH_CLASHES:
                tension_edges.append({
                    "from": f"{order[i]}({p1['branch']})", "to": f"{order[j]}({p2['branch']})",
                    "type": "地支六冲", "strength": 0.90 if (j - i == 1) else 0.65,
                })
            if b_pair in BRANCH_HARMS:
                tension_edges.append({
                    "from": f"{order[i]}({p1['branch']})", "to": f"{order[j]}({p2['branch']})",
                    "type": "地支相害", "strength": 0.60,
                })
            if b_pair in BRANCH_COMBINES:
                synergy_edges.append({
                    "from": f"{order[i]}({p1['branch']})", "to": f"{order[j]}({p2['branch']})",
                    "type": f"地支六合化{BRANCH_COMBINES[b_pair]}", "strength": 0.70,
                })

    # 目标时间相变分析 (流年/流月注入)
    phase_transitions: list[dict[str, Any]] = []
    if target_time_iso:
        dt = datetime.fromisoformat(target_time_iso)
        ly_gz = year_ganzhi(dt)
        lm_gz = month_ganzhi(dt, ly_gz)
        for tag, gz in (("流年", ly_gz), ("流月", lm_gz)):
            for name in order:
                b = pillars[name]["branch"]
                if frozenset((gz[1], b)) in BRANCH_CLASHES:
                    phase_transitions.append({
                        "trigger": f"{tag}({gz})",
                        "target": f"{name}柱({pillars[name]['ganzhi']})",
                        "type": "岁运冲原局",
                        "severity": "high" if name in ("month", "day") else "medium",
                    })
                elif frozenset((gz[1], b)) in BRANCH_COMBINES:
                    phase_transitions.append({
                        "trigger": f"{tag}({gz})",
                        "target": f"{name}柱({pillars[name]['ganzhi']})",
                        "type": "岁运合原局",
                        "severity": "medium",
                    })

    total = sum(weights.values()) or 1.0
    dist = {k: round(v / total, 4) for k, v in weights.items()}
    sorted_els = sorted(dist.items(), key=lambda x: x[1], reverse=True)
    dominant, deficient = sorted_els[0][0], sorted_els[-1][0]
    entropy = _shannon_entropy(weights)

    return {
        "system": "bazi_dynamics",
        "day_master": chart["day_master"],
        "element_distribution": dist,
        "shannon_entropy": entropy,
        "balance_status": "相对均衡" if entropy >= 2.0 else ("偏枯/能量集中" if entropy < 1.65 else "略有偏颇"),
        "dominant_element": dominant,
        "deficient_element": deficient,
        "suggested_regulator": CONTROLS[dominant] if dist[dominant] > 0.35 else GENERATES[dominant],
        "tension_edges": tension_edges,
        "synergy_edges": synergy_edges,
        "phase_transitions": phase_transitions,
        "node_count": len(nodes),
    }


def _qimen_dynamics(chart: dict[str, Any]) -> dict[str, Any]:
    palaces = chart["palaces"]
    weights = {el: 0.0 for el in ELEMENTS}
    tension_edges: list[dict[str, Any]] = []
    synergy_edges: list[dict[str, Any]] = []

    for pid_str, p in palaces.items():
        pid = int(pid_str)
        if pid == 5:
            continue
        p_el = p["element"]
        tp_el = STEM_ELEMENT[p["tianpan_stem"]]
        dp_el = STEM_ELEMENT[p["dipan_stem"]]
        door_el = DOOR_ELEMENT.get(p["door"], p_el)

        weights[p_el] += 1.0
        weights[tp_el] += 0.8
        weights[door_el] += 0.7

        # 门迫 (门克宫) = 内部阻力/执行受阻
        if CONTROLS.get(door_el) == p_el:
            tension_edges.append({
                "from": f"{p['name']}:{p['door']}({door_el})",
                "to": f"{p['name']}({p_el})",
                "type": "门迫(行动通道克制基底)",
                "strength": 0.85,
            })
        # 天地盘相克
        if CONTROLS.get(tp_el) == dp_el:
            tension_edges.append({
                "from": f"{p['name']}:天盘{p['tianpan_stem']}({tp_el})",
                "to": f"{p['name']}:地盘{p['dipan_stem']}({dp_el})",
                "type": "天克地(外势压制内基)",
                "strength": 0.72,
            })
        # 宫生门 (和义/顺势)
        if GENERATES.get(p_el) == door_el:
            synergy_edges.append({
                "from": f"{p['name']}({p_el})",
                "to": f"{p['door']}({door_el})",
                "type": "宫生门(环境和顺助推)",
                "strength": 0.75,
            })

    # 对冲宫位张力 (坎离、震兑、巽乾、坤艮)
    for p1, p2 in OPPOSITE_PALACES:
        d1, d2 = palaces[str(p1)], palaces[str(p2)]
        if CONTROLS.get(d1["element"]) == d2["element"] or CONTROLS.get(d2["element"]) == d1["element"]:
            tension_edges.append({
                "from": d1["name"],
                "to": d2["name"],
                "type": "对宫相克",
                "strength": 0.78,
            })

    zf_p = str(chart["ju"]["zhifu_palace"])
    zs_p = str(chart["ju"]["zhishi_palace"])
    total = sum(weights.values()) or 1.0
    dist = {k: round(v / total, 4) for k, v in weights.items()}

    return {
        "system": "qimen_dynamics",
        "ju_label": chart["ju"]["label"],
        "focal_palaces": {
            "zhifu_palace": palaces[zf_p],
            "zhishi_palace": palaces[zs_p],
        },
        "element_distribution": dist,
        "shannon_entropy": _shannon_entropy(weights),
        "tension_edges": tension_edges,
        "synergy_edges": synergy_edges,
        "kongwang_palaces": [palaces[str(p)]["name"] for p in chart["ju"]["kongwang_palaces"]],
        "yima_palace": palaces[str(chart["ju"]["yima_palace"])]["name"],
    }


def compute_dynamics_graph(chart: dict[str, Any], target_time_iso: str | None = None) -> dict[str, Any]:
    """Unified entry point compiling Bazi or Qimen chart into a weighted dynamical graph."""
    sys_type = chart.get("system", "")
    if sys_type == "bazi":
        return _bazi_dynamics(chart, target_time_iso=target_time_iso)
    if sys_type.startswith("qimen"):
        return _qimen_dynamics(chart)
    raise ValueError(f"Unsupported chart system: {sys_type}")

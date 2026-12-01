"""Deterministic Qimen Dunjia (奇门遁甲·拆补转盘) casting engine."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .calendar_math import (
    current_solar_term,
    day_ganzhi,
    hour_ganzhi,
    month_ganzhi,
    sexagenary_index,
    true_solar_time,
    xunkong,
    year_ganzhi,
    yima_branch,
)

# 24 节气拆补局数表: (是否阳遁, (上元, 中元, 下元))
QIMEN_JU_TABLE: dict[str, tuple[bool, tuple[int, int, int]]] = {
    "冬至": (True, (1, 7, 4)), "小寒": (True, (2, 8, 5)), "大寒": (True, (3, 9, 6)),
    "立春": (True, (8, 5, 2)), "雨水": (True, (9, 6, 3)), "惊蛰": (True, (1, 7, 4)),
    "春分": (True, (3, 9, 6)), "清明": (True, (4, 1, 7)), "谷雨": (True, (5, 2, 8)),
    "立夏": (True, (4, 1, 7)), "小满": (True, (5, 2, 8)), "芒种": (True, (6, 3, 9)),
    "夏至": (False, (9, 3, 6)), "小暑": (False, (8, 2, 5)), "大暑": (False, (7, 1, 4)),
    "立秋": (False, (2, 5, 8)), "处暑": (False, (1, 4, 7)), "白露": (False, (9, 3, 6)),
    "秋分": (False, (7, 1, 4)), "寒露": (False, (6, 9, 3)), "霜降": (False, (5, 8, 2)),
    "立冬": (False, (6, 9, 3)), "小雪": (False, (5, 8, 2)), "大雪": (False, (4, 7, 1)),
}

LIUYI_SANQI = ("戊", "己", "庚", "辛", "壬", "癸", "丁", "丙", "乙")
XUNSHOU_TO_YI = {"甲子": "戊", "甲戌": "己", "甲申": "庚", "甲午": "辛", "甲辰": "壬", "甲寅": "癸"}

# 洛书九宫元信息
PALACE_META: dict[int, dict[str, str]] = {
    1: {"name": "坎一宫", "trigram": "坎", "element": "水", "direction": "北"},
    2: {"name": "坤二宫", "trigram": "坤", "element": "土", "direction": "西南"},
    3: {"name": "震三宫", "trigram": "震", "element": "木", "direction": "东"},
    4: {"name": "巽四宫", "trigram": "巽", "element": "木", "direction": "东南"},
    5: {"name": "中五宫", "trigram": "中", "element": "土", "direction": "中"},
    6: {"name": "乾六宫", "trigram": "乾", "element": "金", "direction": "西北"},
    7: {"name": "兑七宫", "trigram": "兑", "element": "金", "direction": "西"},
    8: {"name": "艮八宫", "trigram": "艮", "element": "土", "direction": "东北"},
    9: {"name": "离九宫", "trigram": "离", "element": "火", "direction": "南"},
}

# 转盘外八宫顺时针序列 (中五寄坤二)
RING_CW = (1, 8, 3, 4, 9, 2, 7, 6)
BASE_STAR_BY_RING = ("天蓬", "天任", "天冲", "天辅", "天英", "天芮", "天柱", "天心")
BASE_DOOR_BY_RING = ("休门", "生门", "伤门", "杜门", "景门", "死门", "惊门", "开门")
EIGHT_DEITIES = ("值符", "腾蛇", "太阴", "六合", "白虎", "玄武", "九地", "九天")

BRANCH_TO_PALACE = {
    "子": 1, "丑": 8, "寅": 8, "卯": 3, "辰": 4, "巳": 4,
    "午": 9, "未": 2, "申": 2, "酉": 7, "戌": 6, "亥": 6,
}


def _xun_yuan_index(day_gz: str) -> int:
    """拆补法按日干支定三元: 0=上元, 1=中元, 2=下元."""
    idx = sexagenary_index(day_gz)
    # 每 5 日一元，15 日一循环 (甲子/己卯上元, 甲午/己酉中元, 甲寅/己巳下元...)
    futou_idx = idx - (idx % 5)
    futou_branch_idx = futou_idx % 12
    if futou_branch_idx in (0, 3, 6, 9):  # 子卯午酉
        return 0
    if futou_branch_idx in (2, 5, 8, 11):  # 寅巳申亥
        return 1
    return 2  # 辰未戌丑


def cast_qimen(
    event_iso: str,
    lon: float = 120.0,
    tz_offset_hours: float = 8.0,
) -> dict[str, Any]:
    """Cast a deterministic Qimen Dunjia (拆补转盘) 9-palace spacetime tensor."""
    dt_local = datetime.fromisoformat(event_iso)
    dt_tst = true_solar_time(dt_local, lon_deg=lon, tz_offset_hours=tz_offset_hours)
    term_name, sun_lon = current_solar_term(dt_local, tz_offset_hours=tz_offset_hours)

    y_gz = year_ganzhi(dt_local, tz_offset_hours=tz_offset_hours)
    m_gz = month_ganzhi(dt_local, y_gz, tz_offset_hours=tz_offset_hours)
    d_gz = day_ganzhi(dt_tst)
    h_gz = hour_ganzhi(dt_tst, d_gz)

    is_yang, yuan_tuple = QIMEN_JU_TABLE[term_name]
    yuan_idx = _xun_yuan_index(d_gz)
    yuan_name = ("上元", "中元", "下元")[yuan_idx]
    ju_num = yuan_tuple[yuan_idx]

    # 1. 排地盘三奇六仪
    dipan: dict[int, str] = {}
    for step, stem in enumerate(LIUYI_SANQI):
        p = ((ju_num - 1 + step) % 9) + 1 if is_yang else ((ju_num - 1 - step) % 9) + 1
        dipan[p] = stem

    # 2. 定旬首、值符星、值使门
    h_idx = sexagenary_index(h_gz)
    xun_offset = h_idx % 10
    xun_head_idx = h_idx - xun_offset
    xun_head_gz = ("甲" + "子丑寅卯辰巳午未申酉戌亥"[xun_head_idx % 12])
    xun_yi = XUNSHOU_TO_YI[xun_head_gz]

    xun_palace = next(p for p, s in dipan.items() if s == xun_yi)
    xun_ring_palace = 2 if xun_palace == 5 else xun_palace
    xun_ring_pos = RING_CW.index(xun_ring_palace)
    zhifu_star = BASE_STAR_BY_RING[xun_ring_pos]
    zhishi_door = BASE_DOOR_BY_RING[xun_ring_pos]

    # 3. 排天盘与九星 (值符随时干加临)
    hour_stem = xun_yi if h_gz[0] == "甲" else h_gz[0]
    target_stem_palace = next(p for p, s in dipan.items() if s == hour_stem)
    zhifu_land_palace = 2 if target_stem_palace == 5 else target_stem_palace
    star_shift = (RING_CW.index(zhifu_land_palace) - xun_ring_pos) % 8

    tianpan: dict[int, str] = {5: dipan[5]}
    stars: dict[int, str] = {5: "天禽"}
    for i, orig_p in enumerate(RING_CW):
        dest_p = RING_CW[(i + star_shift) % 8]
        stars[dest_p] = BASE_STAR_BY_RING[i]
        tianpan[dest_p] = dipan[orig_p]

    # 4. 排八门 (值使随时辰数飞宫落点，再顺时针排布)
    zhishi_land_raw = (
        ((xun_palace - 1 + xun_offset) % 9) + 1
        if is_yang
        else ((xun_palace - 1 - xun_offset) % 9) + 1
    )
    zhishi_land_palace = 2 if zhishi_land_raw == 5 else zhishi_land_raw
    door_shift = (RING_CW.index(zhishi_land_palace) - xun_ring_pos) % 8
    doors: dict[int, str] = {5: "中宫无门"}
    for i in range(8):
        dest_p = RING_CW[(i + door_shift) % 8]
        doors[dest_p] = BASE_DOOR_BY_RING[i]

    # 5. 排八神 (小值符随大值符，阳顺阴逆)
    deities: dict[int, str] = {5: "中宫无神"}
    zf_pos = RING_CW.index(zhifu_land_palace)
    for i, deity in enumerate(EIGHT_DEITIES):
        pos = (zf_pos + i) % 8 if is_yang else (zf_pos - i) % 8
        deities[RING_CW[pos]] = deity

    # 空亡与驿马宫位
    xk_branches = xunkong(h_gz)
    xk_palaces = sorted({BRANCH_TO_PALACE[b] for b in xk_branches})
    ym_branch = yima_branch(h_gz[1])
    ym_palace = BRANCH_TO_PALACE[ym_branch]

    palaces: dict[str, dict[str, Any]] = {}
    for p in range(1, 10):
        meta = PALACE_META[p]
        palaces[str(p)] = {
            "palace_id": p,
            "name": meta["name"],
            "trigram": meta["trigram"],
            "element": meta["element"],
            "direction": meta["direction"],
            "dipan_stem": dipan[p],
            "tianpan_stem": tianpan[p],
            "star": stars[p],
            "door": doors[p],
            "deity": deities[p],
            "is_kongwang": p in xk_palaces,
            "is_yima": p == ym_palace,
        }

    return {
        "system": "qimen_chaibu",
        "input": {
            "event_local": dt_local.isoformat(),
            "true_solar_time": dt_tst.isoformat(timespec="seconds"),
            "longitude": lon,
        },
        "astronomy": {
            "solar_term": term_name,
            "solar_longitude_deg": sun_lon,
            "pillars": {"year": y_gz, "month": m_gz, "day": d_gz, "hour": h_gz},
        },
        "ju": {
            "dun": "阳遁" if is_yang else "阴遁",
            "yuan": yuan_name,
            "number": ju_num,
            "label": f"{'阳遁' if is_yang else '阴遁'}{ju_num}局({yuan_name})",
            "xun_head": f"{xun_head_gz}({xun_yi})",
            "zhifu": zhifu_star,
            "zhishi": zhishi_door,
            "zhifu_palace": zhifu_land_palace,
            "zhishi_palace": zhishi_land_palace,
            "kongwang_branches": list(xk_branches),
            "kongwang_palaces": xk_palaces,
            "yima_branch": ym_branch,
            "yima_palace": ym_palace,
        },
        "palaces": palaces,
    }

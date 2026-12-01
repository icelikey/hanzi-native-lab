"""Deterministic Bazi (八字四柱与大运) casting engine."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .calendar_math import (
    BRANCH_ELEMENT,
    BRANCH_HIDDEN_STEMS,
    BRANCH_YINYANG,
    CONTROLS,
    GENERATES,
    STEM_ELEMENT,
    STEM_YINYANG,
    current_solar_term,
    day_ganzhi,
    hour_ganzhi,
    month_ganzhi,
    sexagenary_from_index,
    sexagenary_index,
    ten_god,
    true_solar_time,
    xunkong,
    year_ganzhi,
    yima_branch,
)


def season_strength(month_branch: str, element: str) -> str:
    """旺相休囚死 state of an element given the month branch (月令)."""
    m_el = BRANCH_ELEMENT[month_branch]
    if element == m_el:
        return "旺"
    if GENERATES[m_el] == element:
        return "相"
    if GENERATES[element] == m_el:
        return "休"
    if CONTROLS[element] == m_el:
        return "囚"
    if CONTROLS[m_el] == element:
        return "死"
    return "平"


def _pillar_detail(name: str, gz: str, day_master: str, month_branch: str) -> dict[str, Any]:
    stem, branch = gz[0], gz[1]
    hidden = [
        {"stem": hs, "element": STEM_ELEMENT[hs], "ten_god": ten_god(day_master, hs)}
        for hs in BRANCH_HIDDEN_STEMS[branch]
    ]
    return {
        "pillar": name,
        "ganzhi": gz,
        "stem": stem,
        "branch": branch,
        "stem_element": STEM_ELEMENT[stem],
        "branch_element": BRANCH_ELEMENT[branch],
        "stem_yinyang": STEM_YINYANG[stem],
        "branch_yinyang": BRANCH_YINYANG[branch],
        "ten_god": "日主" if name == "day" else ten_god(day_master, stem),
        "season_state": season_strength(month_branch, STEM_ELEMENT[stem]),
        "hidden_stems": hidden,
    }


def cast_bazi(
    birth_iso: str,
    lon: float = 120.0,
    gender: str = "male",
    tz_offset_hours: float = 8.0,
) -> dict[str, Any]:
    """Cast a deterministic Bazi chart with True Solar Time and DaYun sequence."""
    dt_local = datetime.fromisoformat(birth_iso)
    dt_tst = true_solar_time(dt_local, lon_deg=lon, tz_offset_hours=tz_offset_hours)
    term_name, sun_lon = current_solar_term(dt_local, tz_offset_hours=tz_offset_hours)

    y_gz = year_ganzhi(dt_local, tz_offset_hours=tz_offset_hours)
    m_gz = month_ganzhi(dt_local, y_gz, tz_offset_hours=tz_offset_hours)
    d_gz = day_ganzhi(dt_tst)
    h_gz = hour_ganzhi(dt_tst, d_gz)

    dm = d_gz[0]
    m_branch = m_gz[1]
    pillars = {
        "year": _pillar_detail("year", y_gz, dm, m_branch),
        "month": _pillar_detail("month", m_gz, dm, m_branch),
        "day": _pillar_detail("day", d_gz, dm, m_branch),
        "hour": _pillar_detail("hour", h_gz, dm, m_branch),
    }

    # 大运顺逆: 阳男阴女顺行，阴男阳女逆行
    is_yang_year = STEM_YINYANG[y_gz[0]] == "阳"
    is_male = gender.lower() in ("male", "m", "男")
    forward = (is_yang_year and is_male) or (not is_yang_year and not is_male)
    step = 1 if forward else -1
    m_idx = sexagenary_index(m_gz)
    dayun = [
        {
            "order": i,
            "ganzhi": sexagenary_from_index(m_idx + step * i),
            "stem_element": STEM_ELEMENT[sexagenary_from_index(m_idx + step * i)[0]],
            "branch_element": BRANCH_ELEMENT[sexagenary_from_index(m_idx + step * i)[1]],
        }
        for i in range(1, 9)
    ]

    return {
        "system": "bazi",
        "input": {
            "birth_local": dt_local.isoformat(),
            "true_solar_time": dt_tst.isoformat(timespec="seconds"),
            "longitude": lon,
            "gender": "男" if is_male else "女",
        },
        "astronomy": {
            "solar_term": term_name,
            "solar_longitude_deg": sun_lon,
        },
        "day_master": {
            "stem": dm,
            "element": STEM_ELEMENT[dm],
            "yinyang": STEM_YINYANG[dm],
            "season_state": season_strength(m_branch, STEM_ELEMENT[dm]),
        },
        "pillars": pillars,
        "xunkong": list(xunkong(d_gz)),
        "yima": yima_branch(d_gz[1]),
        "dayun_direction": "顺行" if forward else "逆行",
        "dayun": dayun,
    }

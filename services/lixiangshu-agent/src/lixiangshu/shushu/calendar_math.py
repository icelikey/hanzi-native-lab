"""Astronomical solar longitude, true solar time, and Sexagenary (干支) math."""

from __future__ import annotations

import math
from datetime import datetime, timedelta

STEMS = ("甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸")
BRANCHES = ("子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥")

STEM_ELEMENT = {
    "甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土",
    "己": "土", "庚": "金", "辛": "金", "壬": "水", "癸": "水",
}
STEM_YINYANG = {s: ("阳" if i % 2 == 0 else "阴") for i, s in enumerate(STEMS)}

BRANCH_ELEMENT = {
    "子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土", "巳": "火",
    "午": "火", "未": "土", "申": "金", "酉": "金", "戌": "土", "亥": "水",
}
BRANCH_YINYANG = {b: ("阳" if i % 2 == 0 else "阴") for i, b in enumerate(BRANCHES)}

# 地支藏干 (主气, 中气, 余气)
BRANCH_HIDDEN_STEMS: dict[str, tuple[str, ...]] = {
    "子": ("癸",),
    "丑": ("己", "癸", "辛"),
    "寅": ("甲", "丙", "戊"),
    "卯": ("乙",),
    "辰": ("戊", "乙", "癸"),
    "巳": ("丙", "庚", "戊"),
    "午": ("丁", "己"),
    "未": ("己", "丁", "乙"),
    "申": ("庚", "壬", "戊"),
    "酉": ("辛",),
    "戌": ("戊", "辛", "丁"),
    "亥": ("壬", "甲"),
}

ELEMENTS = ("木", "火", "土", "金", "水")
# 相生 (+1) 与相克 (+2) 环算子
GENERATES = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
CONTROLS = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}

# 24 节气按太阳黄经 0..345 每 15 度排列 (0° = 春分)
SOLAR_TERMS_BY_LON = (
    "春分", "清明", "谷雨", "立夏", "小满", "芒种",
    "夏至", "小暑", "大暑", "立秋", "处暑", "白露",
    "秋分", "寒露", "霜降", "立冬", "小雪", "大雪",
    "冬至", "小寒", "大寒", "立春", "雨水", "惊蛰",
)


def julian_day(dt_utc: datetime) -> float:
    """Compute Julian Day (UTC) using standard Meeus algorithm."""
    y = dt_utc.year
    m = dt_utc.month
    d = dt_utc.day + (dt_utc.hour + (dt_utc.minute + dt_utc.second / 60.0) / 60.0) / 24.0
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + d + b - 1524.5


def solar_longitude_deg(dt_utc: datetime) -> float:
    """Apparent geocentric solar ecliptic longitude in degrees [0, 360)."""
    jd = julian_day(dt_utc)
    t = (jd - 2451545.0) / 36525.0
    l0 = (280.46646 + 36000.76983 * t + 0.0003032 * t * t) % 360.0
    m = math.radians((357.52911 + 35999.05029 * t - 0.0001537 * t * t) % 360.0)
    c = (
        (1.914602 - 0.004817 * t - 0.000014 * t * t) * math.sin(m)
        + (0.019993 - 0.000101 * t) * math.sin(2 * m)
        + 0.000289 * math.sin(3 * m)
    )
    true_lon = l0 + c
    omega = math.radians(125.04 - 1934.136 * t)
    apparent_lon = true_lon - 0.00569 - 0.00478 * math.sin(omega)
    return apparent_lon % 360.0


def current_solar_term(dt_local: datetime, tz_offset_hours: float = 8.0) -> tuple[str, float]:
    """Return (solar_term_name, solar_longitude_deg) for a local datetime."""
    dt_utc = dt_local - timedelta(hours=tz_offset_hours)
    lon = solar_longitude_deg(dt_utc)
    idx = int(lon // 15.0) % 24
    return SOLAR_TERMS_BY_LON[idx], round(lon, 4)


def true_solar_time(dt_local: datetime, lon_deg: float = 120.0, tz_offset_hours: float = 8.0) -> datetime:
    """Apply longitude correction and equation of time to get True Solar Time."""
    std_meridian = tz_offset_hours * 15.0
    lon_corr_min = (lon_deg - std_meridian) * 4.0
    doy = dt_local.timetuple().tm_yday
    b = 2.0 * math.pi * (doy - 81) / 365.0
    eot_min = 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)
    return dt_local + timedelta(minutes=lon_corr_min + eot_min)


def sexagenary_from_index(idx: int) -> str:
    idx = idx % 60
    return STEMS[idx % 10] + BRANCHES[idx % 12]


def sexagenary_index(gz: str) -> int:
    s_i = STEMS.index(gz[0])
    b_i = BRANCHES.index(gz[1])
    for i in range(60):
        if i % 10 == s_i and i % 12 == b_i:
            return i
    raise ValueError(f"Invalid sexagenary pair: {gz}")


def year_ganzhi(dt_local: datetime, tz_offset_hours: float = 8.0) -> str:
    """Year pillar switched strictly at LiChun (solar longitude 315°)."""
    dt_utc = dt_local - timedelta(hours=tz_offset_hours)
    lon = solar_longitude_deg(dt_utc)
    year = dt_local.year
    # Before LiChun (Jan / early Feb where lon is in [270°, 315°)), still previous lunar-solar year
    if dt_local.month <= 2 and 270.0 <= lon < 315.0:
        year -= 1
    return sexagenary_from_index((year - 4) % 60)


def month_ganzhi(dt_local: datetime, year_gz: str, tz_offset_hours: float = 8.0) -> str:
    """Month pillar by solar longitude (315°=寅月) + WuHuDun (五虎遁)."""
    dt_utc = dt_local - timedelta(hours=tz_offset_hours)
    lon = solar_longitude_deg(dt_utc)
    # Offset from LiChun (315°): every 30° is one zodiac month starting at 寅 (branch index 2)
    shifted = (lon - 315.0) % 360.0
    month_offset = int(shifted // 30.0)  # 0=寅, 1=卯, ..., 11=丑
    branch_idx = (2 + month_offset) % 12
    # 五虎遁: 甲己之年丙作首 (stem_idx 0/5 -> 2), 乙庚->4, 丙辛->6, 丁壬->8, 戊癸->0
    y_stem_idx = STEMS.index(year_gz[0])
    first_month_stem = ((y_stem_idx % 5) * 2 + 2) % 10
    stem_idx = (first_month_stem + month_offset) % 10
    return STEMS[stem_idx] + BRANCHES[branch_idx]


def day_ganzhi(dt_tst: datetime) -> str:
    """Day pillar using integer JDN (23:00-24:00 early Zi shifts to next day)."""
    effective = dt_tst + timedelta(hours=1) if dt_tst.hour >= 23 else dt_tst
    # 2000-01-01 12:00 UTC is JDN 2451545 and is 戊午 (index 54)
    jdn = int(math.floor(julian_day(datetime(effective.year, effective.month, effective.day, 12, 0, 0)) + 0.5))
    idx = (jdn - 2451545 + 54) % 60
    return sexagenary_from_index(idx)


def hour_ganzhi(dt_tst: datetime, day_gz: str) -> str:
    """Hour pillar by 2-hour Chinese double-hour + WuShuDun (五鼠遁)."""
    branch_idx = ((dt_tst.hour + 1) // 2) % 12
    # 五鼠遁: 甲己还加甲 (0/5 -> 0), 乙庚->2, 丙辛->4, 丁壬->6, 戊癸->8
    d_stem_idx = STEMS.index(day_gz[0])
    zi_stem = (d_stem_idx % 5) * 2
    stem_idx = (zi_stem + branch_idx) % 10
    return STEMS[stem_idx] + BRANCHES[branch_idx]


def ten_god(day_master: str, target_stem: str) -> str:
    """Compute Ten-God (十神) relationship from Day Master to target stem."""
    dm_el = STEM_ELEMENT[day_master]
    tg_el = STEM_ELEMENT[target_stem]
    same_pol = STEM_YINYANG[day_master] == STEM_YINYANG[target_stem]
    if dm_el == tg_el:
        return "比肩" if same_pol else "劫财"
    if GENERATES[dm_el] == tg_el:
        return "食神" if same_pol else "伤官"
    if CONTROLS[dm_el] == tg_el:
        return "偏财" if same_pol else "正财"
    if CONTROLS[tg_el] == dm_el:
        return "七杀" if same_pol else "正官"
    if GENERATES[tg_el] == dm_el:
        return "偏印" if same_pol else "正印"
    return "未知"


def xunkong(gz: str) -> tuple[str, str]:
    """Return the two empty branches (旬空/空亡) of a sexagenary pillar."""
    idx = sexagenary_index(gz)
    xun_start_branch = (idx - (idx % 10)) % 12
    return BRANCHES[(xun_start_branch - 2) % 12], BRANCHES[(xun_start_branch - 1) % 12]


def yima_branch(branch: str) -> str:
    """Return YiMa (驿马) branch from a given branch."""
    if branch in ("申", "子", "辰"):
        return "寅"
    if branch in ("寅", "午", "戌"):
        return "申"
    if branch in ("巳", "酉", "丑"):
        return "亥"
    return "巳"

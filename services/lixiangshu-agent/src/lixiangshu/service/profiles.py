"""Persistent user profiles & 7-day underwater phase-pulse generator (Suixiang-compatible)."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from ..memory.archetypes import ELEMENT_ARCHETYPES
from ..shushu.bazi import cast_bazi
from ..shushu.calendar_math import (
    BRANCH_ELEMENT,
    STEM_ELEMENT,
    current_solar_term,
    day_ganzhi,
)
from ..shushu.dynamics_graph import BRANCH_CLASHES, BRANCH_COMBINES, compute_dynamics_graph


class ProfileStore:
    """Stores long-term user natal anchors & quiet-hours boundaries for continuous service."""

    def __init__(self, db_path: str | Path = "data/profiles.sqlite") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS profiles (
                profile_id TEXT PRIMARY KEY,
                nickname TEXT NOT NULL,
                birth_iso TEXT NOT NULL,
                lon REAL NOT NULL,
                gender TEXT NOT NULL,
                quiet_hours TEXT DEFAULT '22:30-08:00',
                natal_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        self.conn.commit()

    def create_profile(
        self,
        nickname: str,
        birth_iso: str,
        lon: float = 120.0,
        gender: str = "male",
        quiet_hours: str = "22:30-08:00",
    ) -> dict[str, Any]:
        pid = f"USR-{uuid.uuid4().hex[:8].upper()}"
        chart = cast_bazi(birth_iso=birth_iso, lon=lon, gender=gender)
        dyn = compute_dynamics_graph(chart)
        natal = {"chart": chart, "dynamics": dyn}
        now = datetime.now(timezone.utc).isoformat()
        self.conn.execute(
            """
            INSERT INTO profiles(profile_id, nickname, birth_iso, lon, gender, quiet_hours, natal_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (pid, nickname, birth_iso, lon, gender, quiet_hours, json.dumps(natal, ensure_ascii=False), now),
        )
        self.conn.commit()
        return self.get_profile(pid)

    def get_profile(self, profile_id: str) -> dict[str, Any]:
        row = self.conn.execute("SELECT * FROM profiles WHERE profile_id = ?", (profile_id,)).fetchone()
        if row is None:
            raise KeyError(f"Profile not found: {profile_id}")
        data = dict(row)
        data["natal"] = json.loads(data.pop("natal_json"))
        return data

    def list_profiles(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT profile_id, nickname, birth_iso, lon, gender, quiet_hours, created_at FROM profiles ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def generate_weekly_pulse(self, profile_id: str, start_date: str | None = None, days: int = 7) -> dict[str, Any]:
        """Generate underwater 7-day phase signals (ready for Suixiang / continuous App services)."""
        prof = self.get_profile(profile_id)
        chart = prof["natal"]["chart"]
        day_branch = chart["pillars"]["day"]["branch"]
        month_branch = chart["pillars"]["month"]["branch"]
        base = datetime.fromisoformat(start_date) if start_date else datetime.now()

        pulses: list[dict[str, Any]] = []
        for offset in range(days):
            d = base + timedelta(days=offset)
            d_noon = datetime(d.year, d.month, d.day, 12, 0, 0)
            term, _ = current_solar_term(d_noon)
            d_gz = day_ganzhi(d_noon)
            d_stem_el = STEM_ELEMENT[d_gz[0]]
            d_branch_el = BRANCH_ELEMENT[d_gz[1]]

            signals: list[str] = []
            intensity = "quiet"
            if frozenset((d_gz[1], day_branch)) in BRANCH_CLASHES:
                signals.append("流日冲日支(内在节奏扰动/宜留白与换视角)")
                intensity = "high"
            elif frozenset((d_gz[1], month_branch)) in BRANCH_CLASHES:
                signals.append("流日冲月令(外部事务推进遇阻力/宜缓步)")
                intensity = "medium"
            elif frozenset((d_gz[1], day_branch)) in BRANCH_COMBINES:
                signals.append("流日合日支(人际与资源顺畅/宜轻度连接)")
                intensity = "medium"

            pulses.append({
                "date": d.strftime("%Y-%m-%d"),
                "solar_term": term,
                "day_ganzhi": d_gz,
                "day_elements": [d_stem_el, d_branch_el],
                "intensity": intensity,
                "should_surface": intensity != "quiet",
                "signals": signals or ["平稳相态(保持安静，不打扰)"],
                "xiang_hint": ELEMENT_ARCHETYPES[d_stem_el]["dynamics"],
            })

        return {
            "profile_id": profile_id,
            "nickname": prof["nickname"],
            "quiet_hours": prof["quiet_hours"],
            "days": days,
            "pulses": pulses,
        }

    def close(self) -> None:
        self.conn.close()

"""SuperAgent-style cross-cycle Ticket state machine (OPEN -> TRACKING -> FEEDBACK -> VERIFIED)."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..memory.store import HermesMemoryStore


class TicketManager:
    """Manages multi-week/multi-month divination consultation tickets & reality verification."""

    def __init__(self, db_path: str | Path = "data/tickets.sqlite") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                ticket_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                question TEXT NOT NULL,
                system_type TEXT NOT NULL,
                shu_json TEXT NOT NULL,
                xiang_json TEXT NOT NULL,
                analysis_text TEXT NOT NULL,
                check_window TEXT,
                feedback_score REAL,
                feedback_note TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        self.conn.commit()

    def create_ticket(
        self,
        question: str,
        system_type: str,
        shu: dict[str, Any],
        xiang: dict[str, Any],
        analysis_text: str,
        check_window: str = "下个节气窗口",
    ) -> dict[str, Any]:
        tid = f"TKT-{uuid.uuid4().hex[:8].upper()}"
        now = datetime.now(timezone.utc).isoformat()
        self.conn.execute(
            """
            INSERT INTO tickets(
                ticket_id, status, question, system_type, shu_json, xiang_json,
                analysis_text, check_window, created_at, updated_at
            ) VALUES (?, 'TRACKING', ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                tid,
                question,
                system_type,
                json.dumps(shu, ensure_ascii=False),
                json.dumps(xiang, ensure_ascii=False),
                analysis_text,
                check_window,
                now,
                now,
            ),
        )
        self.conn.commit()
        return self.get_ticket(tid)

    def get_ticket(self, ticket_id: str) -> dict[str, Any]:
        row = self.conn.execute("SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)).fetchone()
        if row is None:
            raise KeyError(f"Ticket not found: {ticket_id}")
        return dict(row)

    def list_tickets(self, status: str | None = None) -> list[dict[str, Any]]:
        if status:
            rows = self.conn.execute(
                "SELECT * FROM tickets WHERE status = ? ORDER BY created_at DESC", (status,)
            ).fetchall()
        else:
            rows = self.conn.execute("SELECT * FROM tickets ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]

    def submit_feedback(
        self,
        ticket_id: str,
        score: float,
        note: str,
        memory_store: HermesMemoryStore | None = None,
        skill_name: str | None = None,
    ) -> dict[str, Any]:
        """Close the reality-verification loop and optionally persist verified RL trajectory & skill."""
        tkt = self.get_ticket(ticket_id)
        now = datetime.now(timezone.utc).isoformat()
        self.conn.execute(
            """
            UPDATE tickets
            SET status = 'VERIFIED', feedback_score = ?, feedback_note = ?, updated_at = ?
            WHERE ticket_id = ?
            """,
            (score, note, now, ticket_id),
        )
        self.conn.commit()

        if memory_store is not None:
            shu = json.loads(tkt["shu_json"])
            xiang = json.loads(tkt["xiang_json"])
            memory_store.record_trajectory(
                ticket_id=ticket_id,
                question=tkt["question"],
                shu=shu,
                xiang=xiang,
                analysis_text=tkt["analysis_text"],
                feedback_score=score,
                feedback_note=note,
            )
            if score >= 0.8 and skill_name:
                memory_store.save_skill(
                    name=skill_name,
                    pattern=f"system={tkt['system_type']} | check={tkt['check_window']}",
                    guidance=note,
                )
        return self.get_ticket(ticket_id)

    def close(self) -> None:
        self.conn.close()

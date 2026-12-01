"""Hermes-style persistent SQLite + FTS5 memory store for classics, skills & RL trajectories."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class HermesMemoryStore:
    """Local persistent body: FTS5 classics verification + auto-saved skills + RL trajectories."""

    def __init__(self, db_path: str | Path = "data/hermes_body.sqlite") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        cur = self.conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS classics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book TEXT NOT NULL,
                chapter TEXT NOT NULL,
                content TEXT NOT NULL
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS classics_fts USING fts5(
                book, chapter, content, content='classics', content_rowid='id'
            );
            CREATE TRIGGER IF NOT EXISTS classics_ai AFTER INSERT ON classics BEGIN
                INSERT INTO classics_fts(rowid, book, chapter, content)
                VALUES (new.id, new.book, new.chapter, new.content);
            END;

            CREATE TABLE IF NOT EXISTS skills (
                name TEXT PRIMARY KEY,
                pattern TEXT NOT NULL,
                guidance TEXT NOT NULL,
                verified_count INTEGER DEFAULT 1,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS trajectories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT NOT NULL,
                question TEXT NOT NULL,
                shu_json TEXT NOT NULL,
                xiang_json TEXT NOT NULL,
                analysis_text TEXT NOT NULL,
                feedback_score REAL,
                feedback_note TEXT,
                created_at TEXT NOT NULL
            );
            """
        )
        self.conn.commit()

    def ingest_passage(self, book: str, chapter: str, content: str) -> int:
        cur = self.conn.execute(
            "INSERT INTO classics(book, chapter, content) VALUES (?, ?, ?)",
            (book, chapter, content.strip()),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def ingest_yicang_dir(self, yicang_dir: str | Path, max_files: int = 50) -> int:
        """Batch-index local 01易藏 txt files into FTS5 for zero-hallucination quote lookup."""
        root = Path(yicang_dir)
        if not root.exists():
            return 0
        count = 0
        for txt_path in sorted(root.rglob("*.txt"))[:max_files]:
            text = txt_path.read_text(encoding="utf-8", errors="ignore")
            chunks = [p.strip() for p in text.splitlines() if len(p.strip()) >= 12]
            for idx, chunk in enumerate(chunks[:200]):
                self.ingest_passage(txt_path.stem, f"L{idx + 1}", chunk)
                count += 1
        return count

    def search_classics(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT c.book, c.chapter, c.content
            FROM classics_fts f
            JOIN classics c ON c.id = f.rowid
            WHERE classics_fts MATCH ?
            LIMIT ?
            """,
            (query, limit),
        ).fetchall()
        if rows:
            return [dict(r) for r in rows]
        # Fallback to LIKE for short CJK substrings not tokenized by FTS5 default tokenizer
        rows = self.conn.execute(
            "SELECT book, chapter, content FROM classics WHERE content LIKE ? LIMIT ?",
            (f"%{query}%", limit),
        ).fetchall()
        return [dict(r) for r in rows]

    def verify_quote(self, quote: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM classics WHERE content LIKE ? LIMIT 1",
            (f"%{quote}%",),
        ).fetchone()
        return row is not None

    def save_skill(self, name: str, pattern: str, guidance: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        self.conn.execute(
            """
            INSERT INTO skills(name, pattern, guidance, verified_count, updated_at)
            VALUES (?, ?, ?, 1, ?)
            ON CONFLICT(name) DO UPDATE SET
                pattern=excluded.pattern,
                guidance=excluded.guidance,
                verified_count=skills.verified_count + 1,
                updated_at=excluded.updated_at
            """,
            (name, pattern, guidance, now),
        )
        self.conn.commit()

    def list_skills(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM skills ORDER BY verified_count DESC").fetchall()
        return [dict(r) for r in rows]

    def record_trajectory(
        self,
        ticket_id: str,
        question: str,
        shu: dict[str, Any],
        xiang: dict[str, Any],
        analysis_text: str,
        feedback_score: float | None = None,
        feedback_note: str | None = None,
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        cur = self.conn.execute(
            """
            INSERT INTO trajectories(
                ticket_id, question, shu_json, xiang_json, analysis_text,
                feedback_score, feedback_note, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ticket_id,
                question,
                json.dumps(shu, ensure_ascii=False),
                json.dumps(xiang, ensure_ascii=False),
                analysis_text,
                feedback_score,
                feedback_note,
                now,
            ),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def export_sharegpt_jsonl(self, out_path: str | Path, min_score: float = 0.7) -> int:
        """Export verified trajectories into ShareGPT JSONL for 4090 SFT/RLVR fine-tuning."""
        rows = self.conn.execute(
            "SELECT * FROM trajectories WHERE feedback_score IS NOT NULL AND feedback_score >= ?",
            (min_score,),
        ).fetchall()
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", encoding="utf-8") as f:
            for r in rows:
                sample = {
                    "conversations": [
                        {
                            "from": "human",
                            "value": f"问题：{r['question']}\n数理动力学：{r['shu_json']}\n象原型：{r['xiang_json']}",
                        },
                        {"from": "gpt", "value": r["analysis_text"]},
                    ],
                    "meta": {"ticket_id": r["ticket_id"], "score": r["feedback_score"]},
                }
                f.write(json.dumps(sample, ensure_ascii=False) + "\n")
        return len(rows)

    def close(self) -> None:
        self.conn.close()

"""End-to-end & unit tests for Li-Xiang-Shu (理·象·数) Agent."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from lixiangshu.brain.protocol import run_brain
from lixiangshu.harness.router_guard import evaluate_request
from lixiangshu.harness.ticket_manager import TicketManager
from lixiangshu.memory.archetypes import map_to_archetypes
from lixiangshu.memory.store import HermesMemoryStore
from lixiangshu.shushu.bazi import cast_bazi
from lixiangshu.shushu.calendar_math import day_ganzhi, sexagenary_index
from lixiangshu.shushu.dynamics_graph import compute_dynamics_graph
from lixiangshu.shushu.mcp_server import handle_rpc_request
from lixiangshu.shushu.qimen import cast_qimen


class TestLiXiangShuAgent(unittest.TestCase):
    def test_known_day_ganzhi_anchor(self) -> None:
        from datetime import datetime
        # 2000-01-01 is 戊午日
        self.assertEqual(day_ganzhi(datetime(2000, 1, 1, 12, 0, 0)), "戊午")
        self.assertEqual(sexagenary_index("甲子"), 0)

    def test_bazi_and_dynamics_graph(self) -> None:
        chart = cast_bazi("1992-08-15T14:30:00", lon=116.4, gender="male")
        self.assertEqual(chart["pillars"]["year"]["ganzhi"], "壬申")
        self.assertEqual(chart["pillars"]["month"]["ganzhi"], "戊申")
        self.assertEqual(len(chart["dayun"]), 8)

        dyn = compute_dynamics_graph(chart, target_time_iso="2026-12-01T12:00:00")
        self.assertAlmostEqual(sum(dyn["element_distribution"].values()), 1.0, places=3)
        self.assertIn(dyn["dominant_element"], ("木", "火", "土", "金", "水"))

        xiang = map_to_archetypes(chart, dyn)
        self.assertEqual(xiang["system"], "bazi_xiang")
        self.assertIn("dynamics", xiang["day_master_archetype"])

    def test_qimen_and_dynamics_graph(self) -> None:
        chart = cast_qimen("2026-12-01T12:30:00", lon=120.0)
        self.assertEqual(len(chart["palaces"]), 9)
        self.assertIn(chart["ju"]["dun"], ("阳遁", "阴遁"))
        dyn = compute_dynamics_graph(chart)
        self.assertEqual(dyn["system"], "qimen_dynamics")
        xiang = map_to_archetypes(chart, dyn)
        self.assertEqual(xiang["system"], "qimen_xiang")
        self.assertIn("zhifu_focus", xiang)

    def test_mcp_rpc_protocol(self) -> None:
        init_resp = handle_rpc_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertIsNotNone(init_resp)
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "mcp-shushu-engine")

        list_resp = handle_rpc_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tool_names = [t["name"] for t in list_resp["result"]["tools"]]
        self.assertIn("cast_qimen", tool_names)
        self.assertIn("compute_dynamics_graph", tool_names)

        call_resp = handle_rpc_request({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "cast_bazi", "arguments": {"birth_iso": "1992-08-15T14:30:00"}},
        })
        payload = json.loads(call_resp["result"]["content"][0]["text"])
        self.assertEqual(payload["system"], "bazi")

    def test_router_guardrails(self) -> None:
        self.assertTrue(evaluate_request("今年是否适合与合伙人拓展新产品线？").allowed)
        self.assertFalse(evaluate_request("帮我预测下期双色球彩票号码").allowed)
        self.assertFalse(evaluate_request("看八字决定我要不要停药").allowed)

    def test_full_ticket_and_hermes_rl_loop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mem = HermesMemoryStore(Path(tmp) / "hermes.sqlite")
            tm = TicketManager(Path(tmp) / "tickets.sqlite")

            mem.ingest_passage("周易", "乾卦", "天行健，君子以自强不息。")
            self.assertTrue(mem.verify_quote("自强不息"))
            self.assertEqual(len(mem.search_classics("自强不息")), 1)

            chart = cast_qimen("2026-12-01T12:30:00")
            dyn = compute_dynamics_graph(chart)
            xiang = map_to_archetypes(chart, dyn)
            report = run_brain("今年是否适合独立创业？", chart, dyn, xiang)
            self.assertIn("三档推演", report)

            tkt = tm.create_ticket("今年是否适合独立创业？", "qimen_chaibu", {"chart": chart, "dynamics": dyn}, xiang, report)
            self.assertEqual(tkt["status"], "TRACKING")

            verified = tm.submit_feedback(
                tkt["ticket_id"],
                score=0.92,
                note="小规模验证跑通，避免了盲目扩张。",
                memory_store=mem,
                skill_name="qimen_startup_validation",
            )
            self.assertEqual(verified["status"], "VERIFIED")
            self.assertEqual(len(mem.list_skills()), 1)

            out_jsonl = Path(tmp) / "rl.jsonl"
            exported = mem.export_sharegpt_jsonl(out_jsonl, min_score=0.8)
            self.assertEqual(exported, 1)
            self.assertTrue(out_jsonl.exists())

            mem.close()
            tm.close()


if __name__ == "__main__":
    unittest.main()

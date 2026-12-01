"""Integration tests for the Li-Xiang-Shu Foundation API Service & Web UI."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from lixiangshu.service.api_server import LiXiangShuService


class TestServiceAPI(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.svc = LiXiangShuService(db_dir=Path(self._tmp.name))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_web_ui_and_health(self) -> None:
        st, ctype, html = self.svc.handle("GET", "/")
        self.assertEqual(st, 200)
        self.assertIn("text/html", ctype)
        self.assertIn("理·象·数", html)

        h_st, _, h = self.svc.handle("GET", "/api/health")
        self.assertEqual(h_st, 200)
        self.assertEqual(h["status"], "ok")
        self.assertIn("solar_term", h)

    def test_consult_ticket_and_guardrail(self) -> None:
        st, _, res = self.svc.handle("POST", "/api/v1/consult", {
            "mode": "qimen",
            "time_iso": "2026-12-01T12:30:00",
            "question": "今年是否适合推进新产品线？",
        })
        self.assertEqual(st, 200)
        tid = res["ticket_id"]
        self.assertEqual(res["status"], "TRACKING")

        f_st, _, f_res = self.svc.handle("POST", f"/api/v1/tickets/{tid}/feedback", {
            "score": 0.9,
            "note": "小步试错验证有效",
            "skill_name": "api_verified_qimen",
        })
        self.assertEqual(f_st, 200)
        self.assertEqual(f_res["ticket"]["status"], "VERIFIED")

        b_st, _, b_res = self.svc.handle("POST", "/api/v1/consult", {"question": "预测双色球彩票号码"})
        self.assertEqual(b_st, 403)
        self.assertTrue(b_res["blocked"])

    def test_profile_and_weekly_pulse(self) -> None:
        st, _, created = self.svc.handle("POST", "/api/v1/profiles", {
            "nickname": "行者",
            "birth_iso": "1992-08-15T14:30:00",
            "lon": 116.4,
            "quiet_hours": "22:30-08:00",
        })
        self.assertEqual(st, 201)
        pid = created["profile"]["profile_id"]

        p_st, _, pulse = self.svc.handle("GET", f"/api/v1/profiles/{pid}/pulse?days=7&start=2026-12-01")
        self.assertEqual(p_st, 200)
        self.assertEqual(len(pulse["pulses"]), 7)
        self.assertEqual(pulse["quiet_hours"], "22:30-08:00")


if __name__ == "__main__":
    unittest.main()

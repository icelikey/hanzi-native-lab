"""Zero-dependency HTTP REST API + Web UI server for continuous Web/App/MiniProgram service."""

from __future__ import annotations

import json
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from ..brain.protocol import run_brain
from ..harness.router_guard import evaluate_request
from ..harness.ticket_manager import TicketManager
from ..memory.archetypes import map_to_archetypes
from ..memory.store import HermesMemoryStore
from ..shushu.bazi import cast_bazi
from ..shushu.calendar_math import current_solar_term
from ..shushu.dynamics_graph import compute_dynamics_graph
from ..shushu.qimen import cast_qimen
from .profiles import ProfileStore

WEB_DIR = Path(__file__).resolve().parent.parent / "web"


class LiXiangShuService:
    """Transport-agnostic request router (mountable on stdlib HTTP, FastAPI, or serverless)."""

    def __init__(self, db_dir: str | Path = "data") -> None:
        self.db_root = Path(db_dir)
        self.db_root.mkdir(parents=True, exist_ok=True)

    def handle(
        self,
        method: str,
        raw_path: str,
        body: dict[str, Any] | None = None,
    ) -> tuple[int, str, Any]:
        """Return (status_code, content_type, payload)."""
        parsed = urlparse(raw_path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        body = body or {}

        try:
            if method == "GET":
                if path in ("/", "/index.html"):
                    index_file = WEB_DIR / "index.html"
                    html = index_file.read_text(encoding="utf-8") if index_file.exists() else "<h1>Li-Xiang-Shu</h1>"
                    return int(HTTPStatus.OK), "text/html; charset=utf-8", html

                if path == "/api/health":
                    term, lon = current_solar_term(datetime.now())
                    return int(HTTPStatus.OK), "application/json; charset=utf-8", {
                        "status": "ok",
                        "service": "lixiangshu-foundation-api",
                        "version": "0.1.0",
                        "solar_term": term,
                        "solar_longitude_deg": lon,
                    }

                if path == "/api/v1/tickets":
                    status_filter = qs.get("status", [None])[0]
                    tm = TicketManager(self.db_root / "tickets.sqlite")
                    rows = tm.list_tickets(status=status_filter)
                    tm.close()
                    return int(HTTPStatus.OK), "application/json; charset=utf-8", {"tickets": rows}

                if path == "/api/v1/profiles":
                    ps = ProfileStore(self.db_root / "profiles.sqlite")
                    rows = ps.list_profiles()
                    ps.close()
                    return int(HTTPStatus.OK), "application/json; charset=utf-8", {"profiles": rows}

                if path.startswith("/api/v1/profiles/") and path.endswith("/pulse"):
                    pid = path.split("/")[4]
                    days = int(qs.get("days", ["7"])[0])
                    start = qs.get("start", [None])[0]
                    ps = ProfileStore(self.db_root / "profiles.sqlite")
                    pulse = ps.generate_weekly_pulse(pid, start_date=start, days=days)
                    ps.close()
                    return int(HTTPStatus.OK), "application/json; charset=utf-8", pulse

                return int(HTTPStatus.NOT_FOUND), "application/json; charset=utf-8", {"error": f"Not found: {path}"}

            if method == "POST":
                if path == "/api/v1/shu/bazi":
                    chart = cast_bazi(
                        birth_iso=body["birth_iso"],
                        lon=float(body.get("lon", 120.0)),
                        gender=str(body.get("gender", "male")),
                    )
                    dyn = compute_dynamics_graph(chart, target_time_iso=body.get("target_time_iso"))
                    xiang = map_to_archetypes(chart, dyn)
                    return int(HTTPStatus.OK), "application/json; charset=utf-8", {
                        "chart": chart, "dynamics": dyn, "xiang": xiang,
                    }

                if path == "/api/v1/shu/qimen":
                    event_iso = body.get("event_iso") or datetime.now().isoformat(timespec="seconds")
                    chart = cast_qimen(event_iso=event_iso, lon=float(body.get("lon", 120.0)))
                    dyn = compute_dynamics_graph(chart)
                    xiang = map_to_archetypes(chart, dyn)
                    return int(HTTPStatus.OK), "application/json; charset=utf-8", {
                        "chart": chart, "dynamics": dyn, "xiang": xiang,
                    }

                if path == "/api/v1/consult":
                    question = str(body.get("question", "")).strip()
                    decision = evaluate_request(question)
                    if not decision.allowed:
                        return int(HTTPStatus.FORBIDDEN), "application/json; charset=utf-8", {
                            "error": decision.reason, "blocked": True,
                        }

                    mode = body.get("mode", "qimen")
                    ts = body.get("time_iso") or datetime.now().isoformat(timespec="seconds")
                    lon = float(body.get("lon", 120.0))
                    gender = str(body.get("gender", "male"))

                    chart = cast_bazi(ts, lon=lon, gender=gender) if mode == "bazi" else cast_qimen(ts, lon=lon)
                    dyn = compute_dynamics_graph(chart)
                    xiang = map_to_archetypes(chart, dyn)

                    mem = HermesMemoryStore(self.db_root / "hermes_body.sqlite")
                    refs = mem.search_classics(question[:6], limit=3)
                    report = run_brain(question, chart, dyn, xiang, classics_refs=refs)

                    tm = TicketManager(self.db_root / "tickets.sqlite")
                    tkt = tm.create_ticket(
                        question=question,
                        system_type=chart["system"],
                        shu={"chart": chart, "dynamics": dyn},
                        xiang=xiang,
                        analysis_text=report,
                        check_window=f"节气:{chart['astronomy']['solar_term']}后复盘",
                    )
                    mem.close()
                    tm.close()
                    return int(HTTPStatus.OK), "application/json; charset=utf-8", {
                        "ticket_id": tkt["ticket_id"],
                        "status": tkt["status"],
                        "check_window": tkt["check_window"],
                        "chart": chart,
                        "dynamics": dyn,
                        "xiang": xiang,
                        "report": report,
                    }

                if path.startswith("/api/v1/tickets/") and path.endswith("/feedback"):
                    tid = path.split("/")[4]
                    score = float(body["score"])
                    note = str(body.get("note", ""))
                    skill_name = body.get("skill_name")
                    mem = HermesMemoryStore(self.db_root / "hermes_body.sqlite")
                    tm = TicketManager(self.db_root / "tickets.sqlite")
                    updated = tm.submit_feedback(
                        ticket_id=tid, score=score, note=note, memory_store=mem, skill_name=skill_name
                    )
                    mem.close()
                    tm.close()
                    return int(HTTPStatus.OK), "application/json; charset=utf-8", {"ticket": updated}

                if path == "/api/v1/profiles":
                    ps = ProfileStore(self.db_root / "profiles.sqlite")
                    prof = ps.create_profile(
                        nickname=str(body.get("nickname", "访客")),
                        birth_iso=body["birth_iso"],
                        lon=float(body.get("lon", 120.0)),
                        gender=str(body.get("gender", "male")),
                        quiet_hours=str(body.get("quiet_hours", "22:30-08:00")),
                    )
                    ps.close()
                    return int(HTTPStatus.CREATED), "application/json; charset=utf-8", {"profile": prof}

                return int(HTTPStatus.NOT_FOUND), "application/json; charset=utf-8", {"error": f"Not found: {path}"}

            return int(HTTPStatus.METHOD_NOT_ALLOWED), "application/json; charset=utf-8", {"error": "Method not allowed"}
        except KeyError as exc:
            return int(HTTPStatus.NOT_FOUND), "application/json; charset=utf-8", {"error": str(exc)}
        except Exception as exc:
            return int(HTTPStatus.BAD_REQUEST), "application/json; charset=utf-8", {"error": str(exc)}


def create_server(host: str = "127.0.0.1", port: int = 8765, db_dir: str | Path = "data") -> ThreadingHTTPServer:
    service = LiXiangShuService(db_dir=db_dir)

    class LiXiangShuHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_cors(self) -> None:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

        def _dispatch(self, method: str) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}
            status, ctype, payload = service.handle(method, self.path, body)
            raw = (
                payload.encode("utf-8")
                if isinstance(payload, str)
                else json.dumps(payload, ensure_ascii=False).encode("utf-8")
            )
            self.send_response(status)
            self._send_cors()
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_OPTIONS(self) -> None:  # noqa: N802
            self.send_response(HTTPStatus.NO_CONTENT)
            self._send_cors()
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            self._dispatch("GET")

        def do_POST(self) -> None:  # noqa: N802
            self._dispatch("POST")

    return ThreadingHTTPServer((host, port), LiXiangShuHandler)


def serve_http(host: str = "127.0.0.1", port: int = 8765, db_dir: str | Path = "data") -> None:
    server = create_server(host=host, port=port, db_dir=db_dir)
    print(f"Li-Xiang-Shu Foundation Web & API Server running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

"""Zero-dependency stdio JSON-RPC 2.0 MCP Server exposing deterministic Shu (数) tools."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from typing import Any

from .bazi import cast_bazi
from .dynamics_graph import compute_dynamics_graph
from .qimen import cast_qimen


def scan_phase_windows(birth_iso: str, start_date: str, months: int = 12, lon: float = 120.0) -> dict[str, Any]:
    """Scan upcoming months for high-tension Bazi phase-transition windows."""
    chart = cast_bazi(birth_iso=birth_iso, lon=lon)
    base = datetime.fromisoformat(start_date)
    windows: list[dict[str, Any]] = []
    for m in range(months):
        probe = base + timedelta(days=30 * m + 15)
        dyn = compute_dynamics_graph(chart, target_time_iso=probe.isoformat())
        high_events = [e for e in dyn["phase_transitions"] if e["severity"] == "high"]
        if high_events:
            windows.append({
                "probe_date": probe.strftime("%Y-%m-%d"),
                "events": high_events,
            })
    return {"birth_iso": birth_iso, "scanned_months": months, "critical_windows": windows}


TOOLS_SCHEMA = [
    {
        "name": "cast_bazi",
        "description": "Deterministic Bazi (八字四柱大运) casting with True Solar Time and exact solar longitude.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "birth_iso": {"type": "string", "description": "Local ISO datetime, e.g. 1992-08-15T14:30:00"},
                "lon": {"type": "number", "default": 120.0},
                "gender": {"type": "string", "enum": ["male", "female"], "default": "male"},
            },
            "required": ["birth_iso"],
        },
    },
    {
        "name": "cast_qimen",
        "description": "Deterministic Qimen Dunjia (奇门遁甲拆补转盘) 9-palace spacetime tensor.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "event_iso": {"type": "string", "description": "Local ISO datetime, e.g. 2026-12-01T12:30:00"},
                "lon": {"type": "number", "default": 120.0},
            },
            "required": ["event_iso"],
        },
    },
    {
        "name": "compute_dynamics_graph",
        "description": "Compile a Bazi or Qimen chart into a weighted Five-Element dynamical graph.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "chart": {"type": "object"},
                "target_time_iso": {"type": "string"},
            },
            "required": ["chart"],
        },
    },
    {
        "name": "scan_phase_windows",
        "description": "Scan future months for Bazi phase-transition windows (for SuperAgent Solar Clock).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "birth_iso": {"type": "string"},
                "start_date": {"type": "string"},
                "months": {"type": "integer", "default": 12},
                "lon": {"type": "number", "default": 120.0},
            },
            "required": ["birth_iso", "start_date"],
        },
    },
]


def dispatch_tool(name: str, arguments: dict[str, Any]) -> Any:
    if name == "cast_bazi":
        return cast_bazi(
            birth_iso=arguments["birth_iso"],
            lon=float(arguments.get("lon", 120.0)),
            gender=str(arguments.get("gender", "male")),
        )
    if name == "cast_qimen":
        return cast_qimen(
            event_iso=arguments["event_iso"],
            lon=float(arguments.get("lon", 120.0)),
        )
    if name == "compute_dynamics_graph":
        return compute_dynamics_graph(
            chart=arguments["chart"],
            target_time_iso=arguments.get("target_time_iso"),
        )
    if name == "scan_phase_windows":
        return scan_phase_windows(
            birth_iso=arguments["birth_iso"],
            start_date=arguments["start_date"],
            months=int(arguments.get("months", 12)),
            lon=float(arguments.get("lon", 120.0)),
        )
    raise ValueError(f"Unknown tool: {name}")


def handle_rpc_request(req: dict[str, Any]) -> dict[str, Any] | None:
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "mcp-shushu-engine", "version": "0.1.0"},
            },
        }
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS_SCHEMA}}
    if method == "tools/call":
        try:
            res = dispatch_tool(params["name"], params.get("arguments") or {})
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}]},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"isError": True, "content": [{"type": "text", "text": str(exc)}]},
            }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio() -> None:
    """Run MCP server over newline-delimited JSON-RPC stdio."""
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        req = json.loads(line)
        resp = handle_rpc_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()

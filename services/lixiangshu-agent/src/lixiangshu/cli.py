"""CLI entry point for Li-Xiang-Shu (理·象·数) Agent."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime

from .brain.protocol import run_brain
from .harness.router_guard import evaluate_request
from .harness.ticket_manager import TicketManager
from .memory.archetypes import map_to_archetypes
from .memory.store import HermesMemoryStore
from .shushu.bazi import cast_bazi
from .shushu.dynamics_graph import compute_dynamics_graph
from .shushu.mcp_server import serve_stdio
from .shushu.qimen import cast_qimen
from .service.api_server import serve_http


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lixiangshu", description="理·象·数原生命理推演 Agent")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_bazi = sub.add_parser("bazi", help="八字排盘与五行动力学图")
    p_bazi.add_argument("--birth", required=True, help="出生时间 ISO，如 1992-08-15T14:30:00")
    p_bazi.add_argument("--lon", type=float, default=120.0, help="出生地经度")
    p_bazi.add_argument("--gender", default="male", choices=["male", "female"])
    p_bazi.add_argument("--target", default=None, help="目标流年/流月 ISO 时间")

    p_qm = sub.add_parser("qimen", help="奇门遁甲排盘与九宫动力学图")
    p_qm.add_argument("--time", default=datetime.now().isoformat(timespec="seconds"))
    p_qm.add_argument("--lon", type=float, default=120.0)

    p_con = sub.add_parser("consult", help="端到端「理·象·数」推演并生成跨周期 Ticket")
    p_con.add_argument("--question", required=True, help="现实处境或抉择问题")
    p_con.add_argument("--mode", default="qimen", choices=["qimen", "bazi"])
    p_con.add_argument("--time", default=datetime.now().isoformat(timespec="seconds"))
    p_con.add_argument("--lon", type=float, default=120.0)
    p_con.add_argument("--gender", default="male")
    p_con.add_argument("--db-dir", default="data")

    p_fb = sub.add_parser("feedback", help="提交现实复盘反馈，完成 Ticket 验准并沉淀 RL 轨迹")
    p_fb.add_argument("--ticket", required=True)
    p_fb.add_argument("--score", type=float, required=True, help="验准分 0.0 ~ 1.0")
    p_fb.add_argument("--note", required=True, help="现实发生的结果与复盘记录")
    p_fb.add_argument("--skill", default=None, help="高分时沉淀为可复用 Skill 名称")
    p_fb.add_argument("--db-dir", default="data")

    p_tk = sub.add_parser("tickets", help="查看当前跟踪中的 Ticket 列表")
    p_tk.add_argument("--status", default=None)
    p_tk.add_argument("--db-dir", default="data")

    p_exp = sub.add_parser("export-rl", help="导出验准轨迹为 ShareGPT JSONL 供 4090 微调")
    p_exp.add_argument("--out", default="data/verified_trajectories.jsonl")
    p_exp.add_argument("--min-score", type=float, default=0.7)
    p_exp.add_argument("--db-dir", default="data")

    sub.add_parser("mcp", help="启动标准 stdio JSON-RPC MCP Server")

    p_srv = sub.add_parser("serve", help="启动持续服务 REST API 与内置 Web 应用")
    p_srv.add_argument("--host", default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8765)
    p_srv.add_argument("--db-dir", default="data")

    args = parser.parse_args(argv)

    if args.cmd == "bazi":
        chart = cast_bazi(args.birth, lon=args.lon, gender=args.gender)
        dyn = compute_dynamics_graph(chart, target_time_iso=args.target)
        xiang = map_to_archetypes(chart, dyn)
        print(json.dumps({"chart": chart, "dynamics": dyn, "xiang": xiang}, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "qimen":
        chart = cast_qimen(args.time, lon=args.lon)
        dyn = compute_dynamics_graph(chart)
        xiang = map_to_archetypes(chart, dyn)
        print(json.dumps({"chart": chart, "dynamics": dyn, "xiang": xiang}, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "consult":
        decision = evaluate_request(args.question)
        if not decision.allowed:
            print(decision.reason, file=sys.stderr)
            return 2

        chart = (
            cast_bazi(args.time, lon=args.lon, gender=args.gender)
            if args.mode == "bazi"
            else cast_qimen(args.time, lon=args.lon)
        )
        dyn = compute_dynamics_graph(chart)
        xiang = map_to_archetypes(chart, dyn)

        mem = HermesMemoryStore(f"{args.db_dir}/hermes_body.sqlite")
        refs = mem.search_classics(args.question[:6], limit=3)
        report = run_brain(args.question, chart, dyn, xiang, classics_refs=refs)

        tm = TicketManager(f"{args.db_dir}/tickets.sqlite")
        tkt = tm.create_ticket(
            question=args.question,
            system_type=chart["system"],
            shu={"chart": chart, "dynamics": dyn},
            xiang=xiang,
            analysis_text=report,
            check_window=f"节气:{chart['astronomy']['solar_term']}后复盘",
        )
        mem.close()
        tm.close()

        print(report)
        print(f"\n[Ticket 已创建] ID: {tkt['ticket_id']} | 状态: {tkt['status']} | 复盘窗口: {tkt['check_window']}")
        return 0

    if args.cmd == "feedback":
        mem = HermesMemoryStore(f"{args.db_dir}/hermes_body.sqlite")
        tm = TicketManager(f"{args.db_dir}/tickets.sqlite")
        updated = tm.submit_feedback(
            ticket_id=args.ticket,
            score=args.score,
            note=args.note,
            memory_store=mem,
            skill_name=args.skill,
        )
        mem.close()
        tm.close()
        print(json.dumps({"ticket_id": updated["ticket_id"], "status": updated["status"], "score": updated["feedback_score"]}, ensure_ascii=False))
        return 0

    if args.cmd == "tickets":
        tm = TicketManager(f"{args.db_dir}/tickets.sqlite")
        rows = tm.list_tickets(status=args.status)
        tm.close()
        summary = [{"ticket_id": r["ticket_id"], "status": r["status"], "question": r["question"], "window": r["check_window"]} for r in rows]
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "export-rl":
        mem = HermesMemoryStore(f"{args.db_dir}/hermes_body.sqlite")
        n = mem.export_sharegpt_jsonl(args.out, min_score=args.min_score)
        mem.close()
        print(f"Exported {n} verified trajectories to {args.out}")
        return 0

    if args.cmd == "mcp":
        serve_stdio()
        return 0

    if args.cmd == "serve":
        serve_http(host=args.host, port=args.port, db_dir=args.db_dir)
        return 0

    return 1

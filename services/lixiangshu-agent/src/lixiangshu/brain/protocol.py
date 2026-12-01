"""Hot-swappable Brain client (DeepSeek API / local 4090 vLLM / offline deterministic fallback)."""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

SYSTEM_PROMPT = """你是基于「理·象·数」三层神经符号结构的局势推演助手。
严格遵守四条纪律：
1. 【数不可篡改】：排盘、干支、九宫、动力学张力边均由外部确定性引擎算好，严禁自行重算或编造。
2. 【象接现实】：将五行/九星/八门/八神的动力学特征映射到用户真实处境，不讲空洞玄学套话。
3. 【三档推演】：必须给出「顺势推进 / 常规演化 / 失控风险」三档轨迹与可执行策略清单。
4. 【立契复盘】：明确给出 1~2 个近期可观测的现实检验点，便于后续 Ticket 应期复盘。
"""


def build_brain_messages(
    question: str,
    chart: dict[str, Any],
    dynamics: dict[str, Any],
    xiang: dict[str, Any],
    classics_refs: list[dict[str, Any]] | None = None,
) -> list[dict[str, str]]:
    payload = {
        "user_question": question,
        "shu_dynamics": dynamics,
        "xiang_archetypes": xiang,
        "chart_summary": {
            "system": chart.get("system"),
            "astronomy": chart.get("astronomy"),
            "ju": chart.get("ju"),
            "day_master": chart.get("day_master"),
        },
        "verified_classics": classics_refs or [],
    }
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": "请严格基于以下确定性「数」图与「象」原型，结合用户问题输出结构化「理」推演：\n"
            + json.dumps(payload, ensure_ascii=False, indent=2),
        },
    ]


def _offline_structured_report(
    question: str,
    chart: dict[str, Any],
    dynamics: dict[str, Any],
    xiang: dict[str, Any],
) -> str:
    """Zero-API deterministic structured report so the full pipeline runs offline out-of-the-box."""
    lines = [
        f"## 「理·象·数」局势推演报告（离线结构化引擎）",
        f"- **问题锚定**：{question}",
        f"- **数理体系**：`{chart.get('system')}` | 节气：`{chart.get('astronomy', {}).get('solar_term')}`",
        f"- **能量分布**：`{json.dumps(dynamics.get('element_distribution', {}), ensure_ascii=False)}`（信息熵 `{dynamics.get('shannon_entropy')}`）",
    ]
    tensions = dynamics.get("tension_edges", [])
    synergies = dynamics.get("synergy_edges", [])
    lines.append(f"- **核心张力边（{len(tensions)} 条）**：" + (
        "；".join(f"{e['from']} -> {e['to']} [{e['type']}]" for e in tensions[:3]) if tensions else "暂无显著强冲克边"
    ))
    lines.append(f"- **协同助推边（{len(synergies)} 条）**：" + (
        "；".join(f"{e['from']} -> {e['to']} [{e['type']}]" for e in synergies[:3]) if synergies else "暂无显著合化边"
    ))

    if xiang.get("system") == "qimen_xiang":
        zf = xiang["zhifu_focus"]
        zs = xiang["zhishi_focus"]
        lines.extend([
            "",
            "### 象原型投影",
            f"- **大势锚点（值符落{zf['palace']}）**：{zf['element_xiang']['dynamics']}；神煞提示：{zf['deity_xiang'].get('dynamics', '-')}",
            f"- **执行通道（值使落{zs['palace']}）**：{zs['door_xiang'].get('dynamics', '-')} → 建议：{zs['door_xiang'].get('action', '-')}",
            f"- **特殊变量**：{xiang['kongwang_note']}；{xiang['yima_note']}",
        ])
    elif xiang.get("system") == "bazi_xiang":
        lines.extend([
            "",
            "### 象原型投影",
            f"- **主体基调（日主{xiang['day_master_archetype']['element']}）**：{xiang['day_master_archetype']['positive']}",
            f"- **过载风险（{xiang['dominant_archetype']['element']}偏旺）**：{xiang['dominant_archetype']['imbalance']}",
            f"- **调节路径（引入{xiang['regulator_archetype']['element']}机制）**：{xiang['regulator_archetype']['modern_map']}",
        ])

    lines.extend([
        "",
        "### 三档推演与应期立契",
        "1. **顺势推进**：借协同边所指方向先做小规模验证，优先补齐系统短板节点。",
        "2. **常规演化**：维持现有节奏，但需为高张力冲突边预留缓冲冗余。",
        "3. **失控风险**：若在关键相变窗口硬推过载方向，易触发资源透支或关系摩擦。",
        "- **Ticket 复盘检验点**：请在下个节气交替后回传现实进展，通过 `lixiangshu feedback` 完成验准闭环。",
    ])
    return "\n".join(lines)


def run_brain(
    question: str,
    chart: dict[str, Any],
    dynamics: dict[str, Any],
    xiang: dict[str, Any],
    classics_refs: list[dict[str, Any]] | None = None,
) -> str:
    """Invoke DeepSeek / local OpenAI-compatible model if configured, else offline deterministic report."""
    api_key = os.getenv("DEEPSEEK_API_KEY") or os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("DEEPSEEK_BASE_URL") or os.getenv("OPENAI_BASE_URL") or "https://api.deepseek.com/v1"
    model = os.getenv("LIXIANGSHU_MODEL") or "deepseek-chat"

    if not api_key:
        return _offline_structured_report(question, chart, dynamics, xiang)

    messages = build_brain_messages(question, chart, dynamics, xiang, classics_refs)
    req_body = json.dumps({"model": model, "messages": messages, "temperature": 0.4}).encode("utf-8")
    req = urllib.request.Request(
        url=f"{base_url.rstrip('/')}/chat/completions",
        data=req_body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return str(data["choices"][0]["message"]["content"])

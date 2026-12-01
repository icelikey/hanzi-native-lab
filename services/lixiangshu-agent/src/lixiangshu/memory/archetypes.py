"""Structured Xiang (象) latent archetype dictionary mapping Shu symbols to dynamics & context."""

from __future__ import annotations

from typing import Any

ELEMENT_ARCHETYPES: dict[str, dict[str, str]] = {
    "木": {
        "dynamics": "生发、扩张、向上试探、线性生长",
        "positive": "创新破局、战略伸展、自我驱动力强",
        "imbalance": "扩张过猛缺乏根基、倔强难转弯、内耗焦躁",
        "modern_map": "新业务孵化、研发探索、组织扩张、成长周期",
    },
    "火": {
        "dynamics": "显化、发散、高能量传递、快速相变",
        "positive": "品牌传播、势能引爆、清晰洞察、高可见度",
        "imbalance": "过热透支、急躁冲动、华而不实、持续性弱",
        "modern_map": "市场营销、公关声誉、AI/信息流、热点风口",
    },
    "土": {
        "dynamics": "承载、缓冲、稳态整合、资源沉淀",
        "positive": "信誉底座、供应链稳定、包容协调、落地执行",
        "imbalance": "僵化迟钝、流程冗余、犹豫不决、错失窗口",
        "modern_map": "现金流底座、组织制度、基建与长期资产",
    },
    "金": {
        "dynamics": "收敛、切割、规则化、高密度精炼",
        "positive": "果断决策、降本增效、风控边界、技术壁垒",
        "imbalance": "过于严苛、冲突硬碰硬、缺乏弹性、孤立折损",
        "modern_map": "法务风控、财务纪律、裁撤聚焦、核心标准",
    },
    "水": {
        "dynamics": "渗透、流动、低位蓄势、适应变形",
        "positive": "深度洞察、资源流动、绕障破局、战略韧性",
        "imbalance": "漂泊失焦、信息过载、情绪暗涌、边界模糊",
        "modern_map": "资本流动、渠道网络、暗线筹划、灵活转型",
    },
}

DEITY_ARCHETYPES: dict[str, dict[str, str]] = {
    "值符": {"dynamics": "核心主导、高权重锚点", "risk": "过度依赖权威或单一主线"},
    "腾蛇": {"dynamics": "缠绕、高频波动、反复拉扯", "risk": "焦虑内耗、合同/沟通细节生变"},
    "太阴": {"dynamics": "隐蔽蓄力、幕后筹划、细腻缜密", "risk": "过度保守或信息不透明"},
    "六合": {"dynamics": "连接、合作契约、多方耦合", "risk": "关系绑定过深导致切割成本高"},
    "白虎": {"dynamics": "刚猛突进、高张力硬碰撞", "risk": "冲突升级、突发硬风险或过劳"},
    "玄武": {"dynamics": "模糊地带、信息不对称、潜流", "risk": "误判局势、遇到隐瞒或灰色地带"},
    "九地": {"dynamics": "低位潜伏、长期沉淀、厚积薄发", "risk": "节奏过慢、错过短期爆发窗口"},
    "九天": {"dynamics": "高维发散、宏大愿景、高调外扩", "risk": "好高骛远、脱离现实底座而悬空"},
}

DOOR_ARCHETYPES: dict[str, dict[str, str]] = {
    "休门": {"dynamics": "休整蓄能、温和润滑、人脉协调", "action": "宜稳步对接资源、修复关系"},
    "生门": {"dynamics": "价值增量、造血生发、现实收益", "action": "宜聚焦现金流与核心增长点"},
    "伤门": {"dynamics": "竞争摩擦、破旧立新、强攻消耗", "action": "宜明确边界、控制冲突成本"},
    "杜门": {"dynamics": "封闭潜修、技术壁垒、通道受阻", "action": "宜内部打磨壁垒、暂避正面硬推"},
    "景门": {"dynamics": "信息呈现、方案蓝图、声势曝光", "action": "宜打磨方案/传播，防重虚轻实"},
    "死门": {"dynamics": "停滞终结、旧模式出清、沉淀定型", "action": "宜果断止损、切割低效旧包袱"},
    "惊门": {"dynamics": "口舌预警、风险暴露、心理警觉", "action": "宜提前排查合规与沟通隐患"},
    "开门": {"dynamics": "公开启动、平台敞开、正式立项", "action": "宜坦荡推进、争取正式机制支持"},
}


def map_to_archetypes(chart: dict[str, Any], dynamics: dict[str, Any]) -> dict[str, Any]:
    """Project deterministic Shu chart + dynamical graph into Xiang (象) archetype bundle."""
    sys_type = chart.get("system", "")
    if sys_type == "bazi":
        dm_el = chart["day_master"]["element"]
        dom_el = dynamics["dominant_element"]
        def_el = dynamics["deficient_element"]
        reg_el = dynamics["suggested_regulator"]
        return {
            "system": "bazi_xiang",
            "day_master_archetype": {"element": dm_el, **ELEMENT_ARCHETYPES[dm_el]},
            "dominant_archetype": {"element": dom_el, **ELEMENT_ARCHETYPES[dom_el]},
            "deficient_archetype": {"element": def_el, **ELEMENT_ARCHETYPES[def_el]},
            "regulator_archetype": {"element": reg_el, **ELEMENT_ARCHETYPES[reg_el]},
            "tension_count": len(dynamics.get("tension_edges", [])),
            "synergy_count": len(dynamics.get("synergy_edges", [])),
        }

    if sys_type.startswith("qimen"):
        zf = dynamics["focal_palaces"]["zhifu_palace"]
        zs = dynamics["focal_palaces"]["zhishi_palace"]
        return {
            "system": "qimen_xiang",
            "zhifu_focus": {
                "palace": zf["name"],
                "element_xiang": ELEMENT_ARCHETYPES[zf["element"]],
                "deity_xiang": DEITY_ARCHETYPES.get(zf["deity"], {}),
                "door_xiang": DOOR_ARCHETYPES.get(zf["door"], {}),
            },
            "zhishi_focus": {
                "palace": zs["name"],
                "element_xiang": ELEMENT_ARCHETYPES[zs["element"]],
                "deity_xiang": DEITY_ARCHETYPES.get(zs["deity"], {}),
                "door_xiang": DOOR_ARCHETYPES.get(zs["door"], {}),
            },
            "kongwang_note": f"空亡落{dynamics['kongwang_palaces']}，提示该方位/通道存在虚象或未落定变量",
            "yima_note": f"驿马落{dynamics['yima_palace']}，提示局势存在加速变动或跨区域流动因子",
        }

    raise ValueError(f"Unsupported chart system for Xiang mapping: {sys_type}")

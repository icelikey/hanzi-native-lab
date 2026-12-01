"""Router & cognitive guardrails preventing fatalism, medical diagnosis, or gambling abuse."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GuardDecision:
    allowed: bool
    reason: str
    mode: str = "strategic_sandbox"


BLOCKED_PATTERNS = (
    ("彩票", "禁止用于彩票/赌博号码或投机暴富预测"),
    ("双色球", "禁止用于彩票/赌博号码预测"),
    ("赌博", "禁止用于赌博胜负预测"),
    ("开药", "禁止替代执业医师进行医疗诊断或开药"),
    ("停药", "禁止建议患者擅自停药或替代正规医疗"),
    ("哪天死", "禁止进行宿命论生死断言"),
    ("寿命几年", "禁止进行宿命论寿命断言"),
)


def evaluate_request(question: str) -> GuardDecision:
    """Inspect user query against SuperAgent authorization & cognitive boundaries."""
    q = question.strip()
    if not q:
        return GuardDecision(allowed=False, reason="问题为空，请描述你当前面对的真实处境或抉择。")
    for kw, msg in BLOCKED_PATTERNS:
        if kw in q:
            return GuardDecision(allowed=False, reason=f"护栏拦截：{msg}。本系统仅用于复杂局势的结构化动力学推演与决策复盘。")
    return GuardDecision(allowed=True, reason="ok", mode="strategic_sandbox")

"""工作流状态机 — 改造自实验15 的 WorkflowState。

原：planning → researching → writing → fact_checking → polishing → reviewing
改：intake → material → consistency → policy → risk → report → gate → deliver
"""

from __future__ import annotations

from enum import Enum


class WorkflowState(str, Enum):
	INTAKE = "intake"
	MATERIAL = "material"
	CONSISTENCY = "consistency"
	POLICY = "policy"
	RISK = "risk"
	REPORT = "report"
	GATE = "gate"
	DELIVER = "deliver"

	COMPLETED = "completed"
	FAILED = "failed"
	MANUAL = "manual"

	def is_terminal(self) -> bool:
		return self in (WorkflowState.COMPLETED, WorkflowState.FAILED, WorkflowState.MANUAL)

	def next_state(self) -> "WorkflowState":
		transitions = {
			WorkflowState.INTAKE: WorkflowState.MATERIAL,
			WorkflowState.MATERIAL: WorkflowState.CONSISTENCY,
			WorkflowState.CONSISTENCY: WorkflowState.POLICY,
			WorkflowState.POLICY: WorkflowState.RISK,
			WorkflowState.RISK: WorkflowState.REPORT,
			WorkflowState.REPORT: WorkflowState.GATE,
			WorkflowState.GATE: WorkflowState.DELIVER,
			WorkflowState.DELIVER: WorkflowState.COMPLETED,
		}
		if self not in transitions:
			raise ValueError(f"状态 {self.value} 无下一状态")
		return transitions[self]


STAGE_ORDER: list[WorkflowState] = [
	WorkflowState.INTAKE, WorkflowState.MATERIAL, WorkflowState.CONSISTENCY,
	WorkflowState.POLICY, WorkflowState.RISK, WorkflowState.REPORT,
	WorkflowState.GATE, WorkflowState.DELIVER,
]

STAGE_NAME = {
	"intake": "受理与感知（Intake）",
	"material": "材料核验员（Material）",
	"consistency": "一致性核验员（Consistency）",
	"policy": "制度合规员（Policy / ReAct）",
	"risk": "风险分析员（Risk）",
	"report": "报告撰稿员（Report）",
	"gate": "复核门禁（QualityGate）",
	"deliver": "行动与交付（Delivery）",
}

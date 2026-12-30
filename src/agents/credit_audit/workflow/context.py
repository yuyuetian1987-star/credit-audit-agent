"""协作上下文 — 改造自实验15 的 WorkflowContext。

用通用 stage_outputs 字典替代写作工作室固定的 planner/writer 字段，
保留 history / retry_records / retry_counts / to_summary() 等评估接口。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from agents.credit_audit.models.contracts import CreditCase
from agents.credit_audit.workflow.state import WorkflowState


@dataclass
class StageRecord:
	stage: WorkflowState
	started_at: datetime
	completed_at: datetime | None = None
	input_data: dict[str, Any] = field(default_factory=dict)
	output_data: dict[str, Any] = field(default_factory=dict)
	error: str | None = None

	@property
	def duration(self) -> float | None:
		return (self.completed_at - self.started_at).total_seconds() if self.completed_at else None

	@property
	def is_success(self) -> bool:
		return self.error is None and bool(self.output_data)


@dataclass
class RetryRecord:
	from_stage: WorkflowState
	to_stage: WorkflowState
	reason: str
	timestamp: datetime
	retry_count: int


@dataclass
class WorkflowContext:
	case: CreditCase
	workflow_id: str = field(default_factory=lambda: datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
	current_state: WorkflowState = WorkflowState.INTAKE
	ablation: str = "D"
	max_retries: int = 3
	engine: str = "deepseek"
	models: dict[str, str] = field(default_factory=dict)

	stage_outputs: dict[str, dict[str, Any]] = field(default_factory=dict)
	history: list[StageRecord] = field(default_factory=list)
	retry_records: list[RetryRecord] = field(default_factory=list)
	retry_counts: dict[WorkflowState, int] = field(default_factory=dict)

	memory_snapshot: dict[str, Any] = field(default_factory=dict)
	react_trace: list[str] = field(default_factory=list)
	tool_log: list[dict[str, Any]] = field(default_factory=list)
	llm_calls: list[dict[str, Any]] = field(default_factory=list)
	force_manual: bool = False
	started_at: datetime = field(default_factory=datetime.now)
	completed_at: datetime | None = None

	def start_stage(self, stage: WorkflowState, input_data: dict[str, Any]) -> None:
		self.current_state = stage
		self.history.append(StageRecord(stage=stage, started_at=datetime.now(), input_data=input_data))

	def complete_stage(self, stage: WorkflowState, output_data: dict[str, Any]) -> None:
		if self.history and self.history[-1].stage == stage:
			self.history[-1].completed_at = datetime.now()
			self.history[-1].output_data = output_data
		self.stage_outputs[stage.value] = output_data

	def fail_stage(self, stage: WorkflowState, error: str) -> None:
		if self.history and self.history[-1].stage == stage:
			self.history[-1].completed_at = datetime.now()
			self.history[-1].error = error

	def get_stage_output(self, stage: WorkflowState | str) -> dict[str, Any]:
		key = stage.value if isinstance(stage, WorkflowState) else stage
		return self.stage_outputs.get(key, {})

	def record_retry(self, from_stage: WorkflowState, to_stage: WorkflowState, reason: str) -> None:
		self.retry_counts[to_stage] = self.retry_counts.get(to_stage, 0) + 1
		self.retry_records.append(RetryRecord(
			from_stage=from_stage, to_stage=to_stage, reason=reason,
			timestamp=datetime.now(), retry_count=self.retry_counts[to_stage],
		))

	def can_retry(self, stage: WorkflowState) -> bool:
		return self.retry_counts.get(stage, 0) < self.max_retries

	def get_retry_summary(self) -> str:
		if not self.retry_records:
			return "无退回重做"
		return "\n".join(
			[f"共 {len(self.retry_records)} 次退回重做："] +
			[f"  {i}. {r.from_stage.value} → {r.to_stage.value}（第 {r.retry_count} 次）：{r.reason}"
			 for i, r in enumerate(self.retry_records, 1)]
		)

	def to_summary(self) -> dict[str, Any]:
		from agents.credit_audit.workflow.state import STAGE_NAME
		duration = (self.completed_at - self.started_at).total_seconds() if self.completed_at else None
		usage = {
			"calls": len(self.llm_calls),
			"prompt_tokens": sum(int(c.get("prompt_tokens") or 0) for c in self.llm_calls),
			"completion_tokens": sum(int(c.get("completion_tokens") or 0) for c in self.llm_calls),
			"total_tokens": sum(int(c.get("total_tokens") or 0) for c in self.llm_calls),
			"cached_tokens": sum(int(c.get("cached_tokens") or 0) for c in self.llm_calls),
		}
		return {
			"workflow_id": self.workflow_id,
			"case_id": self.case.case_id,
			"cust_no": self.case.cust_no,
			"engine": self.engine,
			"models": self.models,
			"ablation": self.ablation,
			"current_state": self.current_state.value,
			"started_at": self.started_at.isoformat(),
			"completed_at": self.completed_at.isoformat() if self.completed_at else None,
			"duration_seconds": duration,
			"stages_executed": len(self.history),
			"retry_count": len(self.retry_records),
			"retry_summary": self.get_retry_summary(),
			"retry_records": [
				{
					"from_stage": r.from_stage.value,
					"to_stage": r.to_stage.value,
					"reason": r.reason,
					"timestamp": r.timestamp.isoformat(timespec="seconds"),
					"retry_count": r.retry_count,
				}
				for r in self.retry_records
			],
			"react_trace": self.react_trace,
			"tool_log": self.tool_log,
			"llm_calls": self.llm_calls,
			"usage": usage,
			"agents": [
				{"stage": r.stage.value, "name": STAGE_NAME.get(r.stage.value, r.stage.value),
				 "time": r.duration or 0.0, "success": r.is_success,
				 "retries": self.retry_counts.get(r.stage, 0), "error": r.error,
				 "started_at": r.started_at.isoformat(timespec="seconds")}
				for r in self.history
			],
		}

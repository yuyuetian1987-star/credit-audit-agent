"""多智能体编排器 — 8 阶段状态机 + DeepSeek 角色协作 + fail-closed 门禁。

while not terminal:
    选择角色 → 准备输入 → DeepSeek 执行 → 保存中间产物 → 质量门禁 → 流转/退回/转人工

所有启用的智能角色都必须成功调用 DeepSeek；调用或校验失败会让本次工作流失败，
不存在本地规则引擎或离线模式降级。
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from agents.credit_audit.delivery import Delivery
from agents.credit_audit.memory import CustomerMemory, JobMemory
from agents.credit_audit.models import contracts as C
from agents.credit_audit.react_policy import PolicyReAct
from agents.credit_audit.role_defs import ROLE_CLASSES, ROLE_NAME
from agents.credit_audit.tools.business_tools import get_profile, load_policies
from agents.credit_audit.workflow.context import WorkflowContext
from agents.credit_audit.workflow.engine import capabilities_for
from agents.credit_audit.workflow.gate import QualityGate
from agents.credit_audit.workflow.state import STAGE_NAME, STAGE_ORDER, WorkflowState
from inherit.llm.client import LLMClient
from inherit.llm.tool_client import ToolLLMClient
from inherit.prompt.prompt_manager import PromptManager
from inherit.utils.path import get_prj_root

ROOT = get_prj_root()


class AuditOrchestrator:
	def __init__(
			self,
			cfg,
			ctx: WorkflowContext,
			llm: LLMClient,
			pm: PromptManager,
			registry,
			output_dir: Path | None = None,
			event_cb: Callable[[dict[str, Any]], None] | None = None,
	) -> None:
		self.cfg = cfg
		self.ctx = ctx
		self.llm = llm
		self.pm = pm
		self.registry = registry
		self.output_dir = output_dir or ROOT / "output"
		self.event_cb = event_cb
		self.caps = capabilities_for(ctx.ablation)
		self.profile = get_profile(ctx.case.loan_type, ctx.case.guarantee_type,
								   ctx.case.customer_type)
		self.policies = load_policies()["clauses"]
		self.gate = QualityGate(max_retries=cfg.runtime.max_retries)
		self.job = JobMemory(f"{ctx.case.case_id}_{ctx.workflow_id}")
		self.cust_mem = CustomerMemory() if self.caps["memory"] else None
		self.delivery = Delivery(cfg, ctx, registry, self.output_dir)
		tool_llm = ToolLLMClient(
			api_key=llm.api_key, base_url=llm.base_url, model=llm.model,
			temperature=llm.temperature, top_p=llm.top_p, max_tokens=llm.max_tokens,
			usage_hook=llm.usage_hook,
		)
		self.react = PolicyReAct(
			tool_llm=tool_llm, registry=registry,
			max_rounds=cfg.runtime.max_react_rounds,
		)
		self.agents = {k: cls(llm, pm) for k, cls in ROLE_CLASSES.items()}
		self._retry_hint = ""

	def _emit(self, payload: dict[str, Any]) -> None:
		if self.event_cb is None:
			return
		try:
			self.event_cb({"ts": datetime.now().isoformat(timespec="seconds"), **payload})
		except Exception:
			pass

	def run(self) -> WorkflowContext:
		print("\n" + "=" * 72)
		print("授信档案智审数字员工 · DeepSeek 多智能体协作流程启动")
		print("=" * 72)
		print(f"样本：{self.ctx.case.case_id} ｜ 客户号：{self.ctx.case.cust_no} ｜ 工作流：{self.ctx.workflow_id}")
		print(f"推理引擎：DeepSeek ｜ 消融组：{self.ctx.ablation} ｜ 最大退回：{self.ctx.max_retries}")
		print(f"角色链：{' → '.join(s.value for s in STAGE_ORDER)}")
		print("=" * 72)
		self._emit({"type": "workflow_start", "case_id": self.ctx.case.case_id,
					"workflow_id": self.ctx.workflow_id, "ablation": self.ctx.ablation,
					"message": "DeepSeek 多智能体协作流程启动"})

		while not self.ctx.current_state.is_terminal():
			stage = self.ctx.current_state
			try:
				self._execute_stage(stage)
				decision = self._check_gate(stage)
				self._handle_decision(stage, decision)
			except Exception as e:
				print(f"\n[错误] 阶段 {stage.value} 执行失败：{e}")
				self.ctx.fail_stage(stage, str(e))
				self.ctx.current_state = WorkflowState.FAILED
				self._emit({"type": "stage_error", "stage": stage.value, "message": str(e)})
				break

		self.ctx.completed_at = self.ctx.completed_at or datetime.now()
		self._save_final_result()
		self._print_summary()
		report = self.ctx.get_stage_output(WorkflowState.REPORT)
		self._emit({
			"type": "workflow_complete",
			"state": self.ctx.current_state.value,
			"conclusion": report.get("conclusion", ""),
			"retries": len(self.ctx.retry_records),
			"message": "工作流执行完毕" if self.ctx.current_state != WorkflowState.FAILED else "工作流执行失败",
		})
		return self.ctx

	# ── 执行 ────────────────────────────────────────────────
	def _role_input(self, tool_obs: list[str] | None = None,
					extra: dict[str, Any] | None = None) -> C.RoleInput:
		runtime = {
			"workflow_id": self.ctx.workflow_id,
			"case_id": self.ctx.case.case_id,
			"engine": "DeepSeek",
			"reasoning_model": self.cfg.llm.model,
			"vision_model": self.cfg.vlm.model,
			"ablation": self.ctx.ablation,
			"report_retries": self.ctx.retry_counts.get(WorkflowState.REPORT, 0),
			"max_retries": self.ctx.max_retries,
		}
		extra_payload: dict[str, Any] = {**(extra or {}), "runtime": runtime}
		if self._retry_hint and "retry_hint" not in extra_payload:
			extra_payload["retry_hint"] = self._retry_hint
		rules_payload = {
			"profile": self.profile,
			"audit": self.cfg.audit.model_dump(),
			"policies": self.policies,
			"consistency_fields": self.profile.get("consistency_fields", []),
			"capabilities": self.caps,
		}
		return C.RoleInput(
			case_json=self.ctx.case.model_dump_json(),
			upstream_json=json.dumps(self.ctx.stage_outputs, ensure_ascii=False),
			memory_json=json.dumps(self.ctx.memory_snapshot, ensure_ascii=False),
			rules_json=json.dumps(rules_payload, ensure_ascii=False),
			tool_json=json.dumps({"observations": tool_obs or []}, ensure_ascii=False),
			extra_json=json.dumps(extra_payload, ensure_ascii=False),
		)

	def _run_role(self, role_id: str, *, tool_obs: list[str] | None = None,
				  extra: dict[str, Any] | None = None):
		if role_id not in self.agents:
			raise RuntimeError(f"未注册角色：{role_id}")
		return self.agents[role_id].run(self._role_input(tool_obs=tool_obs, extra=extra))

	def _normalize_findings(self, stage: WorkflowState, out: dict[str, Any]) -> None:
		prefix = {"material": "M", "consistency": "C", "policy": "P", "risk": "R"}.get(stage.value)
		findings = out.get("findings")
		if prefix and isinstance(findings, list):
			for i, finding in enumerate(findings, 1):
				if isinstance(finding, dict):
					finding["id"] = f"{prefix}{i:03d}"

	def _execute_stage(self, stage: WorkflowState) -> None:
		print(f"\n{'─' * 72}\n阶段：{stage.value.upper()} — {STAGE_NAME.get(stage.value, '')}\n{'─' * 72}")
		self.ctx.start_stage(stage, {"case_id": self.ctx.case.case_id, "engine": "deepseek",
									 "ablation": self.ctx.ablation})
		self.job.add("stage_start", {"stage": stage.value})
		stage_index = STAGE_ORDER.index(stage) + 1 if stage in STAGE_ORDER else 0
		self._emit({"type": "stage_start", "stage": stage.value,
					"name": STAGE_NAME.get(stage.value, stage.value),
					"index": stage_index, "total": len(STAGE_ORDER)})

		if stage == WorkflowState.INTAKE:
			out = self._intake()
		elif stage == WorkflowState.MATERIAL:
			out = self._run_role("material").model_dump()
		elif stage == WorkflowState.CONSISTENCY:
			if self.caps["consistency"]:
				out = self._run_role("consistency").model_dump()
			else:
				out = C.ConsistencyResult(
					summary="消融组未启用一致性核验（能力裁剪：跳过该角色）").model_dump()
		elif stage == WorkflowState.POLICY:
			out = self._policy()
		elif stage == WorkflowState.RISK:
			out = self._risk()
		elif stage == WorkflowState.REPORT:
			out = self._run_role("report").model_dump()
		elif stage == WorkflowState.GATE:
			out = self._gate().model_dump()
		elif stage == WorkflowState.DELIVER:
			out = self._deliver()
		else:
			raise ValueError(f"未知阶段：{stage.value}")

		self._normalize_findings(stage, out)
		self.ctx.complete_stage(stage, out)
		self._save_stage_output(stage, out)
		summary = str(out.get("summary", out.get("reason", "")))[:300]
		self.job.add("stage_output", {"stage": stage.value, "summary": summary})
		record = self.ctx.history[-1]
		event_type = "gate_decision" if stage == WorkflowState.GATE else "stage_complete"
		self._emit({"type": event_type, "stage": stage.value,
					"name": STAGE_NAME.get(stage.value, stage.value),
					"summary": summary, "duration": record.duration or 0.0,
					"retries": self.ctx.retry_counts.get(stage, 0)})
		print(f"✅ 阶段 {stage.value} 完成：{summary}")

	def _intake(self) -> dict[str, Any]:
		if self.caps["memory"] and self.cust_mem is not None:
			self.ctx.memory_snapshot = self.cust_mem.load(self.ctx.case.cust_no)
			self.registry.execute("get_customer_history", cust_no=self.ctx.case.cust_no)
		self.registry.execute(
			"read_checklist", loan_type=self.ctx.case.loan_type,
			guarantee_type=self.ctx.case.guarantee_type,
			customer_type=self.ctx.case.customer_type)
		self.registry.execute(
			"verify_business_info", name=self.ctx.case.business_info.name,
			uscc=self.ctx.case.business_info.uscc)
		plan: C.ReviewPlan = self._run_role("planner")
		self.job.add("memory_load", self.ctx.memory_snapshot.get("note", ""))
		return {
			"case_id": self.ctx.case.case_id,
			"profile_key": plan.profile_key or self.profile["profile_key"],
			"stages": plan.stages,
			"focus_points": plan.focus_points,
			"reason": plan.reason,
			"memory_loaded": bool(self.ctx.memory_snapshot.get("history")),
			"summary": f"已受理 {len(self.ctx.case.docs)} 份材料；{plan.reason}",
		}

	def _policy(self) -> dict[str, Any]:
		material = C.MaterialCheckResult.model_validate(
			self.ctx.get_stage_output(WorkflowState.MATERIAL) or {})
		focus = ["保证人准入与征信", "客户集中度", "授信额度与期限", "材料齐全性与影像质量",
				 "资产负债率、利息保障倍数等财务审慎指标"]
		if self.caps["tools"]:
			trace, obs = self.react.llm_trace(
				self.ctx.case.model_dump_json(), focus, scope="policy")
		else:
			trace, obs = [], []
		extra = {} if self.caps["tools"] else {
			"capability_note": "本消融组未启用工具：retrieved 必须为空，不得编造工具检索结果；仅依据 rules_json 中制度原文评审。"}
		res: C.ComplianceResult = self._run_role("policy", tool_obs=obs, extra=extra)
		res.react_trace = trace
		if not res.summary:
			res.summary = f"命中 {len(res.clause_nos)} 条制度条款"
		self.ctx.react_trace = list(trace)
		# 保留上游材料结果的一致性引用，避免未使用变量警告
		_ = material
		return res.model_dump()

	def _risk(self) -> dict[str, Any]:
		focus = ["资产负债率", "利息保障倍数", "保证人逾期", "担保能力", "客户集中度"]
		if self.caps["tools"]:
			trace, obs = self.react.llm_trace(
				self.ctx.case.model_dump_json(), focus, scope="risk")
		else:
			trace, obs = [], []
		extra = {} if self.caps["tools"] else {
			"capability_note": "本消融组未启用工具：indicators 必须为空字典，不得自行心算财务指标；可依据档案直接字段识别非财务风险。"}
		res: C.RiskResult = self._run_role("risk", tool_obs=obs, extra=extra)
		self.ctx.react_trace = [*self.ctx.react_trace, *trace]
		out = res.model_dump()
		out["react_trace"] = trace
		return out

	def _gate(self) -> C.GateDecision:
		report = C.ReportOutput.model_validate(
			self.ctx.get_stage_output(WorkflowState.REPORT) or {})
		_ = report
		if not self.caps["gate"]:
			return C.GateDecision(
				action="approve", target_stage="deliver",
				reason="消融组未启用门禁（能力裁剪），直接进入交付")
		precheck = self.gate.precheck(self.ctx, self.cfg.audit, self.policies)
		retry_count = self.ctx.retry_counts.get(WorkflowState.REPORT, 0)
		extra = {
			"objective_issues": precheck.issues,
			"report_retries": retry_count,
			"max_retries": self.cfg.runtime.max_retries,
		}
		decision: C.GateDecision = self._run_role("gate", extra=extra)
		return self.gate.enforce(decision, precheck, retry_count)

	def _deliver(self) -> dict[str, Any]:
		report = C.ReportOutput.model_validate(
			self.ctx.get_stage_output(WorkflowState.REPORT) or {})
		result = self.delivery.deliver(report)
		self.job.add("delivery", result)
		if self.caps["memory"] and self.cust_mem is not None:
			risk = self.ctx.get_stage_output(WorkflowState.RISK)
			self.cust_mem.upsert(self.ctx.case.cust_no, {
				"case_id": self.ctx.case.case_id,
				"date": self.ctx.case.review_date,
				"conclusion": report.conclusion,
				"clause_nos": report.used_clause_nos,
				"supplements": [it.item for it in report.checklist],
				"risk_tags": risk.get("risk_tags", []),
			})
			self.job.add("memory_upsert", self.ctx.case.cust_no)
		return result

	# ── 门禁与流转 ──────────────────────────────────────────
	def _check_gate(self, stage: WorkflowState) -> C.GateDecision:
		if stage == WorkflowState.GATE:
			return C.GateDecision.model_validate(
				self.ctx.get_stage_output(WorkflowState.GATE))
		if stage == WorkflowState.DELIVER:
			return C.GateDecision(action="approve", target_stage="completed", reason="交付完成")
		return C.GateDecision(action="approve", target_stage=stage.next_state().value,
							  reason=f"{stage.value} 完成，进入下一阶段")

	def _handle_decision(self, stage: WorkflowState, decision: C.GateDecision) -> None:
		print(f"[门禁] {decision.reason}")
		if decision.action == "approve":
			nxt = WorkflowState(decision.target_stage)
			print(f"[流转] {stage.value} → {nxt.value}")
			self.ctx.current_state = nxt
			return
		if decision.action == "manual":
			self.ctx.force_manual = True
			report = C.ReportOutput.model_validate(
				self.ctx.get_stage_output(WorkflowState.REPORT) or {})
			report.conclusion = "转人工"
			if "**退回补正**" in report.opinion_markdown:
				report.opinion_markdown = report.opinion_markdown.replace(
					"**退回补正**", "**转人工（门禁降级）**", 1)
			elif "**通过**" in report.opinion_markdown:
				report.opinion_markdown = report.opinion_markdown.replace(
					"**通过**", "**转人工（门禁降级）**", 1)
			report.opinion_markdown += (
				"\n\n> ⚠️ 复核门禁在退回次数耗尽后仍发现未闭环问题，"
				"已按 fail-closed 原则将结论降级为转人工。\n")
			self.ctx.complete_stage(WorkflowState.REPORT, report.model_dump())
			self._save_stage_output(WorkflowState.REPORT, report.model_dump())
			self.ctx.current_state = WorkflowState.DELIVER
			self._emit({"type": "gate_manual", "message": decision.reason})
			return
		target = WorkflowState(decision.target_stage)
		if not self.ctx.can_retry(target):
			self.ctx.current_state = WorkflowState.MANUAL
			return
		self.ctx.record_retry(stage, target, decision.reason)
		self._retry_hint = "；".join(decision.issues[:5]) or decision.reason
		for s in (WorkflowState.REPORT, WorkflowState.GATE, WorkflowState.DELIVER):
			self.ctx.stage_outputs.pop(s.value, None)
		self._emit({"type": "gate_retry", "from": stage.value, "to": target.value,
					"reason": decision.reason,
					"retry_count": self.ctx.retry_counts.get(target, 0),
					"message": f"门禁退回报告重做（第 {self.ctx.retry_counts.get(target, 0)} 次）"})
		print(f"[退回] {stage.value} → {target.value}（第 {self.ctx.retry_counts[target]} 次重试）")
		self.ctx.current_state = target

	# ── 落盘 ────────────────────────────────────────────────
	def _save_stage_output(self, stage: WorkflowState, output: dict) -> None:
		d = self.output_dir / self.ctx.case.case_id / self.ctx.workflow_id
		d.mkdir(parents=True, exist_ok=True)
		(d / f"{stage.value}_output.json").write_text(
			json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

	def _save_final_result(self) -> None:
		d = self.output_dir / self.ctx.case.case_id / self.ctx.workflow_id
		d.mkdir(parents=True, exist_ok=True)
		(d / "workflow_summary.json").write_text(
			json.dumps(self.ctx.to_summary(), ensure_ascii=False, indent=2), encoding="utf-8")
		(d / "react_trace.txt").write_text("\n".join(self.ctx.react_trace), encoding="utf-8")
		(d / "tool_log.json").write_text(
			json.dumps(self.ctx.tool_log, ensure_ascii=False, indent=2), encoding="utf-8")
		(d / "case_perceived.json").write_text(
			self.ctx.case.model_dump_json(indent=2), encoding="utf-8")
		self.job.save()

	def _print_summary(self) -> None:
		dur = (self.ctx.completed_at - self.ctx.started_at).total_seconds()
		print("\n" + "=" * 72)
		print("工作流执行完毕")
		print("=" * 72)
		print(f"最终状态：{self.ctx.current_state.value} ｜ 执行阶段：{len(self.ctx.history)} ｜ "
			  f"退回：{len(self.ctx.retry_records)} ｜ 耗时：{dur:.2f}s")
		print(self.ctx.get_retry_summary())
		print(f"输出目录：{self.output_dir / self.ctx.case.case_id / self.ctx.workflow_id}")
		print("=" * 72 + "\n")

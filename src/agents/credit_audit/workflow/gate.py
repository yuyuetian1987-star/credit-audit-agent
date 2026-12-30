"""复核质量门禁 — DeepSeek 门禁智能体 + 程序化 fail-closed 护栏。

QualityGate 负责先做客观核验（证据链、条款原文、阻塞项闭环、结论一致性、
报告章节完整性），把客观问题交给 DeepSeek GateAgent 独立判断；最后对模型
决定执行 fail-closed 纠正：存在任何问题时绝不允许 approve。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from agents.credit_audit.models.contracts import GateDecision
from agents.credit_audit.workflow.context import WorkflowContext
from agents.credit_audit.workflow.state import WorkflowState

_REQUIRED_SECTIONS = [
	"## 一、审查结论",
	"## 二、客户记忆",
	"## 三、审查任务规划",
	"## 四、逐项审查结论（含证据链）",
	"## 五、财务指标",
	"## 六、制度依据",
	"## 七、审查边界",
	"## 八、ReAct 检索轨迹",
]

_REQUIRED_LEDGER_KEYS = [
	"工作流ID", "样本", "客户号", "贷款品种", "担保方式", "申请金额万元", "结论",
	"结论数", "补正项数", "命中条款", "风险标签", "证据完整率", "推理引擎", "消融组", "退回次数",
]


@dataclass
class GatePrecheck:
	issues: list[str] = field(default_factory=list)
	findings_count: int = 0
	blocking_count: int = 0


def _dedupe(items: list[str]) -> list[str]:
	seen: set[str] = set()
	result: list[str] = []
	for item in items:
		text = str(item).strip()
		if text and text not in seen:
			seen.add(text)
			result.append(text)
	return result


class QualityGate:
	def __init__(self, max_retries: int = 3) -> None:
		self.max_retries = max_retries

	def precheck(self, ctx: WorkflowContext, audit_cfg: Any,
				 policies: list[dict[str, Any]]) -> GatePrecheck:
		"""程序化收集客观问题，供 DeepSeek 门禁智能体复核。"""
		result = GatePrecheck()
		issues = result.issues
		report = ctx.get_stage_output(WorkflowState.REPORT)
		clauses = {c["clause_no"]: c["quote"] for c in policies}
		findings: list[dict] = []
		for stage in ("material", "consistency", "policy", "risk"):
			findings += ctx.get_stage_output(stage).get("findings", [])
		result.findings_count = len(findings)

		for f in findings:
			fid = f.get("id", "?")
			if audit_cfg.require_evidence:
				evidence = f.get("evidence") or []
				if not evidence:
					issues.append(f"结论 {fid} 缺少证据链（无证据不成立）")
				for ev in evidence:
					if not str(ev.get("quote", "")).strip():
						issues.append(f"结论 {fid} 的证据引文为空")
				cn = str(f.get("clause_no", "") or "").strip()
				if cn and (cn not in clauses or str(f.get("clause_quote", "")).strip() != clauses[cn]):
					issues.append(f"结论 {fid} 引用条款 {cn} 原文不可验证")
		blocking = [f for f in findings if f.get("severity") in ("critical", "major")]
		result.blocking_count = len(blocking)

		material = ctx.get_stage_output("material")
		manual = bool(material.get("manual_items") or material.get("quality_docs"))
		titles = {str(it.get("item", "")).strip() for it in report.get("checklist", [])}
		for f in blocking:
			if str(f.get("title", "")).strip() not in titles:
				issues.append(f"critical/major 未闭环：{f.get('title', '')} 未写入补正清单")

		conclusion = str(report.get("conclusion", "")).strip()
		if conclusion == "通过" and blocking:
			issues.append("存在 critical/major 结论但报告给出「通过」，fail-closed 拦截")
		if manual and conclusion != "转人工":
			issues.append("存在影像质量/低置信度人工核对项，但报告结论不是「转人工」")
		if conclusion == "转人工" and not manual:
			issues.append("转人工结论缺少材料阶段的人工核对项说明")
		if not manual and not blocking and conclusion and conclusion != "通过":
			issues.append("无阻塞项且无人工核对项，但报告结论不是「通过」")
		if not manual and blocking and conclusion == "转人工":
			issues.append("存在阻塞项但无人工核对项，结论应为「退回补正」而非「转人工」")

		finding_clauses = sorted({str(f.get("clause_no", "")) for f in findings
								  if str(f.get("clause_no", "")).strip()})
		report_clauses = sorted({str(c) for c in report.get("used_clause_nos", []) if str(c).strip()})
		if finding_clauses != report_clauses:
			issues.append(f"报告命中条款与实际结论不一致：报告 {report_clauses}，实际 {finding_clauses}")
		opinion = str(report.get("opinion_markdown", ""))
		for section in _REQUIRED_SECTIONS:
			if section not in opinion:
				issues.append(f"意见书缺少必备章节：{section}")
		if not str(report.get("checklist_markdown", "")).strip():
			issues.append("补正清单 Markdown 为空")
		ledger_row = report.get("ledger_row") or {}
		missing_ledger_keys = [k for k in _REQUIRED_LEDGER_KEYS if k not in ledger_row]
		if missing_ledger_keys:
			issues.append(f"台账行缺少必要字段：{missing_ledger_keys}")
		if ledger_row and ledger_row.get("推理引擎") != "DeepSeek":
			issues.append("台账行推理引擎必须为 DeepSeek")
		if ledger_row.get("样本") and ledger_row.get("样本") != ctx.case.case_id:
			issues.append(f"台账行样本编号不一致：{ledger_row.get('样本')}")
		if ledger_row.get("结论") and ledger_row.get("结论") != conclusion:
			issues.append("台账行结论与报告结论不一致")
		result.issues = _dedupe(issues)
		return result

	def enforce(self, decision: GateDecision, precheck: GatePrecheck,
				retry_count: int) -> GateDecision:
		"""对 DeepSeek 门禁决定做 fail-closed 程序化纠正。"""
		all_issues = _dedupe([*precheck.issues, *decision.issues])
		action = decision.action
		target = decision.target_stage
		reason = decision.reason.strip()
		overridden = False

		if all_issues:
			if retry_count >= self.max_retries:
				new_action, new_target = "manual", "deliver"
			elif action == "approve":
				new_action, new_target = "reject", "report"
			elif action == "manual":
				new_action, new_target = "manual", "deliver"
			else:
				new_action, new_target = "reject", "report"
			if (new_action, new_target) != (action, target):
				overridden = True
			action, target = new_action, new_target
		else:
			if action == "approve":
				target = "deliver"
			elif action == "manual":
				target = "deliver"
			else:
				action = "reject"
				if retry_count >= self.max_retries:
					action, target = "manual", "deliver"
				else:
					target = "report"

		if not reason:
			reason = ("存在未闭环问题，降级转人工" if action == "manual" else
					  "存在未闭环问题，退回报告重做" if action == "reject" else
					  "证据完整、条款可验证、阻塞项已闭环，门禁通过")
		if overridden:
			reason = f"fail-closed 纠正：{reason}"
		decision.action = action
		decision.target_stage = target
		decision.reason = reason
		decision.issues = all_issues
		return decision

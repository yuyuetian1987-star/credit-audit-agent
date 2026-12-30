"""多智能体角色定义 — 全部继承 BaseRoleAgent，统一由 DeepSeek 驱动。

每个角色都执行：Jinja2 提示词 → DeepSeek chat_with_json → Pydantic 契约校验。
"""

from __future__ import annotations

from agents.credit_audit.base import BaseRoleAgent, RoleMeta
from agents.credit_audit.models import contracts as C


class PlannerAgent(BaseRoleAgent[C.RoleInput, C.ReviewPlan]):
	@classmethod
	def meta(cls) -> RoleMeta:
		return RoleMeta("planner", "审查规划员", "按贷款品种/担保方式动态分解审查任务",
						["任务分解完整性", "重点核查项覆盖"])

	@classmethod
	def input_model(cls): return C.RoleInput

	@classmethod
	def output_model(cls): return C.ReviewPlan


class MaterialAgent(BaseRoleAgent[C.RoleInput, C.MaterialCheckResult]):
	@classmethod
	def meta(cls) -> RoleMeta:
		return RoleMeta("material", "材料核验员", "对照上报清单核验齐全性、有效期、签章、影像质量",
						["清单齐全", "有效期", "签章", "低置信度转人工"])

	@classmethod
	def input_model(cls): return C.RoleInput

	@classmethod
	def output_model(cls): return C.MaterialCheckResult


class ConsistencyAgent(BaseRoleAgent[C.RoleInput, C.ConsistencyResult]):
	@classmethod
	def meta(cls) -> RoleMeta:
		return RoleMeta("consistency", "一致性核验员", "跨材料交叉核对名称/代码/金额/期限/营收",
						["矛盾对检出", "双证据链"])

	@classmethod
	def input_model(cls): return C.RoleInput

	@classmethod
	def output_model(cls): return C.ConsistencyResult


class PolicyAgent(BaseRoleAgent[C.RoleInput, C.ComplianceResult]):
	@classmethod
	def meta(cls) -> RoleMeta:
		return RoleMeta("policy", "制度合规员", "ReAct 检索制度条款并逐条比对取证",
						["条款原文可验证", "不编造条款号"])

	@classmethod
	def input_model(cls): return C.RoleInput

	@classmethod
	def output_model(cls): return C.ComplianceResult


class RiskAgent(BaseRoleAgent[C.RoleInput, C.RiskResult]):
	@classmethod
	def meta(cls) -> RoleMeta:
		return RoleMeta("risk", "风险分析员", "确定性财务计算 + 风险信号分级",
						["指标由Python计算", "三级严重度"])

	@classmethod
	def input_model(cls): return C.RoleInput

	@classmethod
	def output_model(cls): return C.RiskResult


class ReportAgent(BaseRoleAgent[C.RoleInput, C.ReportOutput]):
	@classmethod
	def meta(cls) -> RoleMeta:
		return RoleMeta("report", "报告撰稿员", "汇总生成意见书与补正清单，每条结论附证据",
						["证据链", "结论与阻塞项一致"])

	@classmethod
	def input_model(cls): return C.RoleInput

	@classmethod
	def output_model(cls): return C.ReportOutput


class GateAgent(BaseRoleAgent[C.RoleInput, C.GateDecision]):
	@classmethod
	def meta(cls) -> RoleMeta:
		return RoleMeta("gate", "复核门禁", "独立复核报告、证据链与阻塞项闭环，fail-closed 给出流转决定",
						["证据链完整", "条款原文可验证", "阻塞项闭环", "结论一致"])

	@classmethod
	def input_model(cls): return C.RoleInput

	@classmethod
	def output_model(cls): return C.GateDecision


ROLE_CLASSES = {
	"planner": PlannerAgent,
	"material": MaterialAgent,
	"consistency": ConsistencyAgent,
	"policy": PolicyAgent,
	"risk": RiskAgent,
	"report": ReportAgent,
	"gate": GateAgent,
}

ROLE_NAME = {
	"planner": "审查规划员（任务规划与分解）",
	"material": "材料核验员（材料齐全性/有效期/签章）",
	"consistency": "一致性核验员（跨材料口径）",
	"policy": "制度合规员（ReAct 条款检索）",
	"risk": "风险分析员（混合智能）",
	"report": "报告撰稿员（证据链汇总）",
	"gate": "复核门禁（fail-closed）",
	"deliver": "行动与交付（报告/台账/上报包）",
}

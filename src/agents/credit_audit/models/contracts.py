"""授信档案智审数字员工 — 全链路 Pydantic 数据契约。

对应选题方案 3.3 节。所有角色输出均为强类型模型，
配合 inherit/utils/model_render.py 的 render_model_code() 注入提示词模板。
"""

from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field, field_validator


class Severity(str, Enum):
	CRITICAL = "critical"
	MAJOR = "major"
	MINOR = "minor"
	INFO = "info"


class Evidence(BaseModel):
	"""证据单元：结论必须绑定文件 + 页码 + 原文 + 条款号。"""

	file: str = Field(description="文件名（含编号）")
	page: int = Field(default=1, description="页码")
	quote: str = Field(description="材料原文片段或字段值")
	policy_clause: str = Field(default="", description="引用的制度条款号，无则为空")


class Finding(BaseModel):
	"""一条审查结论（材料/一致性/合规/风险/质量通用）。"""

	id: str = Field(description="结论编号，如 F001")
	category: str = Field(description="类别：material / consistency / compliance / risk / quality")
	severity: str = Field(description="critical / major / minor / info")
	title: str = Field(description="结论标题")
	detail: str = Field(description="详细说明")
	evidence: list[Evidence] = Field(default_factory=list, description="证据链，不得为空")
	clause_no: str = Field(default="", description="依据条款号（合规类必填）")
	clause_quote: str = Field(default="", description="条款原文（须与制度库一致）")
	tag: str = Field(default="", description="风险/问题标签，用于 gold 对比")

	@field_validator("severity")
	@classmethod
	def _severity_allowed(cls, value: str) -> str:
		allowed = {"critical", "major", "minor", "info"}
		if value not in allowed:
			raise ValueError(f"severity 必须为 {sorted(allowed)} 之一")
		return value


class ExtractedField(BaseModel):
	name: str = Field(description="字段名")
	value: str = Field(description="字段值")
	confidence: float = Field(description="VLM 抽取置信度 0-1")


class DocItem(BaseModel):
	file_id: str = Field(description="文件编号")
	doc_type: str = Field(description="材料类型")
	filename: str = Field(description="文件名")
	pages: int = Field(default=1, description="页数")
	quality: str = Field(default="clear", description="clear / blurry")
	confidence: float = Field(default=1.0, description="整体影像置信度")
	has_seal: bool = Field(default=False, description="是否检出印章")
	has_signature: bool = Field(default=False, description="是否检出签名")
	expiry_date: str = Field(default="", description="有效期至 YYYY-MM-DD")
	months: int = Field(default=0, description="流水覆盖月份数")
	fields: list[ExtractedField] = Field(default_factory=list, description="VLM 抽取字段")


class BusinessInfo(BaseModel):
	status: str = "存续"
	name: str = ""
	uscc: str = ""


class GuarantorInfo(BaseModel):
	name: str = ""
	has_overdue: bool = False
	capacity_wan: float = 0.0


class Financials(BaseModel):
	total_assets_wan: float = 0.0
	total_liabilities_wan: float = 0.0
	current_assets_wan: float = 0.0
	current_liabilities_wan: float = 0.0
	ebit_wan: float = 0.0
	interest_expense_wan: float = 0.0
	revenue_wan: float = 0.0
	net_profit_wan: float = 0.0


class CreditCase(BaseModel):
	"""受理输入：一套授信档案（case.json 经 VLM 感知后的结构化结果）。"""

	case_id: str
	cust_no: str
	loan_type: str
	guarantee_type: str
	customer_type: str
	profile_key: str = ""
	apply_amount_wan: float = 0.0
	apply_term_months: int = 0
	review_date: str = ""
	financials: Financials = Field(default_factory=Financials)
	guarantor: GuarantorInfo = Field(default_factory=GuarantorInfo)
	concentration_ratio: float = 0.0
	business_info: BusinessInfo = Field(default_factory=BusinessInfo)
	docs: list[DocItem] = Field(default_factory=list)
	sample_note: str = ""


class RoleInput(BaseModel):
	"""角色统一输入（供 BaseRoleAgent 模板渲染）。"""

	case_json: str = Field(description="授信档案结构化 JSON")
	upstream_json: str = Field(default="{}", description="上游角色结构化结果")
	memory_json: str = Field(default="{}", description="客户长期记忆")
	rules_json: str = Field(default="{}", description="清单 / 制度条款 / 阈值")
	tool_json: str = Field(default="{}", description="ReAct 工具检索与计算观察")
	extra_json: str = Field(default="{}", description="门禁客观问题 / 重试提示 / 运行信息")


class ReviewPlan(BaseModel):
	"""Planner 输出：任务规划与分解（实验8 任务分解能力）。"""

	case_id: str = ""
	profile_key: str = ""
	stages: list[str] = Field(default_factory=list, description="审查子任务顺序")
	focus_points: list[str] = Field(default_factory=list, description="本案例重点核查项")
	reason: str = ""


class MaterialCheckResult(BaseModel):
	"""材料核验员输出。"""

	missing: list[str] = Field(default_factory=list, description="缺失材料类型")
	expired: list[str] = Field(default_factory=list, description="过期材料类型")
	invalid: list[str] = Field(default_factory=list, description="签章/页数/流水月份不合规描述")
	quality_docs: list[str] = Field(default_factory=list, description="影像质量差 / 低置信度材料")
	manual_items: list[str] = Field(default_factory=list, description="转人工核对项")
	findings: list[Finding] = Field(default_factory=list)
	summary: str = ""


class ConflictItem(BaseModel):
	field: str
	value_a: str
	value_b: str
	evidence_a: list[Evidence] = Field(default_factory=list)
	evidence_b: list[Evidence] = Field(default_factory=list)


class ConsistencyResult(BaseModel):
	"""一致性核验员输出。"""

	conflict_fields: list[str] = Field(default_factory=list)
	conflicts: list[ConflictItem] = Field(default_factory=list)
	findings: list[Finding] = Field(default_factory=list)
	summary: str = ""


class PolicyHit(BaseModel):
	clause_no: str
	title: str
	quote: str
	keyword_score: float = 0.0


class ComplianceResult(BaseModel):
	"""制度合规员输出（ReAct 检索结论）。"""

	retrieved: list[PolicyHit] = Field(default_factory=list, description="检索到的候选条款")
	clause_nos: list[str] = Field(default_factory=list, description="实际命中（违规）条款")
	findings: list[Finding] = Field(default_factory=list)
	react_trace: list[str] = Field(default_factory=list, description="thought→act→observe 轨迹")
	summary: str = ""


class RiskResult(BaseModel):
	"""风险分析员输出（混合智能：Python 确定性计算）。"""

	indicators: dict[str, float] = Field(default_factory=dict)
	risk_tags: list[str] = Field(default_factory=list)
	findings: list[Finding] = Field(default_factory=list)
	summary: str = ""


class ChecklistItem(BaseModel):
	item: str = Field(description="需补正/核对事项")
	reason: str = ""
	severity: str = "major"
	evidence: list[Evidence] = Field(default_factory=list)


class ReportOutput(BaseModel):
	"""报告撰稿员输出。"""

	conclusion: str = Field(description="通过 / 退回补正 / 转人工")
	opinion_markdown: str = Field(description="授信审查意见书正文")
	checklist_markdown: str = Field(description="材料补正清单正文")
	checklist: list[ChecklistItem] = Field(default_factory=list)
	ledger_row: dict[str, str] = Field(default_factory=dict)
	used_clause_nos: list[str] = Field(default_factory=list)
	summary: str = ""

	@field_validator("conclusion")
	@classmethod
	def _conclusion_allowed(cls, value: str) -> str:
		allowed = {"通过", "退回补正", "转人工"}
		if value not in allowed:
			raise ValueError(f"conclusion 必须为 {sorted(allowed)} 之一")
		return value


class GateDecision(BaseModel):
	"""复核门禁决策（fail-closed）。"""

	action: str = Field(description="approve / reject / manual")
	target_stage: str = Field(default="", description="退回目标阶段")
	reason: str = ""
	issues: list[str] = Field(default_factory=list, description="门禁发现的问题")

	@field_validator("action")
	@classmethod
	def _action_allowed(cls, value: str) -> str:
		allowed = {"approve", "reject", "manual"}
		if value not in allowed:
			raise ValueError(f"action 必须为 {sorted(allowed)} 之一")
		return value

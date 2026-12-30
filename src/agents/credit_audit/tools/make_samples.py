"""模拟授信档案生成器 — 构造 7 套脱敏样本 + gold 标注 + 模拟扫描件文本。

对应选题方案 3.9 节：全部为合成数据，不含任何真实客户信息。
运行：python src/agents/credit_audit/tools/make_samples.py
产物：data/samples/<case_id>/case.json、docs/*.txt、data/samples/gold_annotation.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # 保证可独立运行
from inherit.utils.path import get_prj_root

ROOT = get_prj_root()
SAMPLES = ROOT / "data" / "samples"
TODAY = "2026-12-17"

BASE_FIN = {
	"total_assets_wan": 2600.0,
	"total_liabilities_wan": 1100.0,
	"current_assets_wan": 1200.0,
	"current_liabilities_wan": 700.0,
	"ebit_wan": 320.0,
	"interest_expense_wan": 80.0,
	"revenue_wan": 4800.0,
	"net_profit_wan": 240.0,
}

# 各材料默认抽取字段（模拟 VLM 输出，value 均为字符串）
DOC_FIELDS: dict[str, list[tuple[str, str]]] = {
	"授信申请书": [("客户名称", "某某农业发展有限公司"), ("统一社会信用代码", "91220100TEACH0001XY"),
				 ("申请金额", "800"), ("申请期限", "24"), ("营业收入", "4800")],
	"营业执照": [("客户名称", "某某农业发展有限公司"), ("统一社会信用代码", "91220100TEACH0001XY"),
			   ("有效期至", "2030-12-31")],
	"公司章程": [("客户名称", "某某农业发展有限公司"), ("统一社会信用代码", "91220100TEACH0001XY")],
	"近三年财务报表": [("客户名称", "某某农业发展有限公司"), ("营业收入", "4800"), ("资产总额", "2600"),
				  ("负债总额", "1100")],
	"银行流水": [("客户名称", "某某农业发展有限公司"), ("流水月份数", "6")],
	"征信报告": [("客户名称", "某某农业发展有限公司"), ("有效期至", "2030-12-31"), ("逾期记录", "无")],
	"担保材料": [("客户名称", "某某农业发展有限公司"), ("保证人", "李某（模拟）"), ("担保能力", "1000")],
	"审批表": [("客户名称", "某某农业发展有限公司"), ("申请金额", "800"), ("申请期限", "24")],
	"身份证": [("客户名称", "张某（模拟）"), ("有效期至", "2030-12-31")],
}

PROFILE_DOCS = {
	"流动资金贷款|抵押|企业": ["授信申请书", "营业执照", "公司章程", "近三年财务报表", "银行流水", "征信报告", "担保材料", "审批表"],
	"流动资金贷款|信用|企业": ["授信申请书", "营业执照", "近三年财务报表", "银行流水", "征信报告", "审批表"],
	"个人经营贷|保证|个人": ["授信申请书", "身份证", "营业执照", "银行流水", "征信报告", "担保材料", "审批表"],
	"农户小额贷款|保证|个人": ["授信申请书", "身份证", "征信报告", "担保材料", "审批表"],
}


def build_docs(profile_key: str, case_id: str) -> list[dict]:
	docs = []
	for i, doc_type in enumerate(PROFILE_DOCS[profile_key], 1):
		if doc_type == "近三年财务报表":
			pages, seal, sign = 3, True, False
		elif doc_type in ("授信申请书", "担保材料", "审批表"):
			pages, seal, sign = 1, True, True
		else:
			pages, seal, sign = 1, False, False
		fields = [{"name": n, "value": v, "confidence": 0.95} for n, v in DOC_FIELDS[doc_type]]
		docs.append({
			"file_id": f"D{i:02d}",
			"doc_type": doc_type,
			"filename": f"{case_id}_{i:02d}_{doc_type}.pdf",
			"pages": pages,
			"quality": "clear",
			"confidence": 0.95,
			"has_seal": seal,
			"has_signature": sign,
			"expiry_date": "2030-12-31" if doc_type in ("营业执照", "征信报告", "身份证") else "",
			"months": 6 if doc_type == "银行流水" else 0,
			"fields": fields,
		})
	return docs


def base_case(case_id: str, cust_no: str, profile_key: str, amount: float, term: int) -> dict:
	loan, guarant, cust = profile_key.split("|")
	return {
		"case_id": case_id,
		"cust_no": cust_no,
		"loan_type": loan,
		"guarantee_type": guarant,
		"customer_type": cust,
		"profile_key": profile_key,
		"apply_amount_wan": amount,
		"apply_term_months": term,
		"review_date": TODAY,
		"financials": dict(BASE_FIN),
		"guarantor": {"name": "李某（模拟）", "has_overdue": False, "capacity_wan": 1000.0},
		"concentration_ratio": 0.05,
		"business_info": {"status": "存续", "name": "某某农业发展有限公司", "uscc": "91220100TEACH0001XY"},
		"docs": build_docs(profile_key, case_id),
		"sample_note": "全部为教学用合成数据",
	}


def set_field(case: dict, doc_type: str, name: str, value: str) -> None:
	for d in case["docs"]:
		if d["doc_type"] == doc_type:
			for f in d["fields"]:
				if f["name"] == name:
					f["value"] = value
					return
	raise KeyError(f"{doc_type}/{name}")


def drop_doc(case: dict, doc_type: str) -> None:
	case["docs"] = [d for d in case["docs"] if d["doc_type"] != doc_type]


def get_doc(case: dict, doc_type: str) -> dict:
	return next(d for d in case["docs"] if d["doc_type"] == doc_type)


def build_cases() -> tuple[dict[str, dict], dict]:
	cases: dict[str, dict] = {}
	gold: dict = {}

	# S01 全合规
	c = base_case("S01", "C001", "流动资金贷款|抵押|企业", 800, 24)
	cases["S01"] = c
	gold["S01"] = {"missing": [], "expired": [], "quality_docs": [], "conflict_fields": [],
				   "clause_nos": [], "risk_tags": [], "expected_conclusion": "通过"}

	# S02 缺流水 + 营业执照过期
	c = base_case("S02", "C002", "流动资金贷款|抵押|企业", 600, 18)
	drop_doc(c, "银行流水")
	get_doc(c, "营业执照")["expiry_date"] = "2025-06-30"
	set_field(c, "营业执照", "有效期至", "2025-06-30")
	cases["S02"] = c
	gold["S02"] = {"missing": ["银行流水"], "expired": ["营业执照"], "quality_docs": [],
				   "conflict_fields": [], "clause_nos": ["DA-2026-001", "DA-2026-002"],
				   "risk_tags": [], "expected_conclusion": "退回补正"}

	# S03 口径矛盾（申请金额、营业收入）
	c = base_case("S03", "C003", "流动资金贷款|抵押|企业", 600, 24)
	set_field(c, "授信申请书", "申请金额", "600")
	set_field(c, "审批表", "申请金额", "900")
	set_field(c, "近三年财务报表", "营业收入", "5200")
	c["apply_amount_wan"] = 600
	cases["S03"] = c
	gold["S03"] = {"missing": [], "expired": [], "quality_docs": [],
				   "conflict_fields": ["申请金额", "营业收入"], "clause_nos": [],
				   "risk_tags": [], "expected_conclusion": "退回补正"}

	# S04 农户小额贷款：保证人逾期 + 担保能力不足
	c = base_case("S04", "C004", "农户小额贷款|保证|个人", 40, 24)
	c["guarantor"] = {"name": "王某（模拟）", "has_overdue": True, "capacity_wan": 10.0}
	set_field(c, "担保材料", "担保能力", "10")
	set_field(c, "授信申请书", "申请金额", "40")
	set_field(c, "审批表", "申请金额", "40")
	get_doc(c, "征信报告")["fields"] = [{"name": "客户名称", "value": "张某（模拟）", "confidence": 0.95},
									{"name": "有效期至", "value": "2030-12-31", "confidence": 0.95},
									{"name": "逾期记录", "value": "有", "confidence": 0.95}]
	cases["S04"] = c
	gold["S04"] = {"missing": [], "expired": [], "quality_docs": [], "conflict_fields": [],
				   "clause_nos": ["XD-2026-007"], "risk_tags": ["保证人逾期", "担保能力不足"],
				   "expected_conclusion": "退回补正"}

	# S05 超权限 + 集中度超限
	c = base_case("S05", "C005", "流动资金贷款|抵押|企业", 3500, 24)
	c["concentration_ratio"] = 0.18
	set_field(c, "授信申请书", "申请金额", "3500")
	set_field(c, "审批表", "申请金额", "3500")
	cases["S05"] = c
	gold["S05"] = {"missing": [], "expired": [], "quality_docs": [], "conflict_fields": [],
				   "clause_nos": ["XD-2026-003", "XD-2026-009"], "risk_tags": ["客户集中度超限"],
				   "expected_conclusion": "退回补正"}

	# S06 扫描件质量差：模糊、缺页、印章不清、低置信度
	c = base_case("S06", "C006", "流动资金贷款|抵押|企业", 500, 12)
	d = get_doc(c, "近三年财务报表")
	d["quality"] = "blurry"
	d["confidence"] = 0.55
	d["pages"] = 2
	d["has_seal"] = False
	for f in d["fields"]:
		f["confidence"] = 0.55
	cases["S06"] = c
	gold["S06"] = {"missing": [], "expired": [], "quality_docs": ["近三年财务报表"],
				   "conflict_fields": [], "clause_nos": ["DA-2026-001", "DA-2026-003"],
				   "risk_tags": [], "expected_conclusion": "转人工"}

	# S07 偿债能力弱
	c = base_case("S07", "C007", "流动资金贷款|抵押|企业", 700, 24)
	c["financials"].update({"total_assets_wan": 1000.0, "total_liabilities_wan": 820.0,
						   "ebit_wan": 60.0, "interest_expense_wan": 100.0})
	set_field(c, "近三年财务报表", "资产总额", "1000")
	set_field(c, "近三年财务报表", "负债总额", "820")
	set_field(c, "授信申请书", "申请金额", "700")
	set_field(c, "审批表", "申请金额", "700")
	cases["S07"] = c
	gold["S07"] = {"missing": [], "expired": [], "quality_docs": [], "conflict_fields": [],
				   "clause_nos": ["FX-2026-012", "FX-2026-013"],
				   "risk_tags": ["资产负债率过高", "利息保障倍数不足"], "expected_conclusion": "退回补正"}

	return cases, gold


def write_material_text(case: dict, case_dir: Path) -> None:
	"""把抽取字段写成模拟材料正文，供证据链 quote 校验使用。"""
	doc_dir = case_dir / "docs"
	doc_dir.mkdir(parents=True, exist_ok=True)
	for d in case["docs"]:
		quality_label = "模糊" if d.get("quality") == "blurry" else "清晰"
		seal_label = "是" if d.get("has_seal") else "否"
		signature_label = "是" if d.get("has_signature") else "否"
		lines = [f"【模拟材料·教学用】{d['doc_type']}", f"文件编号：{d['file_id']}",
				 f"文件名：{d['filename']}", f"页数：{d['pages']}",
				 f"影像质量：{quality_label}", f"影像置信度：{d.get('confidence', 0.95)}",
				 f"是否检出印章：{seal_label}", f"是否检出签名：{signature_label}"]
		if d.get("expiry_date"):
			lines.append(f"有效期至：{d['expiry_date']}")
		if d.get("months"):
			lines.append(f"流水月份数：{d['months']}")
		lines.append("")
		for f in d["fields"]:
			lines.append(f"{f['name']}：{f['value']}")
		lines += ["", "（本文件为合成数据，仅用于课程结课实验演示）"]
		(doc_dir / f"{d['file_id']}_{d['doc_type']}.txt").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
	cases, gold = build_cases()
	for case_id, case in cases.items():
		case_dir = SAMPLES / case_id
		case_dir.mkdir(parents=True, exist_ok=True)
		(case_dir / "case.json").write_text(
			json.dumps(case, ensure_ascii=False, indent=2), encoding="utf-8")
		write_material_text(case, case_dir)
	(SAMPLES / "gold_annotation.json").write_text(
		json.dumps({"version": "TEACH-2026.1", "cases": gold}, ensure_ascii=False, indent=2),
		encoding="utf-8")
	print(f"✅ 已生成 {len(cases)} 套模拟档案 + gold 标注：{SAMPLES}")


if __name__ == "__main__":
	main()

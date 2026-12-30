"""业务工具注册表 — 复用实验15 的 ToolRegistry / ToolDef。

9 个工具覆盖：制度检索、清单读取、客户记忆、工商核验、财务指标计算、
材料字段读取、台账写入、报告导出、上报包打包。
DeepSeek 角色通过 ToolLLMClient 的 Function Calling 调用；编排器在受理/交付阶段也会调用。
"""

from __future__ import annotations

import csv
import json
import zipfile
from pathlib import Path
from typing import Any, Callable

import yaml
from inherit.llm.tool_registry import ToolDef, ToolRegistry
from inherit.utils.path import get_prj_root

from agents.credit_audit.memory import CustomerMemory

ROOT = get_prj_root()
DATA = ROOT / "data"
POLICY_FILE = DATA / "policies" / "credit_policies.json"
CHECKLIST_FILE = DATA / "doc_checklist.yaml"
LEDGER_FILE = ROOT / "output" / "review_ledger.csv"


def load_policies() -> dict:
	return json.loads(POLICY_FILE.read_text(encoding="utf-8"))


def load_checklist() -> dict:
	return yaml.safe_load(CHECKLIST_FILE.read_text(encoding="utf-8"))


def get_profile(loan_type: str, guarantee_type: str, customer_type: str) -> dict:
	spec = load_checklist()
	key = f"{loan_type}|{guarantee_type}|{customer_type}"
	profile = spec["profiles"].get(key) or spec["profiles"][spec["default_profile"]]
	return {"profile_key": key, "naming_rule": spec.get("naming_rule", ""),
			"consistency_fields": spec.get("consistency_fields", []),
			"package_required_files": spec.get("package_required_files", []), **profile}


def search_policy(query: str, top_k: int = 5) -> list[dict]:
	"""本地关键词检索（BM25 简化版），可替换为 ima 知识库 / 向量检索。"""
	clauses = load_policies()["clauses"]
	terms = [t for t in query.replace("，", " ").replace("、", " ").split() if t]
	scored = []
	for c in clauses:
		text = " ".join([c["title"], c["quote"], " ".join(c["keywords"])])
		score = sum(text.count(t) * 2 + (3 if t in c["keywords"] else 0) for t in terms)
		if score > 0:
			scored.append((score, c))
	scored.sort(key=lambda x: -x[0])
	return [{"clause_no": c["clause_no"], "title": c["title"], "quote": c["quote"],
			 "keywords": c["keywords"], "rule": c["rule"], "severity": c["severity"],
			 "version": c["version"], "keyword_score": float(s)}
			for s, c in scored[:top_k]]


def calc_financial_indicators(financials_json: str) -> dict[str, float]:
	"""混合智能：财务指标一律 Python 确定性计算，禁止 LLM 心算。"""
	f = json.loads(financials_json) if isinstance(financials_json, str) else financials_json

	def div(a: float, b: float) -> float:
		return round(a / b, 4) if b else 0.0

	return {
		"资产负债率": div(f.get("total_liabilities_wan", 0), f.get("total_assets_wan", 0)),
		"流动比率": div(f.get("current_assets_wan", 0), f.get("current_liabilities_wan", 0)),
		"利息保障倍数": div(f.get("ebit_wan", 0), f.get("interest_expense_wan", 0)),
		"销售净利率": div(f.get("net_profit_wan", 0), f.get("revenue_wan", 0)),
		"测算额度上限万元": round(min(f.get("revenue_wan", 0) * 0.3,
								 f.get("total_assets_wan", 0) * 0.5), 2),
	}


def build_registry(tool_log: list[dict[str, Any]] | None = None) -> ToolRegistry:
	"""注册全部工具；tool_log 记录调用轨迹写入作业记忆。"""

	log = tool_log if tool_log is not None else []

	def wrap(name: str, fn: Callable[..., Any]) -> Callable[..., Any]:
		def inner(**kwargs: Any) -> Any:
			result = fn(**kwargs)
			log.append({"tool": name, "args": kwargs,
						"result_preview": str(result)[:300]})
			return result
		return inner

	def _read_checklist(loan_type: str, guarantee_type: str, customer_type: str) -> str:
		return json.dumps(get_profile(loan_type, guarantee_type, customer_type), ensure_ascii=False)

	def _search_policy(query: str, top_k: int = 5) -> str:
		return json.dumps(search_policy(query, top_k), ensure_ascii=False)

	def _get_policy_rule(clause_no: str) -> str:
		for c in load_policies()["clauses"]:
			if c["clause_no"] == clause_no:
				return json.dumps(c, ensure_ascii=False)
		return json.dumps({"error": f"条款 {clause_no} 不存在"}, ensure_ascii=False)

	def _calc(financials_json: str) -> str:
		return json.dumps(calc_financial_indicators(financials_json), ensure_ascii=False)

	def _verify(name: str, uscc: str) -> str:
		return json.dumps({"name": name, "uscc": uscc, "status": "存续",
						  "source": "本地 mock 工商数据（教学用）", "verified": True},
						 ensure_ascii=False)

	def _history(cust_no: str) -> str:
		return json.dumps(CustomerMemory().load(cust_no), ensure_ascii=False)

	def _doc_fields(case_id: str, doc_type: str) -> str:
		p = DATA / "samples" / case_id / "case.json"
		case = json.loads(p.read_text(encoding="utf-8"))
		for d in case["docs"]:
			if d["doc_type"] == doc_type:
				return json.dumps(d, ensure_ascii=False)
		return json.dumps({"error": "未找到材料"}, ensure_ascii=False)

	def _write_ledger(row_json: str) -> str:
		row = json.loads(row_json)
		LEDGER_FILE.parent.mkdir(parents=True, exist_ok=True)
		exists = LEDGER_FILE.exists()
		with open(LEDGER_FILE, "a", encoding="utf-8-sig", newline="") as f:
			w = csv.DictWriter(f, fieldnames=list(row.keys()))
			if not exists:
				w.writeheader()
			w.writerow(row)
		return f"台账已写入：{LEDGER_FILE.name}"

	def _export_report(case_id: str, filename: str, content: str) -> str:
		outdir = ROOT / "output" / case_id
		outdir.mkdir(parents=True, exist_ok=True)
		p = outdir / filename
		p.write_text(content, encoding="utf-8")
		return f"报告已导出：{p}"

	def _package(case_id: str) -> str:
		outdir = ROOT / "output" / case_id
		zip_path = outdir / f"{case_id}_上报包.zip"
		case_path = DATA / "samples" / case_id / "case.json"
		case = json.loads(case_path.read_text(encoding="utf-8"))
		cust_no = case["cust_no"]
		# 命名规范：{cust_no}_{doc_type}_{seq}.pdf
		with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
			for p in sorted(outdir.iterdir()):
				if p.is_file() and p.suffix in (".md", ".json", ".csv") and p.name != zip_path.name:
					z.write(p, arcname=p.name)
			for i, d in enumerate(case["docs"], 1):
				src = case_path.parent / "docs" / f"{d['file_id']}_{d['doc_type']}.txt"
				if src.exists():
					z.write(src, arcname=f"材料/{cust_no}_{d['doc_type']}_{i:02d}.txt")
		return json.dumps({"zip": str(zip_path), "size": zip_path.stat().st_size,
						   "naming_rule": load_checklist().get("naming_rule", "")}, ensure_ascii=False)

	defs = [
		("read_checklist", "读取某贷款品种×担保方式×客户类型对应的上报材料清单与限额",
		 {"loan_type": {"type": "string", "description": "贷款品种"},
		  "guarantee_type": {"type": "string", "description": "担保方式"},
		  "customer_type": {"type": "string", "description": "客户类型"}},
		 ["loan_type", "guarantee_type", "customer_type"], _read_checklist),
		("search_policy", "检索信贷制度条款原文，返回条款号/原文/规则/版本",
		 {"query": {"type": "string", "description": "检索关键词，空格分隔"},
		  "top_k": {"type": "integer", "description": "返回条数，默认5"}},
		 ["query"], _search_policy),
		("get_policy_rule", "按条款号取回完整条款（含可判定的规则值）",
		 {"clause_no": {"type": "string", "description": "条款号，如 XD-2026-003"}},
		 ["clause_no"], _get_policy_rule),
		("calc_financial_indicators", "用 Python 确定性计算资产负债率/流动比率/利息保障倍数/测算额度",
		 {"financials_json": {"type": "string", "description": "财务数据 JSON 字符串"}},
		 ["financials_json"], _calc),
		("verify_business_info", "工商/经营状态核验（教学用本地 mock）",
		 {"name": {"type": "string", "description": "企业名称"},
		  "uscc": {"type": "string", "description": "统一社会信用代码"}},
		 ["name", "uscc"], _verify),
		("get_customer_history", "读取客户长期记忆：历次授信、补件历史、风险标签",
		 {"cust_no": {"type": "string", "description": "脱敏客户号"}},
		 ["cust_no"], _history),
		("get_doc_fields", "读取某份材料经 VLM 抽取的字段与置信度",
		 {"case_id": {"type": "string", "description": "样本编号"},
		  "doc_type": {"type": "string", "description": "材料类型"}},
		 ["case_id", "doc_type"], _doc_fields),
		("write_ledger", "把审查结论追加写入审查台账 CSV",
		 {"row_json": {"type": "string", "description": "台账行 JSON 字符串"}},
		 ["row_json"], _write_ledger),
		("export_report", "导出审查意见书 / 补正清单 Markdown 文件",
		 {"case_id": {"type": "string", "description": "样本编号"},
		  "filename": {"type": "string", "description": "文件名"},
		  "content": {"type": "string", "description": "正文"}},
		 ["case_id", "filename", "content"], _export_report),
		("package_submission", "按命名规范整理上报目录并打包 ZIP",
		 {"case_id": {"type": "string", "description": "样本编号"}},
		 ["case_id"], _package),
	]
	reg = ToolRegistry()
	for name, desc, params, required, fn in defs:
		reg.register(ToolDef(name=name, description=desc, parameters=params,
							 required=required, func=wrap(name, fn)))
	return reg

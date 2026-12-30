"""DeepSeek 审查评估器 — 对应选题方案 3.11 指标体系与 4 组消融实验。

对照实验 15 的 Stage/Workflow 双层评估思路，改为「业务 gold 对比 + 消融统计」。
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from inherit.utils.path import get_prj_root

ROOT = get_prj_root()
OUT = ROOT / "output"
EVAL = ROOT / "evaluations"


def _pr(pred: list[str], gold: list[str]) -> tuple[float, float]:
	p, g = set(pred), set(gold)
	tp = len(p & g)
	return (tp / len(p) if p else 1.0, tp / len(g) if g else 1.0)


class Evaluator:
	def __init__(self) -> None:
		self.gold = json.loads((ROOT / "data" / "samples" / "gold_annotation.json")
							   .read_text(encoding="utf-8"))["cases"]

	def _workflows(self) -> list[Path]:
		# 只统计带微秒后缀的工作流目录（唯一 ID，避免同秒运行互相覆盖）
		import re
		return sorted(p for p in OUT.glob("*/*/workflow_summary.json")
					  if re.fullmatch(r"\d{8}_\d{6}_\d{6}", p.parent.name))

	def evaluate_run(self, wf_dir: Path) -> dict[str, Any] | None:
		summary = json.loads((wf_dir / "workflow_summary.json").read_text(encoding="utf-8"))
		if summary.get("engine") != "deepseek":
			return None
		case_id, ablation = summary.get("case_id"), summary.get("ablation", "D")
		if case_id not in self.gold:
			return None
		g = self.gold[case_id]

		def stage(name: str) -> dict:
			p = wf_dir / f"{name}_output.json"
			return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

		mat, cons, pol, risk, rep = (stage(x) for x in
									 ("material", "consistency", "policy", "risk", "report"))
		findings = (mat.get("findings", []) + cons.get("findings", []) +
					pol.get("findings", []) + risk.get("findings", []))
		prec, rec = _pr(mat.get("missing", []), g["missing"])
		cp, cr = _pr(cons.get("conflict_fields", []), g["conflict_fields"])
		lp, lr = _pr(rep.get("used_clause_nos", []), g["clause_nos"])
		rp, rr = _pr(risk.get("risk_tags", []), g["risk_tags"])
		ev_rate = sum(1 for f in findings if f.get("evidence")) / len(findings) if findings else 1.0
		return {
			"case_id": case_id, "ablation": ablation, "engine": summary.get("engine"),
			"models": summary.get("models", {}),
			"workflow_dir": str(wf_dir),
			"缺失项_precision": prec, "缺失项_recall": rec,
			"矛盾对_recall": cr, "条款引用_precision": lp, "条款引用_recall": lr,
			"风险_recall": rr, "证据完整率": ev_rate,
			"结论正确": rep.get("conclusion") == g["expected_conclusion"],
			"预测结论": rep.get("conclusion"), "期望结论": g["expected_conclusion"],
			"耗时秒": summary.get("duration_seconds") or 0.0,
			"退回次数": summary.get("retry_count", 0),
			"记忆复用": int(any(t.get("tool") == "get_customer_history"
							for t in summary.get("tool_log", []))),
			"命中条款": rep.get("used_clause_nos", []),
			"风险标签": risk.get("risk_tags", []),
		}

	def evaluate(self) -> dict:
		rows = [r for p in self._workflows() if (r := self.evaluate_run(p.parent))]
		# 同一 case+ablation 只保留最新一次
		latest: dict[tuple[str, str], dict] = {}
		for r in rows:
			latest[(r["case_id"], r["ablation"])] = r
		rows = list(latest.values())

		by_group: dict[str, list[dict]] = defaultdict(list)
		for r in rows:
			by_group[r["ablation"]].append(r)
		metrics = ["缺失项_precision", "缺失项_recall", "矛盾对_recall", "条款引用_precision",
				   "条款引用_recall", "风险_recall", "证据完整率"]
		group_summary = {}
		for ab, rs in sorted(by_group.items()):
			group_summary[ab] = {
				"样本数": len(rs),
				**{m: round(sum(r[m] for r in rs) / len(rs), 4) for m in metrics},
				"结论准确率": round(sum(r["结论正确"] for r in rs) / len(rs), 4),
				"平均耗时秒": round(sum(r["耗时秒"] for r in rs) / len(rs), 3),
				"平均退回次数": round(sum(r["退回次数"] for r in rs) / len(rs), 3),
				"客户记忆复用率": round(sum(r["记忆复用"] for r in rs) / len(rs), 4),
				"转人工率": round(sum(r["预测结论"] == "转人工" for r in rs) / len(rs), 4),
			}
		report = {"generated_at": datetime.now().isoformat(timespec="seconds"),
				  "gold_version": "TEACH-2026.1", "cases": rows,
				  "ablation_summary": group_summary,
				  "metric_note": "指标口径见选题方案 3.11；仅统计 engine=deepseek 的运行；"
								 "A/B/C/D 能力裁剪见 workflow/engine.py ABLATION_CAPS"}
		EVAL.mkdir(parents=True, exist_ok=True)
		(EVAL / "evaluation_report.json").write_text(
			json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
		(EVAL / "evaluation_report.md").write_text(self._markdown(report), encoding="utf-8")
		return report

	@staticmethod
	def _markdown(report: dict) -> str:
		lines = ["# DeepSeek 智能审查评测报告（教学演示）", "",
				 f"> 生成时间：{report['generated_at']} ｜ gold 版本：{report['gold_version']}", "",
				 "> 仅统计 DeepSeek 多智能体工作流运行记录。", "",
				 "## 一、消融实验汇总", "",
				 "| 组别 | 样本数 | 缺失P | 缺失R | 矛盾R | 条款P | 条款R | 风险R | 证据完整率 | 结论准确率 | 记忆复用率 | 平均耗时s | 平均退回 | 转人工率 |",
				 "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
		for ab, s in report["ablation_summary"].items():
			lines.append(f"| {ab} | {s['样本数']} | {s['缺失项_precision']} | {s['缺失项_recall']} | "
						 f"{s['矛盾对_recall']} | {s['条款引用_precision']} | {s['条款引用_recall']} | "
						 f"{s['风险_recall']} | {s['证据完整率']} | {s['结论准确率']} | "
						 f"{s['客户记忆复用率']} | {s['平均耗时秒']} | {s['平均退回次数']} | {s['转人工率']} |")
		lines += ["", "## 二、逐样本明细", "",
				  "| 样本 | 组 | 预测结论 | 期望结论 | 证据完整率 | 命中条款 | 风险标签 |",
				  "| --- | --- | --- | --- | --- | --- | --- |"]
		for r in sorted(report["cases"], key=lambda x: (x["ablation"], x["case_id"])):
			lines.append(f"| {r['case_id']} | {r['ablation']} | {r['预测结论']} | {r['期望结论']} | "
						 f"{r['证据完整率']:.4f} | {'、'.join(r['命中条款']) or '—'} | "
						 f"{'、'.join(r['风险标签']) or '—'} |")
		lines += ["", "> 全部为合成脱敏样本，教学演示用途。"]
		return "\n".join(lines)

"""行动与交付 — 工具调用生成报告、台账、上报包，并做产物落盘校验。

对应实验12「发送后截图验证」与实验15「双层评估」思想：
生成 ≠ 完成，必须由程序校验产物齐全、命名合规、证据完整。
"""

from __future__ import annotations

import csv
import json
import zipfile
from pathlib import Path
from typing import Any

from agents.credit_audit.models.contracts import ReportOutput
from agents.credit_audit.workflow.context import WorkflowContext
from agents.credit_audit.tools.business_tools import LEDGER_FILE, load_checklist


class Delivery:
	def __init__(self, cfg, ctx: WorkflowContext, registry, output_dir: Path) -> None:
		self.cfg = cfg
		self.ctx = ctx
		self.registry = registry
		self.output_dir = output_dir

	def deliver(self, report: ReportOutput) -> dict[str, Any]:
		case_id = self.ctx.case.case_id
		# ① 工具调用：导出两份报告
		self.registry.execute("export_report", case_id=case_id,
							  filename="授信审查意见书.md", content=report.opinion_markdown)
		self.registry.execute("export_report", case_id=case_id,
							  filename="材料补正清单.md", content=report.checklist_markdown)
		# ② 工具调用：写审查台账
		self.registry.execute("write_ledger", row_json=json.dumps(report.ledger_row, ensure_ascii=False))
		# ③ 工具调用：打包上报目录（材料按命名规范重命名）
		pkg = json.loads(self.registry.execute("package_submission", case_id=case_id))
		# ④ 保存结构化结果
		outdir = self.output_dir / case_id
		(outdir / "review_result.json").write_text(
			json.dumps(report.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")

		validation = self._validate(report, outdir, Path(pkg["zip"]))
		return {
			"summary": f"交付完成：意见书/补正清单/台账/上报包，校验 {sum(validation.values())}/{len(validation)} 项通过",
			"files": {"opinion": str(outdir / "授信审查意见书.md"),
					  "checklist": str(outdir / "材料补正清单.md"),
					  "ledger": str(LEDGER_FILE), "zip": pkg["zip"],
					  "result": str(outdir / "review_result.json")},
			"validation": validation,
			"evidence_rate": report.ledger_row.get("证据完整率", "0"),
		}

	def _validate(self, report: ReportOutput, outdir: Path, zip_path: Path) -> dict[str, bool]:
		v: dict[str, bool] = {}
		opinion = outdir / "授信审查意见书.md"
		checklist = outdir / "材料补正清单.md"
		v["意见书已落盘且含证据链章节"] = opinion.exists() and "逐项审查结论（含证据链）" in opinion.read_text(encoding="utf-8")
		v["补正清单已落盘"] = checklist.exists()
		v["台账行已写入"] = LEDGER_FILE.exists() and self.ctx.case.case_id in LEDGER_FILE.read_text(encoding="utf-8-sig")
		v["报告结论与补正项一致"] = (report.conclusion == "通过" and not report.checklist) or report.conclusion != "通过"
		v["上报包已生成"] = zip_path.exists()
		if zip_path.exists():
			with zipfile.ZipFile(zip_path) as z:
				names = z.namelist()
			spec = load_checklist()
			required = spec.get("package_required_files", [])
			v["上报包含规定文件"] = all(r in names for r in required)
			prefix = f"材料/{self.ctx.case.cust_no}_"
			v["材料命名符合上报规范"] = any(n.startswith(prefix) for n in names)
		else:
			v["上报包含规定文件"] = False
			v["材料命名符合上报规范"] = False
		# 证据链程序化校验
		findings: list[dict] = []
		for stage in ("material", "consistency", "policy", "risk"):
			findings += self.ctx.get_stage_output(stage).get("findings", [])
		v["结论证据完整"] = (not self.cfg.audit.require_evidence) or all(f.get("evidence") for f in findings)
		return v

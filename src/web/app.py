"""FastAPI 后端 — DeepSeek 授信档案智审可视化工作台。

提供样本浏览、DeepSeek 审查任务启动与实时进度、证据链/报告/交付产物查看、
评测看板与文件下载。所有运行结果均落盘在 output/<case>/<workflow_id>/。
"""

from __future__ import annotations

import copy
import json
import re
import sys
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from agents.credit_audit.evaluation.evaluator import Evaluator
from agents.credit_audit.memory import CustomerMemory
from agents.credit_audit.models.contracts import CreditCase
from agents.credit_audit.service import run_audit
from agents.credit_audit.tools.business_tools import get_profile
from agents.credit_audit.workflow.state import STAGE_ORDER, STAGE_NAME, WorkflowState
from config import Config
from inherit.utils.path import get_prj_root

for _stream in (sys.stdout, sys.stderr):
	try:
		_stream.reconfigure(encoding="utf-8", errors="replace")
	except Exception:
		pass

ROOT = get_prj_root()
OUTPUT_DIR = ROOT / "output"
SCAN_DIR = OUTPUT_DIR / "_scans"
STATIC_DIR = Path(__file__).resolve().parent / "static"
CASE_ID_RE = re.compile(r"^S\d{2}$")
FILE_ID_RE = re.compile(r"^D\d{2}$")
SAMPLE_IDS = [f"S{i:02d}" for i in range(1, 8)]

STAGE_META = [
	{"stage": "intake", "label": "受理与感知", "short": "Intake",
	 "description": "DeepSeek Vision 识别扫描件并生成审查计划", "icon": "eye"},
	{"stage": "material", "label": "材料核验", "short": "Material",
	 "description": "材料齐全性、有效期、签章与影像质量", "icon": "clipboard"},
	{"stage": "consistency", "label": "一致性核验", "short": "Consistency",
	 "description": "跨材料字段口径交叉核对", "icon": "git-compare"},
	{"stage": "policy", "label": "制度合规", "short": "Policy · ReAct",
	 "description": "DeepSeek Function Calling 检索条款并取证", "icon": "scale"},
	{"stage": "risk", "label": "风险分析", "short": "Risk",
	 "description": "Python 财务工具 + DeepSeek 风险分级", "icon": "trending-up"},
	{"stage": "report", "label": "报告撰写", "short": "Report",
	 "description": "汇总证据链，生成意见书与补正清单", "icon": "file-text"},
	{"stage": "gate", "label": "复核门禁", "short": "Gate",
	 "description": "DeepSeek 独立复核 + fail-closed 护栏", "icon": "shield"},
	{"stage": "deliver", "label": "行动交付", "short": "Deliver",
	 "description": "导出报告、写入台账并打包上报材料", "icon": "package"},
]

ARTIFACTS = {
	"opinion": ("授信审查意见书.md", "text/markdown; charset=utf-8"),
	"checklist": ("材料补正清单.md", "text/markdown; charset=utf-8"),
	"result": ("review_result.json", "application/json; charset=utf-8"),
	"summary": (None, "application/json; charset=utf-8"),
	"zip": (None, "application/zip"),
}


class RunRequest(BaseModel):
	case_id: str = Field(pattern=r"^S\d{2}$")
	ablation: Literal["A", "B", "C", "D"] = "D"


def _now() -> str:
	return datetime.now().isoformat(timespec="seconds")


def _load_json(path: Path, default: Any = None) -> Any:
	try:
		return json.loads(path.read_text(encoding="utf-8"))
	except Exception:
		return default


def _case_path(case_id: str) -> Path:
	if not CASE_ID_RE.fullmatch(case_id or ""):
		raise HTTPException(status_code=400, detail="非法样本编号")
	path = ROOT / "data" / "samples" / case_id / "case.json"
	if not path.exists():
		raise HTTPException(status_code=404, detail=f"样本 {case_id} 不存在")
	return path


def _load_case(case_id: str) -> CreditCase:
	raw = _load_json(_case_path(case_id))
	return CreditCase.model_validate(raw)


def _config_summary() -> dict[str, Any]:
	try:
		cfg = Config.from_yaml()
	except Exception as e:
		return {"provider": "DeepSeek", "ready": False, "key_configured": False,
				"error": f"配置加载失败：{e}", "reasoning_model": "", "vision_model": "",
				"base_url": "", "generation": {}, "runtime": {}}
	try:
		cfg.llm_api_key()
		cfg.vlm_api_key()
		key_ok, key_error = True, ""
	except Exception as e:
		key_ok, key_error = False, str(e)
	return {
		"provider": cfg.llm.provider,
		"ready": bool(key_ok and cfg.llm.model and cfg.vlm.model),
		"key_configured": bool(key_ok),
		"error": key_error,
		"reasoning_model": cfg.llm.model,
		"vision_model": cfg.vlm.model,
		"base_url": cfg.llm.base_url,
		"vlm_base_url": cfg.vlm.base_url,
		"generation": cfg.generation.model_dump(),
		"runtime": cfg.runtime.model_dump(),
		"audit": cfg.audit.model_dump(),
	}


def _ensure_ready() -> Config:
	cfg = Config.from_yaml()
	if not cfg.llm.model:
		raise RuntimeError("config.yaml 未配置 llm.model")
	if not cfg.vlm.model:
		raise RuntimeError("config.yaml 未配置 vlm.model（应为 deepseek-flash）")
	cfg.llm_api_key()
	cfg.vlm_api_key()
	return cfg


def _workflow_summaries(case_id: str | None = None) -> list[tuple[Path, dict[str, Any]]]:
	root = OUTPUT_DIR / case_id if case_id else OUTPUT_DIR
	if not root.exists():
		return []
	items: list[tuple[Path, dict[str, Any]]] = []
	pattern = "*/workflow_summary.json" if case_id else "*/*/workflow_summary.json"
	for p in root.glob(pattern):
		summary = _load_json(p)
		if not isinstance(summary, dict) or summary.get("engine") != "deepseek":
			continue
		items.append((p.parent, summary))
	items.sort(key=lambda x: str(x[1].get("started_at") or ""), reverse=True)
	return items


def _latest_workflow(case_id: str) -> tuple[Path, dict[str, Any]] | None:
	items = _workflow_summaries(case_id)
	return items[0] if items else None


def _find_workflow(case_id: str, workflow_id: str) -> Path | None:
	if not re.fullmatch(r"\d{8}_\d{6}_\d{6}", workflow_id or ""):
		return None
	path = OUTPUT_DIR / case_id / workflow_id
	return path if (path / "workflow_summary.json").exists() else None


def _safe_case_payload(case_id: str, workflow_dir: Path | None = None) -> dict[str, Any]:
	raw = _load_json(_case_path(case_id))
	if workflow_dir is not None:
		perceived = _load_json(workflow_dir / "case_perceived.json")
		if isinstance(perceived, dict):
			raw = perceived
	raw["profile"] = get_profile(raw.get("loan_type", ""), raw.get("guarantee_type", ""),
								 raw.get("customer_type", ""))
	for doc in raw.get("docs", []):
		fid = str(doc.get("file_id", ""))
		doc["scan_available"] = bool(FILE_ID_RE.fullmatch(fid) and
									 (SCAN_DIR / case_id / f"{fid}.png").exists())
	return raw


def _stage_outputs(wf_dir: Path) -> dict[str, dict[str, Any]]:
	outputs: dict[str, dict[str, Any]] = {}
	for stage in STAGE_ORDER:
		data = _load_json(wf_dir / f"{stage.value}_output.json")
		if isinstance(data, dict):
			outputs[stage.value] = data
	return outputs


def _findings_from_outputs(outputs: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
	findings: list[dict[str, Any]] = []
	for stage in ("material", "consistency", "policy", "risk"):
		findings.extend(outputs.get(stage, {}).get("findings", []) or [])
	return findings


def _stage_summary(stage: str, output: dict[str, Any]) -> str:
	if not output:
		return ""
	if stage == "gate":
		return str(output.get("reason", ""))
	return str(output.get("summary", ""))


def _snapshot_from_files(wf_dir: Path, case_id: str) -> dict[str, Any]:
	summary = _load_json(wf_dir / "workflow_summary.json", {}) or {}
	outputs = _stage_outputs(wf_dir)
	findings = _findings_from_outputs(outputs)
	raw_case = _load_json(_case_path(case_id), {})
	perceived = _load_json(wf_dir / "case_perceived.json")
	if isinstance(perceived, dict):
		raw_case = perceived

	history = summary.get("agents", []) or []
	latest_by_stage: dict[str, dict[str, Any]] = {}
	for record in history:
		latest_by_stage[str(record.get("stage"))] = record
	stage_list: list[dict[str, Any]] = []
	for meta in STAGE_META:
		rec = latest_by_stage.get(meta["stage"])
		output = outputs.get(meta["stage"], {})
		status = "pending"
		if rec:
			status = "done" if rec.get("success") else "failed"
		stage_list.append({
			**meta,
			"name": STAGE_NAME.get(meta["stage"], meta["label"]),
			"status": status,
			"duration": rec.get("time") if rec else 0.0,
			"retries": rec.get("retries") if rec else 0,
			"summary": _stage_summary(meta["stage"], output),
			"error": rec.get("error") if rec else None,
		})

	state = str(summary.get("current_state", "unknown"))
	status = {"completed": "completed", "failed": "failed", "manual": "completed"}.get(state, "running")
	if status == "completed" and summary.get("retry_count"):
		# 交付完成时门禁可能经历退回重做，仍属完成
		pass
	report = outputs.get("report", {})
	gate = outputs.get("gate", {})
	usage = summary.get("usage") or {}
	error = None
	if status == "failed":
		for rec in reversed(history):
			if not rec.get("success") and rec.get("error"):
				error = rec["error"]
				break
		error = error or "工作流执行失败"
	return {
		"run_id": summary.get("workflow_id") or wf_dir.name,
		"workflow_id": summary.get("workflow_id") or wf_dir.name,
		"case_id": case_id,
		"status": status,
		"error": error,
		"workflow_state": state,
		"engine": summary.get("engine", "deepseek"),
		"models": summary.get("models", {}),
		"ablation": summary.get("ablation", "D"),
		"started_at": summary.get("started_at"),
		"completed_at": summary.get("completed_at"),
		"duration_seconds": summary.get("duration_seconds") or 0.0,
		"conclusion": report.get("conclusion", ""),
		"summary": report.get("summary", ""),
		"gate": gate,
		"report": report,
		"delivery": outputs.get("deliver", {}),
		"stage_outputs": outputs,
		"findings": findings,
		"stages": stage_list,
		"timeline": history,
		"retry_records": summary.get("retry_records", []),
		"retry_count": summary.get("retry_count", 0),
		"retry_summary": summary.get("retry_summary", ""),
		"usage": usage,
		"llm_calls": summary.get("llm_calls", []),
		"tool_log": summary.get("tool_log", []),
		"react_trace": summary.get("react_trace", []),
		"case": raw_case,
		"workflow_dir": str(wf_dir.relative_to(ROOT)).replace("\\", "/"),
		"progress": 100 if status == "completed" else round(
			sum(1 for s in stage_list if s["status"] == "done") / len(STAGE_META) * 100, 1),
	}


def _partial_snapshot(job: dict[str, Any]) -> dict[str, Any] | None:
	wf_dir = Path(job["workflow_dir"]) if job.get("workflow_dir") else None
	if wf_dir is None or not wf_dir.exists():
		return None
	outputs = _stage_outputs(wf_dir)
	findings = _findings_from_outputs(outputs)
	report = outputs.get("report", {})
	gate = outputs.get("gate", {})
	ctx = job.get("ctx")
	usage = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0,
			 "cached_tokens": 0}
	llm_calls: list[dict[str, Any]] = []
	if ctx is not None:
		try:
			llm_calls = copy.deepcopy(ctx.llm_calls)
			usage = ctx.to_summary().get("usage", usage)
		except Exception:
			pass
	return {
		"run_id": job.get("workflow_id"),
		"workflow_id": job.get("workflow_id"),
		"case_id": job["case_id"],
		"status": "running",
		"engine": "deepseek",
		"models": job.get("models", {}),
		"ablation": job.get("ablation", "D"),
		"started_at": job.get("started_at"),
		"completed_at": None,
		"duration_seconds": 0.0,
		"conclusion": report.get("conclusion", ""),
		"summary": report.get("summary", ""),
		"gate": gate,
		"report": report,
		"delivery": outputs.get("deliver", {}),
		"stage_outputs": outputs,
		"findings": findings,
		"stages": copy.deepcopy(job.get("stages", [])),
		"timeline": copy.deepcopy(job.get("timeline", [])),
		"retry_records": copy.deepcopy(job.get("retry_records", [])),
		"retry_count": len(job.get("retry_records", [])),
		"retry_summary": "",
		"usage": usage,
		"llm_calls": llm_calls,
		"tool_log": copy.deepcopy(ctx.tool_log) if ctx is not None else [],
		"react_trace": copy.deepcopy(ctx.react_trace) if ctx is not None else [],
		"case": job.get("case", {}),
		"workflow_dir": str(wf_dir.relative_to(ROOT)).replace("\\", "/"),
		"progress": round(sum(1 for s in job.get("stages", []) if s.get("status") == "done") /
						  len(STAGE_META) * 100, 1),
	}


class RunManager:
	def __init__(self) -> None:
		self._lock = threading.RLock()
		self._runs: dict[str, dict[str, Any]] = {}
		self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="deepseek-audit")

	def start(self, case_id: str, ablation: str) -> str:
		cfg = _ensure_ready()
		case = _load_case(case_id)
		with self._lock:
			for job in self._runs.values():
				if job["case_id"] == case_id and job["status"] in {"queued", "running"}:
					raise HTTPException(status_code=409, detail={
						"message": f"样本 {case_id} 正在执行 DeepSeek 审查，请等待当前任务完成。",
						"run_id": job["run_id"],
					})
			run_id = uuid.uuid4().hex[:12]
			job = {
				"run_id": run_id,
				"case_id": case_id,
				"ablation": ablation,
				"status": "queued",
				"created_at": _now(),
				"started_at": None,
				"completed_at": None,
				"workflow_id": None,
				"workflow_dir": None,
				"ctx": None,
				"case": {"case_id": case.case_id, "cust_no": case.cust_no,
						 "loan_type": case.loan_type, "guarantee_type": case.guarantee_type,
						 "customer_type": case.customer_type,
						 "apply_amount_wan": case.apply_amount_wan,
						 "apply_term_months": case.apply_term_months,
						 "models": {"reasoning": cfg.llm.model, "vision": cfg.vlm.model}},
				"models": {"reasoning": cfg.llm.model, "vision": cfg.vlm.model},
				"stages": [{**meta, "status": "pending", "duration": 0.0,
							"summary": "", "error": None, "retries": 0}
						   for meta in STAGE_META],
				"timeline": [],
				"retry_records": [],
				"events": [],
				"message": "任务已进入 DeepSeek 审查队列",
				"current_stage": None,
				"result": None,
				"error": None,
			}
			self._runs[run_id] = job
		self._executor.submit(self._execute, run_id)
		return run_id

	def _set_event(self, run_id: str, event: dict[str, Any]) -> None:
		with self._lock:
			job = self._runs.get(run_id)
			if not job:
				return
			payload = {"ts": event.get("ts") or _now(), **event}
			job["events"].append(payload)
			if len(job["events"]) > 600:
				job["events"] = job["events"][-500:]
			kind = payload.get("type")
			job["message"] = payload.get("message") or job.get("message")
			stages = {s["stage"]: s for s in job["stages"]}
			if kind == "perception_begin":
				job["current_stage"] = "intake"
				job["message"] = payload.get("message", "DeepSeek Vision 正在识别材料")
			elif kind in {"perception_start", "perception_done", "perception_retry"}:
				job["current_stage"] = "intake"
				if kind == "perception_done":
					job["message"] = (f"DeepSeek Vision 已识别 {payload.get('index', 0)}/"
									  f"{payload.get('total', 0)}：{payload.get('doc_type', '')}")
				else:
					job["message"] = payload.get("message") or (
						f"DeepSeek Vision 正在识别：{payload.get('doc_type', '')}")
			elif kind == "stage_start":
				stage = payload.get("stage")
				if stage in stages:
					stages[stage]["status"] = "running"
					job["current_stage"] = stage
			elif kind in {"stage_complete", "gate_decision"}:
				stage = payload.get("stage")
				if stage in stages:
					stages[stage]["status"] = "done"
					stages[stage]["duration"] = payload.get("duration", 0.0)
					stages[stage]["summary"] = payload.get("summary", "")
					job["current_stage"] = stage
					job["timeline"].append({
						"stage": stage, "name": payload.get("name", stage),
						"time": payload.get("duration", 0.0), "success": True,
						"started_at": _now(),
					})
			elif kind == "gate_retry":
				gate = stages.get("gate")
				if gate and gate["status"] == "done":
					gate["status"] = "retry"
				report = stages.get("report")
				if report:
					report["status"] = "pending"
				job["current_stage"] = "report"
				job["retry_records"].append(payload)
				job["message"] = payload.get("message", "门禁退回报告重做")
			elif kind == "gate_manual":
				job["message"] = payload.get("message", "门禁降级转人工")
			elif kind == "stage_error":
				stage = payload.get("stage")
				if stage in stages:
					stages[stage]["status"] = "failed"
					stages[stage]["error"] = payload.get("message", "")
				job["error"] = payload.get("message", "阶段执行失败")
				job["message"] = job["error"]
			elif kind == "workflow_complete":
				job["message"] = payload.get("message", job.get("message"))
				job["current_stage"] = None
		if event.get("type") in {"stage_complete", "gate_decision"}:
			self._refresh_partial(run_id)

	def _refresh_partial(self, run_id: str) -> None:
		with self._lock:
			job = self._runs.get(run_id)
			if not job or not job.get("workflow_dir"):
				return
		partial = _partial_snapshot(job)
		if partial is None:
			return
		with self._lock:
			job = self._runs.get(run_id)
			if job and job["status"] in {"queued", "running"}:
				job["result"] = partial

	def _execute(self, run_id: str) -> None:
		with self._lock:
			job = self._runs[run_id]
			job["status"] = "running"
			job["started_at"] = _now()
			job["message"] = "DeepSeek Vision 正在逐份识别扫描件"
		case_id = job["case_id"]
		ablation = job["ablation"]

		def event_cb(event: dict[str, Any]) -> None:
			self._set_event(run_id, event)

		def on_context(ctx) -> None:
			wf_dir = OUTPUT_DIR / case_id / ctx.workflow_id
			with self._lock:
				job["ctx"] = ctx
				job["workflow_id"] = ctx.workflow_id
				job["workflow_dir"] = str(wf_dir)
				job["models"] = {"reasoning": ctx.models.get("reasoning", ""),
								 "vision": ctx.models.get("vision", "")}
			self._refresh_partial(run_id)

		try:
			cfg = Config.from_yaml()
			ctx = run_audit(case_id, cfg, ablation=ablation,
							event_cb=event_cb, on_context=on_context, output_dir=OUTPUT_DIR)
			wf_dir = OUTPUT_DIR / case_id / ctx.workflow_id
			snapshot = _snapshot_from_files(wf_dir, case_id)
			state = ctx.current_state.value
			status = "completed" if state in {"completed", "manual"} else "failed"
			error = None
			if status == "failed":
				error = str(ctx.history[-1].error) if ctx.history and ctx.history[-1].error else "工作流执行失败"
			with self._lock:
				job["status"] = status
				job["completed_at"] = ctx.completed_at.isoformat(timespec="seconds") if ctx.completed_at else _now()
				job["workflow_id"] = ctx.workflow_id
				job["workflow_dir"] = str(wf_dir)
				job["result"] = snapshot
				job["error"] = error
				job["current_stage"] = None
				job["message"] = ("DeepSeek 审查完成，可查看报告与证据链" if status == "completed"
								  else f"DeepSeek 审查失败：{error}")
		except Exception as e:
			with self._lock:
				job["error"] = str(e)
				job["status"] = "failed"
				job["completed_at"] = _now()
				job["current_stage"] = None
				job["message"] = f"DeepSeek 审查失败：{e}"
		finally:
			try:
				Evaluator().evaluate()
			except Exception:
				pass

	def get(self, run_id: str) -> dict[str, Any]:
		with self._lock:
			job = self._runs.get(run_id)
			if not job:
				raise HTTPException(status_code=404, detail="任务不存在或服务已重启，请重新发起审查")
			done = sum(1 for s in job["stages"] if s["status"] == "done")
			progress = 100.0 if job["status"] == "completed" else round(done / len(STAGE_META) * 100, 1)
			response = {
				"run_id": job["run_id"],
				"case_id": job["case_id"],
				"ablation": job["ablation"],
				"status": job["status"],
				"created_at": job["created_at"],
				"started_at": job["started_at"],
				"completed_at": job["completed_at"],
				"workflow_id": job["workflow_id"],
				"current_stage": job["current_stage"],
				"progress": progress,
				"message": job["message"],
				"stages": copy.deepcopy(job["stages"]),
				"timeline": copy.deepcopy(job["timeline"]),
				"retry_records": copy.deepcopy(job["retry_records"]),
				"events": copy.deepcopy(job["events"][-160:]),
				"result": copy.deepcopy(job["result"]),
				"error": job["error"],
				"case": copy.deepcopy(job["case"]),
			}
			return response

	def active_for_case(self, case_id: str) -> str | None:
		with self._lock:
			for job in self._runs.values():
				if job["case_id"] == case_id and job["status"] in {"queued", "running"}:
					return job["run_id"]
		return None

	def active_runs(self) -> list[dict[str, Any]]:
		with self._lock:
			return [{"run_id": j["run_id"], "case_id": j["case_id"], "status": j["status"],
					 "message": j["message"]}
					for j in self._runs.values() if j["status"] in {"queued", "running"}]

	def recent(self, limit: int = 12) -> list[dict[str, Any]]:
		with self._lock:
			jobs = sorted(self._runs.values(), key=lambda j: j["created_at"], reverse=True)
			return [{"run_id": j["run_id"], "case_id": j["case_id"], "status": j["status"],
					 "created_at": j["created_at"], "completed_at": j["completed_at"],
					 "workflow_id": j["workflow_id"], "ablation": j["ablation"]}
					for j in jobs[:limit]]


manager = RunManager()
app = FastAPI(title="授信档案智审员 · DeepSeek 多智能体工作台", version="2.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
	return FileResponse(STATIC_DIR / "index.html")


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> Response:
	return Response(status_code=204)


@app.get("/api/health")
def health() -> dict[str, Any]:
	cfg = _config_summary()
	return {"status": "ok", "engine": "deepseek", "config": cfg, "time": _now()}


@app.get("/api/overview")
def overview() -> dict[str, Any]:
	cfg = _config_summary()
	cases: list[dict[str, Any]] = []
	for case_id in SAMPLE_IDS:
		if not (ROOT / "data" / "samples" / case_id / "case.json").exists():
			continue
		raw = _load_json(ROOT / "data" / "samples" / case_id / "case.json", {})
		latest = _latest_workflow(case_id)
		latest_info = None
		if latest:
			wf_dir, summary = latest
			report = _load_json(wf_dir / "report_output.json", {}) or {}
			latest_info = {
				"run_id": summary.get("workflow_id"),
				"status": "failed" if summary.get("current_state") == "failed" else "completed",
				"conclusion": report.get("conclusion", ""),
				"workflow_state": summary.get("current_state"),
				"completed_at": summary.get("completed_at"),
				"duration_seconds": summary.get("duration_seconds"),
				"ablation": summary.get("ablation", "D"),
				"models": summary.get("models", {}),
				"engine": summary.get("engine"),
				"summary": report.get("summary", ""),
			}
		cases.append({
			"case_id": case_id,
			"cust_no": raw.get("cust_no", ""),
			"loan_type": raw.get("loan_type", ""),
			"guarantee_type": raw.get("guarantee_type", ""),
			"customer_type": raw.get("customer_type", ""),
			"profile_key": raw.get("profile_key", ""),
			"apply_amount_wan": raw.get("apply_amount_wan", 0),
			"apply_term_months": raw.get("apply_term_months", 0),
			"review_date": raw.get("review_date", ""),
			"doc_count": len(raw.get("docs", [])),
			"sample_note": raw.get("sample_note", ""),
			"latest": latest_info,
		})
	return {
		"engine": "deepseek",
		"brand": "授信档案智审员",
		"config": cfg,
		"cases": cases,
		"stages": STAGE_META,
		"active_runs": manager.active_runs(),
		"recent_runs": manager.recent(),
		"time": _now(),
	}


@app.get("/api/cases")
def list_cases() -> dict[str, Any]:
	data = overview()
	return {"cases": data["cases"], "active_runs": data["active_runs"]}


@app.get("/api/cases/{case_id}")
def case_detail(case_id: str) -> dict[str, Any]:
	_case_path(case_id)
	latest = _latest_workflow(case_id)
	latest_snapshot = None
	if latest:
		latest_snapshot = _snapshot_from_files(latest[0], case_id)
	payload = _safe_case_payload(case_id, latest[0] if latest else None)
	if latest_snapshot and isinstance(latest_snapshot.get("case"), dict):
		payload = latest_snapshot["case"]
		payload["profile"] = get_profile(payload.get("loan_type", ""), payload.get("guarantee_type", ""),
										 payload.get("customer_type", ""))
		for doc in payload.get("docs", []):
			fid = str(doc.get("file_id", ""))
			doc["scan_available"] = bool(FILE_ID_RE.fullmatch(fid) and
										 (SCAN_DIR / case_id / f"{fid}.png").exists())
	scan_files = []
	if (SCAN_DIR / case_id).exists():
		scan_files = sorted(p.name for p in (SCAN_DIR / case_id).glob("*.png"))
	return {
		"case": payload,
		"latest": latest_snapshot,
		"active_run_id": manager.active_for_case(case_id),
		"memory": CustomerMemory().load(payload.get("cust_no", "")),
		"scans": scan_files,
		"artifacts": _artifact_state(case_id),
	}


def _artifact_state(case_id: str) -> dict[str, bool]:
	base = OUTPUT_DIR / case_id
	return {
		"opinion": (base / "授信审查意见书.md").exists(),
		"checklist": (base / "材料补正清单.md").exists(),
		"result": (base / "review_result.json").exists(),
		"zip": (base / f"{case_id}_上报包.zip").exists(),
	}


@app.post("/api/runs")
def start_run(request: RunRequest) -> dict[str, Any]:
	try:
		run_id = manager.start(request.case_id, request.ablation)
	except HTTPException:
		raise
	except Exception as e:
		raise HTTPException(status_code=503, detail=str(e)) from e
	return {"run_id": run_id, "status": "queued",
			"message": "已提交 DeepSeek 多智能体审查任务"}


@app.get("/api/runs/{run_id}")
def get_run(run_id: str) -> dict[str, Any]:
	return manager.get(run_id)


@app.get("/api/runs")
def list_runs(limit: int = 20) -> dict[str, Any]:
	history: list[dict[str, Any]] = []
	for wf_dir, summary in _workflow_summaries()[:max(1, min(limit, 100))]:
		report = _load_json(wf_dir / "report_output.json", {}) or {}
		history.append({
			"workflow_id": summary.get("workflow_id"),
			"case_id": summary.get("case_id"),
			"status": "failed" if summary.get("current_state") == "failed" else "completed",
			"workflow_state": summary.get("current_state"),
			"ablation": summary.get("ablation", "D"),
			"conclusion": report.get("conclusion", ""),
			"summary": report.get("summary", ""),
			"started_at": summary.get("started_at"),
			"completed_at": summary.get("completed_at"),
			"duration_seconds": summary.get("duration_seconds"),
			"engine": summary.get("engine"),
			"models": summary.get("models", {}),
			"usage": summary.get("usage", {}),
		})
	return {"runs": history, "active_runs": manager.active_runs()}


@app.get("/api/cases/{case_id}/scans/{file_id}")
def case_scan(case_id: str, file_id: str) -> FileResponse:
	_case_path(case_id)
	file_id = Path(file_id).stem
	if not FILE_ID_RE.fullmatch(file_id):
		raise HTTPException(status_code=400, detail="非法文件编号")
	path = SCAN_DIR / case_id / f"{file_id}.png"
	if not path.exists():
		raise HTTPException(status_code=404, detail="扫描件尚未生成，请先运行 DeepSeek 视觉感知")
	return FileResponse(path, media_type="image/png")


@app.get("/api/cases/{case_id}/artifacts/{artifact}")
def case_artifact(case_id: str, artifact: str) -> FileResponse:
	_case_path(case_id)
	if artifact not in ARTIFACTS:
		raise HTTPException(status_code=404, detail="未知交付产物")
	filename, media_type = ARTIFACTS[artifact]
	if artifact == "zip":
		filename = f"{case_id}_上报包.zip"
	if artifact == "summary":
		latest = _latest_workflow(case_id)
		if not latest:
			raise HTTPException(status_code=404, detail="暂无可下载的工作流摘要")
		path = latest[0] / "workflow_summary.json"
		filename = f"{case_id}_{latest[0].name}_workflow_summary.json"
	else:
		assert filename
		path = OUTPUT_DIR / case_id / filename
	if not path.exists():
		raise HTTPException(status_code=404, detail="产物尚未生成，请先完成一次审查")
	return FileResponse(path, media_type=media_type, filename=filename)


@app.get("/api/evaluations")
def evaluations() -> dict[str, Any]:
	report = Evaluator().evaluate()
	return {"report": report, "summary": report.get("ablation_summary", {}),
			"cases": report.get("cases", []), "generated_at": report.get("generated_at")}

"""审查服务门面 — CLI 与 Web 共用的 DeepSeek 端到端执行入口。"""

from __future__ import annotations

import threading
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from agents.credit_audit.perception import DocumentPerceiver
from agents.credit_audit.tools.business_tools import build_registry
from agents.credit_audit.workflow.context import WorkflowContext
from agents.credit_audit.workflow.orchestrator import AuditOrchestrator
from inherit.llm.client import LLMClient
from inherit.prompt.prompt_manager import PromptManager
from inherit.utils.path import get_prj_root

ROOT = get_prj_root()


def create_llm(cfg, usage_hook: Callable[[dict[str, Any]], None] | None = None) -> LLMClient:
	"""创建 DeepSeek 文本推理客户端（不使用任何本地替代模型）。"""
	return LLMClient(
		api_key=cfg.llm_api_key(),
		base_url=cfg.llm.base_url,
		model=cfg.llm.model,
		temperature=cfg.generation.temperature,
		top_p=cfg.generation.top_p,
		max_tokens=cfg.generation.max_tokens,
		usage_hook=usage_hook,
	)


def run_audit(
		case_id: str,
		cfg,
		ablation: str = "D",
		event_cb: Callable[[dict[str, Any]], None] | None = None,
		on_context: Callable[[WorkflowContext], None] | None = None,
		output_dir: Path | None = None,
) -> WorkflowContext:
	"""执行一次完整的 DeepSeek 多智能体审查并返回上下文。

	步骤：DeepSeek Vision 逐份感知 → 8 阶段 DeepSeek 多智能体工作流 → 产物交付。
	任一模型调用失败都会抛出异常，不降级到本地规则。
	"""
	usage_lock = threading.Lock()
	usage_log: list[dict[str, Any]] = []

	def usage_hook(info: dict[str, Any]) -> None:
		entry = {"ts": datetime.now().isoformat(timespec="seconds"), **info}
		with usage_lock:
			usage_log.append(entry)

	def emit(event: dict[str, Any]) -> None:
		if event_cb is None:
			return
		payload = {"ts": datetime.now().isoformat(timespec="seconds"), **event}
		event_cb(payload)

	tool_log: list[dict[str, Any]] = []
	registry = build_registry(tool_log)
	perceiver = DocumentPerceiver(cfg, usage_hook=usage_hook, event_cb=emit)
	case = perceiver.perceive(case_id)
	ctx = WorkflowContext(
		case=case,
		ablation=ablation,
		max_retries=cfg.runtime.max_retries,
		engine="deepseek",
		models={"reasoning": cfg.llm.model, "vision": cfg.vlm.model},
	)
	ctx.tool_log = tool_log
	ctx.llm_calls = usage_log
	if on_context is not None:
		try:
			on_context(ctx)
		except Exception:
			pass

	llm = create_llm(cfg, usage_hook=usage_hook)
	orch = AuditOrchestrator(
		cfg, ctx, llm, PromptManager(ROOT / "prompts"), registry,
		output_dir=output_dir, event_cb=emit,
	)
	orch.run()
	return ctx

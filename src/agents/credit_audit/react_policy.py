"""DeepSeek ReAct 制度检索 / 财务工具闭环。

deepseek-v4-pro 通过 Function Calling 自主决定 thought → act → observe，
工具执行结果进入下一轮上下文并交由对应角色形成结构化结论。
模型不可用或工具调用失败时直接抛出异常，不降级为本地检索/计算轨迹。
"""

from __future__ import annotations

import json
from typing import Any

from json_repair import repair_json
from openai.types.chat import (
	ChatCompletionAssistantMessageParam,
	ChatCompletionMessageFunctionToolCallParam,
	ChatCompletionMessageParam,
	ChatCompletionSystemMessageParam,
	ChatCompletionToolMessageParam,
	ChatCompletionUserMessageParam,
)

from inherit.llm.tool_client import ToolLLMClient
from inherit.llm.tool_registry import ToolRegistry

_SCOPE_TOOLS = {
	"policy": ["search_policy", "get_policy_rule", "calc_financial_indicators",
			   "get_doc_fields", "read_checklist", "get_customer_history"],
	"risk": ["calc_financial_indicators", "get_policy_rule", "get_doc_fields"],
}


class PolicyReAct:
	def __init__(self, tool_llm: ToolLLMClient | None, registry: ToolRegistry,
				 max_rounds: int = 4) -> None:
		self.tool_llm = tool_llm
		self.registry = registry
		self.max_rounds = max(1, max_rounds)

	def _system_prompt(self, scope: str, focus: list[str]) -> str:
		if scope == "risk":
			return (
				"你是 DeepSeek 授信审查风险分析员的 ReAct 工具控制器。"
				f"核查重点：{'、'.join(focus)}。\n"
				"必须使用工具，不得凭记忆或自行心算：\n"
				"1. 第一轮必须调用 calc_financial_indicators，financials_json 传入完整财务数据 JSON；\n"
				"2. 调用 get_policy_rule 核对 FX-2026-012、FX-2026-013 与 XD-2026-009 的规则值和原文；\n"
				"3. 如担保/征信事实不清楚，可调用 get_doc_fields 查看相关材料字段；\n"
				"4. 获得工具结果后，用一句话总结已取得的关键数值与条款号并停止调用工具。\n"
				"同一轮可以并行发起多个工具调用，以尽快完成核查。\n"
				"禁止调用未提供的工具，禁止编造工具结果。"
			)
		return (
			"你是 DeepSeek 授信审查制度合规员的 ReAct 检索控制器。"
			f"核查重点：{'、'.join(focus)}。\n"
			"必须使用工具检索制度原文后再下结论，不得凭记忆编造条款号：\n"
			"1. 先调用 search_policy，分别检索担保/保证人、集中度、授信额度、期限、财务指标、材料合规等主题；\n"
			"2. 对每个候选条款调用 get_policy_rule，核对 rule、value、quote 与 version；\n"
			"3. 需要财务指标时调用 calc_financial_indicators，传入完整 financials JSON；\n"
			"4. 检索完毕后用一句话总结已核对的条款号与关键观察并停止调用工具。\n"
			"同一轮可以并行发起多个工具调用，以尽快完成检索。\n"
			"禁止调用未提供的工具，禁止编造工具结果。"
		)

	def llm_trace(self, case_json: str, focus: list[str],
				  scope: str = "policy") -> tuple[list[str], list[str]]:
		"""运行一轮 DeepSeek Function Calling 循环并返回 (轨迹, 工具观察)。"""
		if self.tool_llm is None:
			raise RuntimeError("ToolLLMClient 不可用，无法执行 DeepSeek ReAct 工具调用")
		trace: list[str] = []
		observations: list[str] = []
		allowed = set(_SCOPE_TOOLS.get(scope, _SCOPE_TOOLS["policy"]))
		tools = [t.to_openai_tool() for t in self.registry.list() if t.name in allowed]
		if not tools:
			raise RuntimeError("工具注册表为空，无法执行 ReAct 闭环")

		messages: list[ChatCompletionMessageParam] = [
			ChatCompletionSystemMessageParam(
				role="system", content=self._system_prompt(scope, focus)),
			ChatCompletionUserMessageParam(role="user", content=(
				f"请开始工具核查。授信档案：{case_json[:16000]}")),
		]

		for round_index in range(self.max_rounds):
			content, calls = self.tool_llm.chat_with_tools(
				messages, tools,
				tool_choice="required" if round_index == 0 else "auto",
			)
			if not calls:
				summary = (content or "已获得足够工具观察").strip()
				trace.append(f"thought：{summary}")
				observations.append(summary)
				break

			assistant_calls: list[ChatCompletionMessageFunctionToolCallParam] = []
			for tc in calls:
				assistant_calls.append(ChatCompletionMessageFunctionToolCallParam(
					id=tc.id, type="function",
					function={"name": tc.function.name, "arguments": tc.function.arguments}))
			messages.append(ChatCompletionAssistantMessageParam(
				role="assistant", content=content, tool_calls=assistant_calls))

			for tc in calls:
				args: dict[str, Any] = {}
				try:
					args = json.loads(repair_json(tc.function.arguments or "{}"))
					if not isinstance(args, dict):
						raise ValueError("arguments 不是 JSON 对象")
					result = self.registry.execute(tc.function.name, **args)
				except Exception as e:
					result = f"工具调用参数错误：{e}"
				trace.append(f"act：{tc.function.name}({json.dumps(args, ensure_ascii=False)})")
				preview = result if len(result) <= 1200 else result[:1200] + "…"
				trace.append(f"observe：{preview}")
				observations.append(f"{tc.function.name}({json.dumps(args, ensure_ascii=False)}) -> {result[:4000]}")
				messages.append(ChatCompletionToolMessageParam(
					role="tool", tool_call_id=tc.id, content=result[:4000]))

			if round_index == self.max_rounds - 1:
				trace.append("thought：已达到本次 ReAct 工具轮次上限，交由角色基于已获取观察形成结论。")

		return trace, observations

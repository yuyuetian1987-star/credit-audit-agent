"""角色抽象基类 — 全部角色统一由 DeepSeek 驱动。

模板方法链路：
    Jinja2 渲染 system/task → DeepSeek chat_with_json → 解析 → Pydantic 校验
校验失败时把错误反馈给 DeepSeek 重新生成（最多 3 次）；调用失败直接抛出，
由工作流标记为失败，不存在本地规则引擎降级。
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Generic, TypeVar

from json_repair import repair_json
from openai.types.chat import (
	ChatCompletionAssistantMessageParam,
	ChatCompletionMessageParam,
	ChatCompletionSystemMessageParam,
	ChatCompletionUserMessageParam,
)
from pydantic import BaseModel

from inherit.llm.client import LLMClient
from inherit.prompt.prompt_manager import PromptManager
from inherit.utils.model_render import render_model_code

TInput = TypeVar("TInput", bound=BaseModel)
TOutput = TypeVar("TOutput", bound=BaseModel)


class RoleAgentError(Exception):
	pass


class PromptRenderError(RoleAgentError):
	pass


class LLMCallError(RoleAgentError):
	pass


class OutputParseError(RoleAgentError):
	pass


class OutputValidationError(RoleAgentError):
	pass


@dataclass(frozen=True)
class RoleMeta:
	role_id: str
	role_name: str
	role_description: str
	quality_focus: list[str]


class BaseRoleAgent(ABC, Generic[TInput, TOutput]):
	_OUTPUT_ATTEMPTS: int = 3

	def __init__(self, llm: LLMClient, pm: PromptManager) -> None:
		self._llm = llm
		self._pm = pm

	@classmethod
	@abstractmethod
	def meta(cls) -> RoleMeta:
		...

	@classmethod
	@abstractmethod
	def input_model(cls) -> type[TInput]:
		...

	@classmethod
	@abstractmethod
	def output_model(cls) -> type[TOutput]:
		...

	@property
	def prompt_dir(self) -> str:
		return f"agents/credit_audit/{self.meta().role_id}"

	@staticmethod
	def _parse_json_object(output_text: str) -> dict[str, Any]:
		text = output_text.strip()
		if not text:
			raise OutputParseError("JSON 解析失败：模型返回内容为空")
		try:
			parsed = json.loads(text, strict=False)
		except json.JSONDecodeError:
			cleaned = text
			if cleaned.startswith("```"):
				cleaned = cleaned.strip("`")
				if cleaned.lower().startswith("json"):
					cleaned = cleaned[4:]
				cleaned = cleaned.strip()
			try:
				parsed = json.loads(repair_json(cleaned), strict=False)
			except Exception as e:
				raise OutputParseError(f"JSON 解析失败：{e}") from e
		if not isinstance(parsed, dict):
			raise OutputParseError("JSON 解析失败：顶层必须是 JSON 对象")
		return parsed

	def run(self, task: TInput) -> TOutput:
		try:
			system_prompt = self._pm.render(
				f"{self.prompt_dir}/system.j2",
				output_schema=render_model_code(self.output_model()),
			)
			user_prompt = self._pm.render(f"{self.prompt_dir}/task.j2", **task.model_dump())
		except Exception as e:
			raise PromptRenderError(f"Prompt 渲染失败：{e}") from e

		messages: list[ChatCompletionMessageParam] = [
			ChatCompletionSystemMessageParam(role="system", content=system_prompt),
			ChatCompletionUserMessageParam(role="user", content=user_prompt),
		]

		try:
			output_text = self._llm.chat_with_json(messages)
		except Exception as e:
			raise LLMCallError(f"DeepSeek 调用失败：{e}") from e

		last_error: RoleAgentError | None = None
		for attempt in range(1, self._OUTPUT_ATTEMPTS + 1):
			try:
				raw_dict = self._parse_json_object(output_text)
				output = self.output_model().model_validate(raw_dict)
				return output
			except OutputParseError as e:
				last_error = e
			except Exception as e:
				last_error = OutputValidationError(f"输出未通过模型校验：{e}")

			if attempt < self._OUTPUT_ATTEMPTS:
				print(f"⚠️ [{self.meta().role_name}] 第 {attempt} 次输出未通过校验，"
					  f"将错误反馈给 DeepSeek 重试：{str(last_error)[:240]}")
				messages.append(ChatCompletionAssistantMessageParam(
					role="assistant", content=output_text[:12000]))
				messages.append(ChatCompletionUserMessageParam(role="user", content=(
					f"上一次输出未通过程序校验：{str(last_error)[:1800]}\n"
					"请严格按 system 中的输出 Schema 修正，只输出一个合法的 JSON 对象；"
					"不要包含 Markdown 代码块、解释文字或多余字段。"
				)))
				try:
					output_text = self._llm.chat_with_json(messages)
				except Exception as e:
					raise LLMCallError(f"DeepSeek 调用失败：{e}") from e

		raise last_error or OutputParseError("JSON 解析失败：未知错误")

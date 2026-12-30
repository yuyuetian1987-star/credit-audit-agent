"""DeepSeek 统一调用封装。

基于 OpenAI 兼容 SDK 访问 DeepSeek，提供 chat / chat_with_json 接口。
与配置文件解耦：连接参数、模型与生成参数均由外部显式传入。
支持 usage_hook，将每次调用的 token 用量回传给工作流与可视化界面。
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from json_repair import repair_json
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam
from openai.types.shared_params import ResponseFormatJSONObject

from inherit.utils.retry import retry


class LLMClient:
	"""DeepSeek 文本 / 工具调用客户端。"""

	def __init__(
			self,
			api_key: str,
			base_url: str,
			model: str,
			temperature: float | None = None,
			top_p: float | None = None,
			max_tokens: int | None = None,
			usage_hook: Callable[[dict[str, Any]], None] | None = None,
			timeout: float = 120.0,
	) -> None:
		self._api_key: str = api_key
		self._base_url: str = base_url
		self._model: str = model
		self._temperature: float | None = temperature
		self._top_p: float | None = top_p
		self._max_tokens: int | None = max_tokens
		self._usage_hook = usage_hook
		self._client: OpenAI = OpenAI(
			api_key=api_key,
			base_url=base_url,
			timeout=timeout,
			max_retries=0,
		)

	@property
	def model(self) -> str:
		return self._model

	@property
	def api_key(self) -> str:
		return self._api_key

	@property
	def base_url(self) -> str:
		return self._base_url

	@property
	def temperature(self) -> float | None:
		return self._temperature

	@property
	def top_p(self) -> float | None:
		return self._top_p

	@property
	def max_tokens(self) -> int | None:
		return self._max_tokens

	@property
	def usage_hook(self) -> Callable[[dict[str, Any]], None] | None:
		return self._usage_hook

	def _record_usage(self, completion: Any, operation: str) -> None:
		"""把 DeepSeek 返回的 token 用量记录到回调（失败不影响主流程）。"""
		if self._usage_hook is None:
			return
		usage = getattr(completion, "usage", None)
		if usage is None:
			return
		try:
			raw = usage.model_dump() if hasattr(usage, "model_dump") else dict(usage)
		except Exception:
			raw = {}
		details = raw.get("completion_tokens_details") or raw.get("prompt_tokens_details") or {}
		info = {
			"model": self._model,
			"operation": operation,
			"prompt_tokens": int(raw.get("prompt_tokens") or 0),
			"completion_tokens": int(raw.get("completion_tokens") or 0),
			"total_tokens": int(raw.get("total_tokens") or 0),
			"cached_tokens": int(details.get("cached_tokens") or raw.get("prompt_cache_hit_tokens") or 0),
			"reasoning_tokens": int(details.get("reasoning_tokens") or 0),
		}
		try:
			self._usage_hook(info)
		except Exception:
			pass

	@retry(max_retries=3, delay_s=2.0)
	def chat(
			self,
			messages: Iterable[ChatCompletionMessageParam],
			temperature: float | None = None,
			top_p: float | None = None,
			max_tokens: int | None = None,
	) -> str:
		"""发送消息并返回模型文本回复。"""
		completion = self._client.chat.completions.create(
			model=self.model,
			messages=list(messages),
			temperature=temperature if temperature is not None else self._temperature,
			top_p=top_p if top_p is not None else self._top_p,
			max_tokens=max_tokens if max_tokens is not None else self._max_tokens,
		)
		self._record_usage(completion, "chat")
		return completion.choices[0].message.content or ""

	@retry(max_retries=3, delay_s=2.0)
	def chat_with_json(
			self,
			messages: Iterable[ChatCompletionMessageParam],
			temperature: float | None = None,
			top_p: float | None = None,
			max_tokens: int | None = None,
	) -> str:
		"""发送消息并通过 JSON Object 模式获取结构化回复。"""
		completion = self._client.chat.completions.create(
			model=self.model,
			messages=list(messages),
			response_format=ResponseFormatJSONObject(type="json_object"),
			temperature=temperature if temperature is not None else self._temperature,
			top_p=top_p if top_p is not None else self._top_p,
			max_tokens=max_tokens if max_tokens is not None else self._max_tokens,
		)
		self._record_usage(completion, "chat_with_json")
		return repair_json(completion.choices[0].message.content or "")

	def info(self) -> str:
		"""返回当前 DeepSeek 连接信息的可读字符串。"""
		return f"{self._model} @ {self._base_url}"


if __name__ == "__main__":
	from config import Config

	cfg = Config.from_yaml()
	llm = LLMClient(
		api_key=cfg.llm_api_key(),
		base_url=cfg.llm.base_url,
		model=cfg.llm.model,
		temperature=cfg.generation.temperature,
		top_p=cfg.generation.top_p,
		max_tokens=cfg.generation.max_tokens,
	)
	print(f"DeepSeek: {llm.info()}")
	print(llm.chat([{"role": "user", "content": "用一句话介绍授信档案智能审查。"}]))

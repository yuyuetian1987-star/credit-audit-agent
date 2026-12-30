"""支持 Function Calling 的 DeepSeek 客户端。

继承 inherit.llm.client.LLMClient，新增 chat_with_tools() 方法，
将 tools 参数透传给 OpenAI 兼容接口，返回 content 和 tool_calls 元组。
"""

from __future__ import annotations

from collections.abc import Iterable

from openai.types.chat import (
	ChatCompletionMessageFunctionToolCall,
	ChatCompletionMessageParam,
	ChatCompletionToolChoiceOptionParam,
	ChatCompletionToolParam,
)

from inherit.llm.client import LLMClient
from inherit.utils.retry import retry


class ToolLLMClient(LLMClient):
	"""支持 DeepSeek Function Calling 的客户端。"""

	@retry(max_retries=3, delay_s=2.0)
	def chat_with_tools(
			self,
			messages: Iterable[ChatCompletionMessageParam],
			tools: Iterable[ChatCompletionToolParam],
			tool_choice: ChatCompletionToolChoiceOptionParam = "auto",
			temperature: float | None = None,
			top_p: float | None = None,
			max_tokens: int | None = None,
	) -> tuple[str | None, list[ChatCompletionMessageFunctionToolCall]]:
		"""发送消息并获取模型回复（可能包含 tool_calls）。"""
		completion = self._client.chat.completions.create(
			model=self.model,
			messages=list(messages),
			tools=list(tools),
			tool_choice=tool_choice,
			temperature=temperature if temperature is not None else self._temperature,
			top_p=top_p if top_p is not None else self._top_p,
			max_tokens=max_tokens if max_tokens is not None else self._max_tokens,
		)
		self._record_usage(completion, "chat_with_tools")

		message = completion.choices[0].message
		content: str | None = message.content
		tool_calls: list[ChatCompletionMessageFunctionToolCall] = []
		if message.tool_calls:
			for tc in message.tool_calls:
				if isinstance(tc, ChatCompletionMessageFunctionToolCall):
					tool_calls.append(tc)
		return content, tool_calls

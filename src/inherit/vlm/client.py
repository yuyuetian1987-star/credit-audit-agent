"""DeepSeek 视觉客户端 — 封装扫描件 / 图片理解调用。

使用 DeepSeek 多模态模型（默认 deepseek-flash）的 Chat Completions 接口：
图片以 base64 Data URI 传入，文本提示词下发抽取要求，返回 JSON。
"""

from __future__ import annotations

import base64
import io
from collections.abc import Callable
from typing import Any

from PIL import Image
from openai import OpenAI
from openai.types.chat.chat_completion_content_part_image_param import (
	ChatCompletionContentPartImageParam,
	ImageURL,
)
from openai.types.chat.chat_completion_content_part_text_param import (
	ChatCompletionContentPartTextParam,
)
from openai.types.chat.chat_completion_user_message_param import (
	ChatCompletionUserMessageParam,
)
from openai.types.shared_params import ResponseFormatJSONObject

from inherit.utils.retry import retry

_ALLOWED_PROVIDERS = {"deepseek"}


class VLMClient:
	"""DeepSeek 视觉语言模型客户端。"""

	def __init__(
			self,
			api_key: str,
			base_url: str,
			model: str,
			provider: str = "deepseek",
			usage_hook: Callable[[dict[str, Any]], None] | None = None,
			timeout: float = 120.0,
	) -> None:
		provider = (provider or "deepseek").strip().lower()
		if provider not in _ALLOWED_PROVIDERS:
			raise ValueError("仅支持 DeepSeek 视觉模型：provider 必须为 deepseek")
		self._api_key: str = api_key
		self._base_url: str = base_url
		self._model: str = model
		self._provider: str = provider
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
	def provider(self) -> str:
		return self._provider

	@staticmethod
	def _encode_image(image: Image.Image) -> str:
		"""将 PIL Image 编码为 base64 PNG Data URI。"""
		buf = io.BytesIO()
		image.save(buf, format="PNG")
		return f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"

	def _record_usage(self, completion: Any, operation: str) -> None:
		if self._usage_hook is None:
			return
		usage = getattr(completion, "usage", None)
		if usage is None:
			return
		try:
			raw = usage.model_dump() if hasattr(usage, "model_dump") else dict(usage)
		except Exception:
			raw = {}
		info = {
			"model": self._model,
			"operation": operation,
			"prompt_tokens": int(raw.get("prompt_tokens") or 0),
			"completion_tokens": int(raw.get("completion_tokens") or 0),
			"total_tokens": int(raw.get("total_tokens") or 0),
			"cached_tokens": int(raw.get("prompt_cache_hit_tokens") or 0),
		}
		try:
			self._usage_hook(info)
		except Exception:
			pass

	@retry(max_retries=3, delay_s=2.0)
	def chat_with_image(self, image: Image.Image, prompt: str) -> str:
		"""发送图片+文本到 DeepSeek 视觉模型，返回文本回复。"""
		user_msg: ChatCompletionUserMessageParam = ChatCompletionUserMessageParam(
			role="user",
			content=[
				ChatCompletionContentPartImageParam(
					type="image_url",
					image_url=ImageURL(url=self._encode_image(image), detail="high"),
				),
				ChatCompletionContentPartTextParam(type="text", text=prompt),
			],
		)
		completion = self._client.chat.completions.create(
			model=self._model,
			messages=[user_msg],
			max_tokens=4096,
			temperature=0.0,
		)
		self._record_usage(completion, "vision")
		return completion.choices[0].message.content or ""

	@retry(max_retries=3, delay_s=2.0)
	def chat_with_image_json(self, image: Image.Image, prompt: str) -> str:
		"""发送图片+文本到 DeepSeek 视觉模型，返回 JSON 文本。"""
		user_msg: ChatCompletionUserMessageParam = ChatCompletionUserMessageParam(
			role="user",
			content=[
				ChatCompletionContentPartImageParam(
					type="image_url",
					image_url=ImageURL(url=self._encode_image(image), detail="high"),
				),
				ChatCompletionContentPartTextParam(type="text", text=prompt),
			],
		)
		completion = self._client.chat.completions.create(
			model=self._model,
			messages=[user_msg],
			response_format=ResponseFormatJSONObject(type="json_object"),
			max_tokens=4096,
			temperature=0.0,
		)
		self._record_usage(completion, "vision_json")
		return completion.choices[0].message.content or ""

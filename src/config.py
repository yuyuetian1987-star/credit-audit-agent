"""应用配置 — 基于 Pydantic v2 从 config.yaml 加载。

全部智能能力统一由 DeepSeek 提供：
  - llm：文本推理 / 工具调用 / 报告生成
  - vlm：扫描件图像理解（DeepSeek 多模态模型）
  - runtime：重试与 ReAct 轮次
  - audit：审查阈值（门禁与工具判定依据）

密钥字段 ``api_key_env`` 优先读取环境变量；为兼容已有本地配置，
也接受直接填写 ``sk-`` 开头的密钥。推荐使用项目根目录 ``.env``。
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

from inherit.utils.path import get_prj_root

_DEFAULT_CONFIG_PATH: Path = get_prj_root() / "config.yaml"


def load_dotenv(path: Path | None = None) -> None:
	"""轻量加载项目根目录 .env（不覆盖进程中已存在的环境变量）。"""
	env_path = path or (get_prj_root() / ".env")
	if not env_path.exists():
		return
	for raw_line in env_path.read_text(encoding="utf-8").splitlines():
		line = raw_line.strip()
		if not line or line.startswith("#") or "=" not in line:
			continue
		key, value = line.split("=", 1)
		key = key.strip()
		value = value.strip().strip('"').strip("'")
		if key and value:
			os.environ.setdefault(key, value)


def resolve_api_key(value: str, *, label: str = "DeepSeek") -> str:
	"""解析密钥：环境变量名优先，其次兼容直接填写的密钥字符串。"""
	load_dotenv()
	raw = (value or "").strip()
	if not raw:
		raise RuntimeError(
			f"{label} API Key 未配置：请在 .env 中设置 DEEPSEEK_API_KEY，"
			"或在 config.yaml 的 api_key_env 中填写密钥。"
		)
	from_env = os.environ.get(raw)
	if from_env:
		return from_env.strip()
	if raw.startswith("sk-"):
		return raw
	raise RuntimeError(
		f"{label} API Key 无法解析：环境变量 {raw!r} 不存在。"
		"请在 .env 中设置该变量，或直接填写 sk- 开头的密钥。"
	)


def _require_deepseek(value: str) -> str:
	provider = value.strip().lower()
	if provider != "deepseek":
		raise ValueError("仅支持 DeepSeek：provider 必须为 deepseek")
	return provider


class LLMConfig(BaseModel):
	model_config = ConfigDict(extra="forbid", validate_assignment=True)

	provider: Literal["deepseek"] = "deepseek"
	base_url: str = "https://api.deepseek.com"
	model: str = "deepseek-flash"
	api_key_env: str = "DEEPSEEK_API_KEY"

	@field_validator("provider", mode="before")
	@classmethod
	def _provider_must_be_deepseek(cls, value: str) -> str:
		return _require_deepseek(value)


class GenerationConfig(BaseModel):
	model_config = ConfigDict(extra="forbid", validate_assignment=True)

	temperature: float | None = 0.2
	top_p: float | None = 0.95
	max_tokens: int | None = 16384


class VLMConfig(BaseModel):
	"""多模态视觉模型配置（DeepSeek 图像理解）。"""

	model_config = ConfigDict(extra="forbid", validate_assignment=True)

	provider: Literal["deepseek"] = "deepseek"
	base_url: str = "https://api.deepseek.com"
	model: str = "deepseek-flash"
	api_key_env: str = "DEEPSEEK_API_KEY"

	@field_validator("provider", mode="before")
	@classmethod
	def _provider_must_be_deepseek(cls, value: str) -> str:
		return _require_deepseek(value)


class RuntimeConfig(BaseModel):
	"""运行参数（所有智能体均在线调用 DeepSeek，无本地降级模式）。"""

	model_config = ConfigDict(extra="forbid", validate_assignment=True)

	max_retries: int = Field(default=3, ge=0, le=10)
	max_react_rounds: int = Field(default=3, ge=1, le=10)


class AuditConfig(BaseModel):
	"""审查规则阈值（门禁 fail-closed 判定依据）。"""

	model_config = ConfigDict(extra="forbid", validate_assignment=True)

	confidence_threshold: float = 0.75
	debt_ratio_limit: float = 0.70
	interest_coverage_min: float = 1.0
	current_ratio_min: float = 1.0
	require_evidence: bool = True
	block_on_critical: bool = True


class Config(BaseModel):
	model_config = ConfigDict(extra="forbid", validate_assignment=True)

	llm: LLMConfig
	generation: GenerationConfig = Field(default_factory=GenerationConfig)
	vlm: VLMConfig = Field(default_factory=VLMConfig)
	runtime: RuntimeConfig = Field(default_factory=RuntimeConfig)
	audit: AuditConfig = Field(default_factory=AuditConfig)

	@classmethod
	def from_yaml(cls, path: str | Path | None = None) -> "Config":
		load_dotenv()
		path = Path(path) if path else _DEFAULT_CONFIG_PATH
		if not path.exists():
			raise FileNotFoundError(
				f"配置文件不存在：{path}\n请复制 config.yaml.example 为 config.yaml 并填写 DeepSeek 配置。"
			)
		with open(path, encoding="utf-8") as f:
			raw: dict = yaml.safe_load(f) or {}
		return cls.model_validate(raw)

	def llm_api_key(self) -> str:
		return resolve_api_key(self.llm.api_key_env, label="DeepSeek 文本模型")

	def vlm_api_key(self) -> str:
		return resolve_api_key(self.vlm.api_key_env or self.llm.api_key_env,
							   label="DeepSeek 视觉模型")

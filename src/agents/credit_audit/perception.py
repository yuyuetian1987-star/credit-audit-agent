"""感知层 — 调用 DeepSeek 视觉模型理解授信材料扫描件。

每一份材料都会渲染为扫描件图片并真实调用 DeepSeek（默认 deepseek-flash）
抽取材料类型、页数、影像质量、签章/签名、有效期、流水月份与业务字段。
感知失败会抛出异常并中止本次审查，不使用样本内置抽取结果作为降级。
"""

from __future__ import annotations

import json
import random
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from json_repair import repair_json
from PIL import Image, ImageDraw, ImageFont

from agents.credit_audit.models.contracts import CreditCase, DocItem, Evidence, ExtractedField
from inherit.utils.path import get_prj_root
from inherit.vlm.client import VLMClient

ROOT = get_prj_root()
SCAN_DIR = ROOT / "output" / "_scans"


class PerceptionError(RuntimeError):
	"""DeepSeek 视觉感知失败。"""


_FONT_CANDIDATES = [
	"C:/Windows/Fonts/msyh.ttc",
	"C:/Windows/Fonts/msyhbd.ttc",
	"C:/Windows/Fonts/simhei.ttf",
	"C:/Windows/Fonts/simsun.ttc",
	"/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
	"/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
	"/System/Library/Fonts/PingFang.ttc",
]


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
	for candidate in _FONT_CANDIDATES:
		if Path(candidate).exists():
			try:
				return ImageFont.truetype(candidate, size=size)
			except Exception:
				continue
	return ImageFont.load_default()


def _wrap_line(line: str, font: Any, max_width: int) -> list[str]:
	if not line:
		return [""]
	try:
		if font.getlength(line) <= max_width:
			return [line]
	except Exception:
		pass
	wrapped: list[str] = []
	current = ""
	for ch in line:
		try:
			width = font.getlength(current + ch)
		except Exception:
			width = len(current + ch) * 16
		if width > max_width and current:
			wrapped.append(current)
			current = ch
		else:
			current += ch
	if current:
		wrapped.append(current)
	return wrapped or [""]


def render_scan_image(text: str, out: Path, noisy: bool = False) -> Path:
	"""将合成材料文本渲染成可读的扫描件图片（教学演示用）。"""
	font = _load_font(30)
	small_font = _load_font(24)
	title_font = _load_font(38)
	width, margin = 1500, 80
	body: list[str] = []
	for raw_line in text.splitlines():
		body.extend(_wrap_line(raw_line, font, width - margin * 2))
	line_height = 48
	height = max(1000, 260 + len(body) * line_height)
	img = Image.new("RGB", (width, height), color=(250, 249, 244))
	draw = ImageDraw.Draw(img)
	draw.rectangle([28, 28, width - 28, height - 28], outline=(120, 126, 134), width=3)
	draw.rectangle([28, 28, width - 28, 130], fill=(235, 239, 244), outline=(120, 126, 134), width=3)
	draw.text((margin, 56), "授信档案扫描件（教学合成脱敏材料）", fill=(25, 45, 75), font=title_font)
	y = 175
	for line in body:
		draw.text((margin, y), line, fill=(25, 28, 32), font=font)
		y += line_height
	draw.text((margin, height - 72), "DeepSeek Vision · 合成数据，不作为真实授信依据",
			  fill=(110, 118, 128), font=small_font)
	if noisy:
		rng = random.Random(42)
		for _ in range(5200):
			x, yy = rng.randint(32, width - 32), rng.randint(132, height - 32)
			draw.point((x, yy), fill=(175, 178, 182))
	out.parent.mkdir(parents=True, exist_ok=True)
	img.save(out)
	return out


def _to_bool(value: Any) -> bool:
	if isinstance(value, bool):
		return value
	if isinstance(value, str):
		return value.strip().lower() in {"true", "1", "yes", "是", "有", "已检出", "检出"}
	return bool(value)


def _to_int(value: Any, field_name: str) -> int:
	try:
		return int(float(value))
	except Exception as e:
		raise PerceptionError(f"视觉输出字段 {field_name} 不是整数：{value!r}") from e


def _parse_vision_output(raw: str) -> dict[str, Any]:
	text = (raw or "").strip()
	if not text:
		raise PerceptionError("DeepSeek 视觉模型返回为空")
	try:
		data = json.loads(text, strict=False)
	except Exception:
		try:
			data = json.loads(repair_json(text), strict=False)
		except Exception as e:
			raise PerceptionError(f"DeepSeek 视觉输出不是合法 JSON：{e}") from e
	if not isinstance(data, dict):
		raise PerceptionError("DeepSeek 视觉输出顶层必须是 JSON 对象")
	required = {"doc_type", "pages", "quality", "confidence", "has_seal", "has_signature", "fields"}
	missing = required - set(data)
	if missing:
		raise PerceptionError(f"DeepSeek 视觉输出缺少字段：{sorted(missing)}")
	return data


class DocumentPerceiver:
	def __init__(
			self,
			cfg,
			usage_hook: Callable[[dict[str, Any]], None] | None = None,
			event_cb: Callable[[dict[str, Any]], None] | None = None,
			max_workers: int = 4,
	) -> None:
		self.cfg = cfg
		self.usage_hook = usage_hook
		self.event_cb = event_cb
		self.max_workers = max_workers
		self._event_lock = threading.Lock()
		if not cfg.vlm.model:
			raise PerceptionError("config.yaml 未配置 DeepSeek 视觉模型 vlm.model（应为 deepseek-flash）")
		self.vlm = VLMClient(
			api_key=cfg.vlm_api_key(),
			base_url=cfg.vlm.base_url,
			model=cfg.vlm.model,
			provider=cfg.vlm.provider,
			usage_hook=usage_hook,
		)

	def _emit(self, payload: dict[str, Any]) -> None:
		if self.event_cb is None:
			return
		with self._event_lock:
			try:
				self.event_cb(payload)
			except Exception:
				pass

	@staticmethod
	def _prompt(doc: DocItem) -> str:
		return (
			"你是 DeepSeek 授信档案视觉感知智能体。请阅读这张教学用合成扫描件，逐项抽取真实可见内容，"
			"只输出一个 JSON 对象，不要 Markdown 代码块或解释文字。\n"
			"输出 Schema：\n"
			"{\n"
			'  "doc_type": "材料类型（如 授信申请书/营业执照/近三年财务报表）",\n'
			'  "pages": 1,\n'
			'  "quality": "clear 或 blurry",\n'
			'  "confidence": 0.95,\n'
			'  "has_seal": true,\n'
			'  "has_signature": false,\n'
			'  "expiry_date": "YYYY-MM-DD 或空字符串",\n'
			'  "months": 0,\n'
			'  "fields": [{"name": "业务字段名", "value": "字段值", "confidence": 0.95}]\n'
			"}\n"
			f"当前扫描件文件名：{doc.filename}。\n"
			"规则：\n"
			"1. 页数、影像质量、是否检出印章、是否检出签名必须以页面上的文字/标记为准；"
			"没有写“有/是/已检出”的一律为 false。\n"
			"2. expiry_date 只放“有效期至”的值；months 只放“流水月份数”的整数，没有则为 0。\n"
			"3. fields 抽取页面正文中的业务字段（客户名称、统一社会信用代码、申请金额、申请期限、"
			"营业收入、资产总额、负债总额、保证人、担保能力、逾期记录、流水月份数等），"
			"不要把文件编号、文件名、页数、影像质量、是否检出印章/签名等元数据放进 fields。\n"
			"4. 清晰影像的字段置信度通常不低于 0.90；模糊或难以辨认的影像应如实降低 confidence，"
			"并将 quality 标为 blurry。\n"
			"5. 所有值都用字符串（fields.value、expiry_date），布尔值用 true/false。"
		)

	def _extract_one(self, doc: DocItem, img_path: Path) -> DocItem:
		image = Image.open(img_path)
		last_error: Exception | None = None
		for attempt in range(1, 4):
			prompt = self._prompt(doc)
			if last_error is not None:
				prompt += f"\n上一次输出未通过校验：{last_error}。请严格修正如上字段与类型。"
			raw = self.vlm.chat_with_image_json(image, prompt)
			try:
				data = _parse_vision_output(raw)
				quality = str(data.get("quality", "")).strip().lower()
				if quality not in {"clear", "blurry"}:
					raise PerceptionError(f"quality 必须为 clear/blurry，实际为 {quality!r}")
				fields = []
				for raw_field in data.get("fields") or []:
					if not isinstance(raw_field, dict) or not raw_field.get("name"):
						continue
					fields.append(ExtractedField(
						name=str(raw_field.get("name", "")).strip(),
						value=str(raw_field.get("value", "")).strip(),
						confidence=float(raw_field.get("confidence", 0.5)),
					))
				confidence = float(data.get("confidence", 0.5))
				expiry_date = str(data.get("expiry_date") or "").strip()
				if expiry_date.lower() in {"none", "null", "无", "不适用", "n/a"}:
					expiry_date = ""
				doc.fields = fields
				doc.pages = _to_int(data.get("pages"), "pages")
				doc.quality = quality
				doc.confidence = max(0.0, min(1.0, confidence))
				doc.has_seal = _to_bool(data.get("has_seal"))
				doc.has_signature = _to_bool(data.get("has_signature"))
				doc.expiry_date = expiry_date
				doc.months = _to_int(data.get("months", 0), "months")
				return doc
			except Exception as e:
				last_error = e
				self._emit({"type": "perception_retry", "file_id": doc.file_id,
							"doc_type": doc.doc_type, "attempt": attempt,
							"message": f"视觉抽取校验失败，重试 {attempt}/3：{str(e)[:160]}"})
		raise PerceptionError(
			f"DeepSeek 视觉感知失败：{doc.doc_type}（{doc.filename}），{last_error}")

	def _perceive_doc(self, case_id: str, doc: DocItem, index: int, total: int) -> DocItem:
		doc_dir = ROOT / "data" / "samples" / case_id / "docs"
		text_path = doc_dir / f"{doc.file_id}_{doc.doc_type}.txt"
		if not text_path.exists():
			raise PerceptionError(f"缺少材料正文文件：{text_path}")
		scan_root = SCAN_DIR / case_id
		scan_root.mkdir(parents=True, exist_ok=True)
		work_doc = doc.model_copy(deep=True)
		img_path = render_scan_image(
			text_path.read_text(encoding="utf-8"),
			scan_root / f"{doc.file_id}.png",
			noisy=(doc.quality == "blurry"),
		)
		self._emit({"type": "perception_start", "index": index, "total": total,
					"file_id": doc.file_id, "doc_type": doc.doc_type})
		extracted = self._extract_one(work_doc, img_path)
		self._emit({"type": "perception_done", "index": index, "total": total,
					"file_id": doc.file_id, "doc_type": doc.doc_type,
					"quality": extracted.quality, "confidence": extracted.confidence,
					"fields": len(extracted.fields)})
		return extracted

	def perceive(self, case_id: str) -> CreditCase:
		case_path = ROOT / "data" / "samples" / case_id / "case.json"
		case = CreditCase.model_validate(json.loads(case_path.read_text(encoding="utf-8")))
		docs = [doc.model_copy(deep=True) for doc in case.docs]
		total = len(docs)
		self._emit({"type": "perception_begin", "case_id": case_id, "total": total,
					"model": self.cfg.vlm.model, "message": f"DeepSeek Vision 开始逐份识别 {total} 份材料"})
		results: dict[int, DocItem] = {}
		errors: list[Exception] = []
		with ThreadPoolExecutor(max_workers=max(1, min(self.max_workers, total or 1))) as pool:
			futures = {pool.submit(self._perceive_doc, case_id, doc, i, total): i
					   for i, doc in enumerate(docs)}
			for future in as_completed(futures):
				idx = futures[future]
				try:
					results[idx] = future.result()
				except Exception as e:
					errors.append(e)
		if errors:
			raise PerceptionError(f"DeepSeek 视觉感知失败：{errors[0]}") from errors[0]
		case.docs = [results[i] for i in range(total)]
		self._emit({"type": "perception_complete", "case_id": case_id, "total": total,
					"message": f"DeepSeek Vision 完成 {total} 份材料识别"})
		return case

	@staticmethod
	def evidence_for(doc: DocItem, field_name: str, clause: str = "") -> Evidence:
		"""从材料字段生成证据单元（quote 包含字段值，供程序校验）。"""
		value = next((f.value for f in doc.fields if f.name == field_name), "")
		return Evidence(
			file=doc.filename,
			page=1,
			quote=f"{field_name}：{value}" if value else f"{doc.doc_type}（{doc.filename}）",
			policy_clause=clause,
		)

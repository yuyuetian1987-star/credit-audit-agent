"""记忆机制 — 作业记忆（短期）+ 客户长期记忆（实验8 PreferenceMemory 改造）。

- JobMemory：本次审查消息、工具调用轨迹、证据链，落盘 data/memories/job_<id>.json
- CustomerMemory：按客户号 upsert，保存历次审查结论、补件历史、风险标签；支持 forget
- 制度版本记忆：由制度库 metadata 提供（version / effective_date）
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from inherit.utils.path import get_prj_root

ROOT = get_prj_root()
JOB_DIR = ROOT / "data" / "memories"
CUST_DIR = ROOT / "data" / "memory" / "customers"


class JobMemory:
	"""短期作业记忆：追加式记录，结束后归档。"""

	def __init__(self, job_id: str) -> None:
		self.job_id = job_id
		self.events: list[dict[str, Any]] = []
		JOB_DIR.mkdir(parents=True, exist_ok=True)

	def add(self, event_type: str, content: Any) -> None:
		self.events.append({
			"ts": datetime.now().isoformat(timespec="seconds"),
			"type": event_type,
			"content": content,
		})

	def save(self) -> Path:
		path = JOB_DIR / f"job_{self.job_id}.json"
		path.write_text(json.dumps(
			{"job_id": self.job_id, "events": self.events}, ensure_ascii=False, indent=2
		), encoding="utf-8")
		return path


class CustomerMemory:
	"""客户级长期记忆（只存脱敏客户号与必要业务字段）。"""

	def __init__(self) -> None:
		CUST_DIR.mkdir(parents=True, exist_ok=True)

	@staticmethod
	def _path(cust_no: str) -> Path:
		return CUST_DIR / f"{cust_no}.json"

	def load(self, cust_no: str) -> dict[str, Any]:
		p = self._path(cust_no)
		if not p.exists():
			return {"cust_no": cust_no, "history": [], "risk_tags": [], "last_supplements": [],
					"note": "首次送审，无历史记忆"}
		return json.loads(p.read_text(encoding="utf-8"))

	def upsert(self, cust_no: str, record: dict[str, Any]) -> dict[str, Any]:
		mem = self.load(cust_no)
		mem.setdefault("history", []).append(record)
		mem["updated_at"] = datetime.now().isoformat(timespec="seconds")
		# 合并风险标签与补件历史（去重）
		mem["risk_tags"] = sorted(set(mem.get("risk_tags", [])) | set(record.get("risk_tags", [])))
		mem["last_supplements"] = record.get("supplements", [])
		mem["note"] = (f"历史送审 {len(mem['history'])} 次；"
					   f"最近结论：{record.get('conclusion', '未知')}；"
					   f"上次补件 {len(mem['last_supplements'])} 项")
		self._path(cust_no).write_text(json.dumps(mem, ensure_ascii=False, indent=2), encoding="utf-8")
		return mem

	def forget(self, cust_no: str) -> bool:
		p = self._path(cust_no)
		if p.exists():
			p.unlink()
			return True
		return False

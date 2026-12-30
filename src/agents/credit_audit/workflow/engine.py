"""消融实验能力配置（保留原文件位置，已移除本地规则引擎）。

A/B/C/D 只裁剪工具、一致性、门禁与长期记忆能力；所有启用的智能角色
仍然在线调用 DeepSeek，不存在任何本地规则降级或离线推理路径。
"""

from __future__ import annotations

ABLATION_CAPS: dict[str, dict[str, bool]] = {
	# A 基础对照：不启用工具、一致性核验、门禁与长期记忆
	"A": {"tools": False, "consistency": False, "gate": False, "memory": False},
	# B 工具对照：启用 DeepSeek Function Calling / ReAct 工具，其余关闭
	"B": {"tools": True, "consistency": False, "gate": False, "memory": False},
	# C 协作对照：启用工具、一致性核验与 DeepSeek 复核门禁，无长期记忆
	"C": {"tools": True, "consistency": True, "gate": True, "memory": False},
	# D 完整系统：全部能力启用
	"D": {"tools": True, "consistency": True, "gate": True, "memory": True},
}


def capabilities_for(ablation: str) -> dict[str, bool]:
	return dict(ABLATION_CAPS.get(ablation, ABLATION_CAPS["D"]))

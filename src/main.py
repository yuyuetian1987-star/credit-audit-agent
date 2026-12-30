"""结课实验：授信档案"智审员" —— CLI 入口（全部智能体基于 DeepSeek）。

  python src/main.py samples                      # 生成 7 套模拟档案 + gold 标注
  python src/main.py run --case S02               # 单样本 DeepSeek 端到端审查
  python src/main.py batch                        # 7 个样本批量运行并评测
  python src/main.py ablate                       # A/B/C/D × 7 样本消融实验
  python src/main.py evaluate                     # 生成 DeepSeek 评测报告
  python src/main.py forget --cust-no C001        # 删除客户长期记忆
  python src/main.py web --port 8765              # 启动可视化工作台
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from config import Config
from inherit.utils.path import get_prj_root

ROOT = get_prj_root()
SAMPLE_IDS = [f"S{i:02d}" for i in range(1, 8)]

for _stream in (sys.stdout, sys.stderr):
	try:
		_stream.reconfigure(encoding="utf-8", errors="replace")
	except Exception:
		pass


def ensure_config() -> Config:
	cfg_path = ROOT / "config.yaml"
	if not cfg_path.exists():
		shutil.copy(ROOT / "config.yaml.example", cfg_path)
		print(f"✅ 已生成 {cfg_path}，请在 .env 中配置 DEEPSEEK_API_KEY")
	return Config.from_yaml(cfg_path)


def run_one(case_id: str, cfg: Config, ablation: str = "D", **kwargs):
	from agents.credit_audit.service import run_audit
	from agents.credit_audit.workflow.state import WorkflowState

	ctx = run_audit(case_id, cfg, ablation=ablation, **kwargs)
	report = ctx.get_stage_output(WorkflowState.REPORT)
	if report:
		print(f"\n📄 结论：{report.get('conclusion')} ｜ 补正项 {len(report.get('checklist', []))} ｜ "
			  f"依据条款 {report.get('used_clause_nos', [])}")
	if ctx.current_state == WorkflowState.FAILED:
		raise RuntimeError("审查工作流失败，请查看上方 DeepSeek 调用错误与输出目录。")
	return ctx


def create_parser() -> argparse.ArgumentParser:
	p = argparse.ArgumentParser(description="授信档案智审数字员工（DeepSeek 多智能体 · 教学演示）",
							   formatter_class=argparse.RawDescriptionHelpFormatter)
	sub = p.add_subparsers(dest="cmd", required=True)

	sub.add_parser("samples", help="生成模拟档案与 gold 标注")

	s = sub.add_parser("run", help="运行单个样本（DeepSeek 视觉感知 + 多智能体审查）")
	s.add_argument("--case", required=True, choices=SAMPLE_IDS)
	s.add_argument("--ablation", choices=list("ABCD"), default="D")

	s = sub.add_parser("batch", help="批量运行 7 个样本并刷新评测")
	s.add_argument("--ablation", choices=list("ABCD"), default="D")

	sub.add_parser("ablate", help="A/B/C/D 四组消融实验（全部调用 DeepSeek）")

	sub.add_parser("evaluate", help="生成 DeepSeek 评测报告")

	s = sub.add_parser("forget", help="删除指定客户长期记忆")
	s.add_argument("--cust-no", required=True)

	s = sub.add_parser("web", help="启动 DeepSeek 审查可视化工作台")
	s.add_argument("--host", default="127.0.0.1")
	s.add_argument("--port", type=int, default=8765)
	return p


def main() -> None:
	args = create_parser().parse_args()
	cfg = ensure_config()

	if args.cmd == "samples":
		from agents.credit_audit.tools.make_samples import main as gen
		gen()
		return

	if args.cmd == "forget":
		from agents.credit_audit.memory import CustomerMemory
		ok = CustomerMemory().forget(args.cust_no)
		print(f"{'✅ 已删除' if ok else '⚠️ 未找到'} 客户记忆：{args.cust_no}")
		return

	if args.cmd == "web":
		import uvicorn
		print(f"🚀 DeepSeek 授信档案智审工作台：http://{args.host}:{args.port}")
		uvicorn.run("web.app:app", host=args.host, port=args.port, reload=False)
		return

	if args.cmd == "evaluate":
		from agents.credit_audit.evaluation.evaluator import Evaluator
		r = Evaluator().evaluate()
		print(f"✅ 评测完成：{len(r['cases'])} 条 DeepSeek 运行记录，"
			  f"覆盖 {len(r['ablation_summary'])} 个消融组")
		for ab, s in r["ablation_summary"].items():
			print(f"  {ab} 组：证据完整率 {s['证据完整率']} ｜ 条款召回 {s['条款引用_recall']} ｜ "
				  f"矛盾召回 {s['矛盾对_recall']} ｜ 结论准确率 {s['结论准确率']}")
		print(f"报告：{ROOT / 'evaluations' / 'evaluation_report.md'}")
		return

	if args.cmd == "run":
		run_one(args.case, cfg, args.ablation)
		return

	if args.cmd == "batch":
		for cid in SAMPLE_IDS:
			run_one(cid, cfg, args.ablation)
		from agents.credit_audit.evaluation.evaluator import Evaluator
		Evaluator().evaluate()
		return

	if args.cmd == "ablate":
		for ab in "ABCD":
			for cid in SAMPLE_IDS:
				run_one(cid, cfg, ab)
		from agents.credit_audit.evaluation.evaluator import Evaluator
		Evaluator().evaluate()
		return


if __name__ == "__main__":
	try:
		main()
	except KeyboardInterrupt:
		print("\n[中断] 用户终止执行")
		sys.exit(1)
	except Exception as exc:
		print(f"\n[失败] {exc}")
		sys.exit(1)

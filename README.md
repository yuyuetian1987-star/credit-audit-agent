# 授信档案"智审员" —— 全部基于 DeepSeek 的授信材料智能审查系统

> 教学演示项目。全部样本为合成脱敏数据，制度条款为教学用示例摘录，不接入任何行内真实系统，不构成授信决策依据。
>
> 本版本已将原先的规则引擎 /**规划、材料核验、一致性核验、制度合规、风险分析、报告撰写、复核门禁与扫描件感知全部由 DeepSeek 在线完成**。模型不可用或调用失败时直接失败，不降级到本地规则。

---

## 1. 快速开始

环境：Python 3.10+（已验证 3.14）。

```bash
pip install -r requirements.txt

# 1) 配置 DeepSeek 密钥（写入项目根目录 .env，该文件已加入 .gitignore）
#    Windows PowerShell: Copy-Item .env.example .env
#    macOS / Linux:      cp .env.example .env
#    然后在 .env 中填写 DEEPSEEK_API_KEY=sk-...

# 2) 生成模拟档案与 gold 标注
python src/main.py samples

# 3) 单样本端到端审查（DeepSeek Vision + 8 阶段多智能体）
python src/main.py run --case S02

# 4) 7 个样本批量运行并刷新评测
python src/main.py batch

# 5) A/B/C/D 四组能力裁剪消融实验（全部调用 DeepSeek）
python src/main.py ablate

# 6) 只刷新评测报告
python src/main.py evaluate

# 7) 启动可视化工作台
python src/main.py web --port 8765
#    浏览器打开 http://127.0.0.1:8765

# 8) 删除客户长期记忆
python src/main.py forget --cust-no C001
```

> 若使用 venv 或 IDE 运行，请确认上述命令在项目根目录执行。
> 首次运行若 `config.yaml` 不存在，会从 `config.yaml.example` 自动生成。

### DeepSeek 模型配置

默认配置（`config.yaml`）：

| 能力 | 模型 | 说明 |
| --- | --- | --- |
| 文本推理 / 工具调用 / 报告 | `deepseek-flash` | 支持 JSON 输出、Function Calling，速度适合完整多智能体流程 |
| 扫描件视觉理解 | `deepseek-flash` | 支持图像输入；用于逐份扫描件抽取与质量判断 |

- 两个模型均来自 DeepSeek，统一通过 `https://api.deepseek.com` 访问。
- 如需更强文本推理，可将 `llm.model` 改为 `deepseek-v4-pro`（该模型不支持图像输入，`vlm.model` 仍保留 `deepseek-flash`）。
- 密钥在 `.env` 中设置 `DEEPSEEK_API_KEY`；`config.yaml` 中的 `api_key_env` 指向该环境变量。
- 如果 DeepSeek 未配置或调用失败，CLI 以非零状态退出，Web 启动按钮禁用/任务标记失败；**不存在 offline、本地规则或模拟模型降级路径**。

---

## 2. 可视化工作台

启动命令：

```bash
python src/main.py web --port 8765
```

浏览器访问 `http://127.0.0.1:8765`（默认仅监听本机）。

![DeepSeek 授信审查总览](docs/screenshots/overview.png)

工作台提供：

- **样本侧栏**：7 套合成档案、贷款/担保/客户类型、最近审查结论与运行状态。
- **DeepSeek 引擎状态**：推理模型、视觉模型与 API Key 就绪状态；未配置时禁用启动并给出配置提示。
- **8 阶段流水线**：受理与感知 → 材料核验 → 一致性核验 → 制度合规 → 风险分析 → 报告撰写 → 复核门禁 → 行动交付；实时显示运行阶段、耗时、摘要与门禁退回。
- **实时任务进度**：后台线程执行，页面轮询任务状态；按钮自动切换为“DeepSeek 审查中”，完成后自动刷新样本、评测与结果。
- **扫描件预览**：点击材料的“查看扫描件”即可查看送入 DeepSeek Vision 的合成扫描件（仅本机服务提供）。
- **结果视图**：
  - 审查总览：结论、意见书 Markdown、证据完整率、风险标签、命中条款、客户记忆；
  - 问题与证据：按严重度筛选 findings，逐条展示原文、页码、引文与条款原文；
  - 制度检索：ReAct 轨迹、已命中条款、候选条款及检索分数；
  - 财务与风险：Python 工具计算的指标、阈值标记与风险标签；
  - 工作流轨迹：阶段时间线、退回记录、模型/工具调用、Token 用量、实时事件流；
  - 交付产物：意见书、补正清单、上报包、结构化结果与工作流摘要下载，8 项产物校验；
  - 评测看板：DeepSeek 运行记录的消融指标与 gold 对比。
- **实验组选择**：默认 `D · 完整系统`，可切换 A/B/C 能力裁剪组做对照。

更多界面截图见 [`docs/screenshots/`](docs/screenshots/)：问题证据、制度检索、财务风险、评测看板与移动端适配。

### Web API 摘要

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 服务与 DeepSeek 配置状态 |
| GET | `/api/overview` | 样本、最近结论、活跃任务与引擎配置 |
| GET | `/api/cases/{case_id}` | 样本档案、识读后的材料、最近运行与客户记忆 |
| POST | `/api/runs` | 启动一次审查 `{ "case_id": "S02", "ablation": "D" }` |
| GET | `/api/runs/{run_id}` | 实时阶段、事件、耗时与结果 |
| GET | `/api/evaluations` | 刷新并返回 DeepSeek 评测报告 |
| GET | `/api/cases/{case_id}/scans/{file_id}` | 查看 DeepSeek Vision 输入扫描件 |
| GET | `/api/cases/{case_id}/artifacts/{name}` | 下载交付产物 |

交互式接口文档：`http://127.0.0.1:8765/docs`。

---

## 3. 全部由 DeepSeek 驱动的智能体链路

```text
data/samples/*.txt ──渲染扫描件──▶ DeepSeek Vision（逐份感知）
                                         │
                                         ▼
Planner（审查规划）→ Material（材料核验）→ Consistency（一致性核验）
                                         │
                                         ▼
Policy（ReAct 条款检索）→ Risk（ReAct 财务工具 + 风险分级）
                                         │
                                         ▼
Report（报告撰稿）→ Gate（DeepSeek 复核 + fail-closed 护栏）
                                         │
                                         ▼
Delivery（确定性工具：导出 / 台账 / 上报包 / 8 项校验）
```

| 阶段 / 角色 | DeepSeek 职责 | 代码位置 |
| --- | --- | --- |
| 感知 `DocumentPerceiver` | 扫描件逐份图像理解：材料类型、页数、质量、签章/签名、有效期、流水月份、业务字段 | `src/agents/credit_audit/perception.py` |
| Planner | 按贷款品种/担保/客户类型分解 8 阶段任务与核查重点 | `role_defs.py` + `prompts/.../planner/` |
| Material | 对照上报清单核验齐全性、页数、签章、有效期、流水月份与影像质量 | `prompts/.../material/` |
| Consistency | 跨材料字段一致性核对并生成双证据矛盾项 | `prompts/.../consistency/` |
| Policy | ReAct/Function Calling 检索条款、核对规则并输出合规 findings | `react_policy.py` + `prompts/.../policy/` |
| Risk | 调用 Python 财务工具，再依据规范标签识别与分级风险 | `react_policy.py` + `prompts/.../risk/` |
| Report | 汇总上游生成意见书、补正清单、命中条款与台账行 | `prompts/.../report/` |
| Gate | 对证据链、条款、闭环与报告一致性给出独立复核决定；外层程序做 fail-closed 纠正 | `workflow/gate.py` + `prompts/.../gate/` |
| Delivery | 确定性执行导出、台账、打包与产物校验（非智能判断） | `delivery.py` |

**安全与防幻觉机制**（属于工具与门禁，不属于规则引擎替代）：

- 每条 finding 必须携带 `file/page/quote`；门禁检查空证据、空引文。
- 条款号与条款原文从本地教学制度库读取并由门禁逐字校验；模型不得编造。
- 财务指标仅来自 `calc_financial_indicators` Python 工具返回值；模型不得心算。
- 低置信度/模糊扫描件进入人工核对，报告结论降级为“转人工”。
- Gate 采用 **DeepSeek 门禁智能体 + fail-closed 程序护栏**：存在客观问题或证据缺口时，模型输出 `approve` 也会被程序纠正为 `reject` 或 `manual`。
- 所有启用的模型调用失败时直接抛错并终止，不会静默降级。

---

## 4. 与课程代码的复用映射

| 课程源码 | 本项目复用/改造 | 落点 |
| --- | --- | --- |
| 作业4 `agents/write_studio/base.py` | `BaseRoleAgent` 模板方法（Jinja2 → DeepSeek `chat_with_json` → Pydantic 校验 + 错误反馈重试） | `src/agents/credit_audit/base.py` |
| 作业4 `workflow/state.py` | `WorkflowState` 枚举改为 `intake→material→consistency→policy→risk→report→gate→deliver` | `workflow/state.py` |
| 作业4 `workflow/gate.py` | 改造为 **DeepSeek 门禁 + fail-closed 护栏** | `workflow/gate.py` |
| 作业4 `workflow/orchestrator.py` | 状态机循环、退回重做、中间产物落盘、实时事件、执行摘要 | `workflow/orchestrator.py` |
| 作业4 `workflow/context.py` | `WorkflowContext` 通用 `stage_outputs`、history/retry、LLM 用量与耗时 | `workflow/context.py` |
| 作业4 `researcher.py` | 多轮 Function Calling 改造为制度条款 ReAct 闭环 | `react_policy.py` |
| 作业4 `inherit/llm/client.py`、`tool_client.py`、`tool_registry.py` | 统一 DeepSeek 客户端（usage hook）+ ToolLLMClient + ToolRegistry | `src/inherit/llm/` |
| 作业4 `inherit/prompt/prompt_manager.py`、`utils/model_render.py` | 原样复用，Schema 自动注入 system 提示词 | `src/inherit/` |
| 作业3/实验12 `inherit/vlm/client.py` | 改造为 DeepSeek 视觉客户端（Chat Completions 图像输入、JSON 模式） | `src/inherit/vlm/client.py` |
| 作业5 长期记忆 | `CustomerMemory` 客户级 upsert / forget；`JobMemory` 作业记忆 | `memory.py` |
| 实验8 Verifier 三级严重度 | `Finding.severity` critical/major/minor/info + 门禁反馈重审 | `models/contracts.py`、`workflow/gate.py` |
| 实验15 双层评估 | gold 业务指标 + A/B/C/D 能力裁剪统计 | `evaluation/evaluator.py` |

---

## 5. 目录结构

```text
credit-audit-agent/
├── config.yaml(.example)          # DeepSeek 文本/视觉、运行参数与门禁阈值
├── .env.example                   # DEEPSEEK_API_KEY 模板（.env 不纳入版本控制）
├── requirements.txt               # openai / pydantic / jinja2 / fastapi / uvicorn 等
├── data/
│   ├── doc_checklist.yaml         # 上报规范（品种×担保×客户类型）
│   ├── policies/credit_policies.json  # 脱敏制度条款库（9 条，含可判定 rule）
│   ├── samples/S01..S07/          # 7 套模拟档案 case.json + docs/*.txt
│   ├── samples/gold_annotation.json
│   ├── memories/                  # 作业记忆（运行生成）
│   └── memory/customers/          # 客户长期记忆（运行生成）
├── prompts/agents/credit_audit/<role>/{system,task}.j2   # 7 角色提示词（含 gate）
├── src/
│   ├── config.py / main.py        # 配置与 CLI（含 web 子命令）
│   ├── inherit/                   # DeepSeek 客户端、工具注册、Prompt 与渲染工具
│   ├── web/
│   │   ├── app.py                 # FastAPI 后端：任务队列、实时进度、文件下载、评测
│   │   └── static/{index.html,styles.css,app.js}  # 无构建依赖的单页工作台
│   └── agents/credit_audit/
│       ├── base.py / role_defs.py # 角色基类 + 7 角色定义
│       ├── models/contracts.py    # 全链路 Pydantic 契约与输出约束
│       ├── perception.py          # DeepSeek Vision 逐份材料感知
│       ├── react_policy.py        # DeepSeek ReAct / Function Calling 工具循环
│       ├── memory.py              # 作业记忆 + 客户长期记忆
│       ├── tools/business_tools.py # 10 个业务工具（ToolRegistry）
│       ├── tools/make_samples.py  # 模拟样本与扫描件正文生成器
│       ├── service.py             # CLI 与 Web 共用的端到端服务门面
│       ├── workflow/{state,context,gate,engine,orchestrator}.py
│       │                          # engine.py 现仅保留 A/B/C/D 能力裁剪开关
│       ├── delivery.py            # 报告/台账/ZIP + 8 项产物校验
│       └── evaluation/evaluator.py
├── docs/screenshots/              # 工作台界面截图
├── output/<case_id>/              # 意见书、补正清单、台账、上报包、阶段产物、扫描件
└── evaluations/                   # evaluation_report.json / .md
```

---

## 6. 消融实验与评测

`python src/main.py ablate` 会按 A/B/C/D 四组 × 7 样本运行并写入 `evaluations/`：

| 组别 | 能力裁剪（其余智能角色仍为 DeepSeek） |
| --- | --- |
| A 基础对照 | 不启用工具、一致性核验、门禁、客户长期记忆 |
| B 工具对照 | 启用 DeepSeek Function Calling / ReAct 工具；不启用一致性、门禁、长期记忆 |
| C 协作对照 | 启用工具、一致性核验、DeepSeek 门禁；无长期记忆 |
| D 完整系统 | 全部启用（默认，Web 与 CLI 默认值） |

### 当前实测（2026-12-30，`engine=deepseek`，`deepseek-flash`）

`python src/main.py batch --ablation D` 的 7 个样本全部命中 gold：缺失项、条款引用、矛盾对、风险标签与结论准确率均为 1.0，证据完整率 1.0；平均耗时约 60 秒/样本，无门禁退回；客户记忆复用率 1.0。

| 组别 | 样本数 | 条款召回 | 矛盾召回 | 风险召回 | 证据完整率 | 结论准确率 | 平均耗时 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D 完整系统 | 7 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 60.38 s |

> 完整表格与逐样本明细见 [`evaluations/evaluation_report.md`](evaluations/evaluation_report.md)。当前仓库默认只预跑了 D 组；执行 `ablate` 后会补齐 A/B/C 组对比。

---

## 7. 关键机制说明

- **无本地 offline 模式**：CLI 不再接受 `--mode offline`，Web 不提供切换开关；旧 `RuleEngine` 与 `offline_trace` 已删除。`engine.py` 只剩能力裁剪配置。
- **确定性工具不是降级 AI**：`search_policy`、`get_policy_rule`、`calc_financial_indicators` 等是 DeepSeek 通过 Function Calling 调用的工具，或编排器为门禁做的程序化校验；它们不产生替代模型的业务判断。
- **DeepSeek Vision 感知失败即失败**：不会回退到 `case.json` 中预置字段。
- **Pydantic 校验 + 错误反馈**：角色输出不符合契约时，把错误反馈给 DeepSeek 重新生成（最多 3 次）；仍失败则工作流失败。
- **门禁退回重做**：报告缺少阻塞项、条款不一致或结论矛盾时，DeepSeek Gate 会退回 REPORT；重试耗尽转人工。
- **客户记忆**：`CustomerMemory` 将每次结论、补件与风险标签写入 `data/memory/customers/<cust_no>.json`；`forget` 可删除。
- **历史运行隔离**：评测只统计 `engine=deepseek` 的工作流；旧 offline 产物不会被计入或展示。

---

## 8. 教学边界

- 全部客户、金额、征信、担保与流水均为合成数据。
- 制度库为教学用摘录，规则阈值仅用于演示。
- 工作台只做预审提效，不替代审批人；低置信度材料与重大风险一律转人工。
- 本机密钥仅保存在被 `.gitignore` 忽略的 `.env` 中，请勿提交或分享。

**8 项课程技术**：提示词工程、记忆机制、工具调用、ReAct、任务规划与分解、多模态视觉理解、多智能体协作、混合智能（Python 确定性计算）。

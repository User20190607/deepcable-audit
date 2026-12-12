# V31 Skill Optimization Framework (SOF-1.0)
状态：设计冻结候选（Design Freeze Candidate）
版本：1.0.0
日期：2026-12-02
基线：V30.1（只读控制组）
目标分支：`v31/sof-1.0-design`
架构基线：`v31/architecture-freeze-0.1`

## 1. 目标与非目标

### 1.1 目标
建立可测量、可回滚、可复现的 Skill 优化闭环，在不改变业务规则和验收标准的前提下，降低提示词与输出成本、减少无效 Agent 轮次和工具错误，并保持准确率。

核心表示：
`S = (I, T)`
- `I`：指令层，存放 SKILL.md 中的工作流、决策条件、边界、工具调用签名和异常处理。
- `T`：工具层，存放工作区可执行的确定性 Python 实现；函数体不注入系统提示词，只暴露短调用契约。

注册库/标准证据/授权记录/Golden Dataset 是独立数据资产，不等同于 I 或 T，也不能被优化器随意改写。

V31 燃烧特性前缀映射注册库：`registries/v31/combustion_prefix_mapping_registry.v1.json`（CPM Registry v1.1.1）。注册库记录用户授权的精确前缀别名、适用范围、禁止的子串替换、映射追踪字段和 Gate Policy。优化器只读；新增/变更映射必须经过人工授权并更新回归用例。前缀别名规范化不等于产品标准符合性认证，也不得据此推断阻燃试验等级。 已新增全局规则 CPM-007：精确型号族 `ZR-YJV → ZC-YJV`，优先级高于通用 `ZR → Z`（CPM-002）；仅替换完整前缀 `ZR-YJV`，保留电压、芯数、截面、数量、单位和备注，不得扩大到其他 ZR 产品族。

### 1.1A Legacy Combustion Prefix Conversion Registry

V31 旧体系前缀转换使用 `registries/v31/combustion_prefix_mapping_registry.v1.json`，当前版本 1.1.0。

已确认的企业清单转换：
- 无明确 A/B/C 等级的独立前缀 `ZR-` → `ZC-`。
- 明确等级：`ZRA-` → `ZA-`、`ZRB-` → `ZB-`、`ZRC-` → `ZC-`；不得丢失等级信息。
- 独立前缀 `NH-` → `N-`。
- 已授权的精确组合/产品族规则继续有效：`ZANH-` → `ZAN-`、`ZRN-` → `ZCN-`、`ZR-BYJ` → `WDZ-BYJ`、`ZR-BV` → `ZC-BV`、`ZR-BVR` → `ZC-BVR`、`ZR-YJV` → `ZC-YJV`。

执行顺序：完整复合前缀及产品族精确匹配优先；其次匹配明确 A/B/C 等级；最后才允许独立、无等级的 ZR 转 ZC。NH 仅对独立前缀执行，不能从 ZRNH、ZANH、ZRN、WDZN 等复合前缀中截取替换。禁止子串替换和未授权的多级递归。

这些是用户授权的企业清单标准化规则，不自动证明旧公安行业标准与现行国家标准在试验方法、性能等级或产品认证上技术等效。历史标准等效性必须有标准原文或认证文件支持；不把公安行业等级 I/II/III/IV 自动转换为国家标准等级。

## 1.2 非目标
- 不修改、不覆盖 V30.1 基线代码、规则或入口。
- 不允许优化器创造、删除、扩大或缩小用户已授权的业务映射。
- 不以提示词更短作为正确性证据。
- 不把模型推测、企业产品惯例或未经证实的资料写成国家标准强制要求。
- 不在设计阶段宣称准确率、Token、延迟或成本已有改善；必须实测。

## 2. 设计原则

1. Accuracy-first：先修复失败轨迹得到高可靠 Anchor，再做压缩。
2. Code-first：解析、计算、聚合、格式化、规则查表等确定性逻辑进入 Python。
3. Separation of concerns：指令、工具、注册库、测试数据、授权数据分离。
4. Immutable evaluation：优化器不能编辑评估集、评分器或验收门槛。
5. Human authorization：涉及业务语义、型号映射、标准解释或授权范围变化时，必须由授权人员裁定。
6. Reproducibility：每次运行记录 Skill、工具、注册库、模型、提示模板、数据集和评估器版本。
7. Reversible changes：每个候选变更可单独审查、比较和回滚。

## 3. 两阶段优化算法

### Phase 1 — Discover Anchor Skill（REPAIR）
输入：种子 Skill、冻结 Golden/Validation 集、失败轨迹 mini-batch。
目标：修复失败，不施加 Token 惩罚。
接受条件：候选版本在固定验证集上的主指标严格优于当前 Anchor，且硬门禁无回归。
输出：Anchor Skill（S_acc）、Anchor 指标 A*、完整运行清单和变更记录。
停止条件：连续 N 个 mini-batch 无可验证提升，或达到预设预算/人工停止条件。N 与预算由实验配置固定，不由模型临时决定。

### Phase 2 — Accuracy-Guarded Pruning（PRUNE）
从 S_acc warm-start。默认准确率底线：
`A(candidate) >= 0.90 * A*`
并要求提示词 Token 至少下降 5%，或在准确率不下降时实现其他指标的 Pareto 改进。
任何硬门禁（授权规则、关键字段、数量守恒、格式契约、严重错误）失败均拒绝候选，即使平均准确率达标。
压缩对象：重复指令、冗余解释、无效轮次、可迁移到确定性工具的逻辑。
不得压缩：安全边界、人工授权、证据等级、HOLD 条件、关键校验、输出契约。
输出：Pruned Skill、指标对比、差异报告和可回滚补丁。

## 4. 总体组件

| 组件 | 职责 | 可写对象 |
|---|---|---|
| Anchor Skill Manager | 保存 S0、S_acc、版本和哈希 | Skill 版本元数据 |
| Trace Collector | 采集输入摘要、步骤、工具调用、失败与结果 | 轨迹存储 |
| Failure Classifier | 将失败归类为指令、工具、知识、证据、数据或模型行为 | 失败标签；需审计 |
| Repair Optimizer | 基于失败轨迹提出最小修复补丁 | 候选 I/T；不可写评估资产 |
| Pruning Optimizer | 提出指令精简、工具卸载和轮次减少方案 | 候选 I/T；不可写评估资产 |
| Deterministic Tool Runtime | 执行 Python 工具 | 运行产物 |
| Independent Regression Auditor | 独立运行固定测试、检查反向约束与规则覆盖 | 只读评估 |
| Model Adaptation Evaluator | 换模型后重新评估并执行 Phase 2 | 模型配置和候选 Skill |
| Gatekeeper | 汇总硬门禁、指标与人工授权状态 | 发布判定 |
| Registry & Evidence Store | 保存规则、标准证据、授权和来源 | 仅经授权变更 |

## 5. 数据模型

所有对象均需 schema_version、created_at、producer、content_hash。

### 5.1 SkillManifest
- skill_id
- skill_version
- instruction_path
- instruction_hash
- tools_manifest_path
- tools_hash
- registry_version
- golden_dataset_version
- evaluator_version
- base_model_id
- parent_skill_version
- phase（seed/repair/anchor/prune/adapted）
- status（candidate/accepted/rejected/frozen）

### 5.2 ExecutionTrace
- trace_id、task_id、timestamp
- model_id、model_parameters
- skill_version、tools_hash、registry_version
- input_fingerprint（敏感原文默认不落盘）
- steps[]：step_id、role、action、tool_name、tool_version、input_hash、output_hash、latency_ms、token_usage
- outcome：success/failure/hold
- error_codes[]
- expected_result_ref（仅引用，不复制测试答案）
- human_feedback_ref
- privacy_class、retention_policy

### 5.3 FailureCase
- case_id、source_trace_id
- failure_family：instruction/tool/registry/evidence/model/data/format
- severity：P0/P1/P2/P3
- reproducible
- minimal_reproduction
- expected_behavior_ref
- root_cause_status：confirmed/hypothesis/unknown
- regression_case_ref
- adjudication_ref

### 5.4 OptimizationCandidate
- candidate_id、parent_skill_version
- phase：repair/prune/adapt
- hypothesis
- patch_set[]：file、operation、diff、reason
- expected_token_delta
- expected_turn_delta
- protected_invariants[]
- evaluation_run_ref
- status：proposed/accepted/rejected

### 5.5 EvaluationRun
- run_id、dataset_version、split（train/validation/test）
- evaluator_version、model_id、skill_version、tools_hash
- per_case_results[]
- exact_match、field_accuracy、critical_error_rate、regression_pass_rate
- prompt_tokens、output_tokens、tool_tokens、total_tokens
- turns、tool_error_rate、latency_ms
- hard_gate_results[]
- reproducibility_manifest

### 5.6 AuthorizationRecord
- authorization_id、decision、scope、source_user_decision
- effective_version、created_at
- immutable=true
授权范围不得由 Repair/Pruning Optimizer 自动修改。

## 6. 工具接口契约

所有工具采用显式输入/输出 schema，禁止依赖隐式全局状态；工具必须确定性、可单测、可版本化。

建议统一接口：
```python
def run(input: dict, context: ToolContext) -> ToolResult:
    """
    ToolResult = {
      "status": "ok" | "warning" | "hold" | "error",
      "data": {...},
      "issues": [{"code": str, "severity": str, "message": str,
                  "evidence_refs": [str]}],
      "provenance": {"tool_version": str, "ruleset_version": str}
    }
    """
```

首批工具边界：
- trace_store.append(trace_event) / query(filters)
- failure_classifier.classify(trace_ref)（只建议分类，不能自行裁定授权）
- skill_patch.propose(diff)（只生成候选补丁）
- evaluator.run(dataset_ref, skill_ref, model_ref)
- auditor.audit(evaluation_ref, invariants_ref)
- gatekeeper.decide(evaluation_ref, audit_ref, authorization_refs)
- token_counter.count(messages, tokenizer_id)
- tool_contract.check(tool_manifest, test_results)

工具异常必须返回结构化错误码；不得静默吞错。工具输出需有大小上限和截断标记，禁止悄悄截断业务结果。

## 7. 输出 Token 与执行轮次预算

- 为每类任务配置 max_output_tokens、max_turns、max_tool_calls、wall_clock_timeout。
- 预算是执行控制，不是内容正确性指标。
- 到达预算时返回结构化 partial/blocked 状态，说明未完成部分；不得截断 TSV 行、型号、数量、审计报告或必需字段。
- 任务完成前先检查输出契约；若无法完整交付，分批输出或明确阻塞原因。
- 默认目标轮次可设为 2–3 轮，但不得为满足轮次目标跳过专家核验、独立审计或人工授权。
- 记录预算使用率与超限原因；不得把失败任务计为成功。

## 8. 换基座模型（Phase 2 重剪枝）

模型变更触发 Model Adaptation：
1. 固定 Anchor Skill、注册库、授权记录、Golden Dataset 和评估器。
2. 记录旧/新 model_id、版本、参数和 tokenizer。
3. 先运行未经剪枝的 Anchor，建立新模型基线。
4. 只允许在新模型上执行 Phase 2 PRUNE；必要时提出适配补丁，但不得改业务规则。
5. 通过同一硬门禁和准确率保护线后才接受。
6. 保存 model-specific adapted Skill；原 Anchor 和其他模型版本不覆盖。
7. 模型更新后重复此流程。

## 8A. Mandatory Registry Execution Gate（P0，强制注册表执行门禁）

凡任务识别出附加导体结构（例如 3+1、3+2、4+1），在工程规格判断和最终 TSV 发布前，必须执行本门禁。

强制依赖：
- `Auxiliary Core Sizing Registry`：按结构、相线标称截面和附加芯组合查询。
- `Conductor Nominal Size Registry`：核验所有涉及的标称截面。

执行契约：
1. Parser 必须显式输出 `has_auxiliary_cores`；不得依赖自然语言推测或由后续步骤补猜。
2. Runtime 必须加载真实注册表内容，并记录注册表名称、版本、内容哈希和查询键。
3. 对每张必需注册表实际执行确定性 lookup；模型声称“已查表”不构成证据。
4. 每次 lookup 必须记录 `lookup_performed=true`、`match_result`、`matched_rule_id`（MATCH 时必填）、注册表版本/哈希及查询键。
5. 任一注册表未加载、未查询、无版本/哈希、无匹配规则、结果冲突或返回错误，Gate 状态必须为 BLOCK/HOLD。
6. 注册表匹配只证明与已登记的常见规格/标称截面规则匹配，不等于国家标准符合性认证；N、PE、PEN 的功能与工程条件仍须独立审核。
7. Gatekeeper 必须验证执行证据与输入结构、输出规格一致；缺少证据时，即使输出碰巧正确也判 P0 FAIL。
8. Optimizer 无权修改注册表、匹配结果、必需查询列表或本门禁策略。

确定性接口实现：`tools/v31/registry_execution_gate.py`。
V31 继承注册表清单：`registries/v31/inherited_registry_manifest.v1.json`，指向 V30.1 的两份规范数据文件，不复制、不重建。
实际加载器：`tools/v31/inherited_registry_loader.py`；实际执行入口：`tools/v31/registry_runtime.py::run_auxiliary_registry_gate`。该入口先校验 Git blob SHA、registry_id、version，再对本批所有 3+1/3+2/4+1 型号执行两张表的 Decimal lookup，生成绑定 execution_id/input_fingerprint 的证据，最后调用 Mandatory Registry Execution Gate。
当前规范路径已在 V31 分支验证存在；缺失文件、哈希变化或版本不符均失败关闭。
P0 回归测试：`tests/v31/test_registry_execution_gate.py`。
注意：此门禁不包含或伪造注册表数据；真实注册表未加载时必须失败关闭。
实施状态（2026-12-03）：确定性门禁模块及单元测试已提交到设计分支；尚未接入未实现的 V31 运行时流水线。当前分支下未能定位到两张真实注册表数据文件，因此运行时集成前必须恢复/登记真实注册表资产及版本哈希。此阶段不得宣称端到端门禁已部署。

## 9. 独立审计与发布门禁

硬门禁（任一失败即拒绝）：
- Golden 测试集不可被优化过程修改，测试答案不可泄漏到优化器。
- 授权规则及适用范围无变化。
- 关键型号字段、电压等级、芯数/截面、数量、单位和备注输出契约完整。
- 数量守恒及 Decimal 精度校验通过。
- 所有 P0/P1 回归案例通过。
- 无未授权自动映射；未知证据按 HOLD/既定状态处理。
- 工具合同、异常处理和确定性测试通过。
- 反向审计可追溯原始输入和每次变换。

软指标：
- Accuracy、field-level accuracy
- Regression pass rate、rule coverage
- Prompt/output/tool/total tokens
- Agent turns、tool error rate、latency
- 人工介入率（需区分合理 HOLD 与错误 HOLD）

Phase 2 默认门槛：准确率不低于 0.90A*，且 Prompt Tokens 降低至少 5%，或满足预先声明的 Pareto 改进。A* 为 Anchor 在同一固定验证集、同一评估器上的得分。不得用不同数据集或不同评分口径计算相对值。

## 10. Golden / Validation / Test 数据隔离

- Golden：已裁定、可作为长期正确性基准的真实案例；只读、版本化。
- Validation：用于 Repair/Prune 选择候选；优化器可观察评分和允许的失败摘要，但不得读取隐藏答案细节。
- Test：最终独立验收，优化器不可访问标签或用于调参。
- HOLD/待裁定案例不得计入准确率分母；应单独报告覆盖率、HOLD 率及待裁定数量。
- 新案例进入 Golden 前必须有证据、人工裁定、来源和预期输出。
- 按产品族、规则族、复杂度和时间批次分层，避免同一来源的近重复数据跨集合泄漏。

## 11. 实验协议

每个实验必须固定：
- 数据集及哈希
- Skill 与工具版本及哈希
- 注册库和授权版本
- 模型及参数
- tokenizer
- evaluator 版本
- 随机种子（适用时）
- 环境和依赖版本

报告至少包括：
- Anchor 与 Candidate 的逐项差异
- 每个错误案例变化（修复/新引入/未变化）
- 所有准确率与 Token 指标
- 轮次、工具错误、延迟
- 硬门禁结果
- 置信区间或重复运行波动（模型非确定性时）
- 结论：accept/reject/inconclusive

若样本量不足或波动无法区分，结论为 inconclusive，不得宣称优化成功。

## 12. 开发顺序与交付物

M0 — 冻结契约与基线清单
M1 — Trace Schema、脱敏策略与 Trace Collector
M2 — Python Tool Contract、单元测试与工具清单
M3 — Golden/Validation/Test 数据隔离及 Evaluation Runner
M4 — Independent Regression Auditor 与 Gatekeeper
M5 — Repair Optimizer（先受控、人工审查补丁）
M6 — Pruning Optimizer（准确率保护）
M7 — Model Adaptation Evaluator
M8 — V30.1/V31 双版本对照与发布评审

每个模块独立 PR、独立测试、可回滚；V30.1 保持只读控制组。

## 13. 当前冻结决定与待配置项

已确定：
- 架构：Hybrid；首要目标 Accuracy。
- 优化顺序：先 REPAIR 建 Anchor，再 PRUNE。
- Phase 2 默认准确率底线：0.90A*。
- Token 优化门槛：至少 5% 或 Pareto 改进。
- 模型切换：保留 Anchor，针对新模型重跑 Phase 2。
- 确定性逻辑优先移入 Python 工具。
- 输出 Token/轮次预算不得破坏完整性。
- 业务规则和人工授权不得被优化器修改。
- V30.1 只读，不覆盖主分支。

实施前必须配置并冻结：
- 每类任务的 Token/轮次/超时预算
- 指标权重与关键字段定义
- 数据保留周期与脱敏等级
- Anchor 的具体 Skill/工具版本
- Validation/Test 的具体数据清单和哈希
- mini-batch 大小、Phase 1 停止条件与实验预算

以上未配置项不得由优化器自行猜测；实施时以配置文件显式提供。

## 14. 设计验收清单

- [ ] V30.1 未被修改
- [ ] V31 分支独立
- [ ] I/T/Registry/Dataset/Authorization 分离
- [ ] Anchor 可复现且有哈希
- [ ] Trace 数据脱敏并可追溯
- [ ] Repair 与 Prune 权限隔离
- [ ] Golden/Validation/Test 隔离
- [ ] Evaluator 与 Auditor 独立
- [ ] 关键门禁不可被优化器修改
- [ ] Token 预算不会截断业务输出
- [ ] Model Adaptation 不覆盖 Anchor
- [ ] 每个模块有测试、日志、版本和回滚方案


## 15. Meta-Optimizer Strict JSON Output Contract（强制）

每次 Repair/Prune 元优化器生成技能候选时，必须且只能输出一个符合 JSON Schema 的 JSON 对象，恰好包含以下三个字段：

```json
{
  "feedback": "失败根因分析、证据引用、修改思路、预期影响及风险",
  "skill_md": "更新后的完整 SKILL.md 文件内容",
  "tools_py": "更新后的完整 tools.py 文件内容；未修改时必须为空字符串"
}
```

强制约束：
1. 输出必须是 RFC 8259 有效 JSON；禁止 Markdown 围栏、前后说明文字、注释、尾随逗号及额外字段。
2. 三个字段均为字符串且必须存在；不得使用 null。未修改 `tools.py` 时，`tools_py` 必须为 `""`。
3. `skill_md` 必须是完整、可独立使用的 SKILL.md，不接受 diff、片段、摘要、占位符或“其余不变”。
4. `tools_py` 非空时必须是完整、可独立检查的 tools.py，不接受代码片段或省略函数。
5. `feedback` 必须说明失败案例/轨迹引用、根因（区分已证实与假设）、修改内容、预期效果、潜在回归风险；不得伪造证据或评估结果。
6. JSON 解析、Schema 校验或完整性校验失败，候选立即拒绝；不得尝试猜测或自动修补后继续发布。
7. 候选内容写入隔离 Candidate Workspace，不得直接覆盖 Anchor、Registry、Authorization、Golden/Test、Evaluator 或 Gate Policy。
8. 候选进入评估前，必须依次完成 JSON/Schema 校验、文件完整性检查、Python 编译检查（如 tools_py 非空）、单元测试、工具合同测试及 Golden/Validation 回归。
9. 任一检查失败均拒绝候选，并将结构化失败原因回送 Repair Optimizer；不得跳过失败检查。
10. 只有 Evaluator、Independent Auditor 和 Gatekeeper 全部通过后，候选才可进入人工审查/发布流程；元优化器无发布权限。

该协议是候选生成接口，不代表模型输出可信。JSON 合法仅表示格式合规，不代表修改正确。

## 16. Candidate Validation Pipeline

固定顺序：
`raw_output → strict_json_parse → json_schema_validate → field_completeness_check → candidate_workspace_write → python_compile_check → unit_tests → tool_contract_tests → validation_regression → independent_audit → gatekeeper`

任何阶段失败即停止后续发布步骤。必须记录失败阶段、错误码、候选哈希和关联 Trace/FailureCase。禁止部分覆盖：候选文件应先写入临时隔离目录，全部校验通过后才形成不可变 Candidate Snapshot。


## 16. Artifact Production & Audit Protocol（强制交付流水线）

V31 清单审计与交付统一遵循 `docs/v31/ARTIFACT-PRODUCTION-AUDIT-PROTOCOL.md`。该协议针对 34 行清单审计复盘中发现的全量重建、重复角色复核、哈希重绑和共享文件抢写问题。

固定四阶段：
1. Rule Freeze：冻结原始 TSV/来源文件和 Git ref，提取全量行，输出 `CONFIRMED/PENDING/HOLD` 规则矩阵，集中裁决后冻结 decision log 与规则版本。
2. Deterministic Execution：由确定性工具一次完成解析、标准化、聚合和 canonical checks；中间只维护结构化状态（`audit.json`、`decision_log.json`），不得因局部变化反复渲染 XLSX。
3. Independent Review：机械检查由脚本执行；独立专家只审未闭环语义争议，审查一次冻结的争议包，不重复审核所有无争议记录。
4. Final Sign-off：所有业务内容和元数据定稿后，按证据 → Gate → 独立复核 → 结论/索引 → 最终清单单向生成；最终 XLSX 最后渲染一次，签收后不可修改。

强制工程约束：
- Single Writer：每个共享文件只有一个指定写入者；专家角色只写自己的 review 文件，主代理独占 Gate、manifest、signoff 和最终清单。
- Canonical Checks：同一机械检查只定义一次，以 check_id、输入指纹、工具/规则版本和证据引用复用结果。
- One-way Evidence DAG：禁止循环哈希依赖；下游引用上游哈希，上游不引用下游哈希；最终 XLSX 哈希只写入外部 signoff。
- Preflight：固定运行环境，检查依赖、语法、编码、文件占用、源文件和注册表哈希；失败即停止下游构建。
- Minimal Evidence Output：默认报告摘要和失败项；完整证据存档并通过稳定引用定位，不反复复制大段 JSON/Markdown。
- Re-run Scope：源数据变化触发新批次；规则变化重跑受影响依赖；仅展示文字变化不得触发无关机械检查和全角色复核。
- Immutable Sign-off：签收后任何变化必须生成新 artifact version 和新签收，不覆盖既有签收。

Schema：
- `schemas/v31/audit.schema.json`
- `schemas/v31/decision-log.schema.json`

实施状态（2026-12-06）：`ENV-001` Preflight 已实现并通过独立回归测试，但仍未接入完整 V31 运行时；Rule Freeze、Decision Log、Canonical Checks、Orchestrator、Evidence DAG/Gate、Renderer 和 Sign-off 继续待实现。端到端验收前状态仍为 PARTIALLY IMPLEMENTED，Preflight 单项通过不得解释为生产就绪。


## 19. Output Table Naming and TSV Payload Contract

Every user-facing TSV table uses `registries/v31/output_table_naming_policy.v1.json`.

Canonical identifier: `YYYYMMDD-NN[_公司或项目名称]_业务类型`.
Date, sequence and business type are mandatory; company/project name is optional. Source business date takes precedence over processing date. Sequence is stable within the date/task batch and does not change when the table is edited.

The identifier is displayed outside and above the TSV code block. The TSV code block contains data rows only—no column headings, ID/title, explanatory text, serial-number column or totals unless requested. Emit only requested fields; do not append a blank remarks column by default. A revision retains its table ID.

## 18. Computer & Instrumentation Shielded Cable Module

V31 migrates V28.5 §3.2.1 into the dedicated structured asset `registries/v31/computer_instrumentation_shielded_cable_registry.v1.json`. The V31 inherited registry manifest references it by version and Git blob hash.

Required routing feature: `computer_instrumentation_shielded_cable=true`. The registry is mandatory for such records and must be loaded before normalization, voltage completion, classification or procurement validation.

The module keeps JB/T 13486-2018 and TICW/06 distinct; identifies DJYVP, DJYPV, DJYPVP, DJYP2VP2, DJYP3VP3 and DJYPVP22 structures; distinguishes individual shielding from overall shielding and copper braid from copper tape/aluminum-plastic composite tape; and requires manufacturer/project evidence for voltage and size applicability.

Important correction to the former V31 voltage table: DJYPVP 300/500V is a common manufacturer reference only, not a universal voltage lock for all DJ-series models. Other DJ models require manufacturer standard declaration, product technical sheet or contract evidence. No evidence → preserve missing value/HOLD, do not guess.

## 17. Aggregation & Sorting Policy（多级排序规则）

V31 排序执行 `registries/v31/aggregation_sorting_policy.v1.json`，以用户最近确认的完整型号排序序列作为 Golden 基准。不得退化为全清单统一按截面大小排序。

主分类顺序：
`HV_POWER → MINERAL → FIRE_LSZH_POWER → FIRE_LSZH_SINGLE_WIRE → FIRE_LSZH_CONTROL → FIRE_LSZH_WEAK → FIRE_WEAK_RESISTANT → LSZH_POWER → FLAME_POWER → LSZH_SINGLE_WIRE → LSZH_CONTROL → LSZH_WEAK → FLAME_WEAK → CONTROL → SINGLE_WIRE → COMMUNICATION`。

组内排序必须使用显式产品族优先级；矿物电缆按用户指定的结构族排序，电力电缆按结构族/主截面/附加芯截面排序，控制线按产品族/芯数/截面排序，弱电线按产品族/对绞结构/截面排序。

用户要求保留原始顺序时，必须关闭排序和聚合。排序只改变行顺序，不改变型号、数量、单位和备注。不同前缀、B1/B2、电压、铠装及芯数结构不得错误合并。

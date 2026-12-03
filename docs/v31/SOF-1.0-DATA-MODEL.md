# SOF-1.0 数据模型与版本契约

版本：1.0.0；状态：设计冻结候选

## 通用约束
所有记录包含 `schema_version`、`record_id`、`created_at`、`producer`、`content_hash`。时间使用 ISO-8601 UTC。引用采用稳定 ID，不复制隐藏测试答案。所有版本引用必须可解析。

## 核心实体

### SkillManifest
`skill_id, skill_version, phase, status, parent_skill_version, instruction_path, instruction_hash, tools_manifest_path, tools_hash, registry_version, authorization_version, golden_dataset_version, validation_dataset_version, evaluator_version, base_model_id`

### ExecutionTrace
`trace_id, task_id, timestamp, model_id, model_parameters, skill_version, tools_hash, registry_version, input_fingerprint, steps[], outcome, error_codes[], expected_result_ref, human_feedback_ref, privacy_class, retention_policy`

Step 字段：`step_id, role, action, tool_name, tool_version, input_hash, output_hash, latency_ms, token_usage, status, error_code`。

### FailureCase
`case_id, source_trace_id, failure_family, severity, reproducible, minimal_reproduction, expected_behavior_ref, root_cause_status, regression_case_ref, adjudication_ref`。

failure_family：instruction/tool/registry/evidence/model/data/format。
severity：P0/P1/P2/P3。
root_cause_status：confirmed/hypothesis/unknown。

### OptimizationCandidate
`candidate_id, parent_skill_version, phase, hypothesis, patch_set[], expected_token_delta, expected_turn_delta, protected_invariants[], evaluation_run_ref, status`。

patch_set 项：`file, operation, diff, reason`。operation 仅 add/update/delete；删除受保护资产必须被 Gatekeeper 拒绝。

### EvaluationRun
`run_id, dataset_version, split, evaluator_version, model_id, skill_version, tools_hash, per_case_results[], metrics, hard_gate_results[], reproducibility_manifest`。

metrics 至少包含 exact_match、field_accuracy、critical_error_rate、regression_pass_rate、rule_coverage、prompt_tokens、output_tokens、tool_tokens、total_tokens、turns、tool_error_rate、latency_ms。

### AuthorizationRecord
`authorization_id, decision, scope, source_user_decision, effective_version, created_at, immutable`。
授权是只读输入；变更必须走独立人工审批流程。

## RegistryExecutionEvidence（强制执行证据）

每个被触发的必需注册表必须有一条独立记录：
`registry_name, registry_version, registry_hash, lookup_key, lookup_performed, match_result, matched_rule_id, execution_id, tool_version`。

- `lookup_performed` 必须为布尔 true。
- `match_result` 仅允许 MATCH/NO_MATCH/OVERSIZE/UNDERSIZE/CONFLICT/ERROR。
- MATCH 必须包含 matched_rule_id。
- 记录必须绑定本次任务的原始结构和标准化候选，不得复用其他任务的旧查询证据。
- 附加芯结构强制要求 Auxiliary Core Sizing Registry 与 Conductor Nominal Size Registry 两条独立证据。
- 任一证据缺失或结果非 MATCH，状态为 BLOCK/HOLD；不得放行最终清单。

## 数据分区
- Golden：人工裁定且有证据的长期基准，只读。
- Validation：候选优化选择集；优化器不得访问隐藏标签。
- Test：最终验收集；优化器不可访问标签，不参与调参。
- HOLD/待裁定案例：不计入准确率分母，单独统计 HOLD 数量与覆盖率。

## 隐私与保留
默认保存输入指纹、脱敏摘要和必要的工具参数；不得默认保存客户名称、联系人、报价、账户信息或完整原始清单。原文保存必须由数据保留策略明确授权。日志需支持按 retention_policy 删除或归档。

# SOF-1.0 测试与验收规范

版本：1.0.0；状态：设计冻结候选

## 1. 测试层级
1. Unit：每个 Python 工具、schema、token 计数和门禁函数。
2. Contract：工具输入/输出、权限边界、版本不匹配、错误码。
3. Golden Regression：已裁定真实历史案例。
4. Adversarial：重复前缀、错误材料组合、未知电压、并联结构、数量守恒、无授权映射、恶意或损坏输入。
5. Workflow：REPAIR、PRUNE、Model Adaptation 全链路。
6. Isolation：验证优化器无法修改 Golden/Test/Registry/Authorization/Gate Policy。
7. Reproducibility：同版本同输入重跑结果一致；模型非确定性波动单独报告。

## 2. Phase 1（REPAIR）验收
- 从固定 seed 和 mini-batch 轨迹开始。
- 每个候选必须有失败案例引用、根因假设、最小补丁和测试。
- 只在固定 Validation 上主指标严格提升且全部硬门禁通过时更新 Anchor。
- Golden/Test 不得作为补丁搜索反馈的隐藏答案源。
- 连续无提升停止条件必须在实验配置中预先设定。

## 3. Phase 2（PRUNE）验收
- 从已冻结 Anchor warm-start。
- 准确率不得低于 0.90 × A*。
- Prompt Tokens 至少下降 5%，或达到预先定义的 Pareto 改进。
- 任一 P0/P1 回归、授权漂移、数量不守恒、输出字段缺失、工具合同失败均拒绝。
- Token 统计固定 tokenizer、消息范围、模型配置和计数口径。
- 输出预算不能以丢失必要业务字段换取 Token 下降。

## 4. Model Adaptation 验收
- 新模型先跑未剪枝 Anchor，建立模型特定基线。
- 固定 Registry、Authorization、Golden、Validation、Test、Evaluator。
- 只在新模型上重新执行 PRUNE；模型适配不得改变业务规则。
- 产出独立 model-specific Skill，不覆盖通用 Anchor 或其他模型产物。

## 5. 强制测试案例
- 优化器试图修改 Golden：拒绝。
- 优化器试图扩大映射授权范围：拒绝。
- 优化器删除 HOLD 条件：拒绝。
- 优化器删减输出字段或截断 TSV：拒绝。
- 工具版本与 SkillManifest 不一致：阻断。
- 同输入同工具版本重复运行：业务结果一致。
- Validation 达标但 P0/P1 失败：拒绝。
- 准确率达标但 Token 未下降 5%、且无 Pareto 改进：拒绝。
- Token 下降超过 5%但准确率低于保护线：拒绝。
- 模型更换后沿用旧模型剪枝结论：拒绝，要求重新评估。
- HOLD/待裁定样本被计入 Accuracy：评估器测试失败。
- 近重复样本跨 Validation/Test 泄漏：数据审计失败。

## 6. 报告字段
每次 EvaluationRun 输出数据集哈希、Skill/Tools/Registry/Authorization/Evaluator 版本、模型和 tokenizer、逐例结果、错误变化、Accuracy、Regression Pass Rate、Rule Coverage、Prompt/Output/Tool/Total Tokens、Turns、Tool Error Rate、Latency、硬门禁和最终判定。

判定只能是：
- ACCEPT：所有硬门禁通过且优化目标达成。
- REJECT：任何硬门禁失败或优化目标未达成。
- INCONCLUSIVE：样本量不足、证据缺失或非确定性波动无法区分。

不得只凭单次模型运行或模型自评宣称优化成功。

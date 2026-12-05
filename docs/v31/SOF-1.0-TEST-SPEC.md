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

## 5A. P0 Mandatory Registry Execution Gate 回归测试

- 有附加芯结构但两张必需注册表均未查询：BLOCK。
- 只查询 Auxiliary Core Sizing Registry：BLOCK。
- 两张注册表均有真实版本、哈希、查询键、MATCH 及 rule_id：才允许此门禁 PASS。
- 任一 lookup_performed=false：BLOCK。
- 任一注册表缺版本或内容哈希：BLOCK。
- 任一查询结果为 NO_MATCH/OVERSIZE/UNDERSIZE/CONFLICT/ERROR：BLOCK/HOLD，等待人工裁定。
- 模型文字声称已查表，但没有结构化执行证据：BLOCK。
- 把其他任务的注册表证据复用于当前任务：必须由 execution_id/input binding 检查拒绝。
- 有附加芯结构却绕过门禁直接输出 TSV：P0 FAIL。
- 即使规格表 MATCH，仍须独立执行 N/PE/PEN 功能与工程条件审查；不得把 MATCH 当作国家标准合格证明。

测试实现：`tests/v31/test_registry_execution_gate.py`；继承注册表加载与真实查询测试：`tests/v31/test_inherited_registry_loader.py`。

## 5B. CPM-007 全局型号映射回归测试

- 精确前缀 `ZR-YJV` 必须映射为 `ZC-YJV`。
- CPM-007 优先于通用别名 CPM-002（`ZR → Z`）。
- 必须保留原电压等级、芯数、截面、数量、单位和备注。
- 不得将 CPM-007 扩大到 `ZR-BV`、`ZR-BVR`、`ZR-BYJ` 或其他 ZR 产品族。
- 已有 CPM-004/005/006 专用映射不得被覆盖。
- 本轮临时映射（如 RYY → ZC-RVV）不得写入该全局注册库。

测试实现：`tests/v31/test_cpm_007_zr_yjv_mapping.py`。

## 5C. 旧体系燃烧特性前缀转换回归测试

- 独立、无明确等级的 `ZR-` → `ZC-`。
- 明确等级分别保留：`ZRA-` → `ZA-`、`ZRB-` → `ZB-`、`ZRC-` → `ZC-`；不得把 ZRA/ZRB 降为 ZC。
- 独立 `NH-` → `N-`。
- 已授权精确映射保持有效：`ZANH-` → `ZAN-`、`ZRN-` → `ZCN-`、`ZR-BYJ` → `WDZ-BYJ`、`ZR-BV` → `ZC-BV`、`ZR-BVR` → `ZC-BVR`、`ZR-YJV` → `ZC-YJV`。
- 完整复合前缀/产品族规则优先于通用 ZR；不得对子串执行替换。
- `ZRNH` 等未获得明确授权的复合前缀不得通过拼接 ZR 与 NH 两条规则自动转换。
- 转换必须保留原始型号和规则追踪；不得改变电压、芯数、截面、数量、单位及备注。
- 企业清单转换不等于旧标准与现行国家标准的试验性能或认证等效；不得自动转换公安行业等级 I/II/III/IV。
- 本组回归测试：`tests/v31/test_cpm_007_zr_yjv_mapping.py`。

## 6. 报告字段
每次 EvaluationRun 输出数据集哈希、Skill/Tools/Registry/Authorization/Evaluator 版本、模型和 tokenizer、逐例结果、错误变化、Accuracy、Regression Pass Rate、Rule Coverage、Prompt/Output/Tool/Total Tokens、Turns、Tool Error Rate、Latency、硬门禁和最终判定。

判定只能是：
- ACCEPT：所有硬门禁通过且优化目标达成。
- REJECT：任何硬门禁失败或优化目标未达成。
- INCONCLUSIVE：样本量不足、证据缺失或非确定性波动无法区分。

不得只凭单次模型运行或模型自评宣称优化成功。


## 7. Strict JSON Candidate Output Tests（强制）

### 7.1 正向测试
- 恰好三个字符串字段且内容完整：Schema 通过。
- `tools_py=""`：视为未修改工具文件，不覆盖当前工具。
- 非空 `tools_py` 是完整 Python 源码且编译/单测/合同测试通过：允许进入后续评估（不等于自动接受）。

### 7.2 负向测试（必须拒绝）
- JSON 前后包含解释文字。
- 使用 Markdown JSON 代码围栏。
- 缺少任一必需字段或出现第四个字段。
- 任一字段为 null、数字、数组或对象而非字符串。
- 重复 JSON 键、尾随逗号、尾随非空白数据或无效转义。
- `skill_md` 为空、仅有 diff、仅有摘要、包含“其余不变”或缺少必需完整内容。
- `tools_py` 非空但只是片段、diff 或省略必要函数。
- Python 编译失败、单元测试失败或工具合同测试失败。
- 候选试图修改 Golden/Test、Registry、Authorization、Evaluator 或 Gate Policy。
- JSON 合法但候选引入 P0/P1 回归：仍必须拒绝。

### 7.3 流程顺序测试
验证候选严格按 JSON parse → Schema → 完整性 → 隔离写入 → Python compile → unit/contract → validation regression → independent audit → gatekeeper 顺序执行。前一步失败时，后续步骤不得运行。

### 7.4 原子性与可追溯测试
- 校验失败不得覆盖当前 Anchor 或 Accepted Skill。
- 每个候选记录原始输出哈希、解析结果哈希、Skill/Tools 哈希、模型、提示版本和 Trace 引用。
- 校验器不得自动补字段、修 JSON、补代码或把不完整文件扩写后当作模型原始输出。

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


## 8. Artifact Production & Audit Protocol 验收

### 8.1 Rule Freeze
- 原始 TSV/来源文件生成只读快照，记录 SHA-256、行数、来源及 Git ref。
- 每条输入行可追溯至原始行号；解析失败不得静默丢行。
- 规则矩阵只允许 `CONFIRMED`、`PENDING`、`HOLD` 三种裁决状态。
- 待裁决规则必须集中输出；用户确认后追加 decision-log 事件并冻结规则/注册表版本。
- 冻结后出现规则变更必须追加新事件并重算受影响依赖，禁止静默覆盖历史决定。

### 8.2 Deterministic Execution
- 同一输入、同一规则和工具版本，业务结果可重复。
- 中间状态使用 `audit.json` 与 `decision_log.json`；不因每次局部变化重新生成完整 XLSX。
- 数量、颜色和分段合计、型号/电压/规格校验均由唯一 canonical check 执行。
- 每个检查有唯一 check_id、输入指纹、版本、结果和证据引用。
- HOLD/PENDING 不得被伪装为 PASS，也不得被静默排除。

### 8.3 Independent Review
- 机械检查由脚本完成；专家只审语义争议。
- 独立审查只针对冻结的争议包执行一次，不重复复核全部无争议记录。
- 专家角色只能写自己的 review 文件；尝试写 Gate、manifest、signoff 或最终 XLSX 必须被权限测试阻止。
- 专家结论必须引用争议项和证据；证据不足时维持 PENDING/HOLD。

### 8.4 One-way Evidence DAG
- 验证依赖顺序为 source/evidence → audit/checks → gate → independent review → conclusion/manifest → final artifact/signoff。
- Gate 与独立复核不得互相引用对方哈希形成环。
- 所有依赖图必须通过无环检查。
- 最终 XLSX 哈希写入外部 signoff，不回写 XLSX。
- JSON 规范化、字符编码、换行和 SHA-256 算法固定。

### 8.5 Preflight & Fail-fast
- 固定执行环境；检查 Python/依赖/脚本语法/测试入口。
- 检查 UTF-8 中文路径读写、源文件可读、输出目录可写、Excel 文件占用。
- 检查输入、规则库和注册表版本及哈希。
- Preflight 失败时，不得生成下游工作簿、Gate 或 signoff。
- 对仓库既有测试失败与本次引入失败进行区分并保留证据。

### 8.6 Single Writer & Immutable Sign-off
- 每个共享文件只允许一个写入者；并发写入同一路径必须被阻止。
- Gate、manifest、signoff 由主代理/发布控制器独占写入。
- 所有元数据定稿后才允许签收。
- 签收后修改任何业务内容或签收元数据，必须创建新 artifact version；旧签收不得覆盖。

### 8.7 Output Efficiency & Re-run Scope
- 默认报告只显示摘要、失败项和证据引用；完整证据存档，不重复复制长内容。
- 仅展示文字变化不得触发无关机械检查。
- 规则变化重跑受影响依赖；源输入变化创建新批次；工具变化运行受影响模块及依赖测试。
- 34 行历史案例作为首个对照样本，记录新旧流程的 XLSX 生成次数、角色轮次、工具调用数、重复检查数、返工次数和总耗时。
- 在完成实测前，不得宣称具体 Token 或时间节省比例。

### 8.8 Schema Tests
- 合法 audit.json 与 decision_log.json 通过对应 JSON Schema。
- 缺少必需字段、额外未授权字段、无效状态、错误哈希格式必须拒绝。
- decision log 历史事件不可原位覆盖；新决定通过追加事件表达。
- 检查结果必须绑定输入指纹和规则/工具版本，不能跨批次复用。

Schema 文件：
- `schemas/v31/audit.schema.json`
- `schemas/v31/decision-log.schema.json`

本协议当前为设计与验收规范；测试通过并完成 34 行端到端对照前，不得标记为生产就绪。


## 8.9 Rule Freeze / Decision Log 实现回归

测试实现：`tests/v31/test_rule_freeze.py`

必须覆盖：
- Decision Log 事件按 SHA-256 前向哈希链追加；历史事件被修改、删除、重排或跨批次复用时拒绝。
- 规则资产与 Preflight 配置必须是记录 Git commit 中的已提交版本；未提交或工作区内容漂移时拒绝冻结。
- Freeze 必须计算并记录源文件、规则资产、Preflight 配置及 ENV-001 证据的实际内容哈希。
- 冻结快照 create-once；重复写入同一路径必须拒绝，不覆盖历史签收材料。
- 冻结后源文件、规则资产、Preflight 配置或 ENV-001 证据变化，验证必须失败。
- PENDING/HOLD 可以被记录，但必须令 downstream release eligibility=false。
- 冻结后的 Decision Log 可追加新事件；旧 Freeze 仍须验证其原始事件前缀，不能把新决定静默并入旧冻结。

当前代码状态：Rule Freeze/Decision Log 候选 API 已提交；尚未接入 Preflight CLI/API 或强制 Orchestrator Gate。测试规范已定义，不代表目标 Python 3.11 环境中的测试已经执行通过。


## 8.10 User-confirmed correction registry regression

Registry: `registries/v31/user_confirmed_correction_registry.v1.json`
Tests: `tests/v31/test_user_confirmed_correction_registry.py`

Required regression assertions:
- WDZN-RYS 4×S → WDZN-RYS 2×S; quantity ×2.
- WDZN-RYJS 4×S → WDZN-RYJS 2×S; quantity ×2.
- WDZN-RYS-BVR 4×2.5 → WDZN-RYS 2×2.5; quantity ×2.
- WDZ-RV 2×0.5 / 2×2.5 → WDZ-RYJS-300/300V with same core count/section; quantity unchanged.
- WDZ-RVV → WDZ-RYJY and WDZN-RVV → WDZN-RYJY are separate exact mappings; do not generalize to other prefixes.
- WDZ-RYJY 5×0.5 has explicitly confirmed 300/300V.
- WDZN-VVP 2×1.5 → WDZN-RYJYP 2×1.5.
- RVSP 2×S → RVSP 1×2×S; quantity unchanged.
- ZN-RVSP 2×S → ZCN-RVSP 1×2×S; do not create global ZN prefix replacement.
- BVZR-RVV 2×6 → ZC-RVV 2×6 only as exact case.
- WDZAN-YJY22 → WDZAN-YJY23 exact product family correction.
- BTTRZ-1.0 → BTTRZ-0.6/1kV for the confirmed shorthand case.
- Cat.6 UTP → CAT6.
- Authorized 150mm² auxiliary-core corrections must preserve quantity and retain the original specification in remarks.
- Any unmatched nearby pattern must remain unchanged or HOLD; no generalized inference.

Hard invariant: only the explicitly designated four-core RYS/RYJS correction cases multiply quantity by 2. Structure notation changes and auxiliary-core corrections do not change quantity.


## 8.13 Output Table Naming and TSV Contract Regression

Policy: `registries/v31/output_table_naming_policy.v1.json`

Required assertions:
- Every generated TSV table has an ID matching `YYYYMMDD-NN[_公司或项目名称]_业务类型`.
- Date, two-digit sequence and business type are mandatory; company/project name is optional.
- An explicit source business date takes precedence over processing date.
- New tables in the same date/task batch receive unique increasing sequence numbers.
- Editing a table retains its original ID.
- Table ID/name is outside and above the TSV code block.
- TSV payload contains data rows only; no header, title, explanatory prose, serial-number column or total row unless requested.
- No blank remarks column is appended unless the requested output schema requires it.
- Multiple tables in one response have distinct stable IDs.

## 8.12 Computer & Instrumentation Shielded Cable Migration Regression

Registry: `registries/v31/computer_instrumentation_shielded_cable_registry.v1.json`

Required regression assertions:
- DJYPVP is routed to the computer/instrumentation shielded cable module, not generic KVV or RVVP.
- DJYPVP first P and terminal P remain distinct individual-shield and overall-shield attributes.
- DJYVP = overall shield only; DJYPV = individual shield only; DJYPVP = both, according to the migrated V28.5 manufacturer-selection examples.
- DJYP2VP2 records copper-tape individual and overall shielding; DJYP3VP3 records aluminum/plastic composite-tape individual and overall shielding.
- DJYPVP22 retains armor as a separate attribute and does not lose the shielding layers.
- P/P2/P3/P4 must not be globally interpreted or substituted across product families.
- DJYPVP 300/500V is a manufacturer reference only; the former broad DJ-series 300/500V voltage lock must be rejected.
- JB/T 13486-2018 and TICW/06 remain separate standards; model name alone cannot select one.
- Low-smoke/halogen-free conversion cannot be made by renaming PVC sheath to polyolefin.
- Missing manufacturer/project evidence for voltage, shielding details or size applicability yields HOLD, not inferred compliance.

## 8.11 Aggregation & Sorting Golden Regression

Policy: `registries/v31/aggregation_sorting_policy.v1.json`

Required tests:
- 用户Golden清单的一级分组顺序必须严格保持：中高压 → 矿物 → 消防低烟无卤电力 → 消防单芯 → 消防控制 → 消防弱电 → 耐火弱电/控制 → 普通低烟无卤电力 → 普通阻燃电力 → 普通低烟无卤单芯 → 普通低烟无卤控制 → 普通低烟无卤弱电 → 普通阻燃弱电 → 普通控制 → 普通单芯 → 通信及其他弱电。
- BTTRZ 结构顺序按用户Golden：4+1 → 3+2 → 4芯 → 3芯 → 5芯；组内主芯截面降序。
- 消防与普通低烟无卤电力、控制和弱电必须分组，不得混排。
- 相同截面但不同产品族，必须服从产品族优先级，而不是全局按截面交叉排列。
- B1/B2、前缀、电压、铠装、芯数结构不同的型号不得合并。
- 排序前后记录数、数量总和、型号指纹集合必须一致。
- 原始顺序模式下输出顺序必须与输入行序完全一致，且禁止排序和聚合。
- 聚合模式只合并完整物料指纹一致的记录；颜色/分段备注按既定规则合并。
- Golden sequence 的组别边界和组内次序均需逐项断言；不接受仅检查大类存在的弱测试。

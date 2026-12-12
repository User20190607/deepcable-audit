# V31 Artifact Production & Audit Protocol
版本：1.0.0
状态：设计规范（待模块实现与验收）
适用范围：V31 清单整理、审计、采购稿/阻断稿及最终 XLSX 交付
设计依据：34 行清单审计复盘；用户确认的四阶段流程与十项成本优化结论

## 1. 目标与结论

本协议解决的不是清单计算本身的复杂度，而是流程把小型审计放大为多次全量重建、多角色重复复核和哈希反复重绑的问题。

核心原则：**规则先冻结、数据只计算一次、检查结果可复用、专家只审语义争议、最终文件最后生成并签收一次。**

同类清单默认采用两轮交互：
1. 第一轮：识别输入、发现问题、形成待确认规则矩阵。
2. 第二轮：用户确认后执行确定性处理，输出最终阻断稿或采购稿。
若出现新语义争议、源数据变化或硬门禁失败，才增加针对性轮次；不得为满足“两轮”目标跳过必要审核。

## 2. 四阶段流水线

### Phase 1 — Rule Freeze（规则确认）
1. 冻结原始 TSV/来源文件，记录文件 SHA-256、来源标识、行数及 Git commit/ref。
2. 提取全部数据行，保留原始行号和原始文本。
3. 生成规则矩阵，状态仅使用：
   - `CONFIRMED`：已有明确授权或确定性规则。
   - `PENDING`：需要用户/专家裁决。
   - `HOLD`：当前证据不足或存在冲突，禁止自动处理。
4. 集中列出全部待裁决事项；同一轮合并询问，避免规则边执行边确认。
5. 用户确认后追加 Decision Log 事件；事件包含 actor、authorization_source、effective_ruleset_version、previous_event_hash 和 event_hash，按规范化 JSON 建立 SHA-256 哈希链。
6. Rule Freeze 从实际文件字节计算 source、规则资产、注册表、Preflight 配置及 ENV-001 证据的哈希；不得把外部配置自报的哈希当作事实来源。冻结快照采用 create-once 写入并记录 Decision Log 的事件数与冻结头哈希。
7. 冻结后若新增规则或修改适用范围，必须追加新事件并创建新的 Freeze revision；不得覆盖历史 Freeze 或静默改写已冻结决定。PENDING/HOLD 可以被记录和冻结，但必须令 downstream release eligibility=false。

### Phase 2 — Deterministic Execution（确定性执行）
1. 使用固定解析器和规则版本完成解析、型号标准化、电压补全、规格检查、聚合、颜色/分段备注和数量计算。
2. 所有数值运算使用 Decimal；保留来源行到标准化记录的映射。
3. 中间状态只维护结构化数据，最低要求：
   - `audit.json`：输入指纹、规则/工具版本、检查结果、异常和证据引用。
   - `decision_log.json`：用户裁决、适用范围、生效批次、授权来源及哈希链事件；通过追加新事件表达变更。
- `rule_freeze.json`：源文件、规则/注册表/Preflight 配置、Decision Log 冻结前缀的实际内容哈希及批次冻结状态。
4. 允许生成临时业务数据对象/内存模型；禁止每次局部变化都重新渲染完整 XLSX。
5. 单次运行应同时生成机械审计结果、待阻断项和最终工作簿所需业务数据；失败时输出失败摘要并停止受影响的下游阶段。

### Phase 3 — Independent Review（独立审核）
1. Python/确定性工具负责机械检查：来源行数、解析覆盖、型号规则、注册表命中、数量守恒、颜色/分段合计、排序、字段契约、Decimal 计算、文件完整性及哈希。
2. 专家角色只审脚本无法确定的语义争议、标准解释、异常规格和用户授权边界。
3. 独立专家审查一次冻结的审查包；审查包包括待裁决项、相关原文/标准证据、规则引用和必要上下文，不要求专家重新检查所有无争议记录。
4. 专家只能提交自己的审查意见文件；不得直接写入共享 Gate、索引或最终清单。
5. 主代理汇总专家结论。未闭环语义问题继续保持 PENDING/HOLD，不得由主代理擅自推断。

### Phase 4 — Final Sign-off（最终签收）
1. 所有业务内容、摘要、角色状态、证据引用和元数据先定稿。
2. 按固定单向依赖生成：**证据 → 门禁 → 独立复核 → 结论/索引 → 最终清单**。
3. 最终 XLSX 只在内容及元数据定稿后渲染一次；工作簿只承载业务数据和必要的业务备注，不承载角色状态、内部摘要、审计路径等流程元数据。
4. 对最终文件计算 SHA-256；签收清单记录文件名、大小、哈希、输入指纹、规则/工具版本、Gate 状态和签收时间。
5. 签收完成后最终文件及所有签收对象不可修改。任何修改都必须开启新 artifact version、新哈希链和新签收，不得覆盖旧签收。

## 3. 状态与产物

建议每个批次使用独立目录：
```
runs/<batch_id>/
  source/
  decisions/decision_log.json
  state/audit.json
  evidence/
  reviews/independent_review.json
  gates/gate.json
  index/manifest.json
  artifacts/final.xlsx
  signoff/signoff.json
```

说明：
- `source/`：只读原始输入快照。
- `decision_log.json`：只追加事件；不回写历史决定。
- `audit.json`：当前运行的规范化数据、检查结果摘要和证据引用；不复制大段原始证据。
- `independent_review.json`：独立专家只写自己的审查结果。
- `gate.json`、`manifest.json`、`signoff.json`：由主代理/发布控制器独占写入。
- `final.xlsx`：最终业务交付文件；不得嵌入内部角色执行日志。

## 4. Single Writer Ownership（单写入者）

| 资产 | 唯一写入者 | 其他角色权限 |
|---|---|---|
| 原始输入快照 | 输入冻结器/主代理 | 只读 |
| 规则注册表与授权记录 | 经授权的规则维护者/主代理 | 只读；不得自行扩权 |
| audit.json | 确定性流水线主执行器 | 只读或提交结构化结果 |
| decision_log.json | 主代理/授权记录器 | 只读；只可提出裁决建议 |
| independent_review.json | 指定独立审核角色 | 仅写本角色文件 |
| gate.json | 主代理/Gatekeeper 单一实例 | 其他角色只读 |
| manifest.json、signoff.json | 主代理/发布控制器 | 其他角色只读 |
| final.xlsx | 最终渲染器 | 其他角色不得编辑 |

禁止多个 Agent 同时修改同一文件。专家角色不得抢写 Gate、索引或最终工作簿。

## 5. Canonical Checks（唯一机械检查集）

每个检查只定义一次，生成唯一 check_id、输入指纹、版本、结果和证据引用。所有角色引用同一检查结果，不重复创建口径相同的检查。

最低检查集：
- `SRC-001`：原始文件哈希、来源、行数及原始行覆盖。
- `PAR-001`：每行解析成功/失败，禁止静默丢行。
- `RULE-001`：型号映射授权、精确匹配、规则优先级和映射轨迹。
- `REG-001`：真实注册表版本、内容哈希、查询键和匹配证据。
- `VOLT-001`：电压等级与型号/芯数/截面/执行标准的兼容性。
- `SPEC-001`：导体结构、标称截面及附加芯校验。
- `QTY-001`：原始数量到标准化/聚合数量的守恒。
- `REMARK-001`：颜色与分段备注合计、顺序和信息保留。
- `AGG-001`：标准化后聚合键唯一性及备注不丢失。
- `FMT-001`：TSV/XLSX 字段、列序、单位和输出契约。
- `ART-001`：最终产物文件存在、大小、格式可读及 SHA-256。
- `ENV-001`：工具/依赖/编码/文件占用等运行环境预检。

检查结果统一包含：`check_id`、`status`、`input_fingerprint`、`tool_version`、`rule_version`、`evidence_refs[]`、`failure_items[]`。允许状态：PASS、WARN、BLOCK、NOT_APPLICABLE。HOLD 是业务裁决状态，不与机械检查状态混用。

## 6. 单向证据链与哈希规则

固定依赖链：
```
source/evidence
      ↓
audit + canonical checks
      ↓
gate
      ↓
independent review
      ↓
conclusion / manifest
      ↓
final artifact + signoff
```

约束：
1. 下游可引用上游哈希；上游不得引用下游哈希。
2. 不允许 Gate 引用独立复核哈希，同时独立复核又引用 Gate 哈希。
3. 每个对象只对自身规范化内容计算内容哈希；外部依赖哈希放在下游 manifest。
4. 最终 XLSX 哈希在渲染完成后计算，不写回 XLSX 自身。
5. 若需要将最终 XLSX 哈希纳入签收，写入外部 signoff.json；不得再次修改 XLSX。
6. 哈希算法固定 SHA-256；规范化 JSON 编码、排序键、换行和字符编码需固定并写入 manifest。

## 7. Preflight 与失败快速停止

正式计算前执行：
- 固定 Python/PowerShell/WSL 执行环境，不在一次运行中无计划切换。
- 检查 Python 版本、依赖锁文件、脚本语法和测试入口。
- 检查 UTF-8/中文路径读写。
- 检查源文件可读、输出目录可写、Excel 文件未被占用。
- 检查输入/规则/注册表版本与哈希。
- 检查已有测试套件；区分本次引入错误与仓库既有失败。
- 预检失败时停止构建，输出最小失败摘要，不继续生成工作簿或签收文件。

## 8. 证据与报告体积控制

默认报告只输出：批次摘要、总行数、PASS/WARN/BLOCK/HOLD 计数、失败项、关键证据引用、规则/工具版本和产物哈希。
完整原始证据保存在 evidence 文件中；其他文件只保存稳定引用和内容哈希。
禁止反复复制长段 JSON/Markdown；不得为节省输出而省略失败项、关键字段或原始证据定位。

## 9. 变更与重跑策略

| 变化类型 | 必须重跑的范围 |
|---|---|
| 仅展示文字/摘要变化，业务数据不变 | 重新渲染受影响的展示层；签收前统一生成 |
| 规则或授权变化 | 重跑所有依赖该规则的解析、标准化、检查、聚合和下游签收 |
| 原始输入变化 | 新批次或新 source fingerprint；全流程重跑 |
| 工具代码变化 | 运行受影响模块测试及依赖它的检查；记录新工具哈希 |
| 专家审查意见变化 | 更新独立审查和下游 Gate/结论/签收；不重算无关机械检查 |
| XLSX 业务数据变化 | 重新渲染最终 XLSX 并重新签收 |

禁止“局部变化触发全角色、全工作簿、全哈希链无差别重做”；也禁止在依赖确实受影响时只改最终文字而不重跑上游检查。

## 9A. Output Table Naming & TSV Contract

The mandatory naming policy is `registries/v31/output_table_naming_policy.v1.json`.

- Every user-facing TSV table has a stable ID: `YYYYMMDD-NN[_公司或项目名称]_业务类型`.
- Date, same-day sequence number, and business type are required; company/project name is optional.
- Prefer the explicit date printed on the source business document; if absent, use the batch's first table-generation date.
- A new table gets the next sequence number within the same date/task batch. Revisions retain the existing ID.
- Table name/ID appears above and outside the TSV code block.
- TSV payload is data rows only. No header row, table title, explanatory prose, serial number or total row unless explicitly requested.
- Only requested columns are emitted; do not add a blank remarks column by default.

## 10. 验收指标

- 规则冻结后不再发生静默规则变更。
- 每批次只生成一次最终 XLSX。
- 角色无共享文件抢写。
- 同一 canonical check 不重复执行或重复定义；可复用结果有输入指纹校验。
- 哈希依赖图无环且方向固定。
- Preflight 失败时无下游产物。
- 专家只审未闭环语义问题，审查范围和结论可追溯。
- 签收后任何改动产生新版本，不覆盖旧文件。
- 同输入、同规则、同工具版本下，确定性业务结果一致。
- 34 行复盘案例作为首个真实验收样本；与旧流程比较工作簿生成次数、工具调用数、角色轮次、重复检查数、返工次数和总耗时。没有实测数据前不得宣称节省比例。

## 11. 实施状态

本文件定义设计协议，不代表运行时代码已经部署。实施按模块推进：
1. Schema 与 batch manifest。
2. Preflight。
3. Canonical checks 与 audit/decision log。
4. Evidence DAG 与 Gate。
5. Single-writer orchestration。
6. 一次性 XLSX renderer。
7. Sign-off 与不可变产物。
8. 使用 34 行真实案例进行新旧流程对照测试。

未完成端到端测试前，状态必须标记为 DESIGN / PARTIALLY IMPLEMENTED，不得宣称生产就绪。


## 9. Rule Freeze / Decision Log 实现状态与边界

当前已新增候选实现：
- `tools/v31/rule_freeze.py`：Decision Log 追加、哈希链校验、Rule Freeze 创建与验证。
- `tests/v31/test_rule_freeze.py`：哈希链篡改、源文件变更、规则资产变更、重复冻结和 HOLD 阻断资格测试。
- `schemas/v31/decision-log.schema.json`：补充 actor 与哈希链字段。
- `schemas/v31/rule-freeze.schema.json`：冻结快照契约。

重要边界：
1. 当前模块是可调用的候选实现，尚未接入 Preflight CLI/API、主执行流水线和强制 Gate；绕过调用仍可能执行其他脚本。
2. 规则资产与 Preflight 配置必须与 Freeze 记录的 Git commit 内容逐字节一致；未提交或工作区修改的配置不得冻结。SHA-256 哈希链和只创建一次的冻结文件提供篡改检测与流程约束，不等同于具备外部可信时间戳、数字签名或防管理员篡改的 WORM 存储。
3. 多进程并发追加保护、授权主体的身份认证/签名验证、配置错误统一 JSON 证据仍需实现。
4. 本模块尚未在目标 Python 3.11 环境执行回归；代码已提交不代表测试通过。
5. 在接入 Orchestrator 并通过端到端强制 Gate 前，V31 继续保持 NOT PRODUCTION READY。


## 12. Aggregation & Sorting Policy（用户确认的多级排序）

正式采购清单默认采用 `registries/v31/aggregation_sorting_policy.v1.json`。本策略来自用户最新提供的完整排序样例，覆盖此前“全清单按截面统一排序”的旧做法。

### 12.1 强制排序主序

1. 中高压电力电缆；
2. 矿物绝缘电缆（BTTRZ 等）；
3. 消防低烟无卤电力电缆；
4. 消防低烟无卤单芯电线；
5. 消防低烟无卤控制电缆；
6. 消防低烟无卤弱电线（RYJS、RYS、RYJYP、RYY、RYJY）；
7. 耐火弱电/控制线（如 ZCN-RVSP、N-KVV）；
8. 普通低烟无卤电力电缆；
9. 普通阻燃电力电缆；
10. 普通低烟无卤单芯电线；
11. 普通低烟无卤控制电缆；
12. 普通低烟无卤弱电线；
13. 普通阻燃弱电线；
14. 普通控制电缆；
15. 普通单芯电线；
16. 普通通信及其他弱电线缆。

### 12.2 组内排序

- 先遵循排序注册表中用户明确给出的产品族顺序；不得仅按型号字符串字典序排序。
- 矿物绝缘电缆先按结构族：4芯+1附加芯 → 3芯+2附加芯 → 4芯 → 3芯 → 5芯；各结构族内部按主芯截面降序，再按附加芯截面降序。
- 电力电缆按用户Golden结构顺序分组，再按主芯截面降序、附加芯截面降序。
- 控制电缆按产品族优先级，再按芯数降序、截面降序。
- 单芯线按产品族优先级，再按截面降序。
- 弱电线缆按产品族优先级，再按对绞/芯数结构和截面排序。

### 12.3 不得破坏的边界

- B1/B2、阻燃/耐火前缀、电压等级、产品型号、铠装代号、芯数及截面均属于物料指纹。
- 不同物料指纹不得合并。
- 只有用户要求聚合时才聚合；排序本身不得改变数量。
- 用户明确要求“保留原有顺序”时，跳过排序和聚合，原始行序保持不变。
- 排序是标准化和工程校验之后的展示步骤，不得反向改变型号或规格。

Golden Test：用户提供的以 `WDZAN-YJY23-8.7/15kV 3×300` 开始、以 `RVV-300/500V 2×1.0` 结束的完整型号序列。

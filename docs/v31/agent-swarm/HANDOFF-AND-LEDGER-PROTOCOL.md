# Agent Handoff & Persistent Ledger Protocol

版本：1.0.0  
状态：设计规范（待工具实现）  
适用范围：IEC Cable Intelligence Swarm

## 1. 目的

Agent 之间不得仅通过自然语言摘要交接。每次交接都必须携带可追溯的任务输入、证据、决策、假设、未决问题、版本和下一步动作。

R13 knowledge_handoff_manager 负责资料登记、交接完整性检查和状态追踪；R0 cable_orchestrator 负责任务调度与流程控制。二者不能合并为同一职责：

- R0 决定“谁做什么、何时做、是否进入下一阶段”。
- R13 确保“交付了什么、依据是什么、还缺什么、记录在哪里”。

R13 不批准技术结论，也不能替代 R1/R9/R12。

## 2. 五类持久化账本

建议采用 JSONL 事件记录作为权威记录，Markdown 报告作为可读视图。

| 账本 | 建议文件 | 记录内容 | 写入责任 |
|---|---|---|---|
| 任务交接账本 | handoff_ledger.jsonl | from/to、任务、输入快照、交付物、下一步、状态 | R13 |
| 证据账本 | evidence_ledger.jsonl | IEC 版本、表号/条款、页码、行列、原始单元格、验证状态 | R1 产证据，R13 登记 |
| 决策账本 | decision_log.jsonl | 决策值、理由、授权来源、证据引用、前序哈希 | 决策责任人产出，R13 登记 |
| 问题账本 | issue_register.jsonl | 问题、严重性、阻断性、责任角色、状态、解决证据 | 全角色可提报，R13 跟踪 |
| 产物清单 | artifact_manifest.jsonl | 文件路径、版本、SHA-256、生成者、来源、状态 | 生成者提供，R13 校验登记 |

### 2.1 写入规则
- 采用 append-only 事件记录；修正通过新事件 supersede，不直接篡改历史。
- 每条记录有唯一 ID、task_id、created_at 和 actor/role。
- 文件 SHA-256 必须从实际文件字节计算，不接受调用方自报值作为唯一证据。
- 每条证据引用必须指向可定位的原始来源或数据库记录。
- 未核验资料必须明确标记，不得用“已确认”措辞。
- 决策事件应记录授权来源和生效版本；涉及用户确认的决策必须保留用户授权证据。
- 账本记录不得包含密码、访问令牌或其他秘密。

## 3. 标准交接流程

1. 任务创建：R0 创建 task_id，冻结用户输入和目标标准/数据库版本。
2. 交接草案：生产角色提交结构化产物和 Handoff Envelope。
3. 完整性检查：R13 检查必填字段、证据引用、假设和未决问题。
4. 交接接受/退回：缺少关键字段时返回 NEEDS_REVISION；不能靠 R13 自行补齐。
5. 目标角色执行：只使用冻结快照和已接受的交接版本。
6. 结果登记：R13 登记证据、决策、问题和产物引用。
7. 交叉审查：由职责矩阵指定的独立角色审查。
8. 变更与复算：修订通过 Patch Plan，记录 supersedes，并重跑相关测试。
9. 发布门禁：R12 读取完整审计包后决定 PASS/HOLD/FAIL。

## 4. Handoff Envelope 最小结构

~~~json
{
  "schema_version": "1.0.0",
  "handoff_id": "HO-...",
  "task_id": "CABLE-...",
  "from_role": "installation_conditions_analyst",
  "to_role": "ampacity_analyst",
  "created_at": "2026-12-10T00:00:00Z",
  "status": "READY_FOR_REVIEW",
  "input_snapshot": {
    "snapshot_id": "sha256:...",
    "source_refs": []
  },
  "deliverable": {
    "artifact_refs": [],
    "summary": "..."
  },
  "evidence_refs": [],
  "decisions": [],
  "assumptions": [],
  "unresolved_issues": [],
  "required_action": "..."
}
~~~

完整字段约束见 schemas/v31/agent_handoff.schema.json。

## 5. 状态机

| 状态 | 含义 | 允许的下一状态 |
|---|---|---|
| DRAFT | 生产角色正在整理交付 | READY_FOR_REVIEW |
| READY_FOR_REVIEW | 已提交，等待 R13 完整性检查 | ACCEPTED / NEEDS_REVISION |
| NEEDS_REVISION | 缺字段或引用错误，退回生产者 | DRAFT |
| ACCEPTED | 交接完整，可交给目标角色 | IN_PROGRESS |
| IN_PROGRESS | 目标角色处理中 | COMPLETED / BLOCKED |
| BLOCKED | 依赖、输入或证据不足 | IN_PROGRESS / NEEDS_REVISION |
| COMPLETED | 目标角色已提交产物 | CLOSED |
| CLOSED | 交接完成并归档 | 不可直接重开；新变更创建新 handoff |

R13 只检查交接完整性，不判断交付物技术上是否正确；技术正确性由对应专家和独立审查角色判断。

## 6. 证据账本要求

每个标准数值至少记录：
- evidence_id
- standard_name / edition
- table_or_clause
- source_file_sha256
- source_page
- row_label
- column_header
- raw_cell_text
- normalized_value
- unit
- verification_status
- verified_by / verified_at

验证状态：
- UNVERIFIED
- OCR_EXTRACTED
- SOURCE_VERIFIED
- DISPUTED
- SUPERSEDED

只有 SOURCE_VERIFIED 的记录可作为正式工程计算的已核验标准数值。其他状态必须由计算策略显式处理，不得自动升级。

## 7. 决策账本要求

每个决策记录决策键和值、选择理由、证据引用、决策责任角色、授权来源（用户、标准、已批准规则或项目负责人）、生效版本，以及 previous_event_hash 和 event_hash（启用哈希链时）。

推断值必须标记为 INFERENCE，不得伪装成用户确认或标准要求。

## 8. 问题账本与严重级别

| 等级 | 定义 | 门禁影响 |
|---|---|---|
| P0 | 标准值/单位/核心逻辑错误，可能导致错误放行 | 立即阻断 |
| P1 | 关键条件缺失、修正系数/并联处理错误 | 阻断发布 |
| P2 | 非关键元数据或报告问题 | 记录并按计划修复 |
| P3 | 优化建议 | 排期处理 |

Issue 必须有 owner_role、status、blocking、evidence_refs 和 resolution_evidence。

## 9. 数据与版本冻结

每个任务必须冻结：
- 用户输入文件 SHA-256；
- 原始 IEC 文件 SHA-256；
- 数据库版本与 SHA-256；
- 计算代码版本/commit SHA；
- 角色注册表版本；
- Schema 版本；
- 计算配置版本。

任务执行中不得悄悄切换数据库或规则版本。需要升级时，创建新 snapshot 并记录迁移关系。

## 10. 安全与权限

- R13 可登记和整理资料，但不能更改原始来源。
- R7 可维护数据库派生层，不能覆盖 immutable source layer。
- R1 可标记原文核验结果，不能单独批准自己的数据库迁移。
- R12 只能根据审计证据作发布门禁。
- 任何角色不得将未验证的参数、系数或用户假设写入已确认决策。
- 账本只存业务证据和元数据，不存 API 密钥、密码或个人敏感信息。

## 11. 当前实施状态

本协议及 JSON Schema 是设计资产，不代表账本服务、消息总线或多进程 Agent 已经部署。当前可先通过文件/SQLite 实现单写者日志；后续再接入事件总线或多 Agent 编排运行时。

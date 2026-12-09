# IEC Cable Intelligence Swarm

V31 电缆工程计算多智能体角色池与协作协议。

## 文档入口
- [角色池与职责边界](ROLE-POOL.md)
- [信息交接与五类资料账本协议](HANDOFF-AND-LEDGER-PROTOCOL.md)

## 机器可读资产
- registries/v31/agent_role_registry.v1.json
- schemas/v31/agent_handoff.schema.json
- schemas/v31/evidence_ledger_entry.schema.json
- schemas/v31/decision_event.schema.json
- schemas/v31/issue_register_item.schema.json
- schemas/v31/artifact_manifest_entry.schema.json

## 版本与状态
- Role pool: 1.1.0
- Handoff protocol: 1.0.0
- Registry: 1.0.0
- Target standard: IEC 60364-5-52 Edition 3.0 (2009-10)
- 当前状态：DESIGN / IMPLEMENTATION_PENDING
- 当前 IEC 数据库 v1 的生产使用状态：HOLD，须完成原文审计、缺失表语义化、独立复算与回归门禁。

## 架构约束
- R8 是确定性计算服务，不属于 AI Agent。
- R13 是知识与交接管理员，负责记录、传递、追踪，不负责技术批准。
- 角色独立审查不能被多数投票替代。
- 计算结果必须保留来源、版本和可复现 Calculation Trace。
- 不修改 V31 现有主流程；本目录仅增加 IEC 电缆工程计算多 Agent 设计资产。

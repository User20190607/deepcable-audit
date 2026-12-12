# SOF-1.0 工具接口契约

版本：1.0.0；状态：设计冻结候选

## 统一返回类型

```python
from dataclasses import dataclass, field
from typing import Any, Literal

Status = Literal["ok", "warning", "hold", "error"]

@dataclass(frozen=True)
class Issue:
    code: str
    severity: str
    message: str
    evidence_refs: tuple[str, ...] = ()

@dataclass(frozen=True)
class ToolResult:
    status: Status
    data: dict[str, Any] = field(default_factory=dict)
    issues: tuple[Issue, ...] = ()
    provenance: dict[str, str] = field(default_factory=dict)
```

工具必须无隐式全局状态、显式版本、可重复测试；相同输入与相同版本应得到相同业务结果。时间、随机数、模型输出等非确定性输入必须显式传入并记录。

## 首批接口

```python
def append_trace(event: dict, context: ToolContext) -> ToolResult: ...
def query_traces(filters: dict, context: ToolContext) -> ToolResult: ...
def classify_failure(trace_ref: str, context: ToolContext) -> ToolResult: ...
def propose_patch(candidate: dict, context: ToolContext) -> ToolResult: ...
def run_evaluation(request: dict, context: ToolContext) -> ToolResult: ...
def audit_evaluation(evaluation_ref: str, invariants_ref: str,
                     context: ToolContext) -> ToolResult: ...
def decide_gate(evaluation_ref: str, audit_ref: str,
                authorization_refs: list[str],
                context: ToolContext) -> ToolResult: ...
def count_tokens(messages: list[dict], tokenizer_id: str,
                 context: ToolContext) -> ToolResult: ...
def check_tool_contract(manifest_ref: str, test_results_ref: str,
                        context: ToolContext) -> ToolResult: ...
```

## 权限边界
- Trace Collector：只能写 Trace Store。
- Failure Classifier：只能提出分类建议，不得裁定授权或标准含义。
- Repair/Pruning Optimizer：只能写 Candidate Workspace，不能写 Golden、Test、Registry、Authorization 或 Gate Policy。
- Evaluator/Auditor：对 Skill、Registry、Authorization、Dataset 定义只读。
- Gatekeeper：只读所有评估证据，输出 accept/reject/inconclusive；不能自行修补规则。
- 人工审批：授权记录只能通过独立审批接口变更。

## Mandatory Registry Execution Gate API（P0）

确定性工具入口：`tools.v31.registry_runtime.run_auxiliary_registry_gate(repo_root, cable_models, execution_id, input_fingerprint)`。该入口负责真实加载 V30.1 注册表、执行查表、生成审计证据并调用 `validate_registry_execution`；调用方不得自行伪造 registry_evidence。
底层门禁：`tools.v31.registry_execution_gate.validate_registry_execution(task_features, registry_evidence)`。

当 `task_features.has_auxiliary_cores=true` 时，必须同时提供：
- Auxiliary Core Sizing Registry 的实际查询证据；
- Conductor Nominal Size Registry 的实际查询证据。

证据至少包含 registry_name、registry_version、registry_hash、lookup_key、lookup_performed、match_result；MATCH 还必须包含 matched_rule_id。缺失注册表数据、未执行 lookup、版本/哈希缺失、NO_MATCH、OVERSIZE、UNDERSIZE、CONFLICT 或 ERROR 均返回 BLOCK。此接口只验证执行证据与匹配状态，不替代注册表查询器，也不推断国家标准符合性。

## Preflight API（ENV-001）

确定性入口：`tools.v31.preflight.run_preflight(config, repo_root)`。命令行入口：`python -m tools.v31.preflight --config <contract.json> --repo-root <repo> --evidence-json <path>`。

配置必须固定 Python 主次版本、依赖名、源文件/规则/注册表清单及各自期望 SHA-256；规则和注册表还必须有可核验的版本字段。检查顺序为运行环境与依赖、UTF-8 中文路径、源文件与规则、继承注册表、脚本语法、测试入口、输出目录、Excel 占用，最后才执行可选的测试命令。

任一子检查返回 `BLOCK` 时立即停止，后续子检查不再调用，且不得创建 `audit.json`、Gate、manifest、最终工作簿或 signoff。完整证据写外部 JSON；默认终端输出只列摘要和失败项。退出码 `0` 表示 `PASS/WARN`，`2` 表示 `BLOCK` 或配置无效。独立 Preflight 通过不等于 V31 其余流水线已实现或已验收。

## 错误处理
错误必须结构化返回，至少区分 INVALID_INPUT、TOOL_FAILURE、VERSION_MISMATCH、MISSING_EVIDENCE、BUDGET_EXCEEDED、POLICY_BLOCKED。禁止静默吞错。

## Token 与输出完整性
预算超限返回 partial/blocked 状态及未完成项；不得截断型号、数量、TSV 行、审计记录或 JSON 对象。输出需带 `complete=true/false` 与 `truncated=false`；若无法保证完整，必须停止发布并拆分交付。


## Meta-Optimizer Candidate Output API（强制严格 JSON）

元优化器的唯一候选输出为 JSON 对象，必须恰好包含 `feedback`、`skill_md`、`tools_py` 三个字符串字段：

```json
{
  "feedback": "<根因、证据、修改思路、风险>",
  "skill_md": "<完整更新后的 SKILL.md>",
  "tools_py": "<完整更新后的 tools.py；未修改则为空字符串>"
}
```

### 校验契约
- 使用仓库内版本化 JSON Schema（`schemas/sof-meta-optimizer-output.schema.json`）。
- 解析器必须拒绝 Markdown 围栏、前后缀文本、重复键、额外键、缺失键、错误类型、null 和尾随数据。
- JSON Schema 校验通过后，仍须检查 `skill_md` 非空且为完整文件；`tools_py` 只能为空字符串或完整 Python 源文件。
- 必须拒绝 diff/patch 伪装成完整文件的输出（完整性检查结合文件结构标记、基线比较和必需段落/接口检查；不得只凭长度判断）。
- 若 `tools_py` 非空，执行 `python -m py_compile`、单元测试及工具合同测试。
- 所有输出先写入 Candidate Workspace；不得直接写入已接受 Skill 或受保护资产。
- 失败返回结构化错误码：`INVALID_JSON`、`SCHEMA_VALIDATION_FAILED`、`INCOMPLETE_SKILL_MD`、`INCOMPLETE_TOOLS_PY`、`PYTHON_COMPILE_FAILED`、`UNIT_TEST_FAILED`、`CONTRACT_TEST_FAILED`、`REGRESSION_FAILED`。
- 校验器不得静默修复模型输出。失败后保留原始候选哈希和错误报告，供 Repair Optimizer 重试。
- 此 API 只产生候选，不授予合并、发布或修改业务授权的权限。

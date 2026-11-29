# P0-C.1 — Mandatory Release Gate Integration

## Contract

The V30.1 public processing entrypoint is `v30core.pipeline`. It invokes the archived deterministic core without modifying it, then runs the mandatory release checks:

1. Existing deterministic-core release gate.
2. Rule Coverage Matrix.
3. Independent Validator.
4. Reverse Audit.

The returned `tsv5` field is populated only when all gates pass. When blocked, `tsv5` is null and the candidate output is retained as `draft_tsv5` for diagnosis only. The CLI writes the requested output file only on RELEASED; exit code 2 means blocked.

## Regression cases

- `REG-PREFIX-001-BAD`: raw RYY emitted without WDZ- must BLOCK and withhold TSV.
- `REG-PREFIX-001-GOOD`: WDZ-RYY source and output must pass all gates.
- `REG-REVERSE-001`: duplicate source row IDs must BLOCK.

## Scope and limitations

The immutable beta2 snapshot remains unchanged. The wrapper does not silently rewrite models. If a source family requires a prefix correction, the normalization/mapping layer must produce an authorized compliant model before release; otherwise the release gate blocks it. The five-family prefix matrix reflects the user's explicitly adjudicated instruction and is not silently generalized to other families.

The new CLI is the V30.1 release path:
`PYTHONPATH=V30.1 python -m v30core.pipeline --input batch.json --output result.tsv --audit audit.json`.

Do not use the archived beta2 CLI as a production release path. It remains available for baseline characterization only.

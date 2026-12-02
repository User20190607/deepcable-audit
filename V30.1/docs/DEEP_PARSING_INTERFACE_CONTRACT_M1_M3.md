# V30.1 Deep Parsing — Interface Contract (M1–M3)

- Status: **FROZEN CONTRACT**
- API version: 1.0.0
- Runtime: Python, deterministic, standard-library-first.

## 1. Module boundaries

Proposed package: `v30core/deep_parser/`

- `types.py`: immutable typed contracts and enums.
- `lexical.py`: M1 lexical analyzer.
- `segmenter.py`: M2 field segmenter.
- `family_registry.py`: versioned product-family registry loader and validation.
- `family_recognizer.py`: M3 family recognition.
- `pipeline.py`: pure composition of M1 → M2 → M3.
- `__init__.py`: stable public API.

No existing production module is to be modified in the design-freeze commit.

## 2. Public function signatures

```python
def analyze_lexically(source: SourceRow, *,
                      profile: str = "safe-cable-lexical/1") -> LexicalDocument:
    ...

def segment_fields(lexical: LexicalDocument) -> SegmentedModel:
    ...

def recognize_product_family(
    segmented: SegmentedModel,
    registry: ProductFamilyRegistry
) -> FamilyRecognition:
    ...

def parse_source_row(
    source: SourceRow,
    registry: ProductFamilyRegistry,
    *,
    lexical_profile: str = "safe-cable-lexical/1"
) -> ParseEnvelope:
    ...

def parse_batch(
    rows: Sequence[SourceRow],
    registry: ProductFamilyRegistry,
    *,
    lexical_profile: str = "safe-cable-lexical/1"
) -> list[ParseEnvelope]:
    ...
```

Functions are pure with respect to caller-visible state. They return diagnostics rather than silently correcting or dropping input. Batch output order must equal input order.

## 3. Error handling

- Invalid/empty source row: return `INVALID_INPUT` with diagnostic.
- Ambiguous segmentation: return all candidates and `AMBIGUOUS`.
- Unrecognized family: retain tokens and return `PARTIAL` / family `UNKNOWN`.
- Unexpected exception: convert to `ERROR` with stable error code and row ID at batch boundary; do not swallow programming errors in unit tests.
- Duplicate row IDs: batch validation error; never merge rows.

## 4. Registry contract

M3 reads a versioned, read-only Product Family Registry. A registry entry contains:
- stable `family_id`
- family enum
- exact product-token patterns or grammar references
- precedence/longest-match metadata
- parser route name
- status (active/deprecated)
- provenance and tests

Registry must not contain target model mappings, prefix-completion instructions, voltage defaults or repair actions. Those belong to separate, later stages.

## 5. Dependency restrictions

Allowed:
- Python standard library.
- Existing V30.1 rule and data files may be read for context, but M1–M3 may not execute mapping/normalization functions.

Forbidden:
- Network access.
- LLM/API calls in deterministic parser path.
- Imports from `mappings.py` or legacy `preprocess_model_text` rewrite functions.
- Writes to source rows, global registries, Golden Dataset or active rulebook.
- Hidden fallback from deep parser to legacy parser that changes output semantics.

## 6. Composition contract

`parse_source_row` executes in this exact order:
1. Validate source envelope and row identity.
2. M1 lexical analysis.
3. M2 field segmentation.
4. M3 product-family recognition.
5. Aggregate diagnostics and determine parser status.
6. Emit ParseEnvelope preserving source.

M1/M2/M3 outputs remain individually inspectable for audit. The composed function must not collapse provenance.

## 7. Downstream adapter boundary

A future M4 adapter may consume `ParseEnvelope` and build a deeper AST. A future normalizer may consume a reviewed AST plus authorized mapping rules. Neither adapter is part of this phase. The current V30.1 production pipeline remains unchanged.

## 8. Versioning and compatibility

- Public API changes require contract version update.
- Registry changes require registry version update and golden comparison.
- A parser release must record code commit, schema version, lexical profile hash and family registry hash.
- No change may alter existing TSV-5 output before a separate integration PR and explicit review.

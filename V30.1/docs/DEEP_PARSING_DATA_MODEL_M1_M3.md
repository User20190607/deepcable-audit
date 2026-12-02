# V30.1 Deep Parsing — Data Model (M1–M3)

- Status: **FROZEN CONTRACT**
- Schema version: `deep-parse/1.0.0`
- Design scope: lexical tokens, field segments and family recognition only.

## 1. Source row (immutable)

```json
{
  "schema_version": "source-row/1.0.0",
  "row_id": "stable-source-row-id",
  "batch_id": "source-batch-id",
  "source_index": 0,
  "raw_model_spec": "WDZAN-YJV23-0.6/1kV 4×25+1×16",
  "raw_fields": {
    "model": "WDZAN-YJV23",
    "voltage": "0.6/1kV",
    "conductor": "4×25+1×16",
    "description": null
  }
}
```

- `row_id` is unique within a dataset and stable across parser versions.
- `source_index` preserves original order.
- `raw_model_spec` is exact source text; when source columns are separate, preserve each raw field independently.
- Missing and empty are distinct: use null for absent source field and empty string for explicitly empty source field.

## 2. M1 LexicalDocument

```json
{
  "schema_version": "lexical-document/1.0.0",
  "row_id": "stable-source-row-id",
  "raw_text": "WDZAN-YJV23-0.6/1kV 4×25+1×16",
  "recognition_text": "WDZAN-YJV23-0.6/1kV 4×25+1×16",
  "normalization_profile": "safe-cable-lexical/1",
  "offset_map": [
    {"normalized_start": 0, "normalized_end": 35,
     "source_start": 0, "source_end": 35}
  ],
  "tokens": [
    {
      "token_id": "t0001",
      "kind": "MODEL_CANDIDATE",
      "raw_lexeme": "WDZAN-YJV23",
      "normalized_lexeme": "WDZAN-YJV23",
      "source_span": {"start": 0, "end": 11},
      "recognition_span": {"start": 0, "end": 11},
      "status": "EXACT"
    }
  ],
  "diagnostics": []
}
```

Token kinds are extensible but versioned. Initial kinds: `MODEL_CANDIDATE`, `VOLTAGE_CANDIDATE`, `CONDUCTOR_CANDIDATE`, `INSTALLATION_CANDIDATE`, `SEPARATOR`, `WHITESPACE`, `UNKNOWN`.

## 3. M2 SegmentedModel

```json
{
  "schema_version": "segmented-model/1.0.0",
  "row_id": "stable-source-row-id",
  "raw_model_spec": "WDZAN-YJV23-0.6/1kV 4×25+1×16",
  "segments": {
    "model": {
      "raw": "WDZAN-YJV23",
      "recognition": "WDZAN-YJV23",
      "source_span": {"start": 0, "end": 11},
      "status": "EXACT"
    },
    "voltage": {
      "raw": "0.6/1kV",
      "recognition": "0.6/1kV",
      "source_span": {"start": 12, "end": 19},
      "status": "EXACT"
    },
    "conductor": {
      "raw": "4×25+1×16",
      "recognition": "4×25+1×16",
      "source_span": {"start": 20, "end": 29},
      "status": "EXACT"
    },
    "installation": [],
    "description": [],
    "unassigned_spans": []
  },
  "candidates": [],
  "diagnostics": []
}
```

All offsets use zero-based, half-open Unicode code-point indices into `raw_model_spec`. Any transformed recognition span must map back to a source span. Do not assume byte offsets.

## 4. M3 FamilyRecognition

```json
{
  "schema_version": "family-recognition/1.0.0",
  "row_id": "stable-source-row-id",
  "family_status": "RECOGNIZED",
  "primary_family": "POWER_CABLE",
  "candidate_families": [
    {
      "family": "POWER_CABLE",
      "product_token": "YJV23",
      "matched_registry_id": "POWER-YJV",
      "match_type": "LONGEST_VALID_PRODUCT_TOKEN",
      "source_span": {"start": 6, "end": 11}
    }
  ],
  "routing_parser": "PowerCableParser",
  "registry_version": "product-family-registry/1.0.0",
  "diagnostics": []
}
```

Initial family enum:
- `POWER_CABLE`
- `CONTROL_CABLE`
- `BUILDING_WIRE`
- `FLEXIBLE_CABLE`
- `TWISTED_PAIR_SIGNAL`
- `MEDIUM_HIGH_VOLTAGE_CABLE`
- `SPECIAL_CABLE`
- `UNKNOWN`

Family classification is a routing hint only. It is not standard compliance evidence.

## 5. ParseEnvelope

```json
{
  "schema_version": "parse-envelope/1.0.0",
  "parser_version": "v30.1-deep-parser/0.1.0",
  "row_id": "stable-source-row-id",
  "status": "PARSED",
  "source": {"raw_model_spec": "WDZAN-YJV23-0.6/1kV 4×25+1×16"},
  "lexical": {},
  "segmented": {},
  "family": {},
  "diagnostics": [],
  "provenance": {
    "lexical_profile": "safe-cable-lexical/1",
    "family_registry": "product-family-registry/1.0.0",
    "design_version": "1.0.0"
  }
}
```

## 6. Diagnostics contract

Each diagnostic:
```json
{
  "code": "UNKNOWN_MODEL_TOKEN",
  "severity": "INFO",
  "stage": "M1",
  "message": "Unrecognized token retained.",
  "row_id": "stable-source-row-id",
  "source_span": {"start": 0, "end": 3},
  "evidence": {"raw_lexeme": "ABC"}
}
```

Severity is one of `INFO`, `WARN`, `HOLD`, `BLOCK`. Parser diagnostics must not be confused with downstream release findings.

## 7. Serialization rules

- UTF-8 JSON; stable key order for canonical hash generation.
- Decimal quantities are not part of M1–M3; do not coerce conductor values into binary floats.
- Preserve original numeric lexemes as strings.
- No field may be omitted merely because it is unknown; use explicit null, empty list, or diagnostic according to the schema.
- Additive schema changes require a minor version; incompatible changes require a major version.

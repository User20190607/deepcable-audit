"""Independent validation exports for V30.1."""
from __future__ import annotations
import re
from .voltage_matrix import validate_voltage_matrix

VOLTAGE_RE = re.compile(r"(?:0\.6/1|1\.8/3|3\.6/6|6/10|8\.7/15|12/20|18/30|300/300|300/500|450/750|600/1000)\s*k?v", re.I)

def validate_voltage_completeness_independently(output_rows: list[dict]) -> list[dict]:
    return validate_voltage_matrix(output_rows)["findings"]


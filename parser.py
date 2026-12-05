"""
parser.py — token → CableSpec AST

职责：
  1. 格式统一（乘号、单位清理）
  2. 解析前缀、基础型号、电压、芯线
  3. 返回 CableSpec 结构

不负责：
  - 标准化/修正（那是 normalizer 的事）
  - 校验（那是 validation 的事）
"""

import re
from typing import Optional
from spec import CableSpec, CoreSpec
from cable_rules import PREFIXES, BASE_MODELS


VOLTAGE_PATTERN = r'(\d+(?:\.\d+)?(?:/\d+(?:\.\d+)?)?[kK]?V)'
CORE_PATTERN = r'(\d+)[xX×*](\d+(?:\.\d+)?)'


# ── 格式统一 ─────────────────────────────────────────────────────────

def unify_format(s: str) -> str:
    """预处理：统一乘号、清理单位等"""
    s = re.sub(r'[xX×*]', '×', s)
    s = re.sub(r'(?<=\d)\s*MM[2²]', '', s, flags=re.IGNORECASE)
    s = re.sub(r'(?<=\d)\s*平方', '', s)
    return s


# ── 主解析逻辑 ───────────────────────────────────────────────────────

def parse(model_str: str, color: str = '', is_pv: bool = False) -> Optional[CableSpec]:
    """
    解析纯型号字符串 → CableSpec AST

    参数：
        model_str: tokenizer 输出的 cleaned 字符串
        color: tokenizer 提取的颜色后缀
        is_pv: 是否为光伏电缆

    返回：
        CableSpec 或 None（解析失败）

    示例：
        parse('NHYJV-0.6/1KV-5X16') → CableSpec(prefix='NH', base='YJV', voltage='0.6/1kV', cores=[CoreSpec(5, 16)])
    """
    r = unify_format(model_str)

    spec = CableSpec(
        raw=model_str,
        color=color,
        is_pv=is_pv,
    )

    # PV1-F 用特殊路径
    if is_pv:
        spec.base = 'PV1-F'
        spec.recognized_base = True
        spec.voltage = 'DC1500V'
        m = re.search(r'1×(\d+(?:\.\d+)?)', r)
        if m:
            spec.cores = [CoreSpec(1, float(m.group(1)))]
        return spec

    # Step 1: 提取前缀
    for prefix in PREFIXES:
        if r.startswith(prefix):
            rest = r[len(prefix):]
            # 接受三种情况：
            #   1. 前缀后带短横: NH-YJV
            #   2. 前缀到结尾: just "NH"
            #   3. 无短横直接跟已知 base: NHYJV, NHBV
            if (not rest or rest[0] in ('-', ' ')
                or any(rest.startswith(b) for b in BASE_MODELS)):
                spec.prefix = prefix
                r = rest.lstrip('- ')
                break

    # Step 2: 提取 B1/B2 标志，兼容前缀后或基础型号后的写法。
    grade = re.search(r'(^|[-\s])B([12])(?=[-\s]|$)', r)
    if grade:
        spec.b1 = grade.group(2) == '1'
        spec.b2 = grade.group(2) == '2'
        r = re.sub(r'(^|[-\s])B[12](?=[-\s]|$)', '-', r, count=1).strip('- ')

    # Step 3: 提取基础型号
    found_base = False
    for base in BASE_MODELS:
        if r.startswith(base):
            spec.base = base
            spec.recognized_base = True
            r = r[len(base):].lstrip('- ')
            found_base = True
            break

    if not found_base:
        # 未知型号只读取开头连续字母，禁止在字符串中间“捞”出一个已知型号。
        # 例如 KYJVP 不能因为内部含 YJV 就被误判为 YJV。
        m = re.match(r'([A-Z]+)', r)
        if m:
            spec.base = m.group(1)
            r = r[m.end():].lstrip('- ')
        else:
            spec.unparsed = r
            return spec

    # Step 4: 提取电压（含紧跟型号后的无单位简写 -1 / -0.5 等）
    vm = re.search(VOLTAGE_PATTERN, r)
    if vm:
        spec.voltage = vm.group(1)
        r = r[:vm.start()] + r[vm.end():]
        r = r.strip('- ')
    else:
        sm = re.match(r'^(1|0\.5|0\.6/1|0\.45/0\.75|0\.3/0\.5)(?=[-\s]+\d)', r)
        if sm:
            spec.voltage = sm.group(1)
            r = r[sm.end():].lstrip('- ')

    # Step 5: 提取芯线
    bare_section = bool(re.fullmatch(r'\d+(?:\.\d+)?', r.strip().strip('- ')))
    cores = _parse_cores(r)
    if cores:
        spec.cores = cores
        if bare_section:
            spec.is_guess = True
            spec.inferred_fields.append('core_count')
            spec.patch_log.append('[P0] 补全芯数 1×')

    remainder = '' if bare_section else re.sub(CORE_PATTERN, '', r)
    remainder = re.sub(r'[-+\s]', '', remainder)
    if remainder:
        spec.unparsed = remainder

    return spec


def _parse_cores(s: str) -> list[CoreSpec]:
    """解析芯线规格字符串 → CoreSpec 列表"""
    s = s.strip().strip('- ')
    if not s:
        return []

    # + 分隔的多芯组合：4×25+1×16
    parts = re.split(r'\s*\+\s*', s)
    result = []
    for part in parts:
        part = part.strip()
        m = re.fullmatch(CORE_PATTERN, part)
        if m:
            result.append(CoreSpec(int(m.group(1)), float(m.group(2))))
        # 裸数字 → 单芯线：BV2.5 → 1×2.5
        elif re.fullmatch(r'\d+(?:\.\d+)?', part):
            result.append(CoreSpec(1, float(part)))
    return result

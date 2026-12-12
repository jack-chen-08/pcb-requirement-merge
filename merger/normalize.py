# -*- coding: utf-8 -*-
"""要求项归一：名称对齐、单位换算、值规范化。

设计原则：只做能证明的换算，换算不了的一律标 needs_review，绝不猜。
"""
import re
from fractions import Fraction

# 常见要求项（本单交付的《要求项清单》即以此为准，可外部覆盖）
REQUIRED_ITEMS = [
    "层数", "板厚", "铜厚", "板材", "表面处理", "阻焊颜色", "字符颜色",
    "阻抗", "公差", "验收标准", "特殊工艺", "钻孔", "外形尺寸",
]

ALIASES = {
    "层数": ["层数", "层数要求", "layers", "layer count", "层"],
    "板厚": ["板厚", "成品板厚", "厚度", "board thickness", "thickness", "total thickness"],
    "铜厚": ["铜厚", "铜箔厚度", "copper thickness", "copper weight", "cu thickness", "铜"],
    "板材": ["板材", "基材", "material", "base material", "laminate", "fr4", "fr-4"],
    "表面处理": ["表面处理", "表面工艺", "surface finish", "finish", "enig", "沉金", "hasl", "喷锡", "osp"],
    "阻焊颜色": ["阻焊颜色", "阻焊", "solder mask", "soldermask", "mask color"],
    "字符颜色": ["字符颜色", "字符", "silkscreen", "legend", "legend color"],
    "阻抗": ["阻抗", "impedance", "特性阻抗"],
    "公差": ["公差", "tolerance", "偏差"],
    "验收标准": ["验收标准", "验收", "acceptance", "ipc", "ipc-a-600", "ipc class"],
    "特殊工艺": ["特殊工艺", "工艺要求", "special process", "工艺"],
    "钻孔": ["钻孔", "孔", "drill", "hole", "via"],
    "外形尺寸": ["外形尺寸", "尺寸", "outline", "dimension", "board size"],
}

_ALIAS_INDEX = {}
for canon, names in ALIASES.items():
    for n in names:
        _ALIAS_INDEX[n.lower()] = canon


def canon_item(name: str) -> str:
    """把各种写法映射到标准项名；映射不到就返回去空白后的原名（随后会被标复核）。"""
    if not name:
        return ""
    n = name.strip().lower()
    if n in _ALIAS_INDEX:
        return _ALIAS_INDEX[n]
    for alias, canon in _ALIAS_INDEX.items():
        if alias and alias in n:
            return canon
    return name.strip()


_UNIT_MM = {
    "mm": Fraction(1), "毫米": Fraction(1),
    "cm": Fraction(10),
    "m": Fraction(1000),
    "mil": Fraction(254, 10000), "mils": Fraction(254, 10000),
    "thou": Fraction(254, 10000),
    "in": Fraction(254, 10), "inch": Fraction(254, 10), '"': Fraction(254, 10),
    "um": Fraction(1, 1000), "µm": Fraction(1, 1000), "μm": Fraction(1, 1000), "微米": Fraction(1, 1000),
}

_OZ_TO_UM = Fraction(3539, 100)  # 1 oz/ft^2 铜厚 ≈ 35.39 µm


def _num(s: str):
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    return Fraction(m.group(0)) if m else None


def canon_value(item: str, value: str):
    """返回 (规范化值, 单位, 是否可确定)。无法换算时第三项为 False。"""
    if not value:
        return "", "", False
    raw = value.strip()
    low = raw.lower()

    # 表面处理类：取值是工艺名，不做数值换算，只做小写与同义词归一
    if item in ("表面处理", "板材", "阻焊颜色", "字符颜色", "验收标准", "特殊工艺"):
        v = low
        table = {
            "enig": "ENIG（沉金）", "沉金": "ENIG（沉金）", "化学沉金": "ENIG（沉金）",
            "hasl": "HASL（喷锡）", "喷锡": "HASL（喷锡）",
            "osp": "OSP", "fr4": "FR-4", "fr-4": "FR-4",
            "ipc-a-600": "IPC-A-600", "ipc class 2": "IPC Class 2", "ipc class 3": "IPC Class 3",
        }
        for k, v2 in table.items():
            if k in low:
                return v2, "", True
        return raw, "", True

    # 铜厚：允许 oz 与 µm/mm
    if item == "铜厚":
        n = _num(low)
        if n is None:
            return raw, "", False
        if "oz" in low:
            return "%.1f µm" % float(n * _OZ_TO_UM), "µm", True
        # 单位按长度降序匹配，避免 "µm" 被 "m" 抢先（1 oz -> 35.4 µm 的幂等性问题）
        for u in sorted(_UNIT_MM, key=len, reverse=True):
            if low.endswith(u) or (" " + u) in low:
                return "%.1f µm" % float(n * _UNIT_MM[u] * 1000), "µm", True
        return raw, "", False

    # 阻抗：Ω 系列
    if item == "阻抗":
        n = _num(low)
        if n is None:
            return raw, "", False
        return "%d Ω" % int(n), "Ω", True

    # 默认：长度换算到 mm
    n = _num(low)
    if n is None:
        return raw, "", False
    for u in sorted(_UNIT_MM, key=len, reverse=True):
        if low.endswith(u) or (" " + u) in low:
            return "%.2f mm" % float(n * _UNIT_MM[u]), "mm", True
    if item in ("层数", "钻孔"):
        m = re.search(r"\d+", low)
        return (m.group(0) if m else raw), "", bool(m)
    return raw, "", False

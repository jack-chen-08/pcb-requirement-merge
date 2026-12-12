# -*- coding: utf-8 -*-
"""归并 + 冲突检查。

规则（与 README 的《归并规则说明》一一对应）：
R1 名称归一：别名表把中英文/缩写/俗称映射到标准要求项。
R2 数值归一：单位换算到统一单位后再比较，杜绝「0.063in vs 1.6mm」被当成冲突。
R3 覆盖：某条带 overrides（如「以本邮件为准」「忽略图纸该项」）时，该条为有效值，
   同项其他条目标 superseded 并保留原文——不是删掉，冲突记录里仍可见。
R4 冲突：同项规范化后取值不一致且无覆盖声明 -> conflict=true，不替人挑值。
R5 复核：任一条取值无法归一、或组内覆盖关系不唯一 -> status=needs_review。
R6 未提及：要求项清单里某项全单未出现 -> 进 unmentioned 清单。
"""
from .normalize import canon_item, canon_value, REQUIRED_ITEMS


def _src(e):
    s = e.get("source") or {}
    if isinstance(s, str):
        return {"file": s, "page": None, "layer": None, "coord": None}
    return {
        "file": s.get("file") or "",
        "page": s.get("page"),
        "layer": s.get("layer"),
        "coord": s.get("coord"),
        "note": s.get("note"),
    }


def merge_order(order: dict, required_items=None) -> dict:
    required = list(required_items or REQUIRED_ITEMS)
    groups = {}
    unknown = []
    for e in order.get("items") or []:
        canon = canon_item(e.get("item") or "")
        if canon not in required:
            unknown.append({"item": e.get("item"), "canon": canon, "quote": e.get("quote"),
                            "source": _src(e)})
        val, unit, ok = canon_value(canon, e.get("value") or "")
        groups.setdefault(canon, []).append({
            "item": canon,
            "raw_item": e.get("item"),
            "raw_value": e.get("value"),
            "value": val,
            "unit": unit,
            "determinable": ok,
            "quote": e.get("quote") or "",
            "source": _src(e),
            "status": (e.get("status") or "").lower() or "confirmed",
            "overrides": (e.get("overrides") or "").strip(),
        })

    rows = []
    for item, entries in groups.items():
        overriders = [x for x in entries if x["overrides"]]
        values = {x["value"] for x in entries if x["determinable"]}
        conflict = len(values) > 1 and not overriders
        basis = None
        if len(overriders) > 1:
            status = "needs_review"
            basis = "多条互相声明覆盖，覆盖关系不唯一，交人判断"
        elif len(overriders) == 1:
            win = overriders[0]
            basis = win["overrides"] + "（依据：%s）" % (win["source"].get("file") or "未注明出处")
            for x in entries:
                if x is not win:
                    x["superseded"] = True
            status = "confirmed" if win["determinable"] else "needs_review"
            values = {win["value"]}
        else:
            any_review = any(not x["determinable"] or x["status"] == "needs_review" for x in entries)
            status = "needs_review" if (any_review or conflict) else "confirmed"

        # 冲突的多值并排列出，一个都不丢
        variants = []
        for v in sorted(values):
            variants.append({"value": v, "entries": [
                {"quote": x["quote"], "source": x["source"]} for x in entries if x["value"] == v]})

        rows.append({
            "item": item,
            "value": (sorted(values)[0] if len(values) == 1 else None),
            "variants": variants if conflict else [],
            "conflict": bool(conflict),
            "status": status if not conflict else "needs_review",
            "basis": basis,
            "sources": [{"quote": x["quote"], "source": x["source"],
                         "raw_value": x["raw_value"], "value": x["value"],
                         "superseded": bool(x.get("superseded"))} for x in entries],
        })

    seen = {r["item"] for r in rows}
    unmentioned = [i for i in required if i not in seen]
    rows.sort(key=lambda r: (r["conflict"], required.index(r["item"]) if r["item"] in required else 99))
    return {
        "order_id": order.get("order_id"),
        "requirements": rows,
        "unmentioned": unmentioned,
        "unknown_items": unknown,
        "stats": {
            "items": len(rows),
            "conflicts": sum(1 for r in rows if r["conflict"]),
            "needs_review": sum(1 for r in rows if r["status"] == "needs_review"),
            "confirmed": sum(1 for r in rows if r["status"] == "confirmed"),
            "unmentioned": len(unmentioned),
        },
    }

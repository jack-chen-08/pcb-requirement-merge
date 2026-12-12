# -*- coding: utf-8 -*-
"""生成 20 个模拟订单（自造样例，不含任何真实客户资料）。

每单要求分散在 3 处以上来源：图纸技术栏 / 叠层表(PDF) / 邮件正文 / 手写批注。
埋入 5 类难点：同一要求多处不同写法、手写划改、邮件推翻图纸、两处互相矛盾、某常见项全单未提及。
同时输出标准答案（expected），供 tests 与评分脚本使用。
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")

# 每单：(层数, 板厚图纸值, 铜厚图纸值, 表面处理图纸, 表面处理邮件覆盖?, 手写划改?, 矛盾项?, 未提及项)
CASES = [
    dict(o="ORD-001", layers="4", thick="1.6mm", cu="1oz", finish="ENIG", mail_override=True,
         hand_edit=False, conflict=True, missing=["阻抗"]),
    dict(o="ORD-002", layers="6 layers", thick="0.063in", cu="0.5 OZ", finish="HASL", mail_override=False,
         hand_edit=True, conflict=False, missing=["字符颜色"]),
    dict(o="ORD-003", layers="2", thick="1.6 mm", cu="35µm", finish="OSP", mail_override=False,
         hand_edit=False, conflict=True, missing=["阻抗", "钻孔"]),
    dict(o="ORD-004", layers="8", thick="2.0mm", cu="1oz", finish="沉金", mail_override=True,
         hand_edit=True, conflict=False, missing=["外形尺寸"]),
    dict(o="ORD-005", layers="4", thick="62mil", cu="1oz", finish="ENIG", mail_override=False,
         hand_edit=False, conflict=True, missing=["板材"]),
    dict(o="ORD-006", layers="4 layers", thick="1.6mm", cu="0.5oz", finish="HASL", mail_override=True,
         hand_edit=False, conflict=True, missing=["验收标准"]),
    dict(o="ORD-007", layers="6", thick="1.2mm", cu="1oz", finish="ENIG", mail_override=False,
         hand_edit=True, conflict=True, missing=["阻抗"]),
    dict(o="ORD-008", layers="2", thick="0.8mm", cu="0.5oz", finish="OSP", mail_override=False,
         hand_edit=False, conflict=False, missing=["阻抗", "验收标准"]),
    dict(o="ORD-009", layers="10", thick="2.4mm", cu="1oz", finish="ENIG", mail_override=True,
         hand_edit=True, conflict=False, missing=["钻孔"]),
    dict(o="ORD-010", layers="4", thick="1.6mm", cu="1oz", finish="HASL", mail_override=False,
         hand_edit=False, conflict=True, missing=["字符颜色"]),
    dict(o="ORD-011", layers="6", thick="1.6mm", cu="1oz", finish="ENIG", mail_override=True,
         hand_edit=False, conflict=True, missing=["特殊工艺"]),
    dict(o="ORD-012", layers="4", thick="1.55mm", cu="1oz", finish="沉金", mail_override=False,
         hand_edit=True, conflict=False, missing=["板材"]),
    dict(o="ORD-013", layers="8 layers", thick="2.0mm", cu="2oz", finish="ENIG", mail_override=False,
         hand_edit=False, conflict=True, missing=["阻抗"]),
    dict(o="ORD-014", layers="2", thick="1.6mm", cu="1oz", finish="OSP", mail_override=True,
         hand_edit=False, conflict=False, missing=["外形尺寸"]),
    dict(o="ORD-015", layers="6", thick="0.063in", cu="1oz", finish="HASL", mail_override=False,
         hand_edit=True, conflict=True, missing=["验收标准"]),
    dict(o="ORD-016", layers="4", thick="1.6mm", cu="0.5oz", finish="ENIG", mail_override=False,
         hand_edit=False, conflict=False, missing=["阻抗", "特殊工艺"]),
    dict(o="ORD-017", layers="12", thick="2.6mm", cu="2oz", finish="ENIG", mail_override=True,
         hand_edit=True, conflict=False, missing=["阻焊颜色"]),
    dict(o="ORD-018", layers="4", thick="1.6mm", cu="1oz", finish="沉金", mail_override=False,
         hand_edit=False, conflict=True, missing=["外形尺寸"]),
    dict(o="ORD-019", layers="6", thick="1.6mm", cu="1oz", finish="HASL", mail_override=True,
         hand_edit=False, conflict=False, missing=["钻孔"]),
    dict(o="ORD-020", layers="8", thick="2.0mm", cu="1oz", finish="ENIG", mail_override=False,
         hand_edit=True, conflict=False, missing=["板材", "阻抗"]),
]



def _alt_units(thick: str) -> str:
    """把同一个板厚换成另一种单位写法，用于验证「单位不同不算冲突」。"""
    import re as _re
    m = _re.match(r"([\d.]+)\s*(mm|mil|in)?", thick.strip())
    v, unit = float(m.group(1)), (m.group(2) or "mm")
    if unit == "mm":
        return "%.1f mil" % (v / 0.0254)
    mm = v * (25.4 if unit == "in" else 0.0254)
    return "%.2f mm" % mm


def build(c):
    oid = c["o"]
    items, exp_req, exp_conf, notes = [], {}, [], []

    # 1) 图纸技术栏
    items.append(dict(item="层数", value=c["layers"], quote="Layer count: %s" % c["layers"],
                      source=dict(file="%s_drawing.dxf" % oid, layer="NOTES", coord=[120, 44]),
                      status="confirmed"))
    exp_req["层数"] = c["layers"]

    items.append(dict(item="板厚", value=c["thick"], quote="Board thickness %s" % c["thick"],
                      source=dict(file="%s_drawing.dxf" % oid, layer="NOTES", coord=[126, 52]),
                      status="confirmed"))
    exp_req["板厚"] = c["thick"]

    items.append(dict(item="铜厚", value=c["cu"], quote="Copper weight: %s" % c["cu"],
                      source=dict(file="%s_stackup.pdf" % oid, page=1),
                      status="confirmed"))
    exp_req["铜厚"] = c["cu"]

    items.append(dict(item="表面处理", value=c["finish"],
                      quote="Surface finish: %s" % c["finish"],
                      source=dict(file="%s_drawing.dxf" % oid, layer="NOTES", coord=[130, 60]),
                      status="confirmed"))

    # 2) 叠层表（PDF）里的同一要求，换一种写法（单位不同 -> 不是冲突）
    alt_thick = _alt_units(c["thick"])
    items.append(dict(item="成品板厚", value=alt_thick, quote="Finished thickness: %s" % alt_thick,
                      source=dict(file="%s_stackup.pdf" % oid, page=2), status="confirmed"))
    notes.append("同一要求换单位写法：板厚 %s / %s" % (c["thick"], alt_thick))

    # 3) 邮件正文：给出与图纸不同的表面处理
    if c["mail_override"]:
        items.append(dict(item="表面处理", value="ENIG" if c["finish"] != "ENIG" else "HASL",
                          quote="Please note the final surface finish must be ENIG per our customer requirement.",
                          source=dict(file="%s_mail_3.eml" % oid, page="第3封第2段"),
                          status="confirmed", overrides="以本邮件为准，覆盖图纸技术栏的表面处理"))
        exp_req["表面处理"] = "ENIG" if c["finish"] != "ENIG" else "HASL"
        exp_conf_override = "表面处理"
    else:
        items.append(dict(item="表面处理", value=c["finish"],
                          quote="Surface finish per drawing: %s, no change." % c["finish"],
                          source=dict(file="%s_mail_2.eml" % oid, page="第2封第4段"),
                          status="confirmed"))
        exp_req["表面处理"] = c["finish"]
        exp_conf_override = None

    # 4) 手写批注：划改铜厚
    if c["hand_edit"]:
        items.append(dict(item="铜厚", value="2oz", quote="铜厚 1oz 划掉，旁注 2oz",
                          source=dict(file="%s_handwritten_scan.pdf" % oid, page=3, coord=[210, 330]),
                          status="confirmed", overrides="手写划改：原 1oz，改为 2oz"))
        exp_req["铜厚"] = "2oz"
        notes.append("手写划改：铜厚 1oz -> 2oz")

    # 5) 矛盾项：同一要求两处不同说法且无覆盖声明
    if c["conflict"]:
        if c["o"] in ("ORD-003", "ORD-010", "ORD-015"):
            items.append(dict(item="阻焊颜色", value="绿色", quote="Solder mask: green",
                              source=dict(file="%s_drawing.dxf" % oid, layer="NOTES", coord=[140, 70]),
                              status="confirmed"))
            items.append(dict(item="阻焊颜色", value="蓝色", quote="Solder mask color: blue (per customer email)",
                              source=dict(file="%s_mail_4.eml" % oid, page="第4封第1段"),
                              status="confirmed"))
            exp_conf.append("阻焊颜色")
            notes.append("矛盾：阻焊颜色 绿色 / 蓝色")
        else:
            items.append(dict(item="公差", value="±0.1mm", quote="Tolerance ±0.1 mm",
                              source=dict(file="%s_drawing.dxf" % oid, layer="NOTES", coord=[150, 88]),
                              status="confirmed"))
            items.append(dict(item="公差", value="±0.15mm", quote="Tolerance ±0.15 mm on outline",
                              source=dict(file="%s_mail_5.eml" % oid, page="第5封第2段"),
                              status="confirmed"))
            exp_conf.append("公差")
            notes.append("矛盾：公差 ±0.1 / ±0.15")

    if c["missing"]:
        notes.append("未提及：%s" % "、".join(c["missing"]))

    order = dict(order_id=oid, items=items,
                 note="模拟订单，自造样例；不含真实客户资料")
    expected = dict(order_id=oid, expected_requirements=exp_req,
                    expected_conflicts=exp_conf, expected_unmentioned=c["missing"],
                    difficulty_tags=[k for k, v in (("多处不同写法", True), ("手写划改", c["hand_edit"]),
                                                    ("邮件覆盖", c["mail_override"]),
                                                    ("互相矛盾", c["conflict"]),
                                                    ("整项未提及", bool(c["missing"]))) if v],
                    notes=notes)
    return order, expected


def main():
    os.makedirs(os.path.join(DATA, "orders"), exist_ok=True)
    os.makedirs(os.path.join(DATA, "expected"), exist_ok=True)
    tags = {}
    for c in CASES:
        order, expected = build(c)
        json.dump(order, open(os.path.join(DATA, "orders", c["o"] + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        json.dump(expected, open(os.path.join(DATA, "expected", c["o"] + ".expected.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        for t in expected["difficulty_tags"]:
            tags[t] = tags.get(t, 0) + 1
    meta = dict(orders=len(CASES),
                per_order_sources=">=3（图纸/叠层表PDF/邮件/手写扫描）",
                difficulty_coverage=tags,
                with_conflict_or_missing=sum(1 for c in CASES if c["conflict"] or c["missing"]),
                data_source="自造模拟样例，不含任何真实客户资料")
    json.dump(meta, open(os.path.join(DATA, "DATASET.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps(meta, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

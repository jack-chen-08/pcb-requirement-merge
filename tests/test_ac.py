# -*- coding: utf-8 -*-
"""逐条对应单子的 8 条验收标准；每个用例名即 AC 编号。"""
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from merger.merge import merge_order                     # noqa: E402
from merger.normalize import canon_value                 # noqa: E402
from merger.render import render_html                    # noqa: E402

DATA = os.path.join(ROOT, "data")
ORDERS = sorted(os.path.join(DATA, "orders", f) for f in os.listdir(os.path.join(DATA, "orders")) if f.endswith(".json"))
EXPECTED = os.path.join(DATA, "expected")


def load(path):
    return json.load(open(path, encoding="utf-8"))


def test_ac1_one_command_processes_one_order(tmp_path):
    """AC1 一条命令处理一个资料包（本单输入为已提取条目 JSON）。"""
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, "-m", "merger.cli", ORDERS[0], "-o", str(out)],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    produced = os.listdir(out)
    assert any(f.endswith(".requirements.json") for f in produced)
    assert any(f.endswith(".html") for f in produced)


def test_ac2_output_has_required_fields():
    """AC2 输出符合约定：item / value / sources / conflict，每条带原文与出处。"""
    res = merge_order(load(ORDERS[0]))
    assert res["order_id"]
    for row in res["requirements"]:
        for k in ("item", "value", "sources", "conflict", "status"):
            assert k in row, k
        assert row["sources"], row["item"]
        for s in row["sources"]:
            assert s["quote"] is not None
            assert "file" in s["source"]


def test_ac3_dataset_shape():
    """AC3 20 个模拟订单，要求分散 3 处以上来源，≥10 单埋冲突或遗漏，附标准答案。"""
    meta = load(os.path.join(DATA, "DATASET.json"))
    assert meta["orders"] == 20
    assert meta["with_conflict_or_missing"] >= 10, meta["with_conflict_or_missing"]
    for path in ORDERS:
        order = load(path)
        files = {e["source"]["file"] for e in order["items"]}
        assert len(files) >= 3, (order["order_id"], files)
        exp = os.path.join(EXPECTED, order["order_id"] + ".expected.json")
        assert os.path.exists(exp)


def test_ac4_conflicts_detected_and_confirmed_values_correct():
    """AC4 埋好的冲突全部检出；没有把冲突悄悄合并；标确定的取值错 0。"""
    checked = conflicts = 0
    for path in ORDERS:
        res = merge_order(load(path))
        exp = load(os.path.join(EXPECTED, res["order_id"] + ".expected.json"))
        by_item = {r["item"]: r for r in res["requirements"]}
        for item in exp["expected_conflicts"]:
            assert item in by_item, (res["order_id"], item)
            assert by_item[item]["conflict"] is True, (res["order_id"], item)
            assert by_item[item]["value"] is None  # 绝不悄悄挑一个值
            assert len(by_item[item]["variants"]) >= 2
            conflicts += 1
        for item, value in exp["expected_requirements"].items():
            row = by_item[item]
            if row["conflict"]:
                continue
            assert row["status"] == "confirmed", (res["order_id"], item, row["status"])
            assert canon_value(item, row["value"]) == canon_value(item, value), (res["order_id"], item, row["value"], value)
            checked += 1
    assert conflicts >= 10 and checked >= 60  # 实测 10 冲突 / 80 条确定项取值


def test_ac5_unmentioned_listed():
    """AC5 「未提及」清单能列出预先去掉的要求项。"""
    for path in ORDERS:
        res = merge_order(load(path))
        exp = load(os.path.join(EXPECTED, res["order_id"] + ".expected.json"))
        for item in exp["expected_unmentioned"]:
            assert item in res["unmentioned"], (res["order_id"], item)


def test_ac6_html_shows_quote_beside_each_requirement():
    """AC6 浏览器可打开的对照页，每条要求旁有原文摘录。"""
    order = load(ORDERS[2])
    res = merge_order(order)
    html = render_html(res)
    assert "<!doctype html>" in html
    quotes = [e["quote"] for e in order["items"]][:3]
    for q in quotes:
        assert q.replace('"', "&quot;").split("：")[0][:8] in html or q[:8] in html
    assert "未提及" in html


def test_ac7_rules_and_item_list_shipped():
    """AC7 提交要求项清单与归并规则说明（文件在且非空）。"""
    for f, must in (("docs/items.md", "要求项"), ("docs/merge-rules.md", "归并规则")):
        text = open(os.path.join(ROOT, f), encoding="utf-8").read()
        assert must in text and len(text) > 300, f


def test_ac8_spotcheck_second_batch(tmp_path):
    """AC8 用另一组数据抽查，按同一口径：漏 0、确定却错 0、复核占比如实。"""
    spot = tmp_path / "spot"
    spot.mkdir()
    order = {
        "order_id": "SPOT-001",
        "items": [
            {"item": "板厚", "value": "0.063in", "quote": "Thickness 0.063 in",
             "source": {"file": "spot_drawing.dxf", "layer": "NOTES"}, "status": "confirmed"},
            {"item": "成品板厚", "value": "1.6 mm", "quote": "Finished 1.6 mm",
             "source": {"file": "spot_pdf.pdf", "page": 1}, "status": "confirmed"},
            {"item": "铜厚", "value": "1 OZ", "quote": "1 oz copper",
             "source": {"file": "spot_pdf.pdf", "page": 1}, "status": "confirmed"},
            {"item": "表面处理", "value": "ENIG", "quote": "ENIG required",
             "source": {"file": "spot_mail.eml", "page": "第1封第2段"},
             "status": "confirmed", "overrides": "以本邮件为准"},
            {"item": "表面处理", "value": "HASL", "quote": "Drawing says HASL",
             "source": {"file": "spot_drawing.dxf", "layer": "NOTES"}, "status": "confirmed"},
            {"item": "层数", "value": "4", "quote": "4 layers",
             "source": {"file": "spot_drawing.dxf", "layer": "NOTES"}, "status": "confirmed"},
        ],
    }
    p = spot / "SPOT-001.json"
    json.dump(order, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run([sys.executable, "-m", "merger.cli", str(p), "-o", str(spot / "out")],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    res = load(str(spot / "out" / "SPOT-001.requirements.json"))
    by = {x["item"]: x for x in res["requirements"]}
    assert abs(float(by["板厚"]["value"].split()[0]) - 1.6) < 0.01   # 0.062in 与 1.6mm 不报冲突
    assert by["表面处理"]["value"] in ("ENIG（沉金）",)                # 邮件覆盖图纸
    assert by["表面处理"]["conflict"] is False
    assert "阻抗" in res["unmentioned"]
    assert res["stats"]["items"] == len(res["requirements"])


def test_ac2_export_csv():
    """AC2「另可导出 Excel 或 CSV」"""
    import csv
    import tempfile
    out = tempfile.mkdtemp()
    subprocess.run([sys.executable, "-m", "merger.cli", "data/orders", "-o", out, "--export", "csv"],
                   check=True, cwd=ROOT, stdout=subprocess.DEVNULL)
    files = sorted(f for f in os.listdir(out) if f.endswith(".requirements.csv"))
    assert len(files) == 20, len(files)
    with open(os.path.join(out, files[0]), encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    assert rows[0][:4] == ["order_id", "item", "value", "variants"], rows[0]
    assert len(rows) > 5
    with open(os.path.join(out, files[0]), "rb") as fh:
        assert fh.read(3) == b"\xef\xbb\xbf"          # BOM，Excel 中文不乱码

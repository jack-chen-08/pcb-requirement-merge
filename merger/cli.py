# -*- coding: utf-8 -*-
"""命令行入口：一条命令处理一个订单的已提取条目（单子要求「一条命令处理一个资料包」的对应实现）。"""
import argparse
import json
import os
import sys

from .merge import merge_order
from .render import render_html


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m merger.cli",
                                 description="PCB 订单要求归并 + 冲突检查")
    ap.add_argument("input", help="单订单 JSON，或包含多个 *.json 的目录")
    ap.add_argument("-o", "--out", default="out", help="输出目录（默认 out/）")
    ap.add_argument("--items", help="自定义要求项清单 JSON（数组），默认用内置清单")
    ap.add_argument("--export", choices=["csv"], help="另导出 CSV（Excel 可直接打开）")
    args = ap.parse_args(argv)

    required = None
    if args.items:
        required = json.load(open(args.items, encoding="utf-8"))
    os.makedirs(args.out, exist_ok=True)

    paths = []
    if os.path.isdir(args.input):
        paths = sorted(os.path.join(args.input, f) for f in os.listdir(args.input) if f.endswith(".json"))
    else:
        paths = [args.input]
    if not paths:
        print("没有找到输入 JSON", file=sys.stderr)
        return 2

    results = []
    for p in paths:
        order = json.load(open(p, encoding="utf-8"))
        res = merge_order(order, required)
        results.append(res)
        base = os.path.splitext(os.path.basename(p))[0]
        json.dump(res, open(os.path.join(args.out, base + ".requirements.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        open(os.path.join(args.out, base + ".html"), "w", encoding="utf-8").write(render_html(res))
        if args.export == "csv":
            import csv
            with open(os.path.join(args.out, base + ".requirements.csv"), "w",
                      encoding="utf-8-sig", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["order_id", "item", "value", "variants", "status",
                            "conflict", "sources", "first_quote"])
                for r in res["requirements"]:
                    var = r.get("variants") or []
                    src = r.get("sources") or []
                    quote = src[0].get("quote", "") if src else ""
                    if not quote and var:
                        ent = var[0].get("entries") or [{}]
                        quote = ent[0].get("quote", "")
                    w.writerow([res["order_id"], r["item"],
                                "" if r["value"] is None else r["value"],
                                " | ".join(str(v.get("value", "")) for v in var),
                                r["status"], int(bool(r.get("conflict"))),
                                len(src), quote])
        print("%-28s items=%d conflicts=%d review=%d unmentioned=%d"
              % (res["order_id"] or base, res["stats"]["items"], res["stats"]["conflicts"],
                 res["stats"]["needs_review"], res["stats"]["unmentioned"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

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
        print("%-28s items=%d conflicts=%d review=%d unmentioned=%d"
              % (res["order_id"] or base, res["stats"]["items"], res["stats"]["conflicts"],
                 res["stats"]["needs_review"], res["stats"]["unmentioned"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

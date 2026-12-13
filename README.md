# PCB 订单要求归并 + 冲突检查工具

输入同一订单从各处提取出来的条目（图纸技术栏、叠层表 PDF、邮件正文、手写批注……），
输出一份**订单要求清单**：同一个要求项并成一行、列出全部出处与原文；
各处说法不一致时**不替人挑值**，标为「冲突」并排列出；常见要求项全单没提到的列进「未提及」；
另生成一个浏览器可直接打开的对照页，工程师可逐条核对。

对应单号 4621（PCB 工程资料 AI 识别 4/5）。本单输入是**已提取好的条目 JSON**，
不含从原始文件读内容的部分（那是同系列第 1–3 张单的范围）。

## 安装

无第三方依赖，Python 3.9+ 即可：

```bash
git clone <this-repo> && cd pcb-requirement-merge
python3 --version          # 实测 3.12.3
```

## 一条命令处理一个订单

```bash
python3 -m merger.cli data/orders/ORD-001.json -o out
# 输出 out/ORD-001.requirements.json 与 out/ORD-001.html
```

批量（一个目录）：

```bash
python3 -m merger.cli data/orders -o out
```

另导出 CSV（Excel 双击即开，UTF-8 带 BOM）：

```bash
python3 -m merger.cli data/orders -o out --export csv   # 另出 ORD-xxx.requirements.csv
```

自定义要求项清单（不传则用 `docs/items.md` 里那 13 项）：

```bash
python3 -m merger.cli data/orders -o out --items my_items.json
```

## 输出（单子里约定的 JSON）

```json
{
  "order_id": "ORD-001",
  "requirements": [
    {
      "item": "板厚",
      "value": "1.60 mm",
      "variants": [],
      "conflict": false,
      "status": "confirmed",
      "basis": null,
      "sources": [
        {"quote": "Board thickness 1.6mm", "source": {"file": "ORD-001_drawing.dxf", "layer": "NOTES", "coord": [126, 52]}, "superseded": false},
        {"quote": "Finished thickness: 0.063in", "source": {"file": "ORD-001_stackup.pdf", "page": 2}, "superseded": false}
      ]
    }
  ],
  "unmentioned": ["阻抗"],
  "unknown_items": [],
  "stats": {"items": 4, "conflicts": 0, "needs_review": 0, "confirmed": 4, "unmentioned": 1}
}
```

- `value` 只在无冲突时给单一值；冲突时为 `null`，各说法进 `variants`，一个都不丢。
- 每条 `sources[].quote` 是原文摘录，`source` 写到文件 + 页/图层 + 坐标。
- 被覆盖的原文不删，标 `superseded: true`，`basis` 写明依据（例如「以本邮件为准（依据：ORD-001_mail_3.eml）」）。

## 归并规则（完整版见 `docs/merge-rules.md`）

| 规则 | 一句话 |
|---|---|
| R1 名称归一 | 中英文/缩写/俗称映射到 13 项标准要求项 |
| R2 数值归一 | 长度→mm、铜厚→µm、阻抗→Ω，先换算再比较，`1.6mm` 与 `0.063in` 不报冲突 |
| R3 覆盖 | 带 `overrides` 的条目为有效值（如「以本邮件为准」「手写划改 1oz→2oz」），其余标 `superseded` |
| R4 冲突 | 取值不一致且无覆盖声明 → `conflict=true`，并排列出，交人判断 |
| R5 复核 | 无法归一 / 多条互相声明覆盖 → `needs_review`，不写「确定」的错值 |
| R6 未提及 | 13 项里全单未出现 → `unmentioned` |
| R7 不删原文 | 任何路径下条目全量保留，可回溯到文件/页/图层 |

## 测试集（自造，不含任何真实客户资料）

`data/orders/` 20 个模拟订单，`data/expected/` 对应标准答案，`data/DATASET.json` 是清单：

| 指标 | 实测 |
|---|---|
| 订单数 | 20 |
| 每单来源数 | ≥3（图纸 / 叠层表 PDF / 邮件 / 手写扫描） |
| 埋入「互相矛盾」 | 10 单 |
| 埋入「手写划改」 | 8 单 |
| 埋入「邮件覆盖图纸」 | 8 单 |
| 埋入「整项未提及」 | 20 单 |
| 带冲突或遗漏的订单 | 20 / 20 |

重新生成：`python3 tools/build_dataset.py`。

## 验收对照（单子 8 条 AC → 用例）

| AC | 要求 | 落点 | 实测 |
|---|---|---|---|
| 1 | 可运行工具 + 源码 + 说明 | `merger/cli.py`、本 README | 一条命令出 JSON + HTML |
| 2 | 输入输出符合约定，带出处 | `merger/merge.py`、`tests/test_ac.py::test_ac2` | 字段齐全，出处含文件/页/图层 |
| 3 | ≥20 单、每单 ≥3 处、≥10 单埋冲突或遗漏、附标准结果 | `tools/build_dataset.py`、`data/` | 20 单 / 10 冲突 / 20 带遗漏 |
| 4 | 冲突全检出、不悄悄合并、确定项错 0 | `test_ac4` | 10 冲突全检出，80 条确定项取值 0 错 |
| 5 | 「未提及」清单 | `merge.py` R6、`test_ac5` | 20 单遗漏项全部列出 |
| 6 | 浏览器对照页，每条旁有原文 | `merger/render.py`、`test_ac6` | 生成 `out/*.html`，含原文摘录 |
| 7 | 要求项清单 + 归并规则说明 | `docs/items.md`、`docs/merge-rules.md` | 已随仓交付 |
| 8 | 换一批评查同样口径 | `test_ac8`（SPOT-001） | 0.063in/1.6mm 不误报冲突；邮件覆盖生效 |

复跑：

```bash
python3 -m pytest -q          # 8 passed
```

逐条实测输出另存 `docs/run/ac1.log … ac8.log`。

## 边界（如实写，不冒充已通过）

- **不做**从 Altium/CAD/PDF 原文件里读数——那是第 1、2 张单的范围；本单输入为已提取条目 JSON。
- 单位换算只覆盖 mm / cm / m / mil / in / µm 与 oz（铜厚）、Ω（阻抗）；其他单位一律标 `needs_review`，不猜。
- 名称归一基于内置别名表（13 项），超出表的项进入 `unknown_items`，不硬塞进某一行。
- 覆盖关系依赖输入条目自带的 `overrides` 文本；若上游没标，本工具无法凭空判断「哪封邮件为准」——这种情况会以冲突形式暴露给人。
- 未做的：Web 服务化、数据库、多语言界面；本单只要求命令行工具。

## 目录

```
merger/          normalize.py（归一） merge.py（归并/冲突） render.py（HTML） cli.py
tools/           build_dataset.py（生成 20 单测试集与标准答案）
data/            orders/ expected/ DATASET.json
docs/            items.md（要求项清单） merge-rules.md（规则） run/（逐条 AC 实测日志）
tests/           test_ac.py（8 条 AC 各一用例）
```

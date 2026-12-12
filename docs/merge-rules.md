# 归并规则说明（与 `merger/merge.py` 代码一一对应）

| 规则 | 内容 | 代码位置 | 可观察结果 |
|---|---|---|---|
| R1 名称归一 | 中英文、缩写、俗称映射到标准项名（13 项清单） | `normalize.canon_item()` | 「成品板厚」「board thickness」并入「板厚」一行 |
| R2 数值归一 | 先换算到统一单位再比较：长度→mm，铜厚→µm，阻抗→Ω | `normalize.canon_value()` | 「1.6mm」与「0.063in」判为同一取值，不报冲突 |
| R3 覆盖 | 条目带 `overrides`（如「以本邮件为准」「手写划改 1oz→2oz」）时，该条为有效值；其余条目保留原文并标 `superseded` | `merge.merge_order()` | 最终值取覆盖者，`basis` 写明依据与出处；被覆盖原文仍出现在 `sources` 里 |
| R4 冲突 | 同项规范化后取值不一致且**没有**任何覆盖声明 → `conflict=true`，各取值并排列进 `variants` | `merge.merge_order()` | 不替人挑值，`status=needs_review` |
| R5 复核 | 取值无法归一、或多条互相声明覆盖（覆盖关系不唯一）→ `needs_review` | `merge.merge_order()` | 宁可交给人，不写一个「确定」的错值 |
| R6 未提及 | 13 项清单里某项全单未出现 → 进 `unmentioned` | `merge.merge_order()` | 提醒人工确认是不是真没有这项要求 |
| R7 覆盖不删原文 | 任何情况下都不丢弃条目：`sources` 全量保留，被覆盖的标 `superseded` | `merge.merge_order()` | 抽查时可逐条回溯到文件/页/图层 |

## 三个口径（客户在单子里写明，本工具按此实现）

1. **漏掉的条数 = 0**：所有输入条目都进 `sources`，不会有条目消失。
2. **「确定」却错的条数 = 0**：只有取值可归一、且组内无冲突无多覆盖声明时才标 `confirmed`；其余一律 `needs_review`。
3. **需人工复核占比如实报告**：每次运行在 `stats.needs_review / stats.items` 输出，并在 HTML 顶部汇总。

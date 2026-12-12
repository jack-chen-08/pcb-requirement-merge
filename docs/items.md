# PCB 订单常见要求项清单（本工具内置口径）

随工具交付，作为「有没有漏项」的对照基准。可在 `--items` 传入自定义清单覆盖。

| # | 要求项 | 常见写法/别名 | 取值单位 |
|---|---|---|---|
| 1 | 层数 | layers / layer count / 层 | 整数 |
| 2 | 板厚 | 成品板厚 / board thickness / finished thickness | mm（接受 mil/in/µm） |
| 3 | 铜厚 | copper weight / cu thickness / 铜箔厚度 | µm（接受 oz） |
| 4 | 板材 | 基材 / material / base material / FR-4 | 文本 |
| 5 | 表面处理 | surface finish / ENIG / HASL / OSP / 沉金 / 喷锡 | 文本（归一为工艺名） |
| 6 | 阻焊颜色 | solder mask / mask color | 文本 |
| 7 | 字符颜色 | silkscreen / legend | 文本 |
| 8 | 阻抗 | impedance / 特性阻抗 | Ω |
| 9 | 公差 | tolerance / 偏差 | mm |
| 10 | 验收标准 | acceptance / IPC-A-600 / IPC Class | 文本 |
| 11 | 特殊工艺 | special process / 工艺要求 | 文本 |
| 12 | 钻孔 | drill / hole / via | 数量或规格 |
| 13 | 外形尺寸 | outline / dimension / board size | mm |

> 清单只决定「提醒哪些项容易漏」，不决定「哪句是生产要求」——后者由输入条目的 item 字段给定（见 README 的边界说明）。

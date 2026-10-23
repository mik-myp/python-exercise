# 订单对账：先汇总，再连接

本套 8 题为 AI 原创。一个订单有多条商品行，也可能有多笔支付；直接把两类明细连接会把金额重复展开。报表中每行应先确定为订单，再计算余额。

## 建库与使用

在本目录运行 `sqlite3 -bail practice.db < setup.sql` 与 `sqlite3 -bail practice.db < self-test.sql`，再用 `sqlite3 practice.db` 打开连接 A。先执行 `PRAGMA foreign_keys = ON;`，按 1～8 顺序读取答案。第 7 题需在 A 保持打开时用 B 连接同文件，观察临时对象；共用流程见[上级说明](../README.md)。

setup 删除本套预定对象并重建固定数据，不改动作答文件；只在本套独立库使用。第 8 题重定义视图，重测整套前先重建输入。

## 数据字典

| 表 | 字段 | 含义与边界 |
|---|---|---|
| `orders` | `id` | 订单主键，6 行 |
| `orders` | `customer` | 非空客户显示名，可重复，不用它标识订单 |
| `orders` | `region` | 非空地区，本数据为 `east`、`west`、`north` |
| `orders` | `status` | 非空，`placed` 或 `cancelled` |
| `order_lines` | `id` | 商品行主键，8 行 |
| `order_lines` | `order_id` | 非空订单外键 |
| `order_lines` | `units` | 非空正整数数量 |
| `order_lines` | `unit_price_cents` | 非空非负整数单价，单位分，零价格有效 |
| `payments` | `id` | 支付记录主键，8 行 |
| `payments` | `order_id` | 非空订单外键 |
| `payments` | `amount_cents` | 非空非负整数金额，单位分 |
| `payments` | `state` | 非空，`paid` 为成功到账、`failed` 不计到账 |

所有字段无显式默认值；允许一个订单多商品行、多笔支付，也允许无支付记录。固定数据中每单至少一条商品行，这不是 schema 自动保证的约束。取消订单仍保留明细，本套没有退款表；余额是“商品总金额减成功到账”，允许负数，负数表示多付。

部分题要求无成功到账时显示 0，可用 `COALESCE(值, 0)`：它取第一个非 NULL 值。本套只把“缺少成功支付汇总”转为业务上的 0，不把其他未知值一律改零。

## 作答要求

除指定查询外，视图定义不要求天然排序。不得修改任何原始金额、支付状态或订单。普通视图按顺序复用，CTE 题的独立来源按题目明确要求。

### 第 1 题：订单商品总额

创建普通视图 `order_totals`，只读取 `orders`、`order_lines`。每单一行，含取消订单；输出 `order_id`、`region`、`status`、`item_count`（各行 units 总和）、`total_cents`（units × 单价的总和）。固定输入 6 行、5 列。零价格行仍贡献件数。

### 第 2 题：成功支付汇总

创建普通视图 `paid_totals`，只读取 `payments`，仅计 `state = 'paid'`。每个有成功支付的订单一行，输出 `order_id`、`paid_cents`（到账总和）、`payment_count`（成功支付条数）。无成功支付的订单不补行；取消状态不影响本题统计。固定输入 5 行、3 列。

### 第 3 题：每单余额接口

创建普通视图 `balances`，必须读取前两个视图。保留全部订单，缺成功支付按 0 处理。输出 `order_id`、`region`、`status`、`total_cents`、`paid_cents`、`balance_cents`（总额减到账）。取消订单也保留，负余额也保留。固定输入 6 行、6 列。

### 第 4 题：独立 CTE 找欠款

写一条 `WITH ... SELECT`，直接读取三张基础表，分别按订单汇总商品与成功支付，再组合。不能引用第 1～3 题视图，也不能将未汇总的商品行与支付行直接相乘。

只输出 `placed` 且余额严格大于 0 的订单，列依次为 `order_id`、`total_cents`、`paid_cents`、`balance_cents`。按余额降序、编号升序。缺成功支付按 0，零金额订单不算欠款，固定输入 1 行、4 列。

### 第 5 题：多付款订单

读取 `balances`，只看 `placed` 且余额严格小于 0。输出 `order_id`、`overpaid_cents`（到账减总额，为正值），按多付金额降序、编号升序，不限条数。固定输入 1 行、2 列。

### 第 6 题：区域汇总

创建普通视图 `region_summary`，必须读取 `balances`，只包含 `placed`。每个有正常订单的地区一行，输出 `region`、`order_count`、`total_cents`、`paid_cents`、`balance_cents`，后三项均为对应订单值的总和；负余额参与净额，不截成 0。

固定输入 3 行、5 列。不要把订单数误计为商品行数或支付笔数。

### 第 7 题：当前连接的待处理集

在连接 A 创建临时视图 `needs_attention`，读取 `balances`，取 `placed` 且余额不为 0 的订单；输出 `order_id`、`balance_cents`。随后查询两列，按余额降序、编号升序，固定输入 2 行、2 列，欠款和多付款都出现。

保持 A 打开，连接 B 可读 `balances`，但查询 `needs_attention` 应报对象不存在。把观察写注释，不把预期报错语句写入 `7.sql`。重开 A 后该临时视图也不再存在。

### 第 8 题：重建一个被依赖的视图

在专用练习库删除 `balances` 定义后，`region_summary` 定义虽然还在，但查询会因缺少依赖失败；先在交互端观察该失败。不要删除或重建 `region_summary`，也不要改变基础数据。

在 `8.sql` 中删除旧 `balances`（若已在交互端删除，可用存在性保护），然后创建同名普通视图。这次定义必须使用 `CREATE VIEW ... AS WITH ... SELECT`，直接读取三张原表分别汇总，**不再依赖 `order_totals`、`paid_totals`**，保持第 3 题所有列、行和金额语义。

最后只查询 `region_summary` 的五列，按 `region` 升序，3 行、5 列，完整结果应与重建前一致。此处验证的是重建依赖能让已有下游视图恢复，不是底表数据被恢复。预期失败观察不放进需要顺序执行的答案脚本。

## 输入自测与检查

`self-test.sql` 只验证原始输入，应为 `ok|12` 与三表行数；不判题。八题不改输入，因此始终可运行；删除目标视图不影响输入自检，但也不会因此自动通过作答检查。

完整参考验证覆盖订单多明细相乘风险、失败支付排除、零金额、无支付、负余额、取消订单、两个连接的可见性与重建依赖。结果规模仅为本地验证提示，仍须核对完整内容及排序。

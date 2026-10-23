# 小店订单：一条明细与一张订单

## 问题背景

**本套 8 题均为 AI 拟题，店铺、顾客与商品数据全部虚构。** 小店分别保存顾客、商品、订单和订单明细。一张订单可以购买多种商品，同一种商品在一张订单里只能出现一条明细，多买几件用数量表示。

所有金额以**整数分**保存，不使用浮点元。例如 `1250` 表示 12.50 元。商品当前标价和下单时的成交单价可能不同；成交单价必须保存在明细里。练习重点是设计与约束，并区分“每行算小计”和“按订单合计”。

## 练习文件

- `design.md`、`schema.sql`：第一、二题的空白作答文件。
- `seed.sql`：第三题可直接导入的合法数据，`INSERT` 只是任务外脚手架。
- `probes/`：第四题的独立约束测试，每个文件只写入一次并回滚。
- `1.sql`、`2.sql`、`3.sql`：第五至七题的空白查询文件。
- `answers.md`：第八题的空白解释文件。

不预建目标表，不提供答案数据库和查询参考输出；表结构需要自行完成。

## 数据库规则

使用下面的表列名，只创建所列字段。文本使用默认比较规则，未另行规定的文本不额外限制空字符串。使用普通表和默认立即检查外键，不需要级联、触发器或额外索引。

### 顾客 `customers`

| 列 | 声明类型与要求 |
|---|---|
| `id` | `INTEGER`，单列主键 |
| `name` | `TEXT`，非空，允许同名，无默认值 |
| `email` | `TEXT`，允许 `NULL`，非空值唯一；省略时为 `NULL` |

### 商品 `products`

| 列 | 声明类型与要求 |
|---|---|
| `id` | `INTEGER`，单列主键 |
| `sku` | `TEXT`，非空、唯一，无默认值；即店内商品代码 |
| `name` | `TEXT`，非空，允许同名，无默认值 |
| `price_cents` | `INTEGER`，非空，实际存储必须是整数且大于等于 `0`，无默认值；这是当前标价 |

### 订单 `orders`

一行是一张订单，即使还没有明细也可以保存。

| 列 | 声明类型与要求 |
|---|---|
| `id` | `INTEGER`，单列主键 |
| `order_no` | `TEXT`，非空、唯一，无默认值 |
| `customer_id` | `INTEGER`，非空，引用 `customers.id` |
| `status` | `TEXT`，非空，仅允许 `'draft'`（草稿）、`'paid'`（已付款）、`'cancelled'`（已取消）；省略时为 `'draft'` |
| `note` | `TEXT`，允许 `NULL`，省略时为 `NULL`，不要求唯一 |

本题各状态均允许零明细，不要求状态与明细数量之间的跨表校验，也不记录退款、库存或支付流水。

### 订单明细 `order_items`

一行是某订单中的某种商品。

| 列 | 声明类型与要求 |
|---|---|
| `order_id` | `INTEGER`，非空，引用 `orders.id` |
| `product_id` | `INTEGER`，非空，引用 `products.id` |
| `quantity` | `INTEGER`，非空，实际存储必须是整数且在 `1` 至 `99` 之间，含两端；省略时为 `1` |
| `unit_price_cents` | `INTEGER`，非空，实际存储必须是整数且大于等于 `0`，无默认值；这是下单成交单价 |

`order_id` 与 `product_id` 共同组成组合主键，不额外增加明细编号。同一订单不能用不同价格再插一条相同商品；不同订单可以买同一商品。同一订单中不同商品允许数量、成交单价相同。

不保存可由明细计算的小计或订单总价；不要求成交价等于商品当前标价。顾客可以没有订单，商品可以从未出现在明细中。

SQLite 的 `INTEGER` 声明有类型亲和性，**只写声明不足以拒绝 `1.5` 或普通文本**。本题额外提供一个小工具：`TYPEOF(列名)` 返回实际存储类别，整数的类别字符串是 `'integer'`，可与数值范围一起用于 `CHECK`；仍需单独处理非空。它只帮助落实本周的类型与约束，不要求使用 `STRICT` 表。能无损转成整数的输入可能先由亲和性转换，要求针对转换后的存储类别，而不是输入字面量长相。参见 [SQLite 类型函数](https://sqlite.org/lang_corefunc.html#typeof)。

## 作答要求

### 第一题：区分订单与明细

在 `design.md` 说明四张表各自一行的含义，并回答：为什么一张含多种商品的订单不能只保存一个商品编号？为什么成交单价应放明细而不是只从商品表临时读取？如果后来商品标价改变，哪些历史数据应该保留？

再解释本题为什么用整数分，以及“同一订单同一商品只有一条明细”应该限制哪个组合。

### 第二题：自行建表

在 `schema.sql` 创建四张表，落实全部主键、外键、非空、默认、唯一、整数存储类别与范围约束。不要把商品名称、顾客姓名复制进明细，也不要加不属于规则的“每张订单至少一条明细”限制。

建表文件不包含数据导入与查询；具体 DDL 由你编写。

### 第三题：导入并检查固定数据

在新空库完成建表后导入 `seed.sql`。自行核对各表行数，并确认同名顾客、没有订单的顾客、从未购买的商品、没有明细的订单和零元明细均能保存。

检查脚手架里省略的订单状态、备注、明细数量及顾客邮箱采用所需默认行为；检查至少一条成交单价不等于当前标价的记录确实合法。临时检查可在命令行进行，不要求提交额外查询。

### 第四题：逐个验证约束

依照“自测”逐一读入全部探针；每个文件只包含一次独立写入并回滚。既要拒绝负价、小数分、非法数量、重复明细和不存在的引用，也要接纳免费商品、数量边界、默认数量和不同于标价的成交价。

探针预期报错与脚本损坏不同；缺表、列名不符或语法错误不能算成功验证了约束。需要修正时重建新空库，不改固定数据或探针。

### 第五题：已付款订单的每条明细小计

写入 `1.sql`。只查看 `orders.status = 'paid'` 的订单。

一行代表**一条真实明细**，依次输出订单编号（别名 `order_id`）、`order_no`、商品编号（别名 `product_id`）、商品名称（别名 `product_name`）、`quantity`、`unit_price_cents`、本行数量乘成交单价（别名 `line_total_cents`），共七列。金额仍以整数分输出，不转元、不舍入。

按订单编号升序，再按商品编号升序；保留所有明细，不限数量。零元明细要保留，没有明细的订单在本题不产生占位行。不要按订单分组，也不要拿商品当前标价计算历史小计。

### 第六题：按已付款订单统计

写入 `2.sql`。只查看状态为 `'paid'` 的订单，一行代表**一张已付款订单**，包括没有明细的订单。

依次输出订单编号（别名 `order_id`）、`order_no`、真实明细条数（别名 `line_count`）、所有明细小计之和（别名 `total_cents`），共四列。这里的条数是商品种类对应的明细行数，不是数量之和；金额以整数分输出。按 `total_cents` 降序，再按订单编号升序；金额并列全部保留，不限数量。

**没有明细时，本题要求 `line_count` 为 `0`，`total_cents` 为 SQL 的 `NULL`**，表示没有求和样本；不要替换为 `0` 或文本。非空的零元明细参与计数且贡献 `0`。按 SQLite 默认排序，本题降序时空总额排最后。输出的非聚合列明确参与分组，不依赖分组裸列。

提示：先确定一张订单会匹配多少条明细，再确认是数占位行还是真实明细。不要额外把同一顾客的其他订单连进来，导致本订单明细重复。

### 第七题：从未出现在已付款订单中的商品

写入 `3.sql`。找出**没有出现在任何 `'paid'` 订单明细中**的商品。只在草稿或已取消订单中出现，仍符合条件；出现在已付款订单的零元明细中，也算已经出现。

一行代表**一种商品**，每个编号只出现一次。依次输出商品编号（别名 `product_id`）、`sku`、`name`，按商品编号升序，不限数量。包括完全没有明细关联的商品。

提示：可以先确定已付款订单里出现过的商品编号集合，再判断哪些商品不属于它；也可用其他合理写法。不要把“存在一笔非付款订单”当成“从未出现在付款订单”。

### 第八题：解释金额与空订单边界

在 `answers.md` 逐项回答：

1. 仅声明 `INTEGER` 为什么不能保证金额一定按整数分保存？金额范围检查与非空检查分别承担什么职责？
2. 为什么同一订单同一商品用不同成交价再写一行仍应失败，而相同商品在另一张订单中应成功？
3. 第五题中的一行、第六题中的一行分别是什么？为什么 `SUM(quantity)` 不能当明细条数，当前标价也不能当历史成交价？
4. 没有明细与只有零元明细的订单有什么区别？为什么计数占位行或将空总额当成一条零价明细会误解数据？
5. 为什么商品只出现在已取消订单中仍应进入第七题，而免费赠品出现在已付款订单中却不应进入？

## 使用方式

先完成第二题，把自己的建表语句写入 `schema.sql`。从项目根目录执行：

```sh
cd sql-exercise/cs50-sql/week-2/practice/05-orders
sqlite3 practice.db
```

进入 SQLite 后逐行执行以下命令；点命令不要加分号：

```text
PRAGMA foreign_keys=ON;
PRAGMA foreign_keys;
.read schema.sql
.tables
.schema
.read seed.sql
.headers on
.mode box
```

确认外键开关返回 `1`；确认所有目标表及约束确实存在，才导入数据。**空白作答文件运行时没有报错，不代表完成或通过**。`seed.sql` 不是幂等脚本：重复导入会碰到重复键，不能借用忽略冲突的写法掩盖问题。每次重建请退出 SQLite 后使用另一个不存在的数据库文件名，再依次建表、导入一次；保留已有数据库供自己比较。

外键必须在**每次连接**时开启；探针已自带开关。第四题按下面清单一次读入一个文件，例如：

```text
.read probes/01-duplicate-customer-id.sql
```

每个探针都只有一次写入，用 `BEGIN` 与 `ROLLBACK` 包住，结束后不保留该次写入。它们是本题提供的边界测试脚手架，不要求学习本周之外的事务编程，也不要修改探针来适应漏掉的约束。应在没有未提交操作的连接中运行；读完一个再运行下一个。**标为“失败”的探针报预期约束错误才是符合要求，出现这种错误不表示测试过程失败**；其他语法错误、找不到表或列、锁定错误均不算通过。

写好三份查询后再分别执行：

```text
.read 1.sql
.read 2.sql
.read 3.sql
.quit
```

## 自测

固定数据导入后应为：`customers` 5 行、`products` 6 行、`orders` 6 行、`order_items` 9 行。可用 `.tables`、`.schema` 和自己编写的计数查询检查。下表只是 AI 拟题经本地验证的形状；列名、完整内容和排序还须逐项对照题意，不能只看行列数。

| 查询 | 预期行数 | 预期列数 |
|---|---:|---:|
| 第 5 题 / `1.sql` | 6 | 7 |
| 第 6 题 / `2.sql` | 4 | 4 |
| 第 7 题 / `3.sql` | 2 | 3 |

本套共 **40 个独立探针**，正向边界和非法写入分开文件；都应在导入原始固定数据后运行。省略默认字段的成功探针配合 `.schema` 核对默认定义；固定数据也有省略默认字段的记录，可自行检查。

| 探针文件 | 预期 | 单独核对的规则 |
|---|---|---|
| [`01-duplicate-customer-id.sql`](probes/01-duplicate-customer-id.sql) | 失败 | 顾客编号不能重复 |
| [`02-null-customer-name.sql`](probes/02-null-customer-name.sql) | 失败 | 顾客姓名不能为空 |
| [`03-duplicate-email.sql`](probes/03-duplicate-email.sql) | 失败 | 非空顾客邮箱不能重复 |
| [`04-same-name-null-email.sql`](probes/04-same-name-null-email.sql) | 成功 | 不同顾客可同名，省略邮箱也允许多个空值 |
| [`05-duplicate-product-id.sql`](probes/05-duplicate-product-id.sql) | 失败 | 商品编号不能重复 |
| [`06-duplicate-sku.sql`](probes/06-duplicate-sku.sql) | 失败 | 商品代码不能重复 |
| [`07-null-sku.sql`](probes/07-null-sku.sql) | 失败 | 商品代码不能为空 |
| [`08-null-product-name.sql`](probes/08-null-product-name.sql) | 失败 | 商品名称不能为空 |
| [`09-same-product-name.sql`](probes/09-same-product-name.sql) | 成功 | 不同代码的商品可同名 |
| [`10-null-price.sql`](probes/10-null-price.sql) | 失败 | 商品标价不能为空 |
| [`11-negative-price.sql`](probes/11-negative-price.sql) | 失败 | 商品标价不能为负数 |
| [`12-fractional-price.sql`](probes/12-fractional-price.sql) | 失败 | 商品标价不能存小数分 |
| [`13-text-price.sql`](probes/13-text-price.sql) | 失败 | 商品标价不能存普通文本 |
| [`14-zero-price.sql`](probes/14-zero-price.sql) | 成功 | 商品标价允许零分 |
| [`15-duplicate-order-id.sql`](probes/15-duplicate-order-id.sql) | 失败 | 订单编号不能重复 |
| [`16-duplicate-order-no.sql`](probes/16-duplicate-order-no.sql) | 失败 | 订单号不能重复 |
| [`17-null-order-no.sql`](probes/17-null-order-no.sql) | 失败 | 订单号不能为空 |
| [`18-missing-customer.sql`](probes/18-missing-customer.sql) | 失败 | 订单不能引用不存在的顾客 |
| [`19-null-customer-key.sql`](probes/19-null-customer-key.sql) | 失败 | 订单所属顾客编号不能为空 |
| [`20-unknown-order-status.sql`](probes/20-unknown-order-status.sql) | 失败 | 订单状态只允许三个规定值 |
| [`21-null-order-status.sql`](probes/21-null-order-status.sql) | 失败 | 显式空状态不会自动变成草稿 |
| [`22-default-order-status.sql`](probes/22-default-order-status.sql) | 成功 | 允许省略状态与备注，且允许新订单无明细 |
| [`23-duplicate-item-pair.sql`](probes/23-duplicate-item-pair.sql) | 失败 | 同订单同商品不能通过换价格再写一行 |
| [`24-same-product-other-order.sql`](probes/24-same-product-other-order.sql) | 成功 | 不同订单可以买同一商品且成交价可以不同 |
| [`25-missing-order.sql`](probes/25-missing-order.sql) | 失败 | 明细不能引用不存在的订单 |
| [`26-missing-product.sql`](probes/26-missing-product.sql) | 失败 | 明细不能引用不存在的商品 |
| [`27-null-order-key.sql`](probes/27-null-order-key.sql) | 失败 | 明细组合主键中的订单编号不能为空 |
| [`28-null-product-key.sql`](probes/28-null-product-key.sql) | 失败 | 明细组合主键中的商品编号不能为空 |
| [`29-null-quantity.sql`](probes/29-null-quantity.sql) | 失败 | 数量不能为空 |
| [`30-zero-quantity.sql`](probes/30-zero-quantity.sql) | 失败 | 数量下界为一，零不合法 |
| [`31-excessive-quantity.sql`](probes/31-excessive-quantity.sql) | 失败 | 数量不能超过九十九 |
| [`32-fractional-quantity.sql`](probes/32-fractional-quantity.sql) | 失败 | 数量必须存整数 |
| [`33-text-quantity.sql`](probes/33-text-quantity.sql) | 失败 | 数量不能存普通文本 |
| [`34-default-quantity.sql`](probes/34-default-quantity.sql) | 成功 | 省略数量应采用合法的一件默认值 |
| [`35-maximum-quantity.sql`](probes/35-maximum-quantity.sql) | 成功 | 允许九十九件的上边界 |
| [`36-null-unit-price.sql`](probes/36-null-unit-price.sql) | 失败 | 成交单价不能为空 |
| [`37-negative-unit-price.sql`](probes/37-negative-unit-price.sql) | 失败 | 成交单价不能为负数 |
| [`38-fractional-unit-price.sql`](probes/38-fractional-unit-price.sql) | 失败 | 成交单价不能存小数分 |
| [`39-text-unit-price.sql`](probes/39-text-unit-price.sql) | 失败 | 成交单价不能存普通文本 |
| [`40-zero-unit-price.sql`](probes/40-zero-unit-price.sql) | 成功 | 成交单价允许零分且可以不同于当前标价 |

## 来源与致谢

本套情境、题目和全部人物、商品或作品数据均为 **AI 原创拟题、虚构数据**，不是 CS50 官方 Pset，也不表示学习者已经完成 Week 2。知识范围对照 [CS50 SQL Week 2 官方笔记](https://cs50.harvard.edu/sql/notes/2/)，课程由 CS50 / Harvard University 提供，课程资料许可见 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本套未复制课堂数据或官方作业题目。

SQLite 行为核对：[建表与约束](https://sqlite.org/lang_createtable.html)、[外键及逐连接启用](https://sqlite.org/foreignkeys.html)、[类型亲和性](https://sqlite.org/datatype3.html)。普通表中的组合主键需显式阻止键列为 `NULL`；可空 `UNIQUE` 列允许多个 `NULL`；`CHECK` 不能单独替代 `NOT NULL`。这里只使用 Week 2 的设计、建表与约束，以及 Week 0/1 的查询，不要求触发器、CTE、窗口函数或 ORM。

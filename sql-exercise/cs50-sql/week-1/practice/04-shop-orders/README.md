# 商店订单：明细粒度与金额

本套为 **AI 原创中文练习**，共 8 题；情境、固定数据和题目均为原创，不是官方 Psets 翻译。一张订单可以有多条商品明细和多笔付款。这两种一对多关系各自成立；本组区分商品行、订单和顾客三个统计层级。

## 建库与运行

每套题组使用各自目录内的独立 `practice.db`，不要共用其他套或官方 Psets 的数据库。先在仓库根目录运行：

```sh
cd sql-exercise/cs50-sql/week-1/practice/04-shop-orders
sqlite3 -bail practice.db < setup.sql
sqlite3 -bail practice.db < self-test.sql
```

`setup.sql` 是已给定的建表和插入数据脚手架，不要求学习者设计表或先学写入语句。**再次运行会删除并重建本题组同名表、重置固定数据；不会改动任何 `.sql` 作答文件。** 请只在本题组独立练习库运行。

先阅读下方结构及逐题要求，再在对应编号文件的空白处作答。每题通常一条查询；01-library 第 1 题与 02-course-enrollment 第 1 题分别要求两条独立对照查询，其余题一条即可。当前套的例外以逐题正文为准。

运行已写好的答案，例如第 1 题（两条对照时会连续显示两个结果）：

```sh
sqlite3 -bail -header -column practice.db < 1.sql
```

查看输入表结构可以运行：

```sh
sqlite3 -bail practice.db '.schema'
```

使用交互终端时，每个新连接先执行 `PRAGMA foreign_keys = ON;`。上方 setup/self-test 已各自启用外键。无需 check50 或 submit50。

## 数据字典与关系

一个 customers 对应零到多张 orders；一张 orders 对应零到多条 order_items，也对应零到多笔 payments；一件 products 可出现在多条明细中。所有外键不可空。空订单、少付、多付都是特意保留的固定情境，金额判断以题目口径为准。

不同表的同名字段需按所属表区分，以数字 ID 表示对象身份；查询输出可以包含重名行，不能仅因显示名称相同便合并对象。未指定的额外条件不要自行添加。表中未专门说明可空的列均不可空（主键 ID 作为身份不得缺失）；主键及外键已由脚手架给定。

### `customers`

`id`：顾客身份；`name`：显示姓名，允许重名。

固定规模：5 行、2 列。

### `products`

`id`：商品身份；`name`：商品名可重复；`category`：分类，NULL 表示未分类。

固定规模：5 行、3 列。

### `orders`

`id`：订单身份；`customer_id`：顾客；`order_date`：YYYY-MM-DD；`status` 为 `paid`（业务标记已付款）、`pending`（待处理）或 `cancelled`（取消）。这是业务标签，不保证实际付款合计等于商品合计。

固定规模：9 行、4 列。

### `order_items`

`order_id`、`line_no` 合起来唯一；`product_id`：商品；`quantity`：件数，正整数；`unit_price`：下单时单价，单位元，固定数据为整数。每行金额为件数乘单价，不含运费折扣；所有字段不可空。

固定规模：11 行、5 列。

### `payments`

`id`：付款记录身份；`order_id`：所属订单；`amount`：实付金额，单位元，不可空；`method` 为 `card`（银行卡）或 `cash`（现金），本组不按支付方式筛选。

固定规模：11 行、4 列。

## 作答要求

本题组每题一条查询。下列每题已说明一行的含义、输出列及顺序、边界与排序；无需使用 CTE、窗口函数、视图或 ORM。`COALESCE` 在本套中只需理解为把 NULL 换成题目指定值；它不会创造缺失记录。

### 第 1 题：商品行明细

对 order_date 从 2026-07-01 至 2026-07-31（包含两端）且 orders.status = 'paid' 的订单，列出已有商品明细。每行代表一个 order_id 与 line_no 的组合，不按商品或订单合并，空订单不产生明细行。列依次为 order_id、line_no、product_id、products.name AS product_name、quantity、本行 quantity × unit_price AS line_total（元）。category 为 NULL 不排除商品。先按 order_id，再按 line_no 升序，无数量上限。

作答文件：[1.sql](1.sql)。

### 第 2 题：每张订单的商品合计

统计 order_date 从 2026-07-01 至 2026-07-31（包含两端）、orders.status = 'paid' 的每张订单商品金额。每行代表一张订单，金额为所有明细的 quantity × unit_price 之和，与 payments 无关；没有商品明细也保留，金额为 0。列依次为 orders.id AS order_id、customer_id、商品金额 AS order_total（元）。NULL category 不影响金额。按 order_id 升序，无数量上限。

作答文件：[2.sql](2.sql)。

### 第 3 题：按顾客汇总订单与金额

只统计 order_date 从 2026-07-01 至 2026-07-31（包含两端）且 orders.status = 'paid' 的订单。每行代表一名至少有一张此类订单的顾客；顾客按 ID 区分，同名不合并。列依次为 customers.id AS customer_id、name AS customer_name、订单数 AS order_count、这些订单商品总金额 AS total_amount（元）。空订单仍算一张，商品金额为 0；payments 不决定商品金额，NULL category 不影响。先按 total_amount 降序，再按 customer_id 升序，无数量上限。

作答文件：[3.sql](3.sql)。

### 第 4 题：商品与付款分别核对

对 order_date 从 2026-07-01 至 2026-07-31（包含两端）、orders.status = 'paid' 的每张订单，同时列出全部商品金额与全部实付金额。每行一张订单，列依次为 orders.id AS order_id、商品合计 AS order_total、实付合计 AS paid_total（金额均为元）。无明细合计为 0，无付款合计为 0；两边各按原始记录贡献一次，多笔付款不能重复累计商品金额，多条商品也不能重复累计付款。NULL category 无影响。按 order_id 升序，无数量上限。

作答文件：[4.sql](4.sql)。

### 第 5 题：找出仍欠款的订单

在 order_date 从 2026-07-01 至 2026-07-31（包含两端）、orders.status = 'paid' 的订单中，找出商品合计严格大于实付合计的订单；业务 status 不能替代金额比较。每行代表一张欠款订单，列依次为 orders.id AS order_id、商品合计减实付合计 AS amount_due（元）。无明细或无付款时该侧金额按 0；足额或多付均不出现，NULL category 无影响。先按 amount_due 降序，再按 order_id 升序，无数量上限。

作答文件：[5.sql](5.sql)。

### 第 6 题：商品销量达到门槛

只计 order_date 从 2026-07-01 至 2026-07-31（包含两端）、orders.status = 'paid' 的商品明细，找出销售件数合计至少为 3 的商品。每行一个 product_id，同名商品分开统计；件数不是明细条数。列依次为 products.id AS product_id、name AS product_name、总件数 AS units_sold、商品金额合计 AS revenue（元，不用实付金额）。category 为 NULL 不排除；无销量商品不达门槛。先按 units_sold 降序，再按 product_id 升序，无数量上限。

作答文件：[6.sql](6.sql)。

### 第 7 题：当月没有已付款订单的顾客

找出没有任何 order_date 从 2026-07-01 至 2026-07-31（包含两端）、orders.status = 'paid' 订单的顾客。从未下单、仅其他月份下单、当月只有 pending 或 cancelled 都符合；有符合条件的空订单仍算有订单。每行一名顾客，列依次为 customers.id AS customer_id、name AS customer_name。商品 category 是否 NULL、是否有付款不改变判断。按 customer_id 升序，无数量上限。

作答文件：[7.sql](7.sql)。

### 第 8 题：买过两种同名商品的顾客

找出在 order_date 从 2026-07-01 至 2026-07-31（包含两端）、orders.status = 'paid' 的订单中，既买过 product_id = 1、又买过 product_id = 3 的顾客；可以来自不同订单。两种商品的 name 都是 'Tea'，仍是两个身份，不能用名称交集代替 ID。每行一名顾客，列依次为 customers.id AS customer_id、name AS customer_name；同名顾客分开，NULL category 不影响。按 customer_id 升序，无数量上限。

作答文件：[8.sql](8.sql)。

## 输入自测与结果规模

`self-test.sql` 可独立运行且可重复运行，不依赖先运行其他检查脚本。**它不能判题**：只验证输入库结构、固定行数、空值数量、数据库与外键完整性，不读取 `1.sql`～`8.sql`，也不包含题目答案查询。成功时首个结果为 `ok|31`（`input_check|passed_checks`），随后逐表输出 `table_name|expected_columns|expected_rows|actual_rows`。失败会触发约束错误或 SQL 错误；`-bail` 让命令立即停止，应先核对当前路径、练习库和 setup。

| 表 | expected_columns | expected_rows | actual_rows（完整输入库） |
|---|---:|---:|---:|
| `customers` | 2 | 5 | 5 |
| `products` | 3 | 5 | 5 |
| `orders` | 4 | 9 | 9 |
| `order_items` | 5 | 11 | 11 |
| `payments` | 4 | 11 | 11 |

以下仅为固定数据上经本地验证的预计结果规模，不是答案；同样行列数不能证明正确。完整结果、列名、重复次数和必要排序仍需检查。两条对照查询分别列出规模。

| 题号 | 预计行数 | 预计列数 |
|---|---:|---:|
| 1 | 7 | 6 |
| 2 | 5 | 3 |
| 3 | 3 | 4 |
| 4 | 5 | 3 |
| 5 | 1 | 2 |
| 6 | 3 | 4 |
| 7 | 2 | 2 |
| 8 | 1 | 2 |

## 检查与继续练习

可以每天只写少量题，也可以按题号请求检查。当前套按“检查 → 自己修改 → 再检查”循环，当前套 8 题均无正确性问题后再进入下一套；可选优化建议不阻止通过。检查意见直接在对话反馈，AI 不覆盖你的作答、不生成 review.md。需要帮助时先给思路与提示，不提前解答。

## 知识范围与来源

知识对齐 [CS50 SQL Week 1 官方笔记](https://cs50.harvard.edu/sql/notes/1/) 的关系、子查询、JOIN、集合与分组，并衔接 Week 0 的筛选、聚合与排序。官方课程归 CS50 / Harvard University；本题组未复制官方题目或数据。建表、插入固定数据及自测断言仅是运行脚手架。

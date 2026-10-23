# 小店订单

金额用整数分保存，`1250` 表示 12.50 元。商品当前标价和下单时的成交价可能不同，成交价要留在明细里。先在 `design.md` 说明，再在 `schema.sql` 建表，然后导入 `seed.sql`。查询写在 `1.sql`～`3.sql`。新连接要开启外键。

只声明 INTEGER 还不能拒绝小数或普通文本。需要拒绝时，可以用 `typeof(列)` 检查实际存储类别是不是 `integer`。

表：`customers`

| 字段 | 含义 |
|---|---|
| `id` | 整数主键 |
| `name` | 姓名，必须填写，允许同名 |
| `email` | 可以是 NULL；填了的话必须唯一 |

表：`products`

| 字段 | 含义 |
|---|---|
| `id` | 整数主键 |
| `sku` | 商品代码，必须填写且唯一 |
| `name` | 商品名，必须填写，允许同名 |
| `price_cents` | 当前标价，必须是大于等于 0 的整数分 |

表：`orders`。一张订单可以暂时没有明细。

| 字段 | 含义 |
|---|---|
| `id` | 整数主键 |
| `order_no` | 订单号，必须填写且唯一 |
| `customer_id` | 顾客编号，必须填写，引用 `customers.id` |
| `status` | `draft` 草稿，`paid` 已付款，`cancelled` 已取消；省略时为 `draft` |
| `note` | 备注，可以是 NULL |

表：`order_items`。一行是某订单中的一种商品。

| 字段 | 含义 |
|---|---|
| `order_id` | 订单编号，必须填写，引用 `orders.id` |
| `product_id` | 商品编号，必须填写，引用 `products.id` |
| `quantity` | 件数，必须是 1 到 99 的整数；省略时为 1 |
| `unit_price_cents` | 成交单价，必须是大于等于 0 的整数分 |

`order_id` 和 `product_id` 共同作为主键。不要另存可以由明细算出的总价。

## 题目

### 1. 区分订单和明细

在 `design.md` 说明订单和明细各自一行代表什么。为什么成交价不能只看商品当前标价？

### 2. 自行建表

在 `schema.sql` 按上表创建四张表。

### 3. 导入数据

导入 `seed.sql`。确认有还没写明细的订单，也有成交价和当前标价不同的明细。

### 4. 验证约束

逐个运行探针。每个文件都会回滚。

| 文件 | 结果 | 原因 |
|---|---|---|
| `probes/01-duplicate-customer-id.sql` | 拒绝 | 顾客编号不能重复 |
| `probes/02-null-customer-name.sql` | 拒绝 | 顾客姓名不能为空 |
| `probes/03-duplicate-email.sql` | 拒绝 | 非空顾客邮箱不能重复 |
| `probes/04-same-name-null-email.sql` | 成功 | 不同顾客可同名，省略邮箱也允许多个空值 |
| `probes/05-duplicate-product-id.sql` | 拒绝 | 商品编号不能重复 |
| `probes/06-duplicate-sku.sql` | 拒绝 | 商品代码不能重复 |
| `probes/07-null-sku.sql` | 拒绝 | 商品代码不能为空 |
| `probes/08-null-product-name.sql` | 拒绝 | 商品名称不能为空 |
| `probes/09-same-product-name.sql` | 成功 | 不同代码的商品可同名 |
| `probes/10-null-price.sql` | 拒绝 | 商品标价不能为空 |
| `probes/11-negative-price.sql` | 拒绝 | 商品标价不能为负数 |
| `probes/12-fractional-price.sql` | 拒绝 | 商品标价不能存小数分 |
| `probes/13-text-price.sql` | 拒绝 | 商品标价不能存普通文本 |
| `probes/14-zero-price.sql` | 成功 | 商品标价允许零分 |
| `probes/15-duplicate-order-id.sql` | 拒绝 | 订单编号不能重复 |
| `probes/16-duplicate-order-no.sql` | 拒绝 | 订单号不能重复 |
| `probes/17-null-order-no.sql` | 拒绝 | 订单号不能为空 |
| `probes/18-missing-customer.sql` | 拒绝 | 订单不能引用不存在的顾客 |
| `probes/19-null-customer-key.sql` | 拒绝 | 订单所属顾客编号不能为空 |
| `probes/20-unknown-order-status.sql` | 拒绝 | 订单状态只允许三个规定值 |
| `probes/21-null-order-status.sql` | 拒绝 | 显式空状态不会自动变成草稿 |
| `probes/22-default-order-status.sql` | 成功 | 允许省略状态与备注，且允许新订单无明细 |
| `probes/23-duplicate-item-pair.sql` | 拒绝 | 同订单同商品不能通过换价格再写一行 |
| `probes/24-same-product-other-order.sql` | 成功 | 不同订单可以买同一商品且成交价可以不同 |
| `probes/25-missing-order.sql` | 拒绝 | 明细不能引用不存在的订单 |
| `probes/26-missing-product.sql` | 拒绝 | 明细不能引用不存在的商品 |
| `probes/27-null-order-key.sql` | 拒绝 | 明细组合主键中的订单编号不能为空 |
| `probes/28-null-product-key.sql` | 拒绝 | 明细组合主键中的商品编号不能为空 |
| `probes/29-null-quantity.sql` | 拒绝 | 数量不能为空 |
| `probes/30-zero-quantity.sql` | 拒绝 | 数量下界为一，零不合法 |
| `probes/31-excessive-quantity.sql` | 拒绝 | 数量不能超过九十九 |
| `probes/32-fractional-quantity.sql` | 拒绝 | 数量必须存整数 |
| `probes/33-text-quantity.sql` | 拒绝 | 数量不能存普通文本 |
| `probes/34-default-quantity.sql` | 成功 | 省略数量应采用合法的一件默认值 |
| `probes/35-maximum-quantity.sql` | 成功 | 允许九十九件的上边界 |
| `probes/36-null-unit-price.sql` | 拒绝 | 成交单价不能为空 |
| `probes/37-negative-unit-price.sql` | 拒绝 | 成交单价不能为负数 |
| `probes/38-fractional-unit-price.sql` | 拒绝 | 成交单价不能存小数分 |
| `probes/39-text-unit-price.sql` | 拒绝 | 成交单价不能存普通文本 |
| `probes/40-zero-unit-price.sql` | 成功 | 成交单价允许零分且可以不同于当前标价 |

### 5. 已付款订单的明细小计

写在 `1.sql`。

列出状态为 `paid` 的订单明细。每行是一条明细。写出订单编号、订单号、商品编号、商品名、件数、成交单价和这一行的金额。金额仍用整数分，用成交价而不是当前标价。

### 6. 按已付款订单统计

写在 `2.sql`。

统计每张已付款订单有多少条明细、金额一共多少。没有明细的订单也要留下：条数为 0，金额保持 NULL，不要写成 0。写出订单编号、订单号、条数和金额。

### 7. 没出现在已付款订单里的商品

写在 `3.sql`。

找出没有出现在任何已付款订单明细中的商品。只出现在草稿或已取消订单里的也算。写出商品编号、代码和名称。

### 8. 解释金额边界

在 `answers.md` 说明：为什么只声明 INTEGER 不能保证金额一定是整数分？同一订单同一商品换个价格再写一行为什么应该失败？第 5 题和第 6 题的一行有什么不同？

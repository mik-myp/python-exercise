# 读书会资料

作者、图书和署名要分开保存。同名作者、同名书都可能是不同对象。先在 `design.md` 说明，再在 `schema.sql` 建表，然后导入 `seed.sql`。查询写在 `1.sql`～`3.sql`。新连接要开启外键。

表：`authors`。一行是一名作者。

| 字段 | 含义 |
|---|---|
| `id` | 整数主键 |
| `name` | 姓名，必须填写，允许同名 |
| `country` | 国家，可以是 NULL |
| `contact_email` | 邮箱，可以是 NULL；填了的话必须唯一 |

表：`books`。一行是一份按 ISBN 区分的书。

| 字段 | 含义 |
|---|---|
| `id` | 整数主键 |
| `title` | 书名，必须填写，允许同名 |
| `isbn` | 编号，必须填写且唯一 |
| `publication_year` | 出版年，可以是 NULL；填写时须在 1900 到 2100 之间，含两端 |

表：`book_authors`。一行是某本书的一位署名作者。

| 字段 | 含义 |
|---|---|
| `book_id` | 图书编号，必须填写，引用 `books.id` |
| `author_id` | 作者编号，必须填写，引用 `authors.id` |
| `credit_order` | 署名顺序，必须是 1 到 5 的整数，数字越小越靠前 |

`book_id` 和 `author_id` 共同作为主键。同一本书不能有两位作者占用同一个顺序。允许作者暂时没有书，也允许书暂时没有作者。

## 题目

### 1. 拆开对象与关系

在 `design.md` 说明三张表各自一行代表什么。如果把邮箱复制到每本书，作者改邮箱会怎样？为什么姓名和书名都不能唯一？

### 2. 自行建表

在 `schema.sql` 按上表创建三张表。不要把姓名或书名复制到署名表。

### 3. 导入资料

导入 `seed.sql`。确认同名作者和同名书都还在，未知年份是 NULL。

### 4. 验证约束

逐个运行探针。每个文件都会回滚。

| 文件 | 结果 | 原因 |
|---|---|---|
| `probes/01-duplicate-author-id.sql` | 拒绝 | 作者编号不能重复 |
| `probes/02-null-author-name.sql` | 拒绝 | 作者姓名不能为空 |
| `probes/03-same-author-name.sql` | 成功 | 不同作者可以同名 |
| `probes/04-duplicate-email.sql` | 拒绝 | 非空联系邮箱不能重复 |
| `probes/05-omitted-optional-fields.sql` | 成功 | 允许省略国家与邮箱，且已有空邮箱不妨碍新增 |
| `probes/06-duplicate-book-id.sql` | 拒绝 | 图书编号不能重复 |
| `probes/07-null-book-title.sql` | 拒绝 | 图书标题不能为空 |
| `probes/08-same-book-title.sql` | 成功 | 不同编号与不同藏书号的书可以同名 |
| `probes/09-duplicate-isbn.sql` | 拒绝 | 图书的指定唯一编号不能重复 |
| `probes/10-null-isbn.sql` | 拒绝 | 图书的指定唯一编号不能为空 |
| `probes/11-unknown-year.sql` | 成功 | 允许显式空出版年份 |
| `probes/12-omitted-year.sql` | 成功 | 省略年份时采用空值 |
| `probes/13-year-below-minimum.sql` | 拒绝 | 一八九九年早于允许范围 |
| `probes/14-year-above-maximum.sql` | 拒绝 | 二一零一年晚于允许范围 |
| `probes/15-minimum-year.sql` | 成功 | 允许一九零零年边界 |
| `probes/16-maximum-year.sql` | 成功 | 允许二一零零年边界 |
| `probes/17-duplicate-author-pair.sql` | 拒绝 | 同一本书同一作者不能重复，即使换署名顺序 |
| `probes/18-duplicate-credit-position.sql` | 拒绝 | 同一本书不能把一个署名顺序分给不同作者 |
| `probes/19-same-position-other-book.sql` | 成功 | 同一作者可在不同书中使用相同署名顺序 |
| `probes/20-missing-book.sql` | 拒绝 | 署名不能引用不存在的书 |
| `probes/21-missing-author.sql` | 拒绝 | 署名不能引用不存在的作者 |
| `probes/22-null-book-key.sql` | 拒绝 | 组合主键中的书编号不能为空 |
| `probes/23-null-author-key.sql` | 拒绝 | 组合主键中的作者编号不能为空 |
| `probes/24-null-credit-order.sql` | 拒绝 | 署名顺序不能为空 |
| `probes/25-credit-order-below-minimum.sql` | 拒绝 | 零不是允许的署名顺序 |
| `probes/26-credit-order-above-maximum.sql` | 拒绝 | 六超过允许的署名顺序 |
| `probes/27-fractional-credit-order.sql` | 拒绝 | 小数不在允许的整数顺序集合中 |
| `probes/28-maximum-credit-order.sql` | 成功 | 允许最大署名顺序五，并允许之前的位置空缺 |

### 5. 未知出版年的署名

写在 `1.sql`。

列出出版年未知的书及其署名。没有作者的书也要留下一行，作者信息为空。写出图书编号、书名、作者编号、作者姓名和署名顺序。

### 6. 每位作者的图书数

写在 `2.sql`。

统计每位作者有多少本不同的书。没有书的作者也要留下，数量为 0。写出作者编号、姓名和数量，数量多的在前。

### 7. 某位作者的合著者

写在 `3.sql`。

找出和作者编号 1 共同署名过至少一本书的其他作者。本人不要出现，每人只出现一次。写出作者编号、姓名和国家。

### 8. 解释身份和空关联

在 `answers.md` 说明：为什么不能按姓名互换两位林青？组合主键和“同一本书的署名顺序唯一”分别防止什么？没有作者的书为什么还能有一行，没有书的作者数量为什么是 0？

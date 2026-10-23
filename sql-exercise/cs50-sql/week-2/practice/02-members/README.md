# 社区会员卡

每行是一名会员，用编号区分，不靠姓名。在 `schema.sql` 建表，导入 `seed.sql`，查询写在 `1.sql`～`3.sql`。

表：`members`

| 字段 | 含义 |
|---|---|
| `id` | 整数主键 |
| `name` | 必须填写，不能是空字符串，允许同名 |
| `email` | 可以是 NULL；填了的话必须唯一 |
| `level` | 必须填写，只允许 `standard` 或 `plus`；省略时为 `standard` |
| `credits` | 必须填写的整数，不能小于 0；省略时为 0 |

## 题目

### 1. 一行代表谁

在 `design.md` 回答：两个人都叫 Ada 时，能否只靠姓名识别？没有邮箱的人是否应该被排除？

### 2. 创建会员表

在 `schema.sql` 按上表创建 `members`。

### 3. 导入六名会员

导入 `seed.sql`。有些插入省略了等级或积分，记下它们最后保存的值。

### 4. 验证规则

逐个运行探针。每个文件都会回滚。

| 文件 | 结果 |
|---|---|
| `probes/01-null-email.sql` | 成功 |
| `probes/02-defaults.sql` | 成功 |
| `probes/03-zero-credits.sql` | 成功 |
| `probes/04-empty-name.sql` | 拒绝 |
| `probes/05-duplicate-email.sql` | 拒绝 |
| `probes/06-unknown-level.sql` | 拒绝 |
| `probes/07-negative-credits.sql` | 拒绝 |
| `probes/08-null-level.sql` | 拒绝 |
| `probes/09-null-credits.sql` | 拒绝 |

### 5. 可兑换的 plus 会员

写在 `1.sql`。

找出等级为 `plus` 且积分大于 0 的会员。写出编号、姓名和积分，积分高的在前。

### 6. 按等级统计

写在 `2.sql`。

按等级统计人数和积分总和。写出等级、人数和积分总和。

### 7. 没有邮箱的会员

写在 `3.sql`。

找出邮箱为 NULL 的会员。写出编号和姓名。不是查空字符串。

### 8. 三种区别

在 `answers.md` 说明：省略等级和显式写入 NULL 有什么不同？为什么姓名只要求非空还不够？为什么邮箱唯一仍允许多人没有邮箱？

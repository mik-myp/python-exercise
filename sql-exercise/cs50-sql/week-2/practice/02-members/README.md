# 社区会员卡

AI 拟题 · Week 2 · 8 题。社区需要记录会员等级和积分，允许会员暂不提供邮箱，但已经提供的邮箱不能重复。所有人名与邮箱均为虚构。

## 第 1 题：一行代表谁

在 `design.md` 回答：两个人都叫 `Ada` 时，能否仅凭姓名识别会员？没有邮箱的人是否应该被排除在系统之外？本套每行代表一个会员，使用独立编号识别。

## 第 2 题：创建会员表

在 `schema.sql` 中创建 `members`，字段及规则如下：

| 列 | 要求 |
|---|---|
| `id` | INTEGER，主键 |
| `name` | TEXT，必须填写，拒绝 NULL 与空字符串 `''`；允许同名。本套不要求清除空白字符 |
| `email` | TEXT，可为 NULL；非 NULL 值必须唯一，不做邮箱格式或大小写归一化检查 |
| `level` | TEXT，必须非空，只允许 `'standard'`、`'plus'`；省略时默认 `'standard'` |
| `credits` | INTEGER，必须非空；数值不得小于 0；省略时默认 0 |

本套积分输入以整数和 NULL 为测试范围，不额外要求拒绝任意非数字文本；声明亲和性与严格类型的差异已在类型观察室练习。不要把可选邮箱改成非空，也不要把姓名设为唯一。

## 第 3 题：导入六名会员

执行提供的 `seed.sql`，应成功导入 6 行、5 列。留意有的 INSERT 省略了 `level` 或 `credits`：在 `answers.md` 记录这些行最后保存的值，别只检查是否报错。

## 第 4 题：验证规则与边界

逐个执行 `probes/` 文件，并在 `answers.md` 记录预期与实际是否一致。每个探针都会回滚，不改变原来的 6 行。

| 文件 | 预期 |
|---|---|
| `01-null-email.sql` | 成功：可以再添加一个没有邮箱的会员 |
| `02-defaults.sql` | 成功：省略等级与积分，使用默认值 |
| `03-zero-credits.sql` | 成功：0 是允许的边界 |
| `04-empty-name.sql` | 拒绝：姓名为空字符串 |
| `05-duplicate-email.sql` | 拒绝：已有相同邮箱 |
| `06-unknown-level.sql` | 拒绝：不在约定的等级集合中 |
| `07-negative-credits.sql` | 拒绝：积分为负数 |
| `08-null-level.sql` | 拒绝：显式 NULL 不使用默认值替代 |
| `09-null-credits.sql` | 拒绝：显式 NULL 不使用默认值替代 |

## 第 5 题：可兑换的 plus 会员

在 `1.sql` 查询等级为 `'plus'` 且积分大于 0 的会员。一行代表一个会员，依次输出 `id`、`name`、`credits`；按积分降序，同分按 `id` 升序。应为 1 行、3 列。

## 第 6 题：按等级统计

在 `2.sql` 按等级输出 `level`、会员人数（别名 `member_count`）、积分总和（别名 `total_credits`）。一行代表一个等级，按 `level` 升序，应为 2 行、3 列。不要因为姓名相同就合并不同会员。

## 第 7 题：没有邮箱的会员

在 `3.sql` 查询邮箱为 NULL 的会员。依次输出 `id`、`name`，按 `id` 升序，应为 2 行、2 列。这里不是查空字符串，也不是字符串 `'NULL'`。

## 第 8 题：解释三种区别

在 `answers.md` 简短回答：省略等级与显式写 NULL 有何不同？为什么只有 NOT NULL 还不满足姓名要求？为什么邮箱唯一仍能允许多人没有邮箱？结合探针结果解释，不要求长篇记录。

## 文件与自测

在项目根目录运行：

```sh
cd sql-exercise/cs50-sql/week-2/practice/02-members
sqlite3 practice.db
```

```text
.headers on
.mode column
PRAGMA foreign_keys = ON;
.read schema.sql
.read seed.sql
.schema members
.read 1.sql
.read probes/01-null-email.sql
```

先完成 `schema.sql`；查询写在 `1.sql`～`3.sql`。导入只做一次，重做时换一个新的数据库文件。探针一次运行一个，约束拒绝是预期结果；表仍应有 6 行。行列数仅辅助，查询内容、别名与排序也要核对。

来源：原创中文需求，参考 [Week 2 官方笔记](https://cs50.harvard.edu/sql/notes/2/)与 [SQLite 建表约束](https://www.sqlite.org/lang_createtable.html)。[返回题组入口](../README.md)。

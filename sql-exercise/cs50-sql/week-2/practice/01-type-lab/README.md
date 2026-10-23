# 类型观察室

AI 拟题 · Week 2 · 8 题。这里故意使用 SQLite **普通表**，不使用 `STRICT`：观察列声明与值实际存储类型的区别。所有数据均为虚构测试值。

## 文件与数据

`schema.sql` 由你建表；`seed.sql` 提供 6 行数据；`1.sql`～`3.sql` 为查询作答；`design.md`、`answers.md` 为简短记录。`X'4142'` 是提供的二进制字面量，不需要记住它的编码规则。

## 第 1 题：先预测，再验证

在 `design.md` 中预测：同一个 `'025'` 放进 INTEGER 与 BLOB 亲和性的列，是否一定以同一种存储类别保存？`'hello'` 能否进入只声明 `INTEGER`、没有额外约束的列？先记录猜测，不要求事先答对。

## 第 2 题：创建观察表

在 `schema.sql` 创建一张 `samples` 表，字段顺序固定如下，便于导入测试数据：

| 列 | 声明与要求 |
|---|---|
| `id` | INTEGER，主键 |
| `label` | TEXT，非空；无需唯一约束 |
| `as_integer` | INTEGER，允许 NULL |
| `as_text` | TEXT，允许 NULL |
| `as_numeric` | NUMERIC，允许 NULL |
| `as_real` | REAL，允许 NULL |
| `as_blob` | BLOB，允许 NULL |

不要增加类型校验的 CHECK，否则会改变本套要观察的现象。

## 第 3 题：导入并核对

按下方方式导入 `seed.sql`。用 `.schema samples` 看声明，用普通查询查看记录；应有 6 行、7 列。在 `answers.md` 记录：`25` 与 `'25'` 的写法差异，是否能仅凭终端显示区分？

本套提供一个观察函数：`typeof(表达式)` 返回 `null`、`integer`、`real`、`text` 或 `blob`。这是用于观察实际存储值的小工具，不是列声明的类型名。

## 第 4 题：观察允许与拒绝

逐个运行 `probes/` 文件，把实际结果记入 `answers.md`。每个文件都回滚自己的写入，运行后仍应为 6 行。

| 文件 | 预期 |
|---|---|
| `01-text-in-integer.sql` | 成功：声明 INTEGER 不等于严格拒绝非数字文本 |
| `02-null-value.sql` | 成功：该列允许 NULL |
| `03-blob-in-text.sql` | 成功：观察 BLOB 值不会因为 TEXT 亲和性变成普通文本 |
| `04-duplicate-id.sql` | 拒绝：重复主键 |
| `05-null-label.sql` | 拒绝：label 非空约束 |

## 第 5 题：列出存储类别

在 `1.sql` 写一条查询。一行代表一条样本，依次输出 `id`、`label`，以及后五列各自的 `typeof`，别名依次为 `integer_type`、`text_type`、`numeric_type`、`real_type`、`blob_type`。按 `id` 升序，应为 6 行、7 列。

## 第 6 题：找出整数列里的文本

在 `2.sql` 查询 `as_integer` 的实际存储类别为 `'text'` 的样本。依次输出 `id`、`label`、`as_integer`，按 `id` 升序，应为 1 行、3 列。筛选的是存储类别，不是标签，也不是“长得像文字”。

## 第 7 题：找出 NUMERIC 中的整数

在 `3.sql` 查询 `as_numeric` 的实际存储类别为 `'integer'` 的样本。依次输出 `id`、`label`、`as_numeric`，按 `id` 升序，应为 2 行、3 列。不要把符合条件的编号直接写死。

## 第 8 题：把观察还给设计

在 `answers.md` 简短解释：如果业务要求邮政编码保留前导零，你更倾向于什么亲和性？普通表的 `INTEGER` 列与“只能保存整数”的业务要求是否相同？`NULL` 是否等同于字符串 `'NULL'` 或空字符串？结合本套结果说明。

## 本地运行与自测

从项目根目录进入本套目录，再使用一个新数据库文件：

```sh
cd sql-exercise/cs50-sql/week-2/practice/01-type-lab
sqlite3 practice.db
```

```text
.headers on
.mode column
PRAGMA foreign_keys = ON;
.read schema.sql
.read seed.sql
.read 1.sql
.read probes/01-text-in-integer.sql
```

先完成建表再导入。`seed.sql` 不是重复导入脚本；重做时换一个新文件名。探针一次只读一个，注释说明应成功还是被拒绝；预期约束错误属于观察结果。这里只给行列数用于辅助，完整值与排序仍需自行核对。

来源：本套原创中文需求，知识范围参考 [Week 2 官方笔记](https://cs50.harvard.edu/sql/notes/2/)和 [SQLite 类型文档](https://www.sqlite.org/datatype3.html)。[返回题组入口](../README.md)。

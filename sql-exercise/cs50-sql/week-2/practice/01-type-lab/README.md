# 类型观察室

本套观察普通表里“声明的类型”和“实际存进去的值”有什么不同。不要使用 `STRICT`，也不要加类型检查，否则看不到要观察的现象。

在 `schema.sql` 建表，导入 `seed.sql`，查询写在 `1.sql`～`3.sql`。预测和解释写在 `design.md`、`answers.md`。

表：`samples`

| 字段 | 含义 |
|---|---|
| `id` | 整数主键 |
| `label` | 文本，必须填写，不必唯一 |
| `as_integer` | 声明为 INTEGER，可以是 NULL |
| `as_text` | 声明为 TEXT，可以是 NULL |
| `as_numeric` | 声明为 NUMERIC，可以是 NULL |
| `as_real` | 声明为 REAL，可以是 NULL |
| `as_blob` | 声明为 BLOB，可以是 NULL |

字段顺序按上表，方便导入。`typeof(表达式)` 用来看实际存储类别，返回 `null`、`integer`、`real`、`text` 或 `blob`。

## 题目

### 1. 先预测

在 `design.md` 写下：同一个 `'025'` 放进 INTEGER 列和 BLOB 列，是否一定存成同一种类别？只声明 INTEGER、没有额外约束的列，能不能放进 `'hello'`？先写猜测，不要求事先答对。

### 2. 创建观察表

在 `schema.sql` 按上表创建 `samples`。

### 3. 导入数据

导入 `seed.sql`。看一看数字 `25` 和文本 `'25'` 显示出来是否还能分清。

### 4. 允许与拒绝

逐个运行探针。每个文件都会回滚。

| 文件 | 结果 |
|---|---|
| `probes/01-text-in-integer.sql` | 成功 |
| `probes/02-null-value.sql` | 成功 |
| `probes/03-blob-in-text.sql` | 成功 |
| `probes/04-duplicate-id.sql` | 拒绝 |
| `probes/05-null-label.sql` | 拒绝 |

### 5. 列出实际类别

写在 `1.sql`。

查出每条样本的编号、标签，以及后五列各自的实际存储类别。

### 6. 整数列里的文本

写在 `2.sql`。

找出 `as_integer` 实际存成文本的样本。写出编号、标签和这一列的值。

### 7. 数值列里的整数

写在 `3.sql`。

找出 `as_numeric` 实际存成整数的样本。写出编号、标签和这一列的值。不要把编号写死。

### 8. 把观察用回设计

在 `answers.md` 说明：如果邮政编码必须保留前导零，更适合哪种声明？只声明 INTEGER 是否等于“只能保存整数”？`NULL` 是否等于字符串 `'NULL'` 或空字符串？

# 类型观察室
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

### 1. 预测并建立观察表

在 `design.md` 写下：同一个 `'025'` 放进 INTEGER 列和 BLOB 列，是否一定存成同一种类别？只声明 INTEGER、没有额外约束的列，能不能放进 `'hello'`？然后在 `schema.sql` 按上表创建 `samples`，导入 `seed.sql`，记录最初预测。不要使用 `STRICT`。

### 2. 验证允许与拒绝

逐个运行探针。每个文件都会回滚。

| 文件 | 结果 |
|---|---|
| `probes/01-text-in-integer.sql` | 成功 |
| `probes/02-null-value.sql` | 成功 |
| `probes/03-blob-in-text.sql` | 成功 |
| `probes/04-duplicate-id.sql` | 拒绝 |
| `probes/05-null-label.sql` | 拒绝 |

### 3. 列出实际类别

写在 `1.sql`。查出每条样本的编号、标签，以及后五列各自的实际存储类别。

### 4. 整数列里的文本

写在 `2.sql`。找出 `as_integer` 实际存成文本的样本。写出编号、标签和这一列的值。

### 5. 数值列的混合存储

写在 `3.sql`。找出 `as_numeric` 实际存成整数或小数的样本。写出编号、标签、这一列的原始值、这一列的实际类别，以及 `as_real` 的实际类别。不要把编号写死，按编号排序。

### 6. 设计前导零探针

在 `design.md` 为 `'025'` 分别写入 INTEGER、TEXT 和 BLOB 列设计额外探针，预测每列保存后的实际类别和显示值。说明哪些预测已由现有数据证实，哪些还需要新探针；不要修改已有 `seed.sql`。

### 7. 把观察用回设计

在 `answers.md` 说明：如果邮政编码必须保留前导零，更适合哪种声明？只声明 INTEGER 是否等于“只能保存整数”？`NULL` 是否等于字符串 `'NULL'` 或空字符串？

### 8. 对照预测、探针和查询

在 `answers.md` 对照第 1、2、5 题：各写出一个预测被证实或被修正的例子，并说明“声明类型”“实际存储类别”“约束是否允许”为什么是三个不同问题。

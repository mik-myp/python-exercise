# 社区会员卡
表：`members`

| 字段 | 含义 |
|---|---|
| `id` | 整数主键 |
| `name` | 必须填写，不能是空字符串，允许同名 |
| `email` | 可以是 NULL；填了的话必须唯一 |
| `level` | 必须填写，只允许 `standard` 或 `plus`；省略时为 `standard` |
| `credits` | 必须填写的整数，不能小于 0；省略时为 0 |

## 题目

### 1. 确定身份并创建会员表〔L1〕

在 `design.md` 回答：两个人都叫 Ada 时，能否只靠姓名识别？没有邮箱的人是否应该被排除？然后在 `schema.sql` 按上表创建 `members`，导入 `seed.sql`，记下省略等级或积分的行最后保存的值。

### 2. 验证完整约束链〔L2〕

逐个运行下列 AI 固定探针。探针里的写入和回滚只是验证脚手架，不是本周作答语法；每个文件都会自行回滚。结果与下表不符时，先回到 `schema.sql` 修正结构，再在空库重建并重新导入 `seed.sql`，不要在错误结构上继续。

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
| `probes/12-duplicate-id.sql` | 拒绝 |

12 号验证主键编号重复会被拒绝；10、11 号留在第 3 题做亲和性观察。

### 3. 类型亲和性观察〔L3〕

运行 `probes/10-affinity-numeric-text.sql` 和 `probes/11-affinity-unconvertible.sql`，注意各自输出里 `typeof("credits")` 的结果。在 `answers.md` 回答：文本 `'25'` 最终存成了什么？`'hello'` 存成了什么，为什么只写 `CHECK ("credits" >= 0)` 时它仍能通过？只靠类型声明，能真正保证积分列里只有整数吗？如果你的表已经拒绝了 `'hello'`，说明你额外加了什么条件。

### 4. 保留数据增加加入日期和在册状态〔L3〕

社区要补两个字段：`joined_on` 加入日期，可空（旧会员不知道日期）；`status` 在册状态，必须填写，只允许 `active` 或 `paused`，省略时为 `active`。

先运行 `probes/13-add-not-null-without-default.sql`，观察给已有 6 行的表直接加“必填、无默认值”的列会发生什么，在 `answers.md` 记下失败原因。然后在 `4.sql` 用本周的 `ALTER TABLE` 添加列操作加上这两列，不重建 `members`，也不修改任何已有会员行。再运行 `probes/14-invalid-status.sql`，确认非法状态被拒绝。最后查询编号和这两列，确认 6 个旧会员的 `status` 都是 `active`、`joined_on` 都是 NULL。

### 5. 省略、显式 NULL 与空字符串〔L3〕

对照第 1、2 题和探针 `01`、`02`、`04`、`05`、`08`、`09`，在 `answers.md` 用短语回答：

1. 省略 `level` 和显式写入 NULL 的结果为什么不同？
2. 省略 `credits` 和显式写入 `NULL` 的结果为什么不同？
3. `name` 加了 `NOT NULL` 后，空字符串 `''` 会被拒绝吗？探针 `04` 的结果说明了什么？
4. `email` 的 `UNIQUE` 为什么仍允许多行 NULL？探针 `01`、`05` 分别证明了什么？

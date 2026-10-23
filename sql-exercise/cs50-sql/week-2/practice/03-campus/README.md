# 校园选课：学期也是关系的一部分

## 问题背景

**本套 8 题均为 AI 拟题，数据全部虚构。** 小型校园需要保存学生、课程和每学期的选课记录。同一学生可在不同学期再次选同一门课，同一学期不能重复选同一门课。还没有选课的学生、还没人选的课程也要独立存在。

目标是完成 Week 2 的关系设计和约束，再用 Week 0/1 的查询区分选课明细、按课程统计和跨记录筛选。写查询前先用一句话回答“一行代表什么”，无需预先决定必须用哪一种语法。

## 练习文件

- `design.md`、`schema.sql`：第一、二题的空白作答文件。
- `seed.sql`：第三题可直接使用的合法数据脚手架；尚未学习 `INSERT` 也可直接导入。
- `probes/`：第四题的独立边界写入脚本，每个脚本自行回滚。
- `1.sql`、`2.sql`、`3.sql`：第五至七题的空白查询文件。
- `answers.md`：第八题的空白解释文件。

不附数据库、参考建表语句或查询结果。请自己完成目标结构，不能跳过建表练习。

## 数据库规则

下面给出必须兼容的表列名和业务规则，具体 DDL 由你编写。所有表只含列出的字段，均使用普通 SQLite 表；不需要删除级联、自动编号以外的序列或额外索引。文本使用默认比较规则，未另行规定的文本不额外限制空字符串。

### 学生 `students`

一行是一个学生，身份按编号而不是姓名区分。

| 列 | 声明类型与要求 |
|---|---|
| `id` | `INTEGER`，单列主键 |
| `student_no` | `TEXT`，非空、唯一，必填，无默认值 |
| `name` | `TEXT`，非空，允许同名，无默认值 |
| `email` | `TEXT`，允许 `NULL`、非空值唯一；省略时为 `NULL` |

### 课程 `courses`

一行是一门课程，不是某学期的一次开课。

| 列 | 声明类型与要求 |
|---|---|
| `id` | `INTEGER`，单列主键 |
| `code` | `TEXT`，非空、唯一，无默认值 |
| `title` | `TEXT`，非空，允许同名，无默认值 |
| `credits` | `INTEGER`，非空，只允许整数 `1`、`2`、`3`、`4`、`5`、`6`，无默认值 |

### 选课 `enrollments`

一行是某学生在某学期选某课程。不要把课程名称、学生姓名复制到此表。

| 列 | 声明类型与要求 |
|---|---|
| `student_id` | `INTEGER`，非空，引用 `students.id` |
| `course_id` | `INTEGER`，非空，引用 `courses.id` |
| `term` | `TEXT`，非空，仅允许 `'2026-spring'` 或 `'2026-fall'`，无默认值 |
| `status` | `TEXT`，非空，仅允许 `'enrolled'`（在修）或 `'completed'`（已修完）；省略时为 `'enrolled'` |

三个身份字段 `student_id`、`course_id`、`term` 共同组成组合主键，不增设额外编号。不同学期的相同学生与课程组合合法；只改变 `status` 不能成为同学期再写一条的理由。外键使用默认的立即检查，不另设级联行为。

## 作答要求

### 第一题：解释关系与身份

在 `design.md` 写下三个表各自一行的含义，以及学生与课程为什么是多对多。具体回答：为什么不能给 `name` 加唯一约束？为什么学期不能只作为一个与唯一性无关的备注？如果把每学期课程当成一列，会给后续学期带来什么问题？不必编写 SQL。

### 第二题：自行建表

在 `schema.sql` 创建上述三个表，落实全部非空、唯一、范围、默认值和外键规则。自己选择正确的列级或表级约束写法，注意组合键的每列是否真的禁止 `NULL`。

只写建表语句；不要在这里导入数据，也不要先建一张大表再依靠查询掩盖错误。

### 第三题：导入并核对基础数据

先完成第二题，在新空库建表后导入 `seed.sql`。自行检查三个表的数量、两个同名学生是否仍是不同编号、有没有零选课学生和零选课课程，并核对省略 `status` 的记录采用所需默认值。数据检查查询可在命令行临时执行，不额外增加作答文件。

请保留历史学期，不删除旧记录来让新记录插入成功。

### 第四题：逐个验证约束

依照“自测”的清单运行全部 `probes/*.sql`，核对成功与失败各自的原因。每个探针只测一次独立写入；合法的跨学期重复、多个空邮箱、边界学分也要通过，不能只确认非法写入报错。

若结果不符，先检查自己的建表定义。重新建库再导入固定数据即可重测，不要改变固定数据或探针。

### 第五题：秋季在修明细

写入 `1.sql`。只取 `term = '2026-fall'` 且 `status = 'enrolled'` 的选课。

一行代表**一条符合条件的选课记录**，不是一个学生汇总。依次输出 `student_id`、学生姓名（别名 `student_name`）、课程代码（别名 `course_code`）、课程名称（别名 `course_title`）、`term`，共五列。按学生编号升序、课程代码升序排列；保留所有记录，不限数量。同名学生分别保留，未选课学生与零选课课程不产生明细行。

提示：先明确需要哪些表提供显示字段，再确认每次连接所用的身份列。不要因为连接了三张表就自动分组。

### 第六题：每门课的秋季在修人数

写入 `2.sql`。一行代表**一门课程的统计**，必须包含所有课程，即使该课程秋季没有在修学生。

依次输出课程编号（别名 `course_id`）、`code`、`title`、秋季在修人数（别名 `student_count`），共四列。只把 `'2026-fall'` 且 `'enrolled'` 的选课算入人数；同一个人其他学期的记录不计入。无人符合时显示 `0`。

按 `student_count` 降序，再按 `code` 升序；人数并列时都保留，不限数量。按课程身份统计，输出的非聚合列应明确参与分组，避免依赖 SQLite 的分组裸列（没有参与分组也没有聚合的显示列）。

提示：保留所有课程与只统计符合条件的选课是两个要求；想一想把筛选放在什么位置才不会丢掉空关联，以及究竟在数真实选课还是连接后的占位行。

### 第七题：两个学期都选过同一门课的学生

写入 `3.sql`。找出在 `'2026-spring'` **和** `'2026-fall'` 都选过代码为 `'CS101'` 的学生，不限制选课状态。

一行代表**一个符合两个学期条件的学生**，每个编号只出现一次。依次输出学生编号（别名 `student_id`）、`name`、`email`；邮箱为 `NULL` 时保留 `NULL`，不替换成字符串。按学生编号升序，不限数量，不把同名学生合并。

提示：两个学期在不同选课记录上。先想清楚“两个候选学生集合都含有谁”，再选择子查询、集合或能保持一人一行的连接；不能要求同一条记录的学期同时等于两个值。

### 第八题：解释组合键与统计边界

在 `answers.md` 逐项回答，不必写参考 SQL：

1. 结合一个实际探针解释：同学期重复为何失败，换学期为何成功；为什么仅对学生与课程两个编号去重不够？
2. 为什么一个允许 `NULL` 的唯一邮箱可以出现多次空值，而选课身份字段不能因此也允许 `NULL`？
3. 第五题与第六题一行的含义有什么区别？为什么不能直接用连接结果的总行数作为每门课的在修人数？
4. 第七题若把两个学期条件放在同一行上用 `AND` 连接，会漏掉什么？按姓名比较又会混淆什么？

## 使用方式

先完成第二题，把自己的建表语句写入 `schema.sql`。从项目根目录执行：

```sh
cd sql-exercise/cs50-sql/week-2/practice/03-campus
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
.read probes/01-duplicate-student-id.sql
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

固定数据导入后应为：`students` 6 行、`courses` 5 行、`enrollments` 11 行。可用 `.tables`、`.schema` 和自己编写的计数查询检查。下表只是 AI 拟题经本地验证的形状；列名、完整内容和排序还须逐项对照题意，不能只看行列数。

| 查询 | 预期行数 | 预期列数 |
|---|---:|---:|
| 第 5 题 / `1.sql` | 8 | 5 |
| 第 6 题 / `2.sql` | 5 | 4 |
| 第 7 题 / `3.sql` | 1 | 3 |

本套共 **29 个独立探针**，正向边界和非法写入分开文件；都应在导入原始固定数据后运行。省略默认字段的成功探针配合 `.schema` 核对默认定义；固定数据也有省略默认字段的记录，可自行检查。

| 探针文件 | 预期 | 单独核对的规则 |
|---|---|---|
| [`01-duplicate-student-id.sql`](probes/01-duplicate-student-id.sql) | 失败 | 学生编号不能重复 |
| [`02-duplicate-student-no.sql`](probes/02-duplicate-student-no.sql) | 失败 | 学号不能重复 |
| [`03-null-student-no.sql`](probes/03-null-student-no.sql) | 失败 | 学号不能为空 |
| [`04-null-student-name.sql`](probes/04-null-student-name.sql) | 失败 | 学生姓名不能为空 |
| [`05-same-student-name.sql`](probes/05-same-student-name.sql) | 成功 | 不同编号允许同名 |
| [`06-duplicate-email.sql`](probes/06-duplicate-email.sql) | 失败 | 非空邮箱不能重复 |
| [`07-another-null-email.sql`](probes/07-another-null-email.sql) | 成功 | 已有空邮箱时仍允许省略邮箱 |
| [`08-duplicate-course-id.sql`](probes/08-duplicate-course-id.sql) | 失败 | 课程编号不能重复 |
| [`09-duplicate-course-code.sql`](probes/09-duplicate-course-code.sql) | 失败 | 课程代码不能重复 |
| [`10-null-course-code.sql`](probes/10-null-course-code.sql) | 失败 | 课程代码不能为空 |
| [`11-null-course-title.sql`](probes/11-null-course-title.sql) | 失败 | 课程名称不能为空 |
| [`12-same-course-title.sql`](probes/12-same-course-title.sql) | 成功 | 不同课程允许同名 |
| [`13-null-credits.sql`](probes/13-null-credits.sql) | 失败 | 学分不能为空 |
| [`14-credits-below-minimum.sql`](probes/14-credits-below-minimum.sql) | 失败 | 零学分不在允许范围内 |
| [`15-credits-above-maximum.sql`](probes/15-credits-above-maximum.sql) | 失败 | 七学分不在允许范围内 |
| [`16-fractional-credits.sql`](probes/16-fractional-credits.sql) | 失败 | 小数学分不在允许的整数集合中 |
| [`17-minimum-credits.sql`](probes/17-minimum-credits.sql) | 成功 | 允许一学分的下边界 |
| [`18-maximum-credits.sql`](probes/18-maximum-credits.sql) | 成功 | 允许六学分的上边界 |
| [`19-duplicate-enrollment.sql`](probes/19-duplicate-enrollment.sql) | 失败 | 同学期同学生同课程不能重复，即使状态不同 |
| [`20-another-term.sql`](probes/20-another-term.sql) | 成功 | 相同学生与课程可以在另一个学期再次出现 |
| [`21-missing-student.sql`](probes/21-missing-student.sql) | 失败 | 选课不能引用不存在的学生 |
| [`22-missing-course.sql`](probes/22-missing-course.sql) | 失败 | 选课不能引用不存在的课程 |
| [`23-null-enrollment-student.sql`](probes/23-null-enrollment-student.sql) | 失败 | 组合主键中的学生编号不能为空 |
| [`24-null-enrollment-course.sql`](probes/24-null-enrollment-course.sql) | 失败 | 组合主键中的课程编号不能为空 |
| [`25-null-enrollment-term.sql`](probes/25-null-enrollment-term.sql) | 失败 | 组合主键中的学期不能为空 |
| [`26-unknown-term.sql`](probes/26-unknown-term.sql) | 失败 | 只允许规定的两个学期 |
| [`27-unknown-status.sql`](probes/27-unknown-status.sql) | 失败 | 选课状态只允许两个规定值 |
| [`28-null-status.sql`](probes/28-null-status.sql) | 失败 | 显式空状态不会采用默认值 |
| [`29-default-status.sql`](probes/29-default-status.sql) | 成功 | 省略状态应使用在修默认值 |

## 来源与致谢

本套情境、题目和全部人物、商品或作品数据均为 **AI 原创拟题、虚构数据**，不是 CS50 官方 Pset，也不表示学习者已经完成 Week 2。知识范围对照 [CS50 SQL Week 2 官方笔记](https://cs50.harvard.edu/sql/notes/2/)，课程由 CS50 / Harvard University 提供，课程资料许可见 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本套未复制课堂数据或官方作业题目。

SQLite 行为核对：[建表与约束](https://sqlite.org/lang_createtable.html)、[外键及逐连接启用](https://sqlite.org/foreignkeys.html)、[类型亲和性](https://sqlite.org/datatype3.html)。普通表中的组合主键需显式阻止键列为 `NULL`；可空 `UNIQUE` 列允许多个 `NULL`；`CHECK` 不能单独替代 `NOT NULL`。这里只使用 Week 2 的设计、建表与约束，以及 Week 0/1 的查询，不要求触发器、CTE、窗口函数或 ORM。

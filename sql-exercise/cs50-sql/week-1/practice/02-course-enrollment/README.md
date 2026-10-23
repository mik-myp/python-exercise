# 选课记录：身份与集合

本套为 **AI 原创中文练习**，共 8 题；情境、固定数据和题目均为原创，不是官方 Psets 翻译。同一学生可以跨学期修读同一课程。完成记录、退课记录以及尚无成绩的完成记录各有不同含义；集合必须先明确学期、状态和学生身份。

## 建库与运行

每套题组使用各自目录内的独立 `practice.db`，不要共用其他套或官方 Psets 的数据库。先在仓库根目录运行：

```sh
cd sql-exercise/cs50-sql/week-1/practice/02-course-enrollment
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

students 与 courses 通过 enrollments 构成带学期的多对多关系。相同学生、课程在不同学期可重复；同一学期同一组合只有一条记录。所有外键不可空；学生或课程可以没有任何选课记录。

不同表的同名字段需按所属表区分，以数字 ID 表示对象身份；查询输出可以包含重名行，不能仅因显示名称相同便合并对象。未指定的额外条件不要自行添加。表中未专门说明可空的列均不可空（主键 ID 作为身份不得缺失）；主键及外键已由脚手架给定。

### `students`

`id`：学生身份；`name`：显示姓名，允许重名。

固定规模：7 行、2 列。

### `courses`

`id`：课程身份；`name`：课程显示名。

固定规模：4 行、2 列。

### `enrollments`

`student_id`、`course_id`、`term` 合起来唯一；`term` 仅有 `2024-Fall`（2024 秋季）、`2025-Spring`（2025 春季）；`status` 为 `completed`（完成）或 `withdrawn`（退课）；`grade` 为 0～100 分，NULL 表示尚无可用成绩，不改变 status。

固定规模：16 行、5 列。

## 作答要求

本题组第 1 题需要两条查询；其余每题一条。下列每题已说明一行的含义、输出列及顺序、边界与排序；无需使用 CTE、窗口函数、视图或 ORM。

### 第 1 题：两门完成名单：去重与保留命中

只考虑 term = '2024-Fall'、status = 'completed'、course_id = 1（SQL Basics）或 2（Python Lab）的记录，grade 为 NULL 也算完成，withdrawn 不算。请写两条独立查询，两条输出列依次均为 students.id AS student_id、name AS student_name，按 student_id 升序，不限行数。第一条使用 UNION 合并两门课名单：每行一名学生，按学生 ID 去重，同名不同 ID 保留。第二条使用 UNION ALL 合并两门课名单：每行代表某名学生完成其中一门的命中，两门均完成时同一学生保留两行；输出不额外显示课程。相同 student_id 的重复行完全相同，不要求它们之间再排序。其他学期不参与。

作答文件：[1.sql](1.sql)。

### 第 2 题：同学期两门均完成

找出在 '2024-Fall' 学期内同时完成 course_id = 1 和 course_id = 2 的学生，两门均要求 status = 'completed'。每行代表一名学生，列依次为 students.id AS student_id、name AS student_name。两门记录的 grade 可为 NULL；不同学期的记录不能凑成满足条件，同名不同 ID 不能合并。按 student_id 升序，无数量上限。

作答文件：[2.sql](2.sql)。

### 第 3 题：完成 SQL 但未完成 Python

找出在 '2024-Fall' 完成 course_id = 1、但同学期未完成 course_id = 2 的学生。完成均指 status = 'completed'；未选或仅 withdrawn 的 Python 都属于未完成，其他学期完成不抵扣。每行一名学生，列依次为 students.id AS student_id、name AS student_name。NULL grade 不排除已完成记录。按 student_id 升序，无数量上限。

作答文件：[3.sql](3.sql)。

### 第 4 题：恰好完成指定两门中的一门

在 '2024-Fall' 学期，只考虑 course_id 为 1 或 2 且 status = 'completed' 的记录，找出恰好完成其中一门的学生；两门都完成和两门都未完成均不出现。每行一名学生，以 ID 比较，列依次为 students.id AS student_id、name AS student_name；NULL grade 仍计完成，其他课程和学期不影响。按 student_id 升序，无数量上限。

作答文件：[4.sql](4.sql)。

### 第 5 题：从未完成 SQL 的学生

查看数据库中所有学期，找出从未有 course_id = 1 且 status = 'completed' 记录的学生；从未选课、仅 withdrawn 也应出现。每行一名学生，列依次为 students.id AS student_id、name AS student_name；NULL grade 的 completed 仍算完成。按 student_id 升序，无数量上限。

作答文件：[5.sql](5.sql)。

### 第 6 题：每门课程的完成与成绩统计

统计 '2024-Fall' 中每门课程 status = 'completed' 的人数，并列出有成绩人数及已知成绩平均值。每行一门课程，所有 courses 都要出现，不能将 withdrawn 算入。列依次为 courses.id AS course_id、name AS course_name、完成数 AS completed_count、有成绩数 AS graded_count、平均分 AS average_grade（四舍五入 1 位小数）。NULL grade 只从成绩统计中排除；零完成课程两个计数均为 0，平均值为 NULL。按 course_id 升序，无数量上限。

作答文件：[6.sql](6.sql)。

### 第 7 题：两个学期完成同一门课

找出同一学生对同一 course_id 在 '2024-Fall' 和 '2025-Spring' 均有 status = 'completed' 记录的组合。每行代表一个学生与一门课程的配对；两个不同 course_id 不能配成一行。列依次为 students.id AS student_id、students.name AS student_name、courses.id AS course_id、courses.name AS course_name。NULL grade 不影响完成判断。先按 student_id，再按 course_id 升序，无数量上限。

作答文件：[7.sql](7.sql)。

### 第 8 题：完成多门且成绩齐全

只考虑 '2024-Fall'、status = 'completed' 的全部课程，找出至少完成 2 门且这些完成记录每一条都有非 NULL grade 的学生。withdrawn 不计入完成数，也不要求它有成绩。每行一名学生，列依次为 students.id AS student_id、name AS student_name、完成门数 AS course_count、完成课程平均分 AS average_grade（四舍五入 1 位小数）。同名分开，先按 average_grade 降序，再按 student_id 升序，无数量上限。

作答文件：[8.sql](8.sql)。

## 输入自测与结果规模

`self-test.sql` 可独立运行且可重复运行，不依赖先运行其他检查脚本。**它不能判题**：只验证输入库结构、固定行数、空值数量、数据库与外键完整性，不读取 `1.sql`～`8.sql`，也不包含题目答案查询。成功时首个结果为 `ok|18`（`input_check|passed_checks`），随后逐表输出 `table_name|expected_columns|expected_rows|actual_rows`。失败会触发约束错误或 SQL 错误；`-bail` 让命令立即停止，应先核对当前路径、练习库和 setup。

| 表 | expected_columns | expected_rows | actual_rows（完整输入库） |
|---|---:|---:|---:|
| `students` | 2 | 7 | 7 |
| `courses` | 2 | 4 | 4 |
| `enrollments` | 5 | 16 | 16 |

以下仅为固定数据上经本地验证的预计结果规模，不是答案；同样行列数不能证明正确。完整结果、列名、重复次数和必要排序仍需检查。两条对照查询分别列出规模。

| 题号 | 预计行数 | 预计列数 |
|---|---:|---:|
| 1（第 1 条） | 6 | 2 |
| 1（第 2 条） | 8 | 2 |
| 2 | 2 | 2 |
| 3 | 2 | 2 |
| 4 | 4 | 2 |
| 5 | 2 | 2 |
| 6 | 4 | 5 |
| 7 | 1 | 4 |
| 8 | 2 | 4 |

## 检查与继续练习

可以每天只写少量题，也可以按题号请求检查。当前套按“检查 → 自己修改 → 再检查”循环，当前套 8 题均无正确性问题后再进入下一套；可选优化建议不阻止通过。检查意见直接在对话反馈，AI 不覆盖你的作答、不生成 review.md。需要帮助时先给思路与提示，不提前解答。

## 知识范围与来源

知识对齐 [CS50 SQL Week 1 官方笔记](https://cs50.harvard.edu/sql/notes/1/) 的关系、子查询、JOIN、集合与分组，并衔接 Week 0 的筛选、聚合与排序。官方课程归 CS50 / Harvard University；本题组未复制官方题目或数据。建表、插入固定数据及自测断言仅是运行脚手架。

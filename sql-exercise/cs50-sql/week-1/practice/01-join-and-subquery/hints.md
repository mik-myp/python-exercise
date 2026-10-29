# 分层提示

使用时先完成每题开头的小问题，再逐层展开。不要一次打开全部内容。如果你选择的路径与提示不同，可以先在对话中说明思路，再沿着你的路径检查。

## 第 1 题

先自己回答：两个课程名单是否有共同学生？直接连接后会不会出现重复编号？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一名完成任一指定课程的学生，只需要编号。完成 SQL Basics 和 Python Lab 两门课的学生也只能出现一次。
</details>

<details><summary>第 2 层：核对字段与中间名单</summary>

`enrollments` 提供完成记录，`courses` 提供课程名。课程 1 的完成学生是 1、2、4、6，课程 2 是 1、3、5、6；共同学生是 1、6。候选课程编号有两个，不能用单值等号代替集合判断。
</details>

<details><summary>第 3 层：选择一条可行路径</summary>

**路径 A：候选编号。** 在课程表中同时取得课程 1、2 的编号，再筛选选课记录并保证学生编号唯一。

**路径 B（进阶，先阅读示例 3）：连接后去重。** 连接课程表后直接按两个课程名筛选。共同学生会产生两条记录，因此需要按学生编号去重。

两条路径都能正确，但路径 B 的重复风险在这道题的数据中是实际可观察的。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

两个名单各有 4 人，共同学生有 2 人，所以去重后应是 4 + 4 − 2 = 6 人。不要只检查行数；还要确认只完成其中一门的学生也没有遗漏。
</details>

## 第 2 题

先自己回答：为什么要读取同一学生的两条选课记录，而不是只筛选一条记录？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一名学生的两门课成绩对照，包含学生编号、Python Lab 成绩和 SQL Basics 成绩。输入则是一名学生的两条选课记录，不能把两种“一行”混为一谈。
</details>

<details><summary>第 2 层：确定需要配对的记录</summary>

一条记录来自 Python Lab，另一条来自 SQL Basics。两条记录必须属于同一学生、都在秋季、都是完成状态且成绩非空；课程名可以通过 `courses` 分别转换为课程编号。
</details>

<details><summary>第 3 层：把选课表与自身连接</summary>

把 `enrollments` 分别起两个别名，一个表示 Python 记录，一个表示 SQL 记录，再按学生编号连接。两侧分别限定课程和状态，最后比较 `python.grade > sql.grade`；输出成绩也要来自对应的一侧。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

学生 6 的两门成绩都是 80，不满足“Python 更高”；学生 2、3 缺少另一门课的合格成绩记录，不能形成配对。请继续核对其他配对，并检查是否误把退课或空成绩纳入比较。
</details>

## 第 3 题

先自己回答：为什么学生 1 在结果中可以出现两行？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一条春季完成记录，不是一名学生。学生 1 有两条不同课程的完成记录，所以应出现两行；这里不能按学生去重。
</details>

<details><summary>第 2 层：核对字段与表</summary>

- `enrollments` 提供学生编号、课程编号、学期和状态。
- `students` 提供姓名。

把两张表按学生编号配对即可。先写下连接两侧的等值字段，注意表名是 `students`。
</details>

<details><summary>第 3 层：确定起点与条件</summary>

从 `enrollments` 出发最容易保持“一条选课记录一行”。连接只负责补姓名，学期与完成状态放在行筛选中。本题没有分组，所以不需要考虑 `HAVING`。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

先不输出姓名，只筛选春季完成记录，应有 5 条。补上姓名后仍应是 5 行；若行数减少，检查连接字段，若行数增加，检查是否误连了其他表。
</details>

## 第 4 题

先自己回答：本题要保留完成和退课，应该删除哪个状态条件？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一条秋季选课记录，共涉及 11 条记录。不能按学生或课程合并，也不能只保留完成状态。
</details>

<details><summary>第 2 层：核对字段与表</summary>

- 学生编号来自 `enrollments`。
- 学生姓名来自 `students.name`。
- 课程名来自 `courses.name`，不是 `enrollments.name`。

需要两次连接：一次补学生姓名，一次补课程名。
</details>

<details><summary>第 3 层：确定连接顺序与条件</summary>

从 `enrollments` 出发，先按 `student_id = students.id` 配学生，再按 `course_id = courses.id` 配课程。只筛选 `term = '2024-Fall'`，不要增加状态或成绩条件。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

秋季原始记录是 11 行。每连接一张只用于补名称的表，行数都应保持 11。学生 4、5 的退课记录也必须仍在结果中。
</details>

## 第 5 题

先自己回答：不限学期时，哪个学生会因重复完成同一门课而产生多行？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一名学生，不是一条完成记录。学生 1 在两个学期都完成了 Python Lab，如果直接保留全部匹配记录，他会重复出现。
</details>

<details><summary>第 2 层：核对字段与表</summary>

输出需要 `students` 的编号和姓名；完成状态在 `enrollments`；课程名在 `courses`。同名学生必须靠 `id` 区分，不能只按姓名去重。
</details>

<details><summary>第 3 层：选择一条可行路径</summary>

**路径 A：候选学生名单。** 从 `students` 出发，用完成过课程 2 的学生编号子查询筛选。外层的每个学生天然只出现一次，不必再对选课明细去重。

**路径 B：连接后去重。** 从 `enrollments` 连接 `students` 和 `courses`，按课程名与完成状态筛选，再对“学生编号 + 姓名”整行去重。

路径 A 强调名单归属，路径 B 强调记录连接；路径 B 必须显式处理学生 1 的跨学期重复。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

符合要求的应有 6 名学生。两位 Alex Kim 必须分别出现；学生 1 只能出现一次。若你的路线多出第 7 名学生，检查是否误把“没有选课”当成完成。
</details>

## 第 6 题

先自己回答：结果需要学生姓名吗？需要这张表之外的哪些字段？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一条春季选课记录，输出课程编号、课程名和学生编号。不需要学生姓名，因此不必连接 `students`。
</details>

<details><summary>第 2 层：核对字段与表</summary>

`enrollments` 提供学生编号和学期，`courses` 提供课程编号与课程名。连接条件是 `courses.id = enrollments.course_id`，注意字段名不是 `courses_id`。
</details>

<details><summary>第 3 层：确定起点与条件</summary>

从 `enrollments` 出发保持选课记录粒度，再补课程名。只限定 `2025-Spring`，本题没有完成状态要求；当前数据中的春季记录恰好都是完成记录，但不能据此擅自增加条件。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

春季原始记录共有 5 条，补课程名后仍应是 5 行。课程 2 出现 3 行，课程 1、3 各出现 1 行；同一课程重复出现是因为记录粒度不同，不需要去重。
</details>

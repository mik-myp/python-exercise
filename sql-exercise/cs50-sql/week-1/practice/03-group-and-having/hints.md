# 分层提示

先完成每题开头的小问题，再逐层展开。分组题先写“一组是什么、结果一行是什么”，再讨论计数和筛选；不要从关键字倒推结构。

## 第 1 题

先自己回答：一门课的一组里可能有哪些记录？空成绩记录是否进入组？

<details><summary>第 1 层：核对分组与结果粒度</summary>

一组是一门春季课程的完成记录，结果一行是一门课。空成绩但状态为 `completed` 的记录仍进入组，只是不计入已填成绩数。
</details>

<details><summary>第 2 层：先筛选输入行</summary>

在分组前保留 `2025-Spring` 和 `completed`。不要按学生分组，也不要按学期再拆一层，因为本题只看一个学期。
</details>

<details><summary>第 3 层：区分两种计数</summary>

`COUNT(*)` 数组内全部完成记录；`COUNT(grade)` 只数成绩非空的记录。两者回答的问题不同，不要因为都返回数字就混用。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

春季课程 3 应为 1 条完成、0 条有成绩，这是最关键的边界；其余课程请用同样两种计数自行核对。
</details>

## 第 2 题

先自己回答：不限学期时，是否还要按 `term` 分组？

<details><summary>第 1 层：核对分组与结果粒度</summary>

结果一行是一门课跨全部学期的统计，不是“一门课 + 一个学期”。因此只按课程编号分组，不要加入学期。
</details>

<details><summary>第 2 层：先筛选输入行</summary>

只筛选 `completed`，保留两个学期。若同时筛选某个学期，就会退化为第 1 题的范围。
</details>

<details><summary>第 3 层：区分记录数与成绩数</summary>

完成记录数统计全部组内行，已填成绩数只统计 `grade` 非空行。同一学生跨学期完成同一课程，在本题的记录数中仍各算一条。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

全部课程合计应有 14 条完成记录，不要把 2 条退课算进去；课程 1 有 1 条空成绩完成记录，课程 3 也有 1 条。
</details>

## 第 3 题

先自己回答：“至少三条”是在筛选原始记录，还是筛选统计后的学生组？

<details><summary>第 1 层：核对分组与结果粒度</summary>

一组是一名学生的全部完成记录，结果一行是一名学生及其数量。“至少三条”是对组计数的要求。
</details>

<details><summary>第 2 层：先筛选输入行</summary>

`WHERE status = 'completed'` 在分组前决定哪些记录参与统计。成绩为空的完成记录仍然计数，本题没有成绩非空要求。
</details>

<details><summary>第 3 层：区分 WHERE 与 HAVING</summary>

完成状态用 `WHERE`；`HAVING COUNT(*) >= 3` 在分组后保留学生组。把数量条件放进 `WHERE` 会混淆行筛选和组筛选。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

六名有完成记录的学生，其数量依次为 4、3、2、2、1、2。请自行判断哪些组达到 3；学生 7 没有记录，不会凭空形成一组。
</details>

## 第 4 题

先自己回答：本题有几个条件？它们分别作用于行还是组？

<details><summary>第 1 层：核对分组与结果粒度</summary>

一组是一门春季课程的完成记录，结果一行是一门课。最终只保留数量至少为 2 的课程组。
</details>

<details><summary>第 2 层：先筛选输入行</summary>

学期和完成状态都在分组前使用。先得到春季各课程的完成记录，不要先按学生分组。
</details>

<details><summary>第 3 层：再筛选统计组</summary>

课程数量必须在计数后用 `HAVING` 判断。若把“至少两条”放在 `WHERE`，它不能表达整组的总数。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

春季课程 1、2、3 的完成记录数分别为 1、3、1。请自行应用数量条件，只保留达到要求的组。
</details>

## 第 5 题

先自己回答：补课程名之后，结果粒度应该变成什么？

<details><summary>第 1 层：核对分组与结果粒度</summary>

结果仍是一门春季课程一行。课程名只是该组的附加字段，不应把课程拆成学生明细行。
</details>

<details><summary>第 2 层：核对表与连接</summary>

从 `enrollments` 出发，按 `course_id = courses.id` 补课程名。连接前后都应有 5 条春季完成记录，行数不应增加或减少。
</details>

<details><summary>第 3 层：确定分组与条件</summary>

按 `courses.id` 分组，使编号、名称和计数属于同一组。学期与完成状态仍在分组前筛选，不需要 `HAVING`。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

最终应有三门课程，其中 Python Lab 的数量最高。若出现课程 4，检查是否误把它与空记录强行关联；本题不要求保留零记录课程。
</details>

## 第 6 题

先自己回答：为什么课程 2 的完成记录数不能直接当作不同学生数？

<details><summary>第 1 层：核对分组与结果粒度</summary>

结果一行是一门课及其不同完成学生数。组内可以有多条记录，但同一学生跨学期完成同一课程只能算一人。
</details>

<details><summary>第 2 层：核对表与连接</summary>

从完成记录连接课程表取得名称，再按课程编号分组。完成状态先筛选，不需要按学期拆组。
</details>

<details><summary>第 3 层：确定计数单位</summary>

使用 `COUNT(DISTINCT enrollments.student_id)`，计数单位是学生编号。若用 `COUNT(*)` 或只数课程编号，会把跨学期重复记录也计入。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

课程 2 有 7 条完成记录但只有 6 名学生，因为学生 1 重复一次。先解释这里的 7 与 6，再自行核对另外两门课程。
</details>

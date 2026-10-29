# 分层提示

先完成每题开头的小问题，再逐层展开。遇到与你不同的可行路径时，先比较结果粒度和边界，不要因为起点不同就否定自己的思路。

## 第 1 题

先自己回答：哪张表中的记录必须全部保留？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一名学生，七名学生都要保留。没有秋季完成记录的学生也要出现，数量为 0。
</details>

<details><summary>第 2 层：确定左表与匹配方向</summary>

从 `students` 出发左连接 `enrollments`，因为左表是必须保留的全部学生。按学生编号匹配，不要从完成记录出发，否则无法自然保留无记录学生。
</details>

<details><summary>第 3 层：确定条件与计数</summary>

学期和完成状态描述“什么样的记录可以匹配”，放在 `ON` 中。按学生编号分组，`COUNT(enrollments.course_id)` 只数实际匹配记录，空关联得到 0。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

学生 7 应为 0，学生 1、2、6 的数量较高。请自行汇总其余学生；若学生 7 消失，检查条件是否误放到 `WHERE`。
</details>

## 第 2 题

先自己回答：学生 1 有多条完成记录，为什么不同课程数不能直接等于记录数？

<details><summary>第 1 层：核对结果粒度与计数单位</summary>

一行是一名学生，七名学生都要保留。本题数不同课程，不是完成记录；没有完成记录的学生数量为 0。
</details>

<details><summary>第 2 层：确定左表与匹配记录</summary>

从 `students` 左连接 `enrollments`，按学生编号匹配，并在 `ON` 中限定完成状态。本题不限学期，不要添加单学期条件。
</details>

<details><summary>第 3 层：对课程编号去重计数</summary>

按学生编号分组，使用 `COUNT(DISTINCT enrollments.course_id)` 数不同课程。空关联的课程编号是 NULL，不会计成一门课；`COUNT(*)` 则会把空关联行数成 1。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

学生 1 的完成记录涉及课程 1、2、3，虽然课程 2 在两个学期重复出现，不同课程数仍是 3；学生 7 应为 0。请按同样方法核对其余学生。
</details>

## 第 3 题

先自己回答：成绩非空条件若放到 `WHERE`，会发生什么？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一名学生，包括没有“已填成绩完成记录”的学生。目标不是只保留有成绩的人。
</details>

<details><summary>第 2 层：确定左表与匹配记录</summary>

从 `students` 左连接选课记录。可匹配记录必须同时满足秋季、完成、成绩非空，这三个条件共同定义匹配集合。
</details>

<details><summary>第 3 层：比较 ON 与 WHERE</summary>

三个条件放在 `ON`，无匹配学生仍能保留。若成绩条件放到 `WHERE`，空关联行中的成绩是 NULL，会被过滤，学生整行消失。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

学生 2 虽有两条完成记录，其中一条成绩为空，所以只算 1；学生 7 应为 0。请自行汇总其余学生。
</details>

## 第 4 题

先自己回答：本题要保留全部学生还是全部课程？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一门课程，四门课程都保留。没有已填成绩完成记录的课程数量也为 0。
</details>

<details><summary>第 2 层：确定左表与匹配记录</summary>

从 `courses` 左连接 `enrollments`，按课程编号匹配。匹配记录同时限定秋季、完成状态和成绩非空。
</details>

<details><summary>第 3 层：确定条件与计数</summary>

条件放在 `ON`，按课程编号分组，数实际匹配的学生编号。不要从选课记录开始，也不要把成绩条件移到 `WHERE`。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

Open Seminar 应为 0，SQL Basics 有一条空成绩完成记录不应计入。请自行汇总其余课程，并检查课程 4 是否保留。
</details>

## 第 5 题

先自己回答：最大值是学生编号的最大值，还是分组计数的最大值？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一名“有成绩完成记录数达到最大值”的学生。必须先有每名学生的数量，再比较数量，不能使用 `MAX(student_id)`。
</details>

<details><summary>第 2 层：先形成中间统计</summary>

只统计秋季、完成且成绩非空的记录。每名学生的数量为 2、1、1、1、1、2，最大数量是 2。
</details>

<details><summary>第 3 层：选择一条最大值路径</summary>

**路径 A：分组后比较。** 外层按学生分组，在 `HAVING` 中让组计数等于子查询求得的最大组计数。子查询按学生分组、数量降序取第一项。

**路径 B（进阶，先阅读示例 4）：中间表筛选。** 先把“学生编号、数量”作为 `FROM` 子查询的中间表，再从同类计数中取最大值，保留达到该值的行。

路径 A 直接复用分组与 `HAVING`；路径 B 把统计表显式分开。两者都必须保留并列者。
</details>

<details><summary>第 4 层：核对边界与并列</summary>

有两名学生达到最大值。请根据上面的中间统计自行找出他们；若只返回一人，检查是否在外层直接用了 `LIMIT 1`；若数量不符，检查外层与子查询的条件是否一致。
</details>

## 第 6 题

先自己回答：一门没有任何选课记录的课程，怎样才能出现在统计结果中？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一门秋季完成记录数为 0 的课程。需要先让全部课程分别形成一组，再保留零计数组；不能只从已有完成记录的课程中筛选。
</details>

<details><summary>第 2 层：确定左表与匹配记录</summary>

从 `courses` 左连接 `enrollments`，按课程编号匹配。可匹配记录必须同时满足 `2024-Fall` 和 `completed`，课程编号与课程名都来自左表。
</details>

<details><summary>第 3 层：确定条件、计数与筛选阶段</summary>

学期和完成状态放在 `ON` 中，避免无匹配课程被删除。按课程编号分组，数实际匹配的学生编号；“数量为 0”是分组后的条件，应放在 `HAVING` 中，而不是分组前的 `WHERE` 中。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

按课程编号顺序，四门课的秋季完成记录数是 4、4、1、0。请自行保留数量为 0 的课程；若结果为空，检查是否从完成记录出发，或把学期、状态条件误放进了 `WHERE`。
</details>

## 第 7 题

先自己回答：直接对所有完成记录求平均，平均的单位会是什么？

<details><summary>第 1 层：区分两层结果粒度</summary>

中间结果一行是“一名学生在一个学期的完成记录数”；最终结果一行是“一个学期”。不能直接对原始学生编号或课程编号求平均。
</details>

<details><summary>第 2 层：形成中间统计表</summary>

内层先筛选 `completed`，按 `term, student_id` 分组并计数。秋季数量为 2、2、1、1、1、2，春季为 2、1、1、1。
</details>

<details><summary>第 3 层：用 FROM 子查询汇总</summary>

把内层统计表命名后放在 `FROM` 中，外层只按学期分组，对每组的数量求 `AVG`。内层负责每人计数，外层负责每学期平均。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

秋季应计算 9 ÷ 6，春季应计算 5 ÷ 4，再自行四舍五入。若结果包含没有完成记录学生的 0，说明统计范围与题意不一致。
</details>

## 第 8 题

先自己回答：成绩全为空的课程组应该消失，还是以 0 参与平均？

<details><summary>第 1 层：区分两层结果粒度</summary>

中间结果一行是“一门课在一个学期已填成绩的完成记录数”；最终结果一行是一个学期。成绩全空的课程组仍以 0 参与平均。
</details>

<details><summary>第 2 层：形成中间统计表</summary>

内层先筛选 `completed`，按 `term, course_id` 分组，使用 `COUNT(grade)`。秋季数量为 3、4、1，春季为 1、3、0。
</details>

<details><summary>第 3 层：用 FROM 子查询汇总</summary>

外层按学期对中间表的数量求平均。不要在分组前直接筛选 `grade IS NOT NULL`，否则春季课程 3 会整组消失，而不是以 0 参与。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

秋季应计算 8 ÷ 3，春季应计算 4 ÷ 3，再自行四舍五入。若春季的分母变成 2，通常是漏掉了课程 3 的 0。
</details>

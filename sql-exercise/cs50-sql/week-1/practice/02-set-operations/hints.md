# 分层提示

先完成每题开头的小问题，再逐层展开。本单元重点是名单之间的集合运算；如果你想到连接或子查询，也可以带来讨论，但要先确认它能否保持相同的去重、重复保留或排除语义。

## 第 1 题

先自己回答：完成两门课的人应该在结果中出现一次还是两次？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一名学生，所以完成两门课的人也只出现一次。输出必须包含编号和姓名，避免两位 Alex Kim 因同名被合并。
</details>

<details><summary>第 2 层：分别形成两个名单</summary>

先不要合并。秋季 SQL Basics 完成名单是 1、2、4、6；Python Lab 完成名单是 1、3、5、6。两侧都补齐学生姓名，并分别限定秋季和完成状态。
</details>

<details><summary>第 3 层：选择名单关系</summary>

目标是“两个名单合并后每人一次”。`UNION` 会按编号和姓名整行去重；`UNION ALL` 会保留重复，不符合本题。若用其他思路，也必须保证学生 1、6 不重复。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

两个名单分别有 4 人，共同学生是 1、6，所以合并去重后应是 4 + 4 − 2 = 6 人。学生 3 和 1 虽同名，但必须分别保留。
</details>

## 第 2 题

先自己回答：为什么这一题不能再按学生去重？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一门课的一条完成记录，不是一名学生。完成两门课的人必须出现两次。
</details>

<details><summary>第 2 层：分别形成两个名单</summary>

秋季 SQL Basics 有 4 条完成记录，Python Lab 也有 4 条。学生 1、6 同时出现在两个名单中，这些重复正是题目要保留的。
</details>

<details><summary>第 3 层：选择名单关系</summary>

`UNION ALL` 把两侧全部行相接，不去重。若使用 `UNION`，会把学生 1、6 的重复行删掉，使总记录数从 8 变成 6。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

结果应保留 8 行，学生 1、6 各出现两次。不要为了让名单“看起来整齐”而额外去重，题目未要求顺序。
</details>

## 第 3 题

先自己回答：只完成其中一门课的学生应该保留吗？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一名同时出现在两个完成名单中的学生。只完成一门的人不符合，无论他在第一个名单中出现多少次。
</details>

<details><summary>第 2 层：分别形成两个名单</summary>

秋季 SQL Basics 是 1、2、4、6，Python Lab 是 1、3、5、6。先按学生编号寻找共同项，不要用姓名判断。
</details>

<details><summary>第 3 层：选择名单关系</summary>

共有部分使用 `INTERSECT`。合并会包含只完成一门的人；差集会排除共同学生，方向都不符合“两门都完成”。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

共同人数应为两人。学生 2 只完成 SQL Basics，学生 3、5 只完成 Python Lab，都应排除；请从两个中间名单自行找出共同学生。
</details>

## 第 4 题

先自己回答：应该保留哪个名单中的学生，又排除哪个名单中的学生？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一名在 SQL Basics 完成名单中、但不在 Python Lab 完成名单中的学生。只保留左侧有、右侧没有的记录。
</details>

<details><summary>第 2 层：分别形成两个名单</summary>

左侧 SQL Basics 是 1、2、4、6；右侧 Python Lab 是 1、3、5、6。两侧都只看秋季完成记录，不能把右侧改为退课记录。
</details>

<details><summary>第 3 层：选择名单关系</summary>

`EXCEPT` 表示从左名单减去右名单，顺序不能交换。若交换，结果会变成“完成 Python 但没完成 SQL”的学生。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

左侧有两名学生也出现在右侧，应排除；剩下的两名才保留。学生 3、5 本来就不在左侧，不会凭空加入结果。
</details>

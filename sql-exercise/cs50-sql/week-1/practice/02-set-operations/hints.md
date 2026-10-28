# 分层提示

先完成每题开头的小问题，再逐层展开。本单元重点是两个名单之间的运算；如果你想到连接或子查询，也可以带来讨论，但要先确认它能否保持相同的去重、重复保留或排除语义。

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

先自己回答：两个春季名单有没有共同学生？这会影响哪种运算的结果？

<details><summary>第 1 层：核对结果粒度</summary>

结果仍是一名学生一行。每人一次意味着共同学生不能重复，但不同编号的同名学生不能合并。
</details>

<details><summary>第 2 层：分别形成两个名单</summary>

春季 Python Lab 完成名单是 1、2、4；Data Ethics 完成名单是 1。共同学生是 1，这正是检查去重是否发生的关键数据。
</details>

<details><summary>第 3 层：选择名单关系</summary>

使用能合并并去重的 `UNION`。如果保留全部记录，学生 1 会出现两次；如果取共有部分，又只会留下学生 1，都不符合“两个名单的学生”。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

3 条 Python 记录加 1 条 Data Ethics 记录，共有 4 条输入；学生 1 重复一次，所以最终应是 3 人。请自行核对去重后的名单。
</details>

## 第 3 题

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

## 第 4 题

先自己回答：哪位学生完成了两门课，因此必须出现两次？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一条完成记录。学生 1 同时完成春季 Python Lab 和 Data Ethics，应出现两行。
</details>

<details><summary>第 2 层：分别形成两个名单</summary>

春季 Python Lab 的名单是 1、2、4，Data Ethics 的名单是 1。两侧输出相同的编号和姓名字段，学期与完成状态保持一致。
</details>

<details><summary>第 3 层：选择名单关系</summary>

保留全部记录使用 `UNION ALL`。它与第 2 题使用相同数据，因此可以直接比较：去重后是 3 人，保留全部则是 4 条记录。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

最终应有 4 行，其中一名学生出现两次。如果你的结果与第 2 题完全相同，说明可能误用了去重运算。
</details>

## 第 5 题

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

## 第 6 题

先自己回答：如果两个名单没有共同学生，空结果是否说明查询写错了？

<details><summary>第 1 层：核对结果粒度</summary>

目标仍是一名同时完成两门课的学生。没有共同学生时，正确结果就是空集，不需要人为补一行。
</details>

<details><summary>第 2 层：分别形成两个名单</summary>

春季 SQL Basics 只有学生 3；春季 Python Lab 是 1、2、4。学生 3 的 Python Lab 完成记录在秋季，不能跨学期凑数。
</details>

<details><summary>第 3 层：选择名单关系</summary>

使用 `INTERSECT` 保留两个名单的共有学生。两侧都必须保留 `2025-Spring`，否则可能错误纳入学生 3 的秋季记录。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

两个集合 `{3}` 与 `{1,2,4}` 没有交集，因此应返回 0 行。若出现学生 3，检查是否漏掉了某一侧的学期条件。
</details>

## 第 7 题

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

## 第 8 题

先自己回答：Data Ethics 的退课记录与“没有完成 Data Ethics”是一回事吗？

<details><summary>第 1 层：核对结果粒度</summary>

一行是一名完成 Python Lab、但没有完成 Data Ethics 的学生。关键是排除另一门课的完成记录，不是寻找退课记录。
</details>

<details><summary>第 2 层：分别形成两个名单</summary>

左侧春季 Python Lab 是 1、2、4；右侧春季 Data Ethics 是 1。两侧都用完成状态，学生 1 是需要排除的共同学生。
</details>

<details><summary>第 3 层：选择名单关系</summary>

用左侧完成名单 `EXCEPT` 右侧完成名单。不要从左侧直接筛选 `status != 'completed'`，那会把左侧本身也变成非完成记录。
</details>

<details><summary>第 4 层：用中间结果自检</summary>

共同学生被右侧排除后应剩下两行。若完成两门课的学生仍出现，检查右侧是否误写成退课或遗漏完成状态。
</details>

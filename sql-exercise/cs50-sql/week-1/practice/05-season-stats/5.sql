-- AI 原创中文练习，第 5 题：薪酬记录与已知金额
-- 仅对 salaries 表中 year 为 2023 或 2024 的行分年统计，不要求该人有 performance。每行代表一个年份，列依次为 year、薪酬记录数 AS salary_record_count、非 NULL amount 的记录数 AS known_salary_count、已知金额平均值 AS average_salary（万元，四舍五入 2 位小数）。NULL amount 计入记录数但不计已知数和平均值；没有薪酬行的人不计该年记录；同名不合并。按 year 升序，无数量上限。


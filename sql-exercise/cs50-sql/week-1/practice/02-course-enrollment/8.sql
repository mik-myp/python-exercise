-- AI 原创中文练习，第 8 题：完成多门且成绩齐全
-- 只考虑 '2024-Fall'、status = 'completed' 的全部课程，找出至少完成 2 门且这些完成记录每一条都有非 NULL grade 的学生。withdrawn 不计入完成数，也不要求它有成绩。每行一名学生，列依次为 students.id AS student_id、name AS student_name、完成门数 AS course_count、完成课程平均分 AS average_grade（四舍五入 1 位小数）。同名分开，先按 average_grade 降序，再按 student_id 升序，无数量上限。


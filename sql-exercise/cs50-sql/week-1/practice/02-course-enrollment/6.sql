-- AI 原创中文练习，第 6 题：每门课程的完成与成绩统计
-- 统计 '2024-Fall' 中每门课程 status = 'completed' 的人数，并列出有成绩人数及已知成绩平均值。每行一门课程，所有 courses 都要出现，不能将 withdrawn 算入。列依次为 courses.id AS course_id、name AS course_name、完成数 AS completed_count、有成绩数 AS graded_count、平均分 AS average_grade（四舍五入 1 位小数）。NULL grade 只从成绩统计中排除；零完成课程两个计数均为 0，平均值为 NULL。按 course_id 升序，无数量上限。


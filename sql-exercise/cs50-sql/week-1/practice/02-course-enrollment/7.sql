-- AI 原创中文练习，第 7 题：两个学期完成同一门课
-- 找出同一学生对同一 course_id 在 '2024-Fall' 和 '2025-Spring' 均有 status = 'completed' 记录的组合。每行代表一个学生与一门课程的配对；两个不同 course_id 不能配成一行。列依次为 students.id AS student_id、students.name AS student_name、courses.id AS course_id、courses.name AS course_name。NULL grade 不影响完成判断。先按 student_id，再按 course_id 升序，无数量上限。


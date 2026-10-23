-- AI 原创中文练习，第 1 题：两门完成名单：去重与保留命中
-- 只考虑 term = '2024-Fall'、status = 'completed'、course_id = 1（SQL Basics）或 2（Python Lab）的记录，grade 为 NULL 也算完成，withdrawn 不算。请写两条独立查询，两条输出列依次均为 students.id AS student_id、name AS student_name，按 student_id 升序，不限行数。第一条使用 UNION 合并两门课名单：每行一名学生，按学生 ID 去重，同名不同 ID 保留。第二条使用 UNION ALL 合并两门课名单：每行代表某名学生完成其中一门的命中，两门均完成时同一学生保留两行；输出不额外显示课程。相同 student_id 的重复行完全相同，不要求它们之间再排序。其他学期不参与。


-- 固定的合法数据，由人工智能拟定；请先完成建表，并只在新空库中导入一次。
-- 本文件是数据脚手架，不是本周的写入作业，也不包含建表语句。
INSERT INTO "students" ("id", "student_no", "name", "email") VALUES
(1, 'S001', '林青', 'lin.one@example.test'),
(2, 'S002', '林青', NULL),
(3, 'S003', '许澄', NULL),
(4, 'S004', '周予', 'zhou@example.test'),
(5, 'S005', '沈禾', NULL),
(6, 'S006', '陆遥', NULL);
INSERT INTO "courses" ("id", "code", "title", "credits") VALUES
(1, 'CS101', '计算入门', 3),
(2, 'DB101', '数据与表', 3),
(3, 'ART101', '视觉记录', 2),
(4, 'MUS101', '声音与节奏', 2),
(5, 'GEO101', '城市观察', 1);
INSERT INTO "enrollments" ("student_id", "course_id", "term", "status") VALUES
(1, 1, '2026-spring', 'completed'),
(1, 1, '2026-fall', 'enrolled'),
(1, 2, '2026-fall', 'enrolled'),
(2, 1, '2026-fall', 'enrolled'),
(2, 3, '2026-fall', 'enrolled'),
(3, 2, '2026-fall', 'enrolled'),
(3, 3, '2026-spring', 'completed'),
(4, 1, '2026-spring', 'completed'),
(4, 2, '2026-fall', 'enrolled'),
(5, 4, '2026-fall', 'enrolled');
INSERT INTO "enrollments" ("student_id", "course_id", "term") VALUES
(5, 1, '2026-fall');

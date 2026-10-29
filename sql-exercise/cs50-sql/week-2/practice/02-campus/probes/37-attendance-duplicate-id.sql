.bail off
-- 预期失败：签到编号不能重复；末尾回滚，不保留测试数据。
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO "attendance" ("id", "student_id", "course_id", "term", "checked_in_at")
VALUES (900, 1, 1, '2026-fall', '2026-10-05 09:00');
INSERT INTO "attendance" ("id", "student_id", "course_id", "term", "checked_in_at")
VALUES (900, 1, 2, '2026-fall', '2026-10-05 09:05');
ROLLBACK;

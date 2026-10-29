.bail off
-- 预期失败：签到学期只允许规定的两个值；末尾回滚，不保留测试数据。
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO "attendance" ("id", "student_id", "course_id", "term", "checked_in_at")
VALUES (900, 1, 1, '2027-spring', '2026-10-05 09:00');
ROLLBACK;

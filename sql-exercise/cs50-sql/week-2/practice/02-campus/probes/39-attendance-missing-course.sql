.bail off
-- 预期失败：签到不能引用不存在的课程；末尾回滚，不保留测试数据。
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO "attendance" ("id", "student_id", "course_id", "term", "checked_in_at")
VALUES (900, 1, 999, '2026-fall', '2026-10-05 09:00');
ROLLBACK;

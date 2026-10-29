.bail off
-- 观察探针：同一学生、课程、学期可以有多条签到，应成功。
-- 末尾回滚，不保留测试数据。
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO "attendance" ("id", "student_id", "course_id", "term", "checked_in_at")
VALUES (900, 1, 1, '2026-fall', '2026-10-05 09:00');
INSERT INTO "attendance" ("id", "student_id", "course_id", "term", "checked_in_at")
VALUES (901, 1, 1, '2026-fall', '2026-10-05 09:05');
SELECT "id", "student_id", "course_id", "term", "checked_in_at"
FROM "attendance"
WHERE "id" IN (900, 901)
ORDER BY "id";
ROLLBACK;

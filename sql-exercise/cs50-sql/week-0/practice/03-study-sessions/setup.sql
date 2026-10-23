-- AI 原创固定输入；建表与写入是脚手架，不是需要作答的内容。
-- 警告：重新执行会重置本题组的 sessions 表和数据；不会修改 1.sql～8.sql。
-- 请在本题组目录使用独立 practice.db，不要对其他作业或共享数据库运行。
-- 本组只有一张无外键的表；无需跨表删除排序，不访问其他表。
BEGIN;
DROP TABLE IF EXISTS "sessions";
CREATE TABLE "sessions" (
    "id" INTEGER PRIMARY KEY NOT NULL,
    "learner" TEXT NOT NULL,
    "topic" TEXT NOT NULL,
    "study_date" TEXT NOT NULL,
    "planned_minutes" INTEGER NOT NULL,
    "actual_minutes" INTEGER,
    "pages_read" INTEGER,
    "quality" REAL
);
INSERT INTO "sessions" ("id", "learner", "topic", "study_date", "planned_minutes", "actual_minutes", "pages_read", "quality") VALUES
    (1, 'Alex', 'SQL', '2026-10-01', 60, 45, 12, 4.0),
    (2, 'Bo', 'Python', '2026-10-01', 30, 30, 0, 4.5),
    (3, 'Alex', 'SQL', '2026-10-02', 60, 75, 20, 4.0),
    (4, 'Chen', 'SQL', '2026-10-02', 45, NULL, NULL, NULL),
    (5, 'Dana', 'Python', '2026-10-03', 30, 0, 0, 2.0),
    (6, 'Alex', 'Python', '2026-10-03', 90, 60, 15, 4.5),
    (7, 'Bo', 'SQL', '2026-10-04', 60, 90, 18, 4.0),
    (8, 'Chen', 'SQL', '2026-10-04', 30, 30, NULL, 4.0),
    (9, 'Dana', 'SQL', '2026-10-05', 45, 60, 10, NULL),
    (10, 'Eli', 'Python', '2026-10-05', 60, 45, 12, 4.0),
    (11, 'Alex', 'SQL', '2026-10-06', 40, 50, 15, 4.5),
    (12, 'Eli', 'SQL', '2026-10-06', 60, NULL, 0, NULL),
    (13, 'Bo', 'Python', '2026-10-07', 30, 30, 6, 4.5),
    (14, 'Chen', 'Python', '2026-10-07', 50, 25, 5, 3.5),
    (15, 'Dana', 'SQL', '2026-10-08', 60, 60, 0, 4.0),
    (16, 'Alex', 'SQL', '2026-10-08', 30, 45, 9, 4.5);
COMMIT;

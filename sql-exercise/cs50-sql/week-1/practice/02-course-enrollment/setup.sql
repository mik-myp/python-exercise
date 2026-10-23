-- AI 原创练习的固定表与数据脚手架，不是待作答的设计题。
-- 警告：重置此题组同名表及数据；请只在本题组独立 practice.db 中运行。
-- 不会修改任何 .sql 作答文件。
PRAGMA foreign_keys = ON;
BEGIN;
DROP TABLE IF EXISTS "enrollments";
DROP TABLE IF EXISTS "courses";
DROP TABLE IF EXISTS "students";

CREATE TABLE "students" (
    "id" INTEGER PRIMARY KEY, "name" TEXT NOT NULL
);
INSERT INTO "students" VALUES
    (1, 'Alex Kim'),
    (2, 'Beth Fox'),
    (3, 'Alex Kim'),
    (4, 'Dana Yu'),
    (5, 'Evan Li'),
    (6, 'Fran Wu'),
    (7, 'Gale Xu');

CREATE TABLE "courses" (
    "id" INTEGER PRIMARY KEY, "name" TEXT NOT NULL
);
INSERT INTO "courses" VALUES
    (1, 'SQL Basics'),
    (2, 'Python Lab'),
    (3, 'Data Ethics'),
    (4, 'Open Seminar');

CREATE TABLE "enrollments" (
    "student_id" INTEGER NOT NULL REFERENCES "students"("id"),
    "course_id" INTEGER NOT NULL REFERENCES "courses"("id"),
    "term" TEXT NOT NULL CHECK ("term" IN ('2024-Fall', '2025-Spring')),
    "status" TEXT NOT NULL CHECK ("status" IN ('completed', 'withdrawn')),
    "grade" INTEGER CHECK ("grade" BETWEEN 0 AND 100),
    PRIMARY KEY ("student_id", "course_id", "term")
);
INSERT INTO "enrollments" VALUES
    (1, 1, '2024-Fall', 'completed', 80),
    (1, 2, '2024-Fall', 'completed', 90),
    (2, 1, '2024-Fall', 'completed', NULL),
    (2, 3, '2024-Fall', 'completed', 85),
    (3, 2, '2024-Fall', 'completed', 88),
    (4, 1, '2024-Fall', 'completed', 90),
    (4, 2, '2024-Fall', 'withdrawn', NULL),
    (5, 1, '2024-Fall', 'withdrawn', NULL),
    (5, 2, '2024-Fall', 'completed', 75),
    (6, 1, '2024-Fall', 'completed', 80),
    (6, 2, '2024-Fall', 'completed', 80),
    (2, 2, '2025-Spring', 'completed', 95),
    (3, 1, '2025-Spring', 'completed', 91),
    (4, 2, '2025-Spring', 'completed', 92),
    (1, 3, '2025-Spring', 'completed', NULL),
    (1, 2, '2025-Spring', 'completed', 94);

COMMIT;

-- AI 原创固定输入。只在本套独立临时库运行；重置 books 及其索引。
PRAGMA foreign_keys = ON;
BEGIN;
DROP TABLE IF EXISTS "books";
CREATE TABLE "books" (
    "id" INTEGER PRIMARY KEY,
    "title" TEXT NOT NULL,
    "topic" TEXT NOT NULL,
    "published_year" INTEGER NOT NULL,
    "available" INTEGER NOT NULL CHECK ("available" IN (0, 1)),
    "shelf" TEXT NOT NULL
);
INSERT INTO "books" VALUES
    (1, 'SQL Patterns', 'SQL', 2024, 1, 'A1'),
    (2, 'Python Basics', 'Python', 2022, 1, 'A2'),
    (3, 'SQL Patterns', 'SQL', 2020, 0, 'A1'),
    (4, 'Data Stories', 'SQL', 2023, 1, 'B1'),
    (5, 'Web Forms', 'Web', 2021, 1, 'C1'),
    (6, 'Python Basics', 'Python', 2025, 0, 'A2'),
    (7, 'Index Notes', 'SQL', 2025, 1, 'B1'),
    (8, 'Island Maps', 'Geography', 2018, 1, 'D1'),
    (9, 'Query Atlas', 'SQL', 2026, 0, 'B2'),
    (10, 'API Journeys', 'Web', 2024, 1, 'C2'),
    (11, 'Index Notes', 'SQL', 2021, 0, 'B2'),
    (12, 'Bird Census', 'Biology', 2019, 1, 'D2'),
    (13, 'Garden Math', 'Math', 2020, 1, 'E1'),
    (14, 'Query Atlas', 'SQL', 2023, 1, 'B1'),
    (15, 'Night Sky', 'Science', 2022, 1, 'E2'),
    (16, 'Paper Trails', 'History', 2015, 0, 'F1');
COMMIT;

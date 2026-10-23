-- AI 原创练习的固定表与数据脚手架，不是待作答的设计题。
-- 警告：重置此题组同名表及数据；请只在本题组独立 practice.db 中运行。
-- 不会修改任何 .sql 作答文件。
PRAGMA foreign_keys = ON;
BEGIN;
DROP TABLE IF EXISTS "salaries";
DROP TABLE IF EXISTS "performance";
DROP TABLE IF EXISTS "players";

CREATE TABLE "players" (
    "id" INTEGER PRIMARY KEY, "name" TEXT NOT NULL
);
INSERT INTO "players" VALUES
    (1, 'Alex Reed'),
    (2, 'Blair Cole'),
    (3, 'Alex Reed'),
    (4, 'Drew Park'),
    (5, 'Eden Fox'),
    (6, 'Finn Wu'),
    (7, 'Gray Moon');

CREATE TABLE "performance" (
    "player_id" INTEGER NOT NULL REFERENCES "players"("id"), "year" INTEGER NOT NULL,
    "games" INTEGER NOT NULL CHECK ("games" > 0),
    "goals" INTEGER NOT NULL CHECK ("goals" >= 0),
    "assists" INTEGER CHECK ("assists" >= 0),
    PRIMARY KEY ("player_id", "year")
);
INSERT INTO "performance" VALUES
    (1, 2023, 10, 8, 4),
    (1, 2024, 12, 6, 3),
    (2, 2023, 10, 8, 2),
    (2, 2024, 12, 6, 4),
    (3, 2023, 8, 4, NULL),
    (3, 2024, 12, 12, 6),
    (4, 2023, 10, 0, 1),
    (4, 2024, 9, 3, NULL),
    (5, 2023, 10, 4, 2),
    (5, 2024, 10, 0, 0),
    (7, 2024, 8, 6, 1);

CREATE TABLE "salaries" (
    "player_id" INTEGER NOT NULL REFERENCES "players"("id"), "year" INTEGER NOT NULL,
    "amount" INTEGER CHECK ("amount" >= 0), PRIMARY KEY ("player_id", "year")
);
INSERT INTO "salaries" VALUES
    (1, 2023, 101),
    (1, 2024, 120),
    (2, 2023, 101),
    (2, 2024, 90),
    (3, 2023, 60),
    (3, 2024, 240),
    (4, 2023, 50),
    (4, 2024, NULL),
    (5, 2023, 80),
    (5, 2024, 70),
    (6, 2023, 40),
    (6, 2024, 100);

COMMIT;

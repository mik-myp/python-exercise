-- AI 原创美术馆固定输入；仅重置本套独立 SQLite 库。
PRAGMA foreign_keys = ON;
DROP VIEW IF EXISTS "current_works";
DROP TABLE IF EXISTS "sale_log";
DROP TABLE IF EXISTS "works";
CREATE TABLE "works" (
    "id" INTEGER PRIMARY KEY, "title" TEXT NOT NULL,
    "acquired" TEXT,
    "deleted" INTEGER NOT NULL DEFAULT 0 CHECK ("deleted" IN (0,1))
);
CREATE TABLE "sale_log" (
    "id" INTEGER PRIMARY KEY,
    "work_id" INTEGER NOT NULL UNIQUE REFERENCES "works" ("id"),
    "action" TEXT NOT NULL CHECK ("action" = 'sold')
);
INSERT INTO "works" VALUES
(1,'River','2020-01-01',0),(2,'Night',NULL,0),(3,'River','2021-03-01',1),
(4,'Stone','2021-12-31',0),(5,'Dawn','2022-01-01',0);
INSERT INTO "sale_log" VALUES (1,3,'sold');

-- AI 原创固定数据脚手架，仅在本题组独立 SQLite 库运行。
PRAGMA foreign_keys = ON;
DROP VIEW IF EXISTS "public_swipes";
DROP TABLE IF EXISTS "swipes";
DROP TABLE IF EXISTS "stations";
DROP TABLE IF EXISTS "cards";
CREATE TABLE "cards" ("id" INTEGER PRIMARY KEY, "label" TEXT NOT NULL UNIQUE);
CREATE TABLE "stations" (
    "id" INTEGER PRIMARY KEY, "name" TEXT NOT NULL UNIQUE,
    "line" TEXT NOT NULL CHECK ("line" IN ('red', 'blue'))
);
CREATE TABLE "swipes" (
    "id" INTEGER PRIMARY KEY,
    "card_id" INTEGER NOT NULL REFERENCES "cards" ("id"),
    "station_id" INTEGER REFERENCES "stations" ("id"),
    "kind" TEXT NOT NULL CHECK ("kind" IN ('enter', 'exit', 'deposit')),
    "occurred_at" TEXT NOT NULL,
    "amount_cents" INTEGER NOT NULL CHECK (typeof("amount_cents") = 'integer' AND "amount_cents" != 0)
);
INSERT INTO "cards" VALUES (1,'Card A'),(2,'Card B'),(3,'Card C'),(4,'Unused');
INSERT INTO "stations" VALUES (1,'North','red'),(2,'Central','red'),(3,'Harbor','blue');
INSERT INTO "swipes" VALUES
(1,1,NULL,'deposit','2026-10-01 00:00:00',1000),
(2,1,1,'enter','2026-10-02 08:00:00',-240),
(3,1,2,'exit','2026-10-02 08:30:00',-60),
(4,2,NULL,'deposit','2026-10-03 09:00:00',500),
(5,2,1,'enter','2026-10-03 10:00:00',-240),
(6,3,NULL,'deposit','2026-10-04 09:00:00',100),
(7,3,3,'enter','2026-10-04 10:00:00',-240),
(8,1,NULL,'deposit','2026-11-01 00:00:00',250),
(9,2,2,'exit','2026-10-31 23:59:59',-60),
(10,1,1,'enter','2026-09-30 23:59:59',-240);

-- AI 原创练习的固定表与数据脚手架，不是待作答的设计题。
-- 警告：重置此题组同名表及数据；请只在本题组独立 practice.db 中运行。
-- 不会修改任何 .sql 作答文件。
PRAGMA foreign_keys = ON;
BEGIN;
DROP TABLE IF EXISTS "registrations";
DROP TABLE IF EXISTS "participants";
DROP TABLE IF EXISTS "events";
DROP TABLE IF EXISTS "venues";

CREATE TABLE "venues" (
    "id" INTEGER PRIMARY KEY, "name" TEXT NOT NULL, "capacity" INTEGER
);
INSERT INTO "venues" VALUES
    (1, 'Hall A', 50),
    (2, 'Hall B', 30),
    (3, 'Garden', NULL),
    (4, 'Studio', 20);

CREATE TABLE "events" (
    "id" INTEGER PRIMARY KEY, "venue_id" INTEGER NOT NULL REFERENCES "venues"("id"),
    "title" TEXT NOT NULL, "event_date" TEXT NOT NULL,
    "status" TEXT NOT NULL CHECK ("status" IN ('held', 'cancelled'))
);
INSERT INTO "events" VALUES
    (1, 1, 'Repair Cafe', '2026-05-01', 'held'),
    (2, 1, 'Code Night', '2026-05-15', 'held'),
    (3, 2, 'Repair Cafe', '2026-05-20', 'cancelled'),
    (4, 3, 'Seed Swap', '2026-05-31', 'held'),
    (5, 2, 'Photo Walk', '2026-06-01', 'held'),
    (6, 1, 'Quiet Reading', '2026-04-30', 'held'),
    (7, 2, 'Story Hour', '2026-05-10', 'held'),
    (8, 3, 'Moon Talk', '2026-05-25', 'cancelled');

CREATE TABLE "participants" (
    "id" INTEGER PRIMARY KEY, "name" TEXT NOT NULL
);
INSERT INTO "participants" VALUES
    (1, 'Sam Lee'),
    (2, 'Tia Park'),
    (3, 'Sam Lee'),
    (4, 'Uma Day'),
    (5, 'Vic Moon'),
    (6, 'Wen Yu');

CREATE TABLE "registrations" (
    "event_id" INTEGER NOT NULL REFERENCES "events"("id"),
    "participant_id" INTEGER NOT NULL REFERENCES "participants"("id"),
    "status" TEXT NOT NULL CHECK ("status" IN ('attended', 'no_show', 'cancelled')),
    "rating" INTEGER CHECK ("rating" BETWEEN 1 AND 5),
    PRIMARY KEY ("event_id", "participant_id")
);
INSERT INTO "registrations" VALUES
    (1, 1, 'attended', 5),
    (1, 2, 'attended', NULL),
    (1, 3, 'no_show', NULL),
    (1, 4, 'attended', 5),
    (2, 1, 'attended', 4),
    (2, 3, 'attended', 2),
    (2, 5, 'cancelled', NULL),
    (2, 6, 'attended', NULL),
    (3, 2, 'attended', 5),
    (4, 2, 'attended', 3),
    (4, 3, 'attended', NULL),
    (4, 5, 'no_show', NULL),
    (5, 1, 'attended', 5),
    (6, 4, 'attended', 4),
    (8, 5, 'attended', 5);

COMMIT;

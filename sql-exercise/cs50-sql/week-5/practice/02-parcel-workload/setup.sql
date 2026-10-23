-- AI 原创固定输入。重置本套视图、表及索引，只在独立临时库运行。
PRAGMA foreign_keys = ON;
BEGIN;
DROP VIEW IF EXISTS "pending_dispatch";
DROP TABLE IF EXISTS "events";
DROP TABLE IF EXISTS "parcels";
DROP TABLE IF EXISTS "depots";
CREATE TABLE "depots" ("id" INTEGER PRIMARY KEY, "name" TEXT NOT NULL);
CREATE TABLE "parcels" (
    "id" INTEGER PRIMARY KEY,
    "tracking" TEXT NOT NULL UNIQUE,
    "depot_id" INTEGER NOT NULL REFERENCES "depots"("id"),
    "status" TEXT NOT NULL CHECK ("status" IN ('pending', 'delivered', 'cancelled')),
    "created_on" TEXT NOT NULL
);
CREATE TABLE "events" (
    "id" INTEGER PRIMARY KEY,
    "parcel_id" INTEGER NOT NULL REFERENCES "parcels"("id"),
    "event_type" TEXT NOT NULL,
    "happened_at" TEXT NOT NULL
);
INSERT INTO "depots" VALUES (1, 'Harbor'), (2, 'Central'), (3, 'Hill');
INSERT INTO "parcels" VALUES
    (1, 'PK-001', 1, 'pending', '2026-10-01'),
    (2, 'PK-002', 2, 'delivered', '2026-09-30'),
    (3, 'PK-003', 2, 'pending', '2026-10-01'),
    (4, 'PK-004', 2, 'pending', '2026-10-31'),
    (5, 'PK-005', 2, 'cancelled', '2026-10-15'),
    (6, 'PK-006', 3, 'pending', '2026-10-16'),
    (7, 'PK-007', 2, 'pending', '2026-11-01'),
    (8, 'PK-008', 1, 'delivered', '2026-10-05'),
    (9, 'PK-009', 2, 'pending', '2026-09-30'),
    (10, 'PK-010', 2, 'delivered', '2026-10-18'),
    (11, 'PK-011', 3, 'pending', '2026-10-31'),
    (12, 'PK-012', 2, 'pending', '2026-10-20');
INSERT INTO "events" VALUES
    (1, 1, 'accepted', '2026-10-01 08:00:00'),
    (2, 1, 'loaded', '2026-10-01 09:00:00'),
    (3, 2, 'accepted', '2026-09-30 08:00:00'),
    (4, 2, 'delivered', '2026-10-01 14:00:00'),
    (5, 3, 'accepted', '2026-10-01 08:00:00'),
    (6, 3, 'loaded', '2026-10-01 09:00:00'),
    (7, 3, 'sorted', '2026-10-01 09:00:00'),
    (8, 4, 'accepted', '2026-10-31 08:00:00'),
    (9, 5, 'cancelled', '2026-10-15 10:00:00'),
    (10, 6, 'accepted', '2026-10-16 08:00:00'),
    (11, 7, 'accepted', '2026-11-01 08:00:00'),
    (12, 8, 'accepted', '2026-10-05 08:00:00'),
    (13, 8, 'delivered', '2026-10-06 08:00:00'),
    (14, 9, 'accepted', '2026-09-30 08:00:00'),
    (15, 10, 'accepted', '2026-10-18 08:00:00'),
    (16, 10, 'delivered', '2026-10-19 08:00:00'),
    (17, 11, 'accepted', '2026-10-31 09:00:00'),
    (18, 12, 'accepted', '2026-10-20 08:00:00');
COMMIT;

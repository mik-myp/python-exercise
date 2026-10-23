-- AI 原创固定行程与日志；不是权限隔离器。
PRAGMA foreign_keys = ON;
DROP VIEW IF EXISTS "analysis";
DROP TABLE IF EXISTS "audit_events";
DROP TABLE IF EXISTS "rides";
CREATE TABLE "rides" (
    "id" INTEGER PRIMARY KEY, "rider_id" INTEGER NOT NULL,
    "rider_name" TEXT NOT NULL, "origin" TEXT NOT NULL,
    "destination" TEXT NOT NULL, "fare_cents" INTEGER NOT NULL CHECK ("fare_cents" >= 0)
);
CREATE TABLE "audit_events" (
    "id" INTEGER PRIMARY KEY, "actor" TEXT NOT NULL, "action" TEXT NOT NULL
);
INSERT INTO "rides" VALUES
(1,10,'Lin','Campus','Airport',2500),(2,11,'Lin','Station','Campus',1200),
(3,10,'Lin','Airport','Campus',2600),(4,12,'Mo','Campus','Museum',800),
(5,13,'Qin','Station','Airport',2100),(6,14,'Ren','Campus','Airport',2500);
INSERT INTO "audit_events" VALUES (1,'loader','seed');

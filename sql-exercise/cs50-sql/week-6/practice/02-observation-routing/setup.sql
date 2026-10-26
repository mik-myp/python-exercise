-- AI 原创固定路由/副本快照；同一 SQLite 库模拟，不是真实分布式部署。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS "replica_readings";
DROP TABLE IF EXISTS "readings";
CREATE TABLE "readings" (
    "id" INTEGER PRIMARY KEY, "observed_at" TEXT NOT NULL UNIQUE,
    "hour" INTEGER NOT NULL CHECK ("hour" BETWEEN 0 AND 23),
    "hash_value" INTEGER NOT NULL CHECK ("hash_value" BETWEEN 0 AND 1499),
    "random_boat" TEXT NOT NULL CHECK ("random_boat" IN ('A','B','C')),
    "temperature_tenths" INTEGER NOT NULL
);
CREATE TABLE "replica_readings" (
    "id" INTEGER PRIMARY KEY, "observed_at" TEXT NOT NULL UNIQUE,
    "temperature_tenths" INTEGER NOT NULL
);
INSERT INTO "readings" VALUES
(1,'2026-10-01 00:00:00.000',0,0,'A',125),
(2,'2026-10-01 00:10:00.000',0,499,'B',126),
(3,'2026-10-01 00:20:00.000',0,500,'C',127),
(4,'2026-10-01 00:30:00.000',0,999,'A',128),
(5,'2026-10-01 07:59:59.999',7,1000,'B',129),
(6,'2026-10-01 08:00:00.000',8,1499,'C',130),
(7,'2026-10-01 16:00:00.000',16,600,'A',131),
(8,'2026-10-01 23:59:59.999',23,1200,'B',132);
INSERT INTO "replica_readings" VALUES
(1,'2026-10-01 00:00:00.000',125),(2,'2026-10-01 00:10:00.000',126),
(3,'2026-10-01 00:20:00.000',127),(4,'2026-10-01 00:30:00.000',128),
(5,'2026-10-01 07:59:59.999',129),(6,'2026-10-01 08:00:00.000',130);

-- AI 原创固定输入。仅在本套独立库运行；会重置本套对象，不改动作答文件。
PRAGMA foreign_keys = ON;
DROP VIEW IF EXISTS "high_revenue_dates";
DROP VIEW IF EXISTS "daily_revenue";
DROP VIEW IF EXISTS "october_done";
DROP VIEW IF EXISTS "clinician_totals";
DROP VIEW IF EXISTS "visit_details";
DROP VIEW IF EXISTS "public_visits";
DROP TABLE IF EXISTS "visits";
DROP TABLE IF EXISTS "patients";
DROP TABLE IF EXISTS "clinicians";
CREATE TABLE "patients" (
    "id" INTEGER PRIMARY KEY, "name" TEXT NOT NULL, "phone" TEXT
);
CREATE TABLE "clinicians" (
    "id" INTEGER PRIMARY KEY, "name" TEXT NOT NULL, "specialty" TEXT NOT NULL
);
CREATE TABLE "visits" (
    "id" INTEGER PRIMARY KEY,
    "patient_id" INTEGER NOT NULL REFERENCES "patients"("id"),
    "clinician_id" INTEGER NOT NULL REFERENCES "clinicians"("id"),
    "visited_on" TEXT NOT NULL,
    "fee_cents" INTEGER NOT NULL CHECK ("fee_cents" >= 0),
    "status" TEXT NOT NULL CHECK ("status" IN ('booked', 'done', 'cancelled'))
);
INSERT INTO "patients" VALUES
(1,'Lin','10001'),(2,'Lin',NULL),(3,'Omar','10003'),(4,'Nia','10004'),(5,'Uma',NULL);
INSERT INTO "clinicians" VALUES
(1,'Aster','general'),(2,'Birch','therapy'),(3,'Cedar','general');
INSERT INTO "visits" VALUES
(1,1,1,'2026-10-01',10000,'done'),
(2,2,1,'2026-10-01',12000,'done'),
(3,1,2,'2026-10-02',8000,'booked'),
(4,3,2,'2026-10-02',5000,'cancelled'),
(5,4,1,'2026-09-30',0,'done'),
(6,3,2,'2026-10-31',7000,'done'),
(7,4,2,'2026-11-01',9000,'done'),
(8,2,1,'2026-10-01',10000,'booked');

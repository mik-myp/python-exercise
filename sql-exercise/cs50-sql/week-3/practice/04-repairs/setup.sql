-- AI 原创固定脚手架；触发器是学习者任务，初始不创建。
PRAGMA foreign_keys = ON;
DROP TRIGGER IF EXISTS "audit_insert";
DROP TRIGGER IF EXISTS "audit_status";
DROP TRIGGER IF EXISTS "audit_delete";
DROP TABLE IF EXISTS "audit";
DROP TABLE IF EXISTS "tickets";
CREATE TABLE "tickets" (
    "id" INTEGER PRIMARY KEY,
    "title" TEXT NOT NULL,
    "status" TEXT NOT NULL CHECK ("status" IN ('open', 'closed')),
    "deleted" INTEGER NOT NULL DEFAULT 0 CHECK ("deleted" IN (0, 1))
);
CREATE TABLE "audit" (
    "id" INTEGER PRIMARY KEY,
    "ticket_id" INTEGER NOT NULL,
    "action" TEXT NOT NULL CHECK ("action" IN ('created', 'status', 'removed')),
    "old_status" TEXT,
    "new_status" TEXT
);
INSERT INTO "tickets" ("id", "title", "status") VALUES
    (1, '修理门锁', 'open'),
    (2, '更换灯泡', 'closed'),
    (3, '检查水管', 'open');

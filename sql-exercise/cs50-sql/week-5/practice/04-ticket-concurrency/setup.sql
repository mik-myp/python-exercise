-- AI 原创固定输入。先关闭其他连接与事务；只重置本套独立临时库。
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = DELETE;
BEGIN;
DROP TABLE IF EXISTS "bookings";
DROP TABLE IF EXISTS "inventory";
CREATE TABLE "inventory" (
    "id" INTEGER PRIMARY KEY,
    "event_name" TEXT NOT NULL,
    "remaining" INTEGER NOT NULL CHECK ("remaining" >= 0)
);
CREATE TABLE "bookings" (
    "id" INTEGER PRIMARY KEY,
    "inventory_id" INTEGER NOT NULL REFERENCES "inventory"("id"),
    "buyer" TEXT NOT NULL,
    "quantity" INTEGER NOT NULL CHECK ("quantity" > 0)
);
INSERT INTO "inventory" VALUES (1, 'SQL Night', 1), (2, 'Python Day', 3);
COMMIT;

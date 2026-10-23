-- AI 原创固定输入；删除视图也会移除其关联触发器。
PRAGMA foreign_keys = ON;
DROP TRIGGER IF EXISTS "archive_asset";
DROP TRIGGER IF EXISTS "restore_asset";
DROP TRIGGER IF EXISTS "new_asset";
DROP VIEW IF EXISTS "current_assets";
DROP TABLE IF EXISTS "assets";
CREATE TABLE "assets" (
    "id" INTEGER PRIMARY KEY,
    "code" TEXT NOT NULL UNIQUE,
    "name" TEXT NOT NULL,
    "category" TEXT NOT NULL CHECK ("category" IN ('media', 'computing')),
    "deleted" INTEGER NOT NULL DEFAULT 0 CHECK ("deleted" IN (0, 1))
);
INSERT INTO "assets" VALUES
(1,'EQ-A','Camera','media',0),
(2,'EQ-B','Tripod','media',1),
(3,'EQ-C','Laptop','computing',0),
(4,'EQ-D','Router','computing',0),
(5,'EQ-E','Lens','media',1);

-- AI 原创固定脚手架；先删除子表和父表，再重建父表和父表数据。三张子表由学习者在 schema.sql 中完成。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS "messages";
DROP TABLE IF EXISTS "bookings";
DROP TABLE IF EXISTS "enrollments";
DROP TABLE IF EXISTS "groups";
DROP TABLE IF EXISTS "members";
CREATE TABLE "members" (
    "id" INTEGER PRIMARY KEY,
    "name" TEXT NOT NULL
);
CREATE TABLE "groups" (
    "id" INTEGER PRIMARY KEY,
    "name" TEXT NOT NULL UNIQUE
);
INSERT INTO "members" VALUES (1, '小林'), (2, '小周'), (3, '小林'), (4, '小吴');
INSERT INTO "groups" VALUES (1, '阅读社'), (2, '摄影社'), (3, '跑步社');
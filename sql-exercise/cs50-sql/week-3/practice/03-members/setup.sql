-- AI 原创固定脚手架；每题独立重置，外键设置对每个新连接单独生效。
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS "bookings";
DROP TABLE IF EXISTS "enrollments";
DROP TABLE IF EXISTS "messages";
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
CREATE TABLE "enrollments" (
    "member_id" INTEGER NOT NULL REFERENCES "members" ("id") ON DELETE CASCADE,
    "group_id" INTEGER NOT NULL REFERENCES "groups" ("id") ON DELETE CASCADE,
    PRIMARY KEY ("member_id", "group_id")
);
CREATE TABLE "bookings" (
    "id" INTEGER PRIMARY KEY,
    "member_id" INTEGER NOT NULL REFERENCES "members" ("id") ON DELETE RESTRICT,
    "booked_on" TEXT NOT NULL
);
CREATE TABLE "messages" (
    "id" INTEGER PRIMARY KEY,
    "sender_id" INTEGER REFERENCES "members" ("id") ON DELETE SET NULL,
    "body" TEXT NOT NULL
);
INSERT INTO "members" VALUES (1, '小林'), (2, '小周'), (3, '小林'), (4, '小吴');
INSERT INTO "groups" VALUES (1, '阅读社'), (2, '摄影社'), (3, '跑步社');
INSERT INTO "enrollments" VALUES (1,1), (2,1), (2,2), (3,2), (4,3);
INSERT INTO "bookings" VALUES (1,2,'2026-10-10'), (2,1,'2026-10-11');
INSERT INTO "messages" VALUES (1,2,'周末活动提醒'), (2,1,'已收到'), (3,NULL,'历史匿名留言'), (4,2,'补充报名说明');

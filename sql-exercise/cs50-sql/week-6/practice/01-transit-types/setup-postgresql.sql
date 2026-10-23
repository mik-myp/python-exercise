-- 仅提供第8题的独立 PostgreSQL 起点；不实现命名枚举与事件表。
DROP TABLE IF EXISTS "server_swipes";
DROP TYPE IF EXISTS "swipe_kind";
DROP TABLE IF EXISTS "stations";
DROP TABLE IF EXISTS "cards";
CREATE TABLE "cards" ("id" INTEGER PRIMARY KEY, "label" VARCHAR(32) NOT NULL UNIQUE);
CREATE TABLE "stations" ("id" INTEGER PRIMARY KEY, "name" VARCHAR(32) NOT NULL UNIQUE);
INSERT INTO "cards" VALUES (1,'Card A'),(2,'Card B'),(3,'Card C'),(4,'Unused');
INSERT INTO "stations" VALUES (1,'North'),(2,'Central'),(3,'Harbor');

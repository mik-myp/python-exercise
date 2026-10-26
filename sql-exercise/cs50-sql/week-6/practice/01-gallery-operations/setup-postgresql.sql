-- 第8题起点，只给待迁移文本日期，专用 PostgreSQL 数据库。
DROP VIEW IF EXISTS "dated_works";
DROP TABLE IF EXISTS "legacy_works";
CREATE TABLE "legacy_works" (
    "id" INTEGER PRIMARY KEY, "title" VARCHAR(64) NOT NULL,
    "acquired" TEXT,
    "deleted" SMALLINT NOT NULL CHECK ("deleted" IN (0,1))
);
INSERT INTO "legacy_works" VALUES
(1,'River','2020-01-01',0),(2,'Night',NULL,0),(3,'River','2021-03-01',1),
(4,'Stone','2021-12-31',0),(5,'Dawn','2022-01-01',0);

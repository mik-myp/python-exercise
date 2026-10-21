-- 从官方随题数据库读取的表结构，仅供查看；无需执行建表。

CREATE TABLE "episodes" (
    "id" INTEGER,
    "season" INTEGER,
    "episode_in_season" INTEGER,
    "title" TEXT,
    "topic" TEXT,
    "air_date" NUMERIC,
    "production_code" TEXT,
    PRIMARY KEY("id")
);

-- 演示部分索引
-- 使用 movies.db

-- 计时查询 2023 年的电影
.timer on
SELECT "title" FROM "movies" WHERE "year" = 2023;

-- 建立部分索引以加速查询 2023 年的电影（课堂所称当年）
CREATE INDEX "recents" ON "movies" ("title")
WHERE "year" = 2023;

-- 再次运行查询
SELECT "title" FROM "movies" WHERE "year" = 2023;

-- 查看查询对索引的使用
EXPLAIN QUERY PLAN
SELECT "title" FROM "movies" WHERE "year" = 2023;

-- 观察不满足部分索引条件的查询计划
EXPLAIN QUERY PLAN
SELECT "title" FROM "movies" WHERE "year" = 1998;

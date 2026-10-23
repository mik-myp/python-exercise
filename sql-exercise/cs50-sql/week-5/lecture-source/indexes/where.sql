-- 演示单列索引
-- 使用 movies.db

-- 查看 movies.db 的结构
.schema

-- 查看 movies 表的少量记录
SELECT * FROM "movies" LIMIT 5;

-- 查询标题为 Cars 的电影记录
SELECT * FROM "movies" WHERE "title" = 'Cars';

-- 再次查询并计时
.timer on
SELECT * FROM "movies" WHERE "title" = 'Cars';
.timer off

-- 为 title 列建立索引并计时
.timer on
CREATE INDEX "title_index" ON "movies" ("title");
.timer off

-- 查看结构中记录的索引
.schema

-- 通过索引再次查询并计时
.timer on
SELECT * FROM "movies" WHERE "title" = 'Cars';
.timer off

-- 使用 EXPLAIN QUERY PLAN 查看索引使用情况
EXPLAIN QUERY PLAN
SELECT * FROM "movies" WHERE "title" = 'Cars';

-- 删除 title_index 索引
DROP INDEX "title_index";

-- 查看没有此索引时的查询计划
EXPLAIN QUERY PLAN
SELECT * FROM "movies" WHERE "title" = 'Cars';

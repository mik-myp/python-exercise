-- 演示使用范围条件筛选记录
-- 使用数据库 longlist.db

-- 使用范围条件查询 2019 年至 2022 年入围的图书，包含起止年份
SELECT "title", "year" FROM "longlist" WHERE "year" >= 2019 AND "year" <= 2022;

-- 使用 BETWEEN 查询 2019 年至 2022 年入围的图书，包含起止年份
SELECT "title", "year" FROM "longlist" WHERE "year" BETWEEN 2019 AND 2022;

-- 查询评分大于 4.0 的图书
SELECT "title", "rating" FROM "longlist" WHERE "rating" > 4.0;

-- 查询评分大于 4.0，且评分人数超过 1000 的图书
SELECT "title", "rating" FROM "longlist" WHERE "rating" > 4.0 AND "votes" > 1000;

-- 查询页数少于 300 页的图书
SELECT "title", "pages" FROM "longlist" WHERE "pages" < 300;

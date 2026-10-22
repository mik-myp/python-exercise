-- 用范围条件改写上一个查询，筛选 2019 年至 2022 年入围的图书，包含起止年份
SELECT "title", "year" FROM "longlist" WHERE "year" >= 2019 AND "year" <= 2022;

-- 用 BETWEEN 改写范围条件，包含 2019 年和 2022 年两个端点
SELECT "title", "year" FROM "longlist" WHERE "year" BETWEEN 2019 AND 2022;

-- 查询评分大于 4.0 的图书
SELECT "title", "rating" FROM "longlist" WHERE "rating" > 4.0;

-- 查询评分大于 4.0，且评分人数超过 1000 的图书
SELECT "title", "rating" FROM "longlist" WHERE "rating" > 4.0 AND "votes" > 1000;

-- 查询页数少于 300 页的图书
SELECT "title", "pages" FROM "longlist" WHERE "pages" < 300;

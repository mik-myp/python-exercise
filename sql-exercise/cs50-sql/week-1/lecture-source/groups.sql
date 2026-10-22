-- 演示使用 GROUP BY 分组，再对各组进行聚合计算
-- 使用数据库 longlist.db

-- 按图书编号分组，计算每本图书的平均评分
SELECT "book_id", ROUND(AVG("rating"), 2) AS "average rating" FROM "ratings"
GROUP BY "book_id";

-- 关联 books 表，在平均评分旁显示书名
SELECT "title", ROUND(AVG("rating"), 2) AS "average rating" FROM "ratings"
JOIN "books" ON "books"."id" = "ratings"."book_id"
GROUP BY "book_id";

-- 使用 HAVING 筛选显示的平均评分大于 4.0 的图书
SELECT "title", ROUND(AVG("rating"), 2) AS "average rating" FROM "ratings"
JOIN "books" ON "books"."id" = "ratings"."book_id"
GROUP BY "book_id"
HAVING "average rating" > 4.0;

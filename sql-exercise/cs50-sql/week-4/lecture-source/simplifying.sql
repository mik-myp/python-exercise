-- 演示用视图简化数据查询
-- 使用 longlist.db

-- 查询 Fernanda Melchor 创作的书籍
SELECT "title" FROM "books"
WHERE "id" IN (
    SELECT "book_id" FROM "authored"
    WHERE "author_id" = (
        SELECT "id" FROM "authors"
        WHERE "name" = 'Fernanda Melchor'
    )
);

-- 连接作者与其创作的书籍
SELECT "name", "title" FROM "authors"
JOIN "authored" ON "authors"."id" = "authored"."author_id"
JOIN "books" ON "books"."id" = "authored"."book_id";

-- 将作者与书籍的连接查询定义为视图
CREATE VIEW "longlist" AS
SELECT "name", "title" FROM "authors"
JOIN "authored" ON "authors"."id" = "authored"."author_id"
JOIN "books" ON "books"."id" = "authored"."book_id";

-- 查看视图的前五行
SELECT * FROM "longlist" LIMIT 5;

-- 改用视图查询 Fernanda Melchor 的书籍
SELECT "title" FROM "longlist" WHERE "name" = 'Fernanda Melchor';

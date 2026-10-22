-- 演示使用 WHERE 筛选记录
-- 使用数据库 longlist.db

-- 查询 2023 年入围图书的书名和作者
SELECT "title", "author" FROM "longlist" WHERE "year" = 2023;

-- 查询 Fernanda Melchor 所写的所有图书
SELECT "title", "author" FROM "longlist" WHERE "author" = 'Fernanda Melchor';

-- 查询装帧形式不是精装（hardcover）的图书
SELECT "title", "format" FROM "longlist" WHERE "format" != 'hardcover';

-- 查询装帧形式不是精装（hardcover）的图书
SELECT "title", "format" FROM "longlist" WHERE "format" <> 'hardcover';

-- 查询装帧形式不是精装（hardcover）的图书
SELECT "title", "format" FROM "longlist" WHERE NOT "format" = 'hardcover';

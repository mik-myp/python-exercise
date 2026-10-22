-- 查询 2023 年入围的所有图书
SELECT "title", "author" FROM "longlist" WHERE "year" = 2023;

-- 同时显示入围年份，确认只选中了 2023 年入围的图书
SELECT "title", "year" FROM "longlist" WHERE "year" = 2023;

-- 查询 Fernanda Melchor 所写的所有图书
SELECT "title", "author" FROM "longlist" WHERE "author" = 'Fernanda Melchor';

-- 查询装帧形式不是精装（hardcover）的图书
SELECT "title", "format" FROM "longlist" WHERE "format" != 'hardcover';

-- 查询装帧形式不是精装（hardcover）的图书
SELECT "title", "format" FROM "longlist" WHERE "format" <> 'hardcover';

-- 查询装帧形式不是精装（hardcover）的图书
SELECT "title", "format" FROM "longlist" WHERE NOT "format" = 'hardcover';
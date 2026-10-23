-- 演示用视图划分数据的逻辑子集
-- 使用 longlist.db

-- 查询 2022 年入围书籍
SELECT "id", "title" FROM "books"
WHERE "year" = 2022;

-- 创建 2022 年入围书籍视图
CREATE VIEW "2022" AS
SELECT "id", "title" FROM "books"
WHERE "year" = 2022;

-- 查询 2021 年入围书籍
SELECT "id", "title" FROM "books"
WHERE "year" = 2021;

-- 创建 2021 年入围书籍视图
CREATE VIEW "2021" AS
SELECT "id", "title" FROM "books"
WHERE "year" = 2021;

-- 演示使用 SELECT 选择输出列
-- 使用数据库 longlist.db

-- 查询 "longlist" 表的所有列
SELECT * FROM "longlist";

-- 查询 "longlist" 表的书名列 "title"
SELECT "title" FROM "longlist";

-- 查询 "longlist" 表的书名 "title" 和作者 "author"
SELECT "title", "author" FROM "longlist";

-- 查询 "longlist" 表的书名 "title"、作者 "author" 和译者 "translator"
SELECT "title", "author", "translator" FROM "longlist";

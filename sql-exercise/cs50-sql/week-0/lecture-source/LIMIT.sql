-- 演示使用 LIMIT 限制返回行数
-- 使用数据库 longlist.db

-- 只返回前 3 行结果
SELECT "title", "author" FROM "longlist" LIMIT 3;

-- 只返回前 10 行结果
SELECT "title", "author" FROM "longlist" LIMIT 10;

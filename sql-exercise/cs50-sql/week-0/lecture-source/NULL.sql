-- 演示使用 NULL 表示缺失值
-- 使用数据库 longlist.db

-- 查询译者字段为 NULL 的图书，即未记录译者的图书
SELECT "title", "translator" FROM "longlist" WHERE "translator" IS NULL;

-- 查询译者字段不为 NULL 的图书，即已记录译者的图书
SELECT "title", "translator" FROM "longlist" WHERE "translator" IS NOT NULL;

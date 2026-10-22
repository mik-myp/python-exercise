-- 演示使用 LIKE 进行模式匹配
-- 使用数据库 longlist.db

-- 查询书名中包含 "love" 的图书
SELECT "title" FROM "longlist" WHERE "title" LIKE '%love%';

-- 查询书名以 "The" 开头的图书（也会匹配 "There" 等开头）
SELECT "title" FROM "longlist" WHERE "title" LIKE 'The%';

-- 查询书名以 "The " 开头的图书，保留 The 后的空格以匹配完整单词
SELECT "title" FROM "longlist" WHERE "title" LIKE 'The %';

-- 不确定书名的完整拼写时，用下划线匹配一个字符
SELECT "title" FROM "longlist" WHERE "title" LIKE 'P_re';

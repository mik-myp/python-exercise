-- 演示 SQL 注入
-- 使用 bank 数据库

-- 执行普通输入生成的语句
SELECT * FROM `accounts`
WHERE `id` = 1;

-- 执行拼接恶意输入生成的语句；仅在课堂演示库观察
SELECT * FROM `accounts`
WHERE `id` = 1 UNION SELECT * FROM `accounts`;

-- 演示使用 AND、OR 组合条件
-- 使用数据库 longlist.db

-- 查询仅在 2022 年或 2023 年入围的图书
SELECT "title", "year" FROM "longlist" WHERE "year" = 2022 OR "year" = 2023;

-- 查询仅在 2022 年或 2023 年入围的精装图书
SELECT "title", "year" FROM "longlist" WHERE ("year" = 2022 OR "year" = 2023) AND "format" = 'hardcover';

-- 使用多个 OR 查询 2019 年至 2022 年连续四年内入围的图书，包含起止年份
SELECT "title", "year" FROM "longlist" 
WHERE "year" = 2019 OR "year" = 2020 OR "year" = 2021 OR "year" = 2022;

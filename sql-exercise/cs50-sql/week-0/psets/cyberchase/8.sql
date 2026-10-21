-- 错误： SELECT COUNT("id") FROM "episodes" WHERE "air_date" BETWEEN 2018 AND 2023;
-- 修复：
SELECT COUNT("id") FROM "episodes" WHERE "air_date" BETWEEN '2018-01-01' AND '2023-12-31';
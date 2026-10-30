-- 错误： SELECT COUNT("id") FROM "episodes" WHERE "air_date" BETWEEN 2002 AND 2007;
-- 修复：
SELECT COUNT("id") FROM "episodes" WHERE "air_date" BETWEEN '2002-01-01' AND '2007-12-31';
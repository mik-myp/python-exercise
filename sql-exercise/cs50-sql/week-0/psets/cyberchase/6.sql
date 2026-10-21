-- 错误： SELECT "title" FROM "episodes" WHERE "air_date" <= '2007' AND "season" = 6; 
-- 修复：
SELECT "title" FROM "episodes" WHERE "air_date" BETWEEN '2007-01-01' AND '2007-12-31' AND "season" = 6;

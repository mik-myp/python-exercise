-- 错误： SELECT "title" FROM "episodes" ORDER BY "title" DESC WHERE "season" = 5;
-- 修复：
SELECT "title" FROM "episodes" WHERE "season" = 5 ORDER BY "title" DESC ;
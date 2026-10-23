-- 演示从单表删除记录
-- 使用 mfa.db

-- 删除指定标题的藏品
DELETE FROM "collections" WHERE "title" = 'Spring outing';

-- 删除购藏日期为 NULL 的藏品
DELETE FROM "collections" WHERE "acquired" IS NULL;

-- 删除 1909 年迁馆前购藏的藏品
DELETE FROM "collections" WHERE "acquired" < '1909-01-01';

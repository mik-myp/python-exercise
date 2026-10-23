-- 演示清洗最受欢迎作品投票 CSV 中的数据
-- 用于创建 votes.db

-- 导入 votes.csv（需在外部先设置 CSV 模式）
.import votes.csv votes

-- 按作品名称统计票数
SELECT "title", COUNT("title") FROM "votes" GROUP BY "title";

-- 去除标题两端的空格
UPDATE "votes" SET "title" = trim("title");

-- 统一转换为大写
UPDATE "votes" SET "title" = upper("title");

-- 手动统一 Farmers working at dawn 的标题写法
UPDATE "votes" SET "title" = 'FARMERS WORKING AT DAWN'
WHERE "title" = 'FARMERS WORKING';

UPDATE "votes" SET "title" = 'FARMERS WORKING AT DAWN'
WHERE "title" = 'FAMERS WORKING AT DAWN';

-- 统一 Farmers working at dawn 的误拼写法
UPDATE "votes" SET "title" = 'FARMERS WORKING AT DAWN'
WHERE "title" LIKE 'Fa%';

-- 统一 Imaginative landscape 的误拼写法
UPDATE "votes" SET "title" = 'IMAGINATIVE LANDSCAPE'
WHERE "title" LIKE 'Imag%';

-- 统一 Profusion of flowers 的误拼写法
UPDATE "votes" SET "title" = 'PROFUSION OF FLOWERS'
WHERE "title" LIKE 'Profusion %';

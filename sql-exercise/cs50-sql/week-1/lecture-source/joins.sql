-- 演示使用 JOIN 关联数据表
-- 使用数据库 sea_lions.db

-- 只显示海狮表与迁徙表中编号匹配的记录
SELECT * FROM "sea_lions"
JOIN "migrations" ON "migrations"."id" = "sea_lions"."id";

-- 保留所有海狮，即使没有匹配的迁徙记录
SELECT * FROM "sea_lions"
LEFT JOIN "migrations" ON "migrations"."id" = "sea_lions"."id";

-- 保留所有迁徙记录，即使没有匹配的海狮信息
SELECT * FROM "sea_lions"
RIGHT JOIN "migrations" ON "migrations"."id" = "sea_lions"."id";

-- 同时保留两表中的所有记录，无匹配的一侧用 NULL 表示
SELECT * FROM "sea_lions"
FULL JOIN "migrations" ON "migrations"."id" = "sea_lions"."id";

-- 使用 NATURAL JOIN，按两表同名列自动匹配海狮与迁徙记录
SELECT * FROM "sea_lions"
NATURAL JOIN "migrations";

-- 关联后使用 WHERE，筛选迁徙距离大于 1500 的记录
SELECT * FROM "sea_lions"
JOIN "migrations" ON "migrations"."id" = "sea_lions"."id"
WHERE "migrations"."distance" > 1500;

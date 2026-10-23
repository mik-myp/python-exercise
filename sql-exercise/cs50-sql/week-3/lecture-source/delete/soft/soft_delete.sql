-- 演示软删除
-- 使用 mfa.db

-- 给 collections 表添加 deleted 列
ALTER TABLE "collections" ADD COLUMN "deleted" INTEGER DEFAULT 0;

-- 查看 collections 更新后的表结构
.schema "collections"

-- 查看数据
SELECT * FROM "collections";

-- 不物理删除藏品，而把其 deleted 列更新为 1
UPDATE "collections" SET "deleted" = 1 WHERE "title" = 'Farmers working at dawn';

-- 只查询未被标记删除的藏品
SELECT * FROM "collections" WHERE "deleted" != 1;

-- 软删除演示；与 soft_delete.sql 为替代版本，不要连续执行
-- 使用 mfa.db

-- 查看数据
SELECT * FROM "collections";

-- 查看 collections 表结构
.schema collections

-- 为 collections 添加 deleted 列
ALTER TABLE "collections" ADD COLUMN "deleted" INTEGER DEFAULT 0;

-- 查看数据
SELECT * FROM "collections";

-- 查看 collections 表结构
.schema collections

-- 将 deleted 改为 1，保留原记录
UPDATE "collections" SET "deleted" = 1 WHERE "title" = 'Farmers working at dawn';

-- 查询未标记删除的藏品
SELECT * FROM "collections" WHERE "deleted" = 0;

-- 创建 current_collections 视图，名称实际不同于原表 collections
CREATE VIEW "current_collections" AS
SELECT "id", "title", "accession_number", "acquired" FROM "collections" WHERE "deleted" = 0;

-- 查询视图中仍有效的藏品
SELECT * FROM "current_collections";

-- 刻意演示直接删除视图行时报错；此时尚未定义替代触发器
DELETE FROM "current_collections" WHERE "title" = 'Imaginative landscape';

-- 创建替代触发器，把视图删除转为原表的软删除
CREATE TRIGGER "delete"
INSTEAD OF DELETE ON "current_collections"
FOR EACH ROW
BEGIN
    UPDATE "collections" SET "deleted" = 1 WHERE "id" = OLD."id";
END;

-- 创建触发器，在藏品已存在时恢复软删除记录
CREATE TRIGGER "insert_when_exists"
INSTEAD OF INSERT ON "current_collections"
FOR EACH ROW 
WHEN NEW."accession_number" IN (SELECT "accession_number" FROM "collections")
BEGIN
    UPDATE "collections" SET "deleted" = 0 WHERE "accession_number" = NEW."accession_number";
END;

-- 创建触发器，在藏品不存在时插入原表
CREATE TRIGGER "insert_when_new"
INSTEAD OF INSERT ON "current_collections"
FOR EACH ROW
WHEN NEW."accession_number" NOT IN (SELECT "accession_number" FROM "collections")
BEGIN
    INSERT INTO "collections" ("title", "accession_number", "acquired")
    VALUES (NEW."title", NEW."accession_number", NEW."acquired");
END;

-- 演示删除与插入触发器
-- 使用 mfa.db

-- 创建记录藏品买入与卖出的流水表
CREATE TABLE "transactions" (
    "id" INTEGER,
    "title" TEXT,
    "action" TEXT,
    PRIMARY KEY("id")
);

-- 创建记录藏品卖出的触发器
CREATE TRIGGER "sell" 
BEFORE DELETE ON "collections"
BEGIN
    INSERT INTO "transactions" ("title", "action")
    VALUES (OLD."title", 'sold');
END;

-- 查看现有结构（包括触发器）
.schema

-- 从藏品表删除指定藏品
DELETE FROM "collections" WHERE "title" = 'Profusion of flowers';

-- 创建记录藏品买入的触发器
CREATE TRIGGER "buy" 
AFTER INSERT ON "collections"
BEGIN
    INSERT INTO "transactions" ("title", "action")
    VALUES (NEW."title", 'bought');
END;

-- 向藏品表添加藏品
INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES ('Profusion of flowers', '56.257', '1956-04-12');

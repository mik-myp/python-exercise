-- 演示导入 CSV 并自动生成主键
-- 用于创建 mfa.db

-- 删除已经存在的旧表（会清除数据）
DROP TABLE IF EXISTS "collections";
DROP TABLE IF EXISTS "artists";
DROP TABLE IF EXISTS "created";

-- 将不含主键的 CSV 导入中转表
.import --csv mfa.csv temp

-- 创建保存导入数据的最终表
CREATE TABLE "collections" IF NOT EXISTS (
    "id" INTEGER,
    "title" TEXT NOT NULL,
    "accession_number" TEXT NOT NULL UNIQUE,
    "acquired" NUMERIC,
    PRIMARY KEY("id")
);

-- 从中转表查询数据并插入最终表
INSERT INTO "collections" ("title", "accession_number", "acquired") 
SELECT "title", "accession_number", "acquired" FROM "temp";

-- 删除导入中转表
DROP TABLE "temp";

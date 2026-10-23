-- 演示将 CSV 导入表中
-- 用于创建 mfa.db

-- 删除已经存在的旧表（会清除数据）
DROP TABLE IF EXISTS "collections";
DROP TABLE IF EXISTS "artists";
DROP TABLE IF EXISTS "created";

-- 指定 CSV 模式并跳过首行表头导入表中
.import --csv --skip 1 mfa.csv collections

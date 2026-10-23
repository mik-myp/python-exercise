-- 演示使用 VACUUM 回收未使用空间
-- 使用 movies.db

-- 删除指定的已有索引
DROP INDEX IF EXISTS "title_index";
DROP INDEX IF EXISTS "people_index";
DROP INDEX IF EXISTS "name_index";

-- 运行 VACUUM 回收空间
VACUUM;

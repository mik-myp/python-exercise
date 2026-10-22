-- 演示使用 ORDER BY 排序
-- 使用数据库 longlist.db

-- 按评分选出前 10 本图书（错误示例：默认升序会先选出低分图书）
SELECT "title", "rating" FROM "longlist" ORDER BY "rating" LIMIT 10;

-- 按评分选出最高的 10 本图书（正确示例：使用 DESC 降序）
SELECT "title", "rating" FROM "longlist" ORDER BY "rating" DESC LIMIT 10;

-- 按多列排序：先按评分降序，再按评分人数降序
SELECT "title", "rating", "votes" FROM "longlist" 
ORDER BY "rating" DESC, "votes" DESC
LIMIT 10;

-- 先按条件筛选，再对结果排序
SELECT "title", "rating" FROM "longlist" 
WHERE "votes" > 10000 ORDER BY "rating" DESC 
LIMIT 10;

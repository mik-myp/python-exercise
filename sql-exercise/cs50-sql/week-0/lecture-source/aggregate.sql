-- 演示使用聚合函数汇总数据
-- 使用数据库 longlist.db

-- 计算所有入围图书的平均评分
SELECT AVG("rating") FROM "longlist";

-- 将结果四舍五入到小数点后 2 位
SELECT ROUND(AVG("rating"), 2) FROM "longlist";

-- 使用 AS 为结果列指定别名
SELECT ROUND(AVG("rating"), 2) AS "Average Rating" FROM "longlist";

-- 查询最高评分
SELECT MAX("rating") FROM "longlist";

-- 查询最低评分
SELECT MIN("rating") FROM "longlist";

-- 累加所有图书的评分人数
SELECT SUM("votes") FROM "longlist";

-- 统计图书记录总数
SELECT COUNT(*) FROM "longlist";

-- 统计译者字段非空的图书记录数，不对译者去重
SELECT COUNT("translator") FROM "longlist";

-- 统计出版社数量的错误示例：未去重，会重复计算同一出版社
SELECT COUNT("publisher") FROM "longlist";

-- 先对出版社去重，再统计不同出版社的数量
SELECT COUNT(DISTINCT "publisher") FROM "longlist";

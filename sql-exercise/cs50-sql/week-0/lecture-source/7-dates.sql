-- 查看图书出版日期的记录格式
SELECT "title", "published" FROM "longlist";

-- 查询出版日期在 2022-05-01 至 2022-08-01 连续区间内的图书，包含起止两天（课程以此范围演示夏季日期筛选）
SELECT "title", "published" FROM "longlist" WHERE "published" BETWEEN date('2022-05-01') AND date('2022-08-01');

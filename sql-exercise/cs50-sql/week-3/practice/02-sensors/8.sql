-- AI 拟题；作答留空。
-- 按站点核对样本范围
-- 
-- 在 `8.sql` 输出所有注册站点的 `code, COUNT(readings.id) AS reading_count, COUNT(readings.concentration) AS measured_count, ROUND(AVG(readings.concentration), 2) AS avg_concentration`。按代码升序，3 行 4 列。
-- 
-- WEST 没有读数也必须出现；缺测记录计入读数条数，不计入有效测量数；有效值 0 参与平均，无有效测量时平均值保留 NULL。此题只查询，不改变数据。

-- 在下方编写 SQL：


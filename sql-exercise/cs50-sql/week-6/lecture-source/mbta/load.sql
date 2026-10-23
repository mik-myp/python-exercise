-- 演示从 CSV 文件加载数据

-- 将 CSV 中的车站加载到 stations 表；原注释误写为 riders
LOAD DATA INFILE 'red.csv'
INTO TABLE `stations`
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

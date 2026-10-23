-- 演示 MySQL 相较 SQLite 更丰富的 ALTER TABLE 支持
-- https://www.sqlite.org/omitted.html

-- 添加一条地铁线路
ALTER TABLE `stations` 
MODIFY `line` ENUM('blue', 'green', 'orange', 'red', 'silver') NOT NULL;

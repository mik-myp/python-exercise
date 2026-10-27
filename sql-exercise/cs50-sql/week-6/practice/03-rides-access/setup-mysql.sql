-- 第6题隔离 MySQL 起点；不创建目标 analysis 视图或测试账户。
DROP VIEW IF EXISTS `analysis`;
DROP TABLE IF EXISTS `rides`;
CREATE TABLE `rides` (
    `id` INT PRIMARY KEY, `rider_id` INT NOT NULL,
    `rider_name` VARCHAR(32) NOT NULL, `origin` VARCHAR(32) NOT NULL,
    `destination` VARCHAR(32) NOT NULL, `fare_cents` INT NOT NULL CHECK (`fare_cents` >= 0)
);
INSERT INTO `rides` VALUES
(1,10,'Lin','Campus','Airport',2500),(2,11,'Lin','Station','Campus',1200),
(3,10,'Lin','Airport','Campus',2600),(4,12,'Mo','Campus','Museum',800),
(5,13,'Qin','Station','Airport',2100),(6,14,'Ren','Campus','Airport',2500);

-- 仅提供第7题的独立 MySQL 起点；不创建目标 server_swipes 表。
-- 重置本套对象，只在当前题组专用数据库执行。
DROP TABLE IF EXISTS `server_swipes`;
DROP TABLE IF EXISTS `stations`;
DROP TABLE IF EXISTS `cards`;
CREATE TABLE `cards` (`id` INT PRIMARY KEY, `label` VARCHAR(32) NOT NULL UNIQUE);
CREATE TABLE `stations` (`id` INT PRIMARY KEY, `name` VARCHAR(32) NOT NULL UNIQUE);
INSERT INTO `cards` VALUES (1,'Card A'),(2,'Card B'),(3,'Card C'),(4,'Unused');
INSERT INTO `stations` VALUES (1,'North'),(2,'Central'),(3,'Harbor');

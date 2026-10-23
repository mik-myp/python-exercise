-- 第7题起点，专用 MySQL 数据库；不预建目标过程。
DROP PROCEDURE IF EXISTS `retire_work`;
DROP TABLE IF EXISTS `sale_log`;
DROP TABLE IF EXISTS `works`;
CREATE TABLE `works` (
    `id` INT PRIMARY KEY, `title` VARCHAR(64) NOT NULL,
    `acquired` DATE, `deleted` TINYINT NOT NULL DEFAULT 0 CHECK (`deleted` IN (0,1))
) ENGINE=InnoDB;
CREATE TABLE `sale_log` (
    `id` INT AUTO_INCREMENT PRIMARY KEY, `work_id` INT NOT NULL UNIQUE,
    `action` ENUM('sold') NOT NULL,
    FOREIGN KEY (`work_id`) REFERENCES `works` (`id`)
) ENGINE=InnoDB;
INSERT INTO `works` VALUES
(1,'River','2020-01-01',0),(2,'Night',NULL,0),(3,'River','2021-03-01',1),
(4,'Stone','2021-12-31',0),(5,'Dawn','2022-01-01',0);
INSERT INTO `sale_log` (`work_id`,`action`) VALUES (3,'sold');

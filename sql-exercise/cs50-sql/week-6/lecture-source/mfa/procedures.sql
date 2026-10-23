-- 演示存储过程

-- 选择并准备数据库
USE `mfa`;

-- 在 collections 表添加 deleted 列
ALTER TABLE `collections` 
ADD COLUMN `deleted` TINYINT DEFAULT 0;

-- 创建查询所有未软删除藏品的存储过程
delimiter //
CREATE PROCEDURE `current_collections`()
BEGIN
SELECT `title`, `accession_number`, `acquired` FROM `collections` WHERE `deleted` = 0;
END//
delimiter ;

-- 调用存储过程
CALL `current_collections`();

-- 将一件藏品标记为已删除
UPDATE `collections` SET `deleted` = 1 
WHERE `title` = 'Farmers working at dawn';

-- 再次调用存储过程
CALL `current_collections`();

-- 创建记录藏品买卖的日志表
CREATE TABLE `transactions` (
    `id` INT AUTO_INCREMENT,
    `title` VARCHAR(64) NOT NULL,
    `action` ENUM('bought', 'sold') NOT NULL,
    PRIMARY KEY(`id`)
);

-- 创建带参数的存储过程，将指定藏品标记为已售出
delimiter //
CREATE PROCEDURE `sell`(IN `sold_id` INT)
BEGIN
UPDATE `collections` SET `deleted` = 1 WHERE `id` = `sold_id`;
INSERT INTO `transactions` (`title`, `action`)
VALUES ((SELECT `title` FROM `collections` WHERE `id` = `sold_id`), 'sold');
END//
delimiter ;

-- 售出一件藏品
CALL `sell`((
    SELECT `id` FROM `collections`
    WHERE `title` = 'Farmers working at dawn'
));

-- 查看结果
SELECT * FROM `transactions`;
SELECT * FROM `collections`;

-- 改进存储过程以处理边界情况
DROP PROCEDURE `sell`;

-- 创建存储过程，处理藏品已被删除的情况
delimiter //
CREATE PROCEDURE `sell`(IN `sold_id` INT)
BEGIN
IF `sold_id` IN (
    SELECT `id` FROM `collections` WHERE `deleted` = 0
) THEN
    UPDATE `collections` SET `deleted` = 1 WHERE `id` = `sold_id`;
    INSERT INTO `transactions` (`title`, `action`)
    VALUES ((SELECT `title` FROM `collections` WHERE `id` = `sold_id`), 'sold');
END IF;
END//
delimiter ;

-- 演示通过 SQLSTATE 报告错误状态
delimiter //
CREATE PROCEDURE `sell`(IN `sold_id` INT)
BEGIN
IF `sold_id` NOT IN (
    SELECT `id` FROM `collections` WHERE `deleted` = 0
) THEN
    SIGNAL SQLSTATE '45000';
END IF;
UPDATE `collections` SET `deleted` = 1 WHERE `id` = `sold_id`;
INSERT INTO `transactions` (`title`, `action`)
VALUES ((SELECT `title` FROM `collections` WHERE `id` = `sold_id`), 'sold');
END//
delimiter ;

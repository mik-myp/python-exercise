-- 演示授予和收回权限

-- 以 carter 身份尝试列出可见数据库
SHOW DATABASES;

-- 以 root 身份仅授予 rideshare.analysis 视图的 SELECT 权限
GRANT SELECT ON `rideshare`.`analysis` TO 'carter';

-- 以 carter 身份尝试列出可见数据库
SHOW DATABASES;
USE `rideshare`;
SELECT * FROM `analysis`;

-- 以 carter 身份不能查询 rides 表；此处预期报错
SELECT * FROM `rides`;

-- 以 carter 身份尝试创建新视图
CREATE VIEW `destinations` AS
SELECT `destination` FROM `analysis`;

-- 以 root 身份授予创建视图权限
GRANT CREATE VIEW ON `rideshare`.* TO 'carter';

-- 现在可以创建视图
CREATE VIEW `destinations` AS
SELECT `destination` FROM `analysis`;

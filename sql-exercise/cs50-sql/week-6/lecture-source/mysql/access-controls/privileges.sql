-- 演示授予和收回权限
-- 使用 rideshare 数据库

-- 创建用户名为 carter、密码为 password 的课堂用户
CREATE USER 'carter' IDENTIFIED BY 'password';

-- 以 carter 身份列库，尚看不到业务数据库；不一定是命令报错
SHOW DATABASES;

-- 以 root 身份仅授予 rideshare.analysis 视图的 SELECT 权限
GRANT SELECT ON `rideshare`.`analysis` TO 'carter';

-- 以 carter 身份现在可以看到 rideshare 数据库
SHOW DATABASES;
USE `rideshare`;

-- 以 carter 身份现在可以查询 analysis 视图
SELECT * FROM `analysis`;

-- 以 carter 身份不能查询 rides 表；此处预期报错
SELECT * FROM `rides`;

-- 以 carter 身份创建视图失败；此处预期报错
CREATE VIEW `destinations` AS
SELECT `destination` FROM `analysis`;

-- 以 root 身份授予 carter 在 rideshare 库创建视图的权限；原注释库名有笔误
GRANT CREATE VIEW ON `rideshare`.* TO 'carter';

-- 现在可以创建视图
CREATE VIEW `destinations` AS
SELECT `destination` FROM `analysis`;

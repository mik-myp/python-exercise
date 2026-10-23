-- 演示预处理语句

-- 创建预处理语句
PREPARE `balance_check`
FROM 'SELECT * FROM `accounts`
WHERE `id` = ?';

-- 使用普通输入执行预处理语句
-- 设置用户变量
SET @id = 1;
EXECUTE `balance_check` USING @id;

-- 使用含注入片段的输入执行预处理语句
-- 设置用户变量
SET @id = '1 UNION SELECT * FROM `accounts`';
EXECUTE `balance_check` USING @id;

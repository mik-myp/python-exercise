# Week 6 · Scaling（扩展、方言与访问控制）复习讲义

最近更新：2026-11-17

需要先会 [Week 2 的类型和约束](../../week-2/notes/note.md)及 [Week 3 的写入](../../week-3/notes/note.md)。本周先迁移建表和客户端操作，再看存储过程、扩展、授权与参数绑定；回查区别见[方法选择速查](#方法选择速查)。

以下语句按小节标出的方言运行。用独立学习服务器和库，数据库、初始化文件与各客户端的操作方式见[课堂源码说明](../lecture-source/README.md)。

## 课堂主线

### 1. 连接、客户端与语句

迁移第一步不是改 SQL，而是确认“现在谁在执行命令”。

| 内容类型 | 例子 | 由谁处理 |
|---|---|---|
| shell 命令 | `mysql -h ...`、`psql ...` | 操作系统 shell |
| 客户端元命令 | `\dt`、`\c mbta`、`DELIMITER //` | mysql / psql 客户端 |
| SQL 语句 | `CREATE TABLE`、`GRANT`、`PREPARE` | 数据库服务器 |

| 目的 | MySQL 客户端 | PostgreSQL psql |
|---|---|---|
| 查看数据库 | `SHOW DATABASES;` | `\l` |
| 创建数据库 | `CREATE DATABASE mbta;` | `CREATE DATABASE "mbta";` |
| 切换数据库 | `USE mbta;` | `\c mbta` |
| 查看表 | `SHOW TABLES;` | `\dt` |
| 查看结构 | `DESCRIBE cards;` | `\d cards` |
| 退出 | `quit` | `\q` |

MySQL 常用反引号标识对象，PostgreSQL 常用双引号，两者都用单引号表示字符串。登录脚本混有 shell 命令，不能整份导入。

### 2. MySQL 类型与枚举

MySQL 建表基本形态：

```text
CREATE TABLE `表名` (
    `列名` 类型 [列约束],
    ...,
    [表级约束]
);
```


先在空的 MySQL 练习库建立 MBTA 的交通卡、刷卡和车站表：

<a href="images/mbta-card-swipe-station.jpg"><img src="images/mbta-card-swipe-station.jpg" alt="交通卡、刷卡事件和车站的关系，每次刷卡关联一张卡和一个车站" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

```sql
CREATE TABLE `cards` (
    `id` INT AUTO_INCREMENT,
    PRIMARY KEY (`id`)
);

CREATE TABLE `stations` (
    `id` INT AUTO_INCREMENT,
    `name` VARCHAR(32) NOT NULL UNIQUE,
    `line` ENUM('blue', 'green', 'orange', 'red') NOT NULL,
    PRIMARY KEY (`id`)
);

CREATE TABLE `swipes` (
    `id` INT AUTO_INCREMENT,
    `card_id` INT,
    `station_id` INT,
    `type` ENUM('enter', 'exit', 'deposit') NOT NULL,
    `datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `amount` DECIMAL(5, 2) NOT NULL CHECK (`amount` != 0),
    PRIMARY KEY (`id`),
    FOREIGN KEY (`card_id`) REFERENCES `cards` (`id`),
    FOREIGN KEY (`station_id`) REFERENCES `stations` (`id`)
);
```

| 类型 | 适合 / 含义 | 注意 |
|---|---|---|
| `TINYINT`～`BIGINT` | 不同范围的整数 | `UNSIGNED` 改变范围，不改变业务含义 |
| `CHAR(n)` | 定长文本 | 短于 `n` 通常补空格 |
| `VARCHAR(n)` | 变长文本，有长度上限 | 不等于最多只存 n 个字节 |
| `TEXT` / `BLOB` | 长文本 / 二进制 | 与普通业务短字段区分 |
| `ENUM(...)` | 一个预定义选项 | 修改集合是 schema 变化 |
| `SET(...)` | 多个预定义选项 | 复杂多值关系常用关联表更稳 |
| `FLOAT` / `DOUBLE` | 近似浮点 | 不适合金额 |
| `DECIMAL(p, s)` | 共 `p` 位数字，小数部分 `s` 位 | 金额、余额常用；先核对所需范围 |
| `DATETIME` / `TIMESTAMP` | 日期时间 | 范围、时区和迁移语义必须核对 |

<a href="images/mysql-integer-ranges.jpg"><img src="images/mysql-integer-ranges.jpg" alt="MySQL TINYINT、SMALLINT、MEDIUMINT、INT、BIGINT 的存储大小和有符号范围对照" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

例如 `DECIMAL(5, 2)` 为小数点前留 3 位、后留 2 位，可表示 `-999.99` 到 `999.99`，不是任意大小金额；超过小数位数的输入还涉及舍入。选择类型要同时考虑范围和精度。

MySQL 修改列定义的基本形态：

```text
ALTER TABLE 表名
MODIFY 列名 新类型或新约束;
```

修改允许线路：

```sql
ALTER TABLE `stations`
MODIFY `line` ENUM('blue', 'green', 'orange', 'red', 'silver') NOT NULL;
```

这不是更新几行数据，而是修改列定义和允许集合。选项会持续演化时，独立线路表加关联常常比不断修改 `ENUM` 更容易维护。

课堂源码还演示了 MySQL 服务器端 CSV 导入。语法顺序如下：

```text
LOAD DATA INFILE '服务器上的文件'
INTO TABLE 表名
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(列清单);
```

`LOAD DATA INFILE` 读取的是 MySQL 服务器可访问的文件，受 `secure_file_priv`、服务器文件权限和路径影响；不等同于把文件放在客户端当前目录就一定能读取。课堂 `red.csv` 只有 `name` 和 `line`，导入自增 `id` 的 `stations` 表时应显式写 `(name, line)`，不能把原始脚本当作所有环境都能直接成功的完整导入方案。

### 3. 存储过程

MySQL 服务端过程与客户端调用流程：

```text
-- mysql 客户端命令：临时改变语句分隔符
DELIMITER //

-- 发送给 MySQL 服务器的 SQL
CREATE PROCEDURE `过程名`(参数)
BEGIN
    语句;
END //

-- mysql 客户端命令：恢复分隔符
DELIMITER ;

-- 调用过程
CALL 过程名(参数);
```


存储过程把一组 SQL 操作命名，之后用 `CALL` 调用。本节换到 MySQL 的 MFA 练习库；先按源码说明载入藏品 `collections`、准备 `deleted` 列和 `transactions` 表：

```sql
DELIMITER //

CREATE PROCEDURE `current_collections`()
BEGIN
    SELECT `title`, `accession_number`, `acquired`
    FROM `collections`
    WHERE `deleted` = 0;
END //

DELIMITER ;

CALL current_collections();
```

`DELIMITER` 是 mysql 客户端命令，用来让客户端知道过程体内的分号不是整段定义的结束，不是发送给服务器的 SQL。

带参数的过程可以把“卖哪件藏品”作为输入。以下定义可单独在同一 MFA 练习库中用 `mysql` 客户端输入：

```sql
DELIMITER //

CREATE PROCEDURE `sell`(IN `sold_id` INT)
BEGIN
    UPDATE `collections`
    SET `deleted` = 1
    WHERE `id` = sold_id;

    INSERT INTO `transactions` (`title`, `action`)
    SELECT `title`, 'sold'
    FROM `collections`
    WHERE `id` = sold_id;
END //

DELIMITER ;
```

课堂源码随后改进 `sell`：只有传入的编号仍属于未软删除藏品时，才执行更新和写流水。以下是用来替换过程体内容的 `IF` 片段，不能当作独立 SQL 运行；观察两版时使用不同的练习副本，或先由你确认删除旧版同名过程：

```text
IF `sold_id` IN (
    SELECT `id` FROM `collections` WHERE `deleted` = 0
) THEN
    UPDATE `collections`
    SET `deleted` = 1
    WHERE `id` = `sold_id`;

    INSERT INTO `transactions` (`title`, `action`)
    VALUES ((SELECT `title` FROM `collections` WHERE `id` = `sold_id`), 'sold');
END IF;
```

过程把语句组织起来，`BEGIN … END` 在这里表示过程体，不会自动把多条写入合成事务。条件可阻止串行重复调用再次写入已售藏品的流水；并发调用时仍需独立验证事务和锁，不能用这个 `IF` 推出只执行一次。

### 4. PostgreSQL 类型

PostgreSQL 命名枚举要先创建类型，再在需要该类型的建表列中使用：

```text
CREATE TYPE 类型名 AS ENUM (...);

CREATE TABLE 表名 (
    列名 类型 [约束],
    ...
);
```


PostgreSQL 可用 `SERIAL` 创建自增整数标识，枚举先定义命名类型：

```sql
CREATE TABLE "cards" (
    "id" SERIAL PRIMARY KEY
);

CREATE TABLE "stations" (
    "id" SERIAL PRIMARY KEY,
    "name" VARCHAR(32) NOT NULL UNIQUE,
    "line" VARCHAR(32) NOT NULL
);

CREATE TYPE "swipe_type" AS ENUM ('enter', 'exit', 'deposit');

CREATE TABLE "swipes" (
    "id" SERIAL PRIMARY KEY,
    "card_id" INT,
    "station_id" INT,
    "type" "swipe_type" NOT NULL,
    "datetime" TIMESTAMP NOT NULL DEFAULT now(),
    "amount" NUMERIC(5, 2) NOT NULL CHECK ("amount" != 0),
    FOREIGN KEY ("card_id") REFERENCES "cards" ("id"),
    FOREIGN KEY ("station_id") REFERENCES "stations" ("id")
);
```

`SERIAL` 为列配置序列生成的默认值；`PRIMARY KEY` 另外保证唯一性。它与 MySQL `AUTO_INCREMENT` 都不保证连续编号，事务回滚也可能留下空号。外键仍需单独声明，类型迁移不能漏掉关系约束。PostgreSQL 没有与 MySQL 完全相同的 `UNSIGNED` 类型，范围应按当前版本文档核对。

<a href="images/postgresql-integer-ranges.jpg"><img src="images/postgresql-integer-ranges.jpg" alt="PostgreSQL small integer、integer、bigint 的存储大小和范围对照" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

迁移时不能只替换引号：类型名、枚举定义、自增、日期时间、精确小数和客户端命令都可能不同。

### 5. 扩展、复制与分片

| 方式 | 做什么 | 取舍 |
|---|---|---|
| 纵向扩展 | 增加单机资源 | 迁移较简单，但有单机上限和单点风险 |
| 横向扩展 | 把工作分散到多台机器 | 复杂度进入网络、路由和数据一致性 |
| 复制 | 多处保存同一批数据 | 提高读可用性，但副本同步可能滞后 |
| 单主复制 | 主节点写，副本读 | 写后立即读副本可能读到旧值 |
| 分片 | 不同记录存到不同节点 | 分散负载，但跨片查询和事务更复杂 |

复制不是分片：前者是一份数据多个副本，后者是把不同记录拆到不同位置。服务器和客户端都可能使用缓存，不能单凭“服务器使用 RAM”判断某条查询更快。

### 6. 权限控制

MySQL 权限语句基本形态：

```text
CREATE USER '用户名' IDENTIFIED BY '密码';
GRANT 权限 ON 数据库.对象 TO '用户名';
REVOKE 权限 ON 数据库.对象 FROM '用户名';
```


沿用课堂 MySQL `rideshare` 示例，先在隔离服务中按源码说明建好 `analysis` 视图，再由负责学习库的管理员创建演示账户并只授予视图的读取权限。示例密码只在临时服务使用：

```sql
CREATE USER 'carter' IDENTIFIED BY 'password';

GRANT SELECT ON `rideshare`.`analysis` TO 'carter';
```

普通用户可以查询被授权的 `analysis` 视图，但不能因此查询底表 `rides`。收回权限：

```sql
REVOKE SELECT ON `rideshare`.`analysis` FROM 'carter';
```

权限演示需要两个连接：管理员负责创建和授权，普通用户验证可见范围。预期拒绝是实验结果，不是环境故障。SQLite 视图隐藏列不提供这种服务器级权限隔离。

### 7. SQL 注入与参数绑定

MySQL 预处理语句顺序：

```text
PREPARE 语句名 FROM '含 ? 的 SQL';
SET @参数 = 值;
EXECUTE 语句名 USING @参数;
DEALLOCATE PREPARE 语句名;
```


拼接用户输入可能改变 SQL 结构：

```sql
-- MySQL：应用把恶意输入拼接进去后，形成了这条完整 SQL。
SELECT `id`, `name`, `balance`
FROM `accounts`
WHERE `id` = 1
UNION
SELECT `id`, `name`, `balance`
FROM `accounts`;
```

如果应用把用户输入直接拼进 `WHERE id = ...`，攻击者可以用 `UNION`、引号或布尔表达式改变语句结构。

MySQL 预处理语句将结构与值分开：

```sql
PREPARE `balance_check`
FROM 'SELECT * FROM `accounts` WHERE `id` = ?';

SET @id = 1;
EXECUTE `balance_check` USING @id;

SET @id = '1 UNION SELECT * FROM `accounts`';
EXECUTE `balance_check` USING @id;

DEALLOCATE PREPARE `balance_check`;
```

第二个输入仍是一个值，不会变成新的 `UNION` 分支。参数绑定不是搜索并删除“危险词”；它保持查询结构固定。即使注入未执行，输入仍可能被业务校验拒绝或隐式转换。标识符、排序方向等 SQL 结构不能一律用值占位符替代；应用应在允许列表中选择这些结构。

服务器 SQL 必须在对应 MySQL / PostgreSQL 环境执行；运行前提和源码状态见[课堂源码说明](../lecture-source/README.md)。

### 8. 方言语法与书写顺序

| 环境 | 语法顺序 |
|---|---|
| MySQL 建表 | 反引号表名 → 列和类型 → 列约束 → 表级约束 |
| MySQL 存储过程 | 客户端改 `DELIMITER` → `CREATE PROCEDURE` → 参数 → `BEGIN ... END` → 恢复 delimiter → `CALL` |
| PostgreSQL 枚举 | 先 `CREATE TYPE`，再在建表列中使用该类型 |
| MySQL 授权 | 用户 → 权限 → 数据库和对象 → 授权或收回 |
| MySQL 预处理 | `PREPARE` → 参数变量 → `EXECUTE USING` → `DEALLOCATE` |

这些形态不能跨方言混用；同一段代码旁要始终记得它属于 SQLite、MySQL 还是 PostgreSQL。

## 方法选择速查


### 1. 先读题四问

```text
当前命令由 shell、客户端还是数据库服务器执行？
目标 DBMS 和版本是什么？
值的范围、精度、格式和允许集合是什么？
安全边界来自类型、权限，还是参数绑定？
```

### 2. 选择主结构

```text
A. 嵌入式本地文件 → SQLite
B. 独立服务与账号体系 → MySQL / PostgreSQL
C. 数值有范围 → 按当前 DBMS 选择整数类型
D. 金额需要精确 → DECIMAL / NUMERIC
E. 固定选项 → ENUM 或独立 lookup 表
F. 操作要命名复用 → 存储过程
G. 读负载或可用性压力 → 复制
H. 不同记录分散存储 → 分片
I. 限制用户可见对象 → GRANT / REVOKE
J. 用户输入作为查询值 → 预处理语句 / 参数绑定
```

### 3. 易混判断

| 容易混淆 | 判断标准 |
|---|---|
| shell vs客户端元命令 vs SQL | 分别由操作系统、客户端、数据库服务器处理 |
| SQLite vs服务器数据库 | 前者嵌入本地文件；后者是独立服务和账号体系 |
| MySQL 反引号 vsPostgreSQL 双引号 | 都是标识符引用；字符串仍用单引号 |
| `VARCHAR` vs `TEXT` | 前者有声明上限；后者面向长文本 |
| `FLOAT` vs `DECIMAL` | 近似计算与精确十进制的用途不同 |
| `ENUM` vs关联表 | 固定短选项可考虑枚举；持续演化或多值关系常用表 |
| `AUTO_INCREMENT` vs `SERIAL` | 都生成标识，不保证业务连续编号 |
| 复制 vs分片 | 同一数据多副本 vs不同记录拆分 |
| 视图隐藏列 vs `GRANT` | 前者只是投影；后者才是服务器权限 |
| 参数绑定 vs清洗危险词 | 前者固定 SQL 结构，值不会改变语法 |
| 值参数 vs结构选择 | 用户输入可作值；表名、列名、排序应来自允许列表 |

### 4. 两个完整决策样例

#### 样例 1：为 MySQL 中的刷卡金额选择类型

- 读题：金额有固定精度，不能使用近似值；可能有小数，且业务规则禁止为零。
- 推理：`FLOAT` / `DOUBLE` 会引入近似误差；金额要精确十进制。
- 结论：使用 `DECIMAL(5, 2)`，并配合 `NOT NULL` 与 `CHECK (amount != 0)`。

#### 样例 2：根据用户输入查询账户

- 读题：用户输入的是账户编号值；SQL 查询结构必须固定。
- 推理：拼接字符串可能让输入中的 `UNION` 改变语法结构。
- 结论：使用预处理语句或参数绑定；表名、列名和排序方向不由该输入决定，而由应用允许列表选择。

## 来源

- [CS50 SQL · Week 6 官方视频](https://cs50.harvard.edu/sql/weeks/6/)
- [CS50 SQL · Week 6 官方笔记](https://cs50.harvard.edu/sql/notes/6/)
- [本地课堂源码](../lecture-source/README.md)
- [图片来源说明](images/README.md)
- [MySQL · Integer Types](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/integer-types.html)
- [MySQL · String Types](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/string-types.html)
- [MySQL · Date and Time Types](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/date-and-time-types.html)
- [MySQL · DECIMAL](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/fixed-point-types.html)
- [MySQL · ENUM](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/enum.html)
- [MySQL · CREATE PROCEDURE](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/create-procedure.html)
- [MySQL · Flow Control Statements](https://dev.mysql.com/doc/refman/8.0/en/flow-control-statements.html)
- [MySQL · GRANT](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/grant.html)
- [MySQL · PREPARE](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/sql-prepared-statements.html)
- [MySQL · LOAD DATA](https://dev.mysql.com/doc/refman/8.0/en/load-data.html)
- [PostgreSQL · Numeric Types](https://www.postgresql.org/docs/current/datatype-numeric.html)
- [PostgreSQL · Enum Types](https://www.postgresql.org/docs/current/datatype-enum.html)

课程材料来自 CS50 / Harvard University，按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本文是中文复习讲义，不是官方笔记的 1:1 翻译。

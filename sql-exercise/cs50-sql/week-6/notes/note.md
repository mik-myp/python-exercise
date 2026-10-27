# Week 6 · 扩展、方言与访问控制

## 本周问题与成果

前五周主要使用 SQLite。SQL 的筛选、连接、分组等思路可以沿用，但进入更大系统后，数据类型、客户端命令、存储过程和权限不能只靠替换引号迁移。

本周复习目标：

1. 区分 shell 命令、客户端元命令和 SQL 语句。
2. 比较 SQLite、MySQL、PostgreSQL 的部署形态和类型语义。
3. 理解存储过程、扩展、复制、分片各自解决的问题。
4. 用账号权限限制可见对象。
5. 用预处理语句 / 参数绑定防止 SQL 注入。

SQLite 是嵌入式数据库；MySQL、PostgreSQL 通常是独立数据库服务。服务器和客户端都可能利用缓存，不能单凭“服务器使用 RAM”判断某条查询更快。

## 数据与源码地图

全项目主题追溯见[官方覆盖矩阵](../../官方覆盖矩阵.md)，源码运行方式见[源码执行地图](../../源码执行地图.md)。本周源码细节见[课堂源码说明](../lecture-source/README.md)。

| 课堂阶段 | 源码 | 环境 | 观察 |
|---|---|---|---|
| 登录与导航 | [mysql/login.sql](../lecture-source/mysql/login.sql)、[mysql/navigate.sql](../lecture-source/mysql/navigate.sql) | shell + MySQL 客户端 | 登录、列库、切库、看结构 |
| MySQL 类型与枚举 | [mysql/types/schema.sql](../lecture-source/mysql/types/schema.sql)、[alter.sql](../lecture-source/mysql/types/alter.sql) | MySQL | 整数、文本、时间、金额、`ENUM` |
| MySQL 存储过程 | [mysql/stored-procedures/schema.sql](../lecture-source/mysql/stored-procedures/schema.sql)、[procedures.sql](../lecture-source/mysql/stored-procedures/procedures.sql) | MySQL | `DELIMITER`、`CALL`、参数 |
| PostgreSQL 类型 | [postgresql/login.sql](../lecture-source/postgresql/login.sql)、[schema.sql](../lecture-source/postgresql/schema.sql) | psql | `SERIAL`、命名枚举、类型差异 |
| 扩展与分片 | 官方讲解，无独立源码 | 概念 | 纵向 / 横向扩展、复制、分片 |
| 权限 | [mysql/access-controls/schema.sql](../lecture-source/mysql/access-controls/schema.sql)、[privileges.sql](../lecture-source/mysql/access-controls/privileges.sql) | MySQL 管理员 + 普通用户 | 视图授权、预期拒绝 |
| 注入与参数绑定 | [mysql/injection-attacks/schema.sql](../lecture-source/mysql/injection-attacks/schema.sql)、[injection.sql](../lecture-source/mysql/injection-attacks/injection.sql)、[prepared.sql](../lecture-source/mysql/injection-attacks/prepared.sql) | MySQL | 拼接结构与绑定值 |

旧版 `mbta/`、`mfa/`、`access/`、`injection/`、`postgres/` 是版本对照记录，不是连续迁移链。扩展与分片没有独立源码，只做概念整理。

## 课堂检查点

| 检查点 | 必须观察到什么 |
|---|---|
| 谁在执行命令 | shell、mysql / psql、数据库服务器职责不同 |
| MySQL 建表 | 类型、自增、枚举、默认值按 MySQL 语义执行 |
| 修改枚举 | `ALTER TABLE ... MODIFY` 会改变允许集合 |
| 存储过程 | 客户端 delimiter 与服务端过程定义分离 |
| PostgreSQL 建表 | `SERIAL`、命名枚举、类型名不能直接照搬 |
| 扩展 | 增加资源、复制、分片解决不同问题 |
| 权限 | 授权视图查询不等于授权底表 |
| 注入 | 拼接输入可改变 SQL 结构；参数绑定保持结构固定 |

## 核心概念

### 连接、客户端与语句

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

### MySQL：从一行含义选择类型

课堂继续使用 MBTA 的交通卡、刷卡、车站模型：

<a href="images/mbta-card-swipe-station.jpg"><img src="images/mbta-card-swipe-station.jpg" alt="交通卡、刷卡事件和车站的关系，每次刷卡关联一张卡和一个车站" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

MySQL 建表示例：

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

类型选择要点：

| 类型 | 适合 / 含义 | 注意 |
|---|---|---|
| `TINYINT`～`BIGINT` | 不同范围的整数 | `UNSIGNED` 改变范围，不改变语义 |
| `CHAR(n)` | 定长文本 | 短于 `n` 通常补空格 |
| `VARCHAR(n)` | 变长文本，有长度上限 | 不等于最多只存 n 个字节 |
| `TEXT` / `BLOB` | 长文本 / 二进制 | 与普通业务短字段区分 |
| `ENUM(...)` | 一个预定义选项 | 修改集合是 schema 变化 |
| `SET(...)` | 多个预定义选项 | 复杂多值关系常用关联表更稳 |
| `FLOAT` / `DOUBLE` | 近似浮点 | 不适合金额 |
| `DECIMAL(p, s)` | 精确十进制 | 金额、账户余额常用 |
| `DATE` / `TIME` / `DATETIME` / `TIMESTAMP` | 日期、时间、组合值 | 范围、时区和迁移语义必须核对 |

<a href="images/mysql-integer-ranges.jpg"><img src="images/mysql-integer-ranges.jpg" alt="MySQL TINYINT、SMALLINT、MEDIUMINT、INT、BIGINT 的存储大小和有符号范围对照" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

修改允许线路：

```sql
ALTER TABLE `stations`
MODIFY `line` ENUM('blue', 'green', 'orange', 'red', 'silver') NOT NULL;
```

这不是更新几行数据，而是修改列定义和允许写入的集合。业务上如果选项会持续演化，独立线路表加关联常常比不断修改 `ENUM` 更容易维护。

### MySQL 存储过程

存储过程把一组 SQL 操作命名，之后用 `CALL` 调用：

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

带参数的过程可以把“卖哪件藏品”作为输入：

```sql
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
```

过程把语句组织起来，不自动保证业务正确、事务安全或权限最小化。重复创建同名过程、重复加列或重复写流水，仍需显式处理。

### PostgreSQL：相似关系，不同类型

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
    "amount" NUMERIC(5, 2) NOT NULL CHECK ("amount" != 0)
);
```

`SERIAL` 和 MySQL `AUTO_INCREMENT` 都不保证连续编号；它们主要为标识生成值。PostgreSQL 没有与 MySQL 完全相同的 `UNSIGNED` 类型，数值范围应按当前版本文档核对。

<a href="images/postgresql-integer-ranges.jpg"><img src="images/postgresql-integer-ranges.jpg" alt="PostgreSQL small integer、integer、bigint 的存储大小和范围对照" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

迁移时不能只替换引号：类型名、枚举定义、自增、日期时间、精确小数和客户端命令都可能不同。

### 扩展、复制与分片

| 方式 | 做什么 | 取舍 |
|---|---|---|
| 纵向扩展 | 增加单机资源 | 迁移较简单，但有单机上限和单点风险 |
| 横向扩展 | 把工作分散到多台机器 | 复杂度进入网络、路由和数据一致性 |
| 复制 | 多处保存同一批数据 | 提高读可用性，但副本同步可能滞后 |
| 单主复制 | 主节点写，副本读 | 写后立即读副本可能读到旧值 |
| 分片 | 不同记录存到不同节点 | 分散负载，但跨片查询和事务更复杂 |

复制不是分片：前者是一份数据多个副本，后者是把不同记录拆到不同位置。分片还要避免热点和单点失效；没有复制时，一个分片失效会直接导致整体数据不完整。

### 权限控制

创建用户并授权：

```sql
CREATE USER 'carter' IDENTIFIED BY 'password';

GRANT SELECT ON `rideshare`.`analysis` TO 'carter';
```

普通用户可以查询被授权的 `analysis` 视图，但不能因此查询底表 `rides`。收回权限：

```sql
REVOKE SELECT ON `rideshare`.`analysis` FROM 'carter';
```

权限演示需要两个连接：管理员负责创建和授权，普通用户验证可见范围。预期拒绝不是环境故障。SQLite 视图隐藏列不提供这种服务器级权限隔离。

### SQL 注入与参数绑定

拼接用户输入可能改变 SQL 结构：

```sql
SELECT "id", "name", "balance"
FROM "accounts"
WHERE "id" = 1
UNION
SELECT "id", "name", "balance"
FROM "accounts";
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

第二个输入仍是一个值，不会变成新的 `UNION` 查询分支。参数绑定不是搜索并删除“危险词”；它保持查询结构固定。即使注入未执行，输入仍可能被业务校验拒绝，或被数据库隐式转换成数值。

标识符、排序方向等 SQL 结构不能一律用值占位符替代；应用应在允许列表中选择这些结构。

## 预期错误与运行提醒

- 登录记录中的 shell、客户端、SQL 命令必须按位置阅读，不能整份导入。
- MySQL、PostgreSQL、SQLite 对象不能混在同一个数据库中执行。
- `CREATE TABLE`、`CREATE TYPE`、`CREATE PROCEDURE`、`CREATE USER`、`GRANT` 常因重复执行冲突。
- 每个演示使用专用空库；权限演示使用自己管理的隔离服务。
- `DELIMITER` 是 mysql 客户端命令，不是服务端 SQL。
- 授权前后需要用普通用户验证可见对象；预期拒绝是实验结果。
- 参数绑定防结构注入，不等于输入合法、身份已认证或业务规则已通过。

## 跨周连接

- Week 2 的 MBTA schema 在 MySQL / PostgreSQL 中重新表达类型和枚举。
- Week 3 的写入与 Week 4 的软删除在存储过程中继续组合。
- Week 5 的并发与扩展问题在服务器数据库、复制和分片中放大。
- 访问控制与参数绑定共同构成应用侧安全边界。

## 复习自测

### 闭卷问题

1. shell 命令、客户端元命令、SQL 语句分别由谁执行？
2. SQLite、MySQL、PostgreSQL 的部署形态有什么差异？
3. MySQL `CHAR`、`VARCHAR`、`TEXT`、`BLOB`、`ENUM`、`SET` 分别适合什么值？
4. 为什么金额不应使用 `FLOAT` / `DOUBLE`？
5. `DATETIME` 与 `TIMESTAMP` 为什么不能只按名字迁移？
6. MySQL `AUTO_INCREMENT` 与 PostgreSQL `SERIAL` 是否保证连续编号？
7. PostgreSQL 为什么先 `CREATE TYPE` 再使用枚举列？
8. `DELIMITER //` 的作用是什么？
9. 纵向扩展、横向扩展、复制、分片分别解决什么问题？
10. 复制和分片的区别是什么？
11. 只授权视图查询，为什么可能仍不能查询底表？
12. Prepared statement 为什么防注入？它为什么不是清洗危险词？
13. 标识符和排序方向为什么不能一律作为值参数绑定？

### 运行观察题

1. 在 MySQL 专用库中执行 `SHOW DATABASES`、`USE`、`SHOW TABLES`、`DESCRIBE`，记录每类命令由谁处理。
2. 在 PostgreSQL 专用库中创建命名枚举并查看 `\d swipes`，对比 MySQL 的列内 `ENUM`。
3. 用管理员和普通用户两个连接验证 `GRANT SELECT ON analysis` 前后的可见对象。
4. 执行普通输入和包含 `UNION` 的输入参数，确认预处理语句没有生成新查询分支。

## 官方资料与许可

课程示例与插图归 CS50 / Harvard University，中文整理与 SQLite 对照为本地改编。本文保留迁移、扩展、权限和注入主线，压缩课程环境细节和低复习价值问答，不作为官方笔记的 1:1 翻译。

- 本地资料：[课堂源码](../lecture-source/README.md)、[图片来源说明](images/README.md)。
- 项目索引：[官方覆盖矩阵](../../官方覆盖矩阵.md)、[源码执行地图](../../源码执行地图.md)。
- 署名与许可：按[课程许可](https://cs50.harvard.edu/sql/license/)使用，通常为 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。

参考文档：

- [CS50 SQL Week 6 官方笔记](https://cs50.harvard.edu/sql/notes/6/)
- [CS50 SQL Week 6 官方视频](https://cs50.harvard.edu/sql/weeks/6/)
- [MySQL 整数类型](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/integer-types.html)
- [MySQL 字符串类型](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/string-types.html)
- [MySQL 日期时间类型](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/date-and-time-types.html)
- [MySQL DECIMAL](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/fixed-point-types.html)
- [MySQL ENUM](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/enum.html)
- [MySQL CREATE PROCEDURE](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/create-procedure.html)
- [MySQL GRANT](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/grant.html)
- [MySQL PREPARE](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/sql-prepared-statements.html)
- [PostgreSQL 数值类型](https://www.postgresql.org/docs/current/datatype-numeric.html)
- [PostgreSQL 枚举类型](https://www.postgresql.org/docs/current/datatype-enum.html)

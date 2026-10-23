# Week 6 · 扩展、方言与访问控制

SQL 的筛选、连接、分组等思路可以沿用，但**数据类型、客户端命令、过程和权限不能只靠替换引号迁移**。

SQLite 把数据库嵌入程序。MySQL、PostgreSQL 通常由独立服务管理连接和并发。

两类系统都可能利用缓存，不能单凭“服务器使用 RAM”判断哪个查询更快。

## 先分清连接与语句

`mysql`、`psql` 是客户端，数据库名不是本地 `.db` 文件路径。

先登录有权使用的学习服务器，再选择专用数据库。

本页同时涉及 SQLite、MySQL 和 PostgreSQL。每段 SQL 都按其所在标题选择执行环境，不能把不同方言的建表、查询或客户端命令串在同一数据库中运行。

| 目的 | MySQL 客户端 | PostgreSQL 的 psql |
|---|---|---|
| 查看数据库 | `SHOW DATABASES;` | `\l` |
| 切换数据库 | `USE mbta;` | `\c mbta` |
| 查看表 | `SHOW TABLES;` | `\dt` |
| 查看结构 | `DESCRIBE cards;` | `\d cards` |
| 退出 | `quit` | `\q` |

MySQL 用反引号标识表和列，PostgreSQL 用双引号，两者都用单引号表示字符串。

psql 的反斜杠命令和 mysql 的 `delimiter` 是客户端命令，不是可任意发送给驱动的 SQL。

[本地登录操作记录](../lecture-source/mysql/login.sql)与 [PostgreSQL 操作记录](../lecture-source/postgresql/login.sql)混有 shell 命令，应按位置阅读，不能整份导入。

课堂 Docker 路径与密码只适用于自己创建的对应环境。

## 从 MBTA 的一行含义选择类型

一张卡对应多次刷卡，一座站也对应多次刷卡。

`swipes` 的一行代表**一次事件**，不是一张卡的最终余额。

| 表 | 字段 | 含义 |
|---|---|---|
| `cards` | `id` | 交通卡身份 |
| `stations` | `id` | 车站身份 |
| `stations` | `name` | 唯一站名 |
| `stations` | `line` | 所属线路 |
| `swipes` | `id` | 一次刷卡事件身份 |
| `swipes` | `card_id` | 关联交通卡 |
| `swipes` | `station_id` | 关联车站 |
| `swipes` | `type` | `enter`、`exit` 或 `deposit` |
| `swipes` | `datetime` | 事件发生时间 |
| `swipes` | `amount` | 此次余额变化，正数充值、负数扣费 |

<a href="images/mbta-card-swipe-station.jpg"><img src="images/mbta-card-swipe-station.jpg" alt="交通卡和车站分别关联多次刷卡事件的实体关系图" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：沿 Card → Swipe ← Station 理解事件归属。

需要余额时按卡汇总金额。需要进站明细时保留刷卡行，不能因为有两个外键就默认分组。

### MySQL：范围、长度与固定选项

`INT AUTO_INCREMENT` 在省略 ID 时生成身份值，不保证连续无缺口。

普通有符号 `INT` 最大为 2,147,483,647，只有 `INT UNSIGNED` 才到 4,294,967,295。

类型要覆盖预期范围，外键双方的类型和符号属性应兼容。

<a href="images/mysql-integer-ranges.jpg"><img src="images/mysql-integer-ranges.jpg" alt="MySQL有符号整数的字节数和范围" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：先看业务上限，再选整数范围；图中范围是有符号版本。

以下是 **MySQL**，在专用空库依次执行。完整源码：[mysql/types/schema.sql](../lecture-source/mysql/types/schema.sql)。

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
```

站名长度可变，因此用 `VARCHAR`。线路只允许固定集合，因此用 **ENUM**。

`VARCHAR(32)` 限制字符数，实际存储随内容和编码变化，不会让每个短名字都固定占 32 字节。

类型转换、越界是否报错也受 SQL 模式影响。不能把 MySQL 当成完全没有隐式转换的系统。

`ENUM` 的选项须在定义中明确列出，不能把查询结果直接塞进枚举定义。

若选项由业务频繁维护，沿用关系表及外键通常更合适。这与用字符串拼出一份新 DDL 是不同的事。

### 金额与时间不能沿用类型名字猜语义

MySQL 的 **DECIMAL(p,s)** 用 `p` 表示总位数，`s` 表示小数位数。

`DECIMAL(5,2)` 可表示 -999.99～999.99。为精确的两位小数金额选择它，而不是二进制近似的 `FLOAT`／`DOUBLE`。

超过指定小数位仍可能被舍入或转换，不表示任意输入都原样保存。

MySQL 的事件表：

```sql
CREATE TABLE `swipes` (
    `id` INT AUTO_INCREMENT,
    `card_id` INT,
    `station_id` INT,
    `type` ENUM('enter', 'exit', 'deposit') NOT NULL,
    `datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `amount` DECIMAL(5,2) NOT NULL CHECK (`amount` != 0),
    PRIMARY KEY (`id`),
    FOREIGN KEY (`card_id`) REFERENCES `cards` (`id`),
    FOREIGN KEY (`station_id`) REFERENCES `stations` (`id`)
);
```

**`amount != 0` 拒绝零，允许正负数**，才能表达充值与扣费。它不检查事件类型与金额符号是否配套。

外键列未写 `NOT NULL`，仍可为空。

MySQL 8.0.16 以前并不真正执行此类 `CHECK`，运行时应核对版本。

`DATETIME` 保存日期与时间，`DEFAULT CURRENT_TIMESTAMP` 在未提供该列时填当前时间。显式 `NULL` 不等于省略。

SQLite 没有对应的原生时间类型，可按约定保存 `TEXT`、`REAL` 或 `INTEGER`。

SQLite 里写 `DECIMAL(5,2)` 也不会获得 MySQL 的固定小数精度保证，练习金额可用整数分。

### 修改集合会影响允许写入的值

要加入 `silver` 线路，修改 MySQL 列定义：

```sql
ALTER TABLE `stations`
MODIFY `line` ENUM('blue', 'green', 'orange', 'red', 'silver') NOT NULL;
```

需要保留原有 `NOT NULL` 等属性时在新定义中继续写明。结构变更不是把所有旧数据自动变成新业务含义，先核对已有值，再执行迁移。

## MySQL 存储过程：命名一组操作

**存储过程**把服务端的一组 SQL 命名，之后用 `CALL` 调用。

MFA 的 `collections` 一行是一件藏品。`deleted = 1` 代表软删除，行仍存在。

| 表 | 字段 | 含义 |
|---|---|---|
| `collections` | `id` | 藏品身份 |
| `collections` | `title` | 名称，不作为唯一身份 |
| `collections` | `accession_number` | 唯一馆藏编号 |
| `collections` | `acquired` | 获藏日期，可空 |
| `collections` | `deleted` | 本演示新增的软删除标记，默认 0 |
| `transactions` | `id` | 买卖日志身份 |
| `transactions` | `title` | 记录当时的藏品名称 |
| `transactions` | `action` | `bought` 或 `sold` |

先在专用库加载 [MFA schema](../lecture-source/mysql/stored-procedures/schema.sql)。下面的 MySQL 客户端代码新增软删除列，再定义只读过程：

```sql
ALTER TABLE `collections`
ADD COLUMN `deleted` TINYINT DEFAULT 0;

DELIMITER //
CREATE PROCEDURE `current_collections`()
BEGIN
    SELECT `title`, `accession_number`, `acquired`
    FROM `collections`
    WHERE `deleted` = 0;
END//
DELIMITER ;

CALL `current_collections`();
```

`DELIMITER` 让客户端不要在过程体内的第一个分号就截断定义。`BEGIN … END` 在这里是过程体，**并不自动开启事务**。

只想复用查询且参与其他查询组合时可用视图。要以一个名字调用一组操作时考虑过程。

带参数的过程把“处理哪件藏品”交给调用者，而不是把标题写死。以下是课堂第一版 MySQL 演示；先定义日志表，再定义过程：

```sql
CREATE TABLE `transactions` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `title` VARCHAR(64) NOT NULL,
    `action` ENUM('bought', 'sold') NOT NULL
);

DELIMITER //
CREATE PROCEDURE `sell`(IN `sold_id` INT)
BEGIN
    UPDATE `collections`
    SET `deleted` = 1
    WHERE `id` = `sold_id`;

    INSERT INTO `transactions` (`title`, `action`)
    VALUES ((SELECT `title` FROM `collections` WHERE `id` = `sold_id`), 'sold');
END//
DELIMITER ;

CALL `sell`(2);
```

参数 `sold_id` 表示输入的藏品 ID。

重复调用会重复记日志，传不存在的 ID 会使子查询没有标题。若先更新后记日志失败，第一步也未必自动撤销。

课堂后续用 `IF` 限定有效对象。业务上还要考虑事务、并发与失败恢复，不能把能运行的演示当作最终接口。

[完整过程版本对照](../lecture-source/mysql/stored-procedures/procedures.sql)按段阅读，不与旧目录的同名过程连续重复创建。

## PostgreSQL：相同关系，另一套类型

PostgreSQL 的 `SMALLINT`、`INTEGER`、`BIGINT` 都是**有符号整数，没有原生 `UNSIGNED` 整数类型**。

`SERIAL` 是自增序列相关的简写，沿用课堂便于对照，不代表身份值必然连续。

<a href="images/postgresql-integer-ranges.jpg"><img src="images/postgresql-integer-ranges.jpg" alt="PostgreSQL三种有符号整数的范围" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：与 MySQL 的范围图对照，不能把 MySQL 的 `UNSIGNED` 原样迁入 PostgreSQL。

下面是 **PostgreSQL**，在另一个专用空库运行，不能接着在 MySQL 的同名表上执行。它沿用前文逐字段解释的 MBTA 关系。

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
    "card_id" INT REFERENCES "cards" ("id"),
    "station_id" INT REFERENCES "stations" ("id"),
    "type" "swipe_type" NOT NULL,
    "datetime" TIMESTAMP NOT NULL DEFAULT now(),
    "amount" NUMERIC(5,2) NOT NULL CHECK ("amount" != 0)
);
```

枚举先通过 **CREATE TYPE** 成为命名类型，再给列使用。

`NUMERIC` 与 `DECIMAL` 在 PostgreSQL 是等价名称，不是“一种可用、另一种不存在”。

`TIMESTAMP` 表示时间戳，`now()` 提供默认当前时间。课堂 `stations.line` 是普通 `VARCHAR`，不会自行限制为四条线路。

[本地 PostgreSQL schema](../lecture-source/postgresql/schema.sql)保留了完整课堂写法；同一个数据库不能反复创建同名类型而期待自动覆盖。

## 扩展前先明确需要增加什么

**纵向扩展**增加单机资源。**横向扩展**把工作分散到多台机器。

它们解决容量或吞吐问题，不改变查询结果中一行的业务含义。

| 方法 | 数据如何放 | 需要承担的后果 |
|---|---|---|
| 复制 replication | 多处保存同一批数据 | 副本之间需要同步；读副本可能滞后 |
| 单主复制 | 主节点负责写入，副本主要承担读取 | 写后立即读副本可能还看不到刚写的数据 |
| 同步复制 | 写入确认需等待规定的复制确认 | 增加等待，具体持久性保证取决于配置 |
| 异步复制 | 主节点可先回应，再传播变化 | 更低等待与较旧读结果之间的取舍 |
| 分片 sharding | 不同记录存到不同节点 | 点查询、范围查询和跨片关联的路由不同 |

复制不是分片：一份数据有多个副本，不等于把它拆成不同子集。

按时间分片便于定位时间范围，却可能把高峰全部压到一片。哈希分片有助于分散负载，但时间范围查询可能需要访问多片。

分片还需要考虑节点失效与备份，不能只看平均分布。

## 权限：让账号只接触需要的对象

视图能隐藏列，但**隐藏列不等于限制权限**。

课堂 `rides` 一行是一程行程。`analysis` 视图只保留前三列，不输出乘客名。

| 表 | 字段 | 含义 |
|---|---|---|
| `rides` | `id` | 行程身份 |
| `rides` | `origin` | 起点 |
| `rides` | `destination` | 终点 |
| `rides` | `rider` | 乘客名 |

MySQL 演示需管理员和普通用户两个连接。先在独立服务准备 [rideshare schema](../lecture-source/mysql/access-controls/schema.sql)，管理员执行：

```sql
CREATE USER 'carter' IDENTIFIED BY 'password';
GRANT SELECT ON `rideshare`.`analysis` TO 'carter';
```

`carter` 此后可查询视图，但没有直接读基础表的授权。

示例中的 `password` 仅为课堂占位，账户名的 host 部分还影响匹配。不能给真实业务账户照搬这份配置。

需要收回刚才授予的权限时，管理员在 MySQL 执行：

```sql
REVOKE SELECT ON `rideshare`.`analysis` FROM 'carter';
```

授权影响的是账户对对象的操作，不能让 SQL 拼接变安全，也不能代替应用判断“这个用户能否看这条记录”。SQLite 没有对应的 `GRANT` 账户系统，任何能任意读取库文件的连接不能仅靠视图挡住基础表。

## 注入：值和 SQL 结构分开传

课堂 bank 数据每个 `accounts` 行是一份账户，固定示例有 Alice、Bob、Charlie 三行。以下 **SQLite 复现**使用相同三行玩具数据，表由临时验证脚手架准备，不把 MySQL 原始 schema 直接导入 SQLite。

| 字段 | 含义 |
|---|---|
| `id` | 账户身份 |
| `name` | 账户名 |
| `balance` | 余额 |

```sql
SELECT "id", "name", "balance"
FROM "accounts"
WHERE "id" = 1;

SELECT "id", "name", "balance"
FROM "accounts"
WHERE "id" = 1
UNION
SELECT "id", "name", "balance"
FROM "accounts";
```

第一条只读指定账户。第二条多出独立查询分支，结果包含三份账户。

漏洞来自把输入当作 SQL 结构拼接。不能靠“用户名来自输入框”就认为条件受到限制。

MySQL 的预处理对照：先在同一个专用学习库加载 [bank schema](../lecture-source/mysql/injection-attacks/schema.sql)，再执行以下代码：

```sql
PREPARE `balance_check`
FROM 'SELECT * FROM `accounts` WHERE `id` = ?';

SET @id = 1;
EXECUTE `balance_check` USING @id;

SET @id = '1 UNION SELECT * FROM `accounts`';
EXECUTE `balance_check` USING @id;

DEALLOCATE PREPARE `balance_check`;
```

**参数绑定保持查询结构固定，把输入当作值处理**，不是先找出“危险词”再删掉。

最后一次输入不会执行 `UNION`。但 MySQL 的数值比较可能把该字符串转换成 1，因此“没注入”并不表示输入合法或有权查询账户 1。

标识符、排序方向等结构也不能简单用值占位符替代，需要应用选择允许的结构。

## 官方资料与许可

- [CS50 SQL Week 6 官方笔记](https://cs50.harvard.edu/sql/notes/6/)与[官方视频](https://cs50.harvard.edu/sql/weeks/6/)
- [MySQL 整数范围](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/integer-types.html)、[CHAR/VARCHAR](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/char.html)、[DECIMAL](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/fixed-point-types.html)
- [MySQL ENUM](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/enum.html)、[CHECK](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/create-table-check-constraints.html)、[预处理语句](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/sql-prepared-statements.html)
- [PostgreSQL 数值类型](https://www.postgresql.org/docs/current/datatype-numeric.html)、[枚举类型](https://www.postgresql.org/docs/current/datatype-enum.html)
- [SQLite 浮点精度](https://www.sqlite.org/floatingpoint.html)、[Python sqlite3 参数绑定](https://docs.python.org/3/library/sqlite3.html)
- [本地课堂源码与前提](../lecture-source/README.md)、[图片来源及逐张取舍](images/README.md)

课程示例与插图归 CS50 / Harvard University，中文整理与 SQLite 对照为本地改编。

按[课程许可](https://cs50.harvard.edu/sql/license/)及 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)使用。资料准备不表示学习者已复习或完成作业。

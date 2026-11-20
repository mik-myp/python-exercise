# Week 6 · Scaling（扩展、方言与访问控制）复习讲义

最近更新：2026-11-20

同一类数据库操作换到 MySQL 或 PostgreSQL 后，哪些写法和执行环境会变？本周从客户端与方言差异开始，再看类型、存储过程、扩展、授权与参数绑定。需要先会 [Week 2 的类型和约束](../../week-2/notes/note.md)及 [Week 3 的写入](../../week-3/notes/note.md)；回查区别见[方法选择速查](#方法选择速查)。

以下语句按小节标出的方言运行。用独立学习服务器和库，数据库、初始化文件与各客户端的操作方式见[课堂源码说明](../lecture-source/README.md)。

## 课堂主线

### 1. 连接、客户端与语句

迁移第一步不是改 SQL，而是确认“现在谁在执行命令”。同一份文本里混有 shell、客户端元命令和 SQL 时，发错处理者会报错，即使 SQL 本身没有问题。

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

MySQL 常用反引号标识对象，PostgreSQL 常用双引号，两者都用单引号表示字符串。引号差异属于方言，不能靠替换引号完成迁移；登录脚本混有 shell 命令，不能整份导入。

迁移一段示例时可以先做三项标记：写出目标 DBMS 和版本，标出由客户端解释的行，再标出真正发送给服务器的 SQL。然后逐项核对标识符引用、类型、默认值、约束和参数占位符。这样即使两端都接受 `CREATE TABLE`，也能继续发现 `CHECK`、`ENUM`、日期时间或文件权限语义的差异。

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

> **待确认/建议修正**：上面 `CHECK (`amount` != 0)` 的实际约束效果依赖 MySQL 服务器版本。MySQL 官方文档说明，8.0.16 之前的版本会解析这类语法但忽略约束；准备实际环境时，应先核对服务器版本和 `CHECK` 是否被强制执行。[MySQL 官方文档：CHECK 约束](https://dev.mysql.com/doc/refman/8.0/en/create-table-check-constraints.html)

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

例如 `DECIMAL(5, 2)` 为小数点前留 3 位、后留 2 位，可表示 `-999.99` 到 `999.99`，不是任意大小金额；超过小数位数的输入还涉及舍入。类型选择要同时满足业务范围和精度，不能只因某个类型叫“金额”就省略范围判断。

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

这不是更新几行数据，而是修改列定义和允许集合。选项会持续演化时，独立线路表加关联常常比不断修改 `ENUM` 更容易维护，因为新增选项不必每次都改列定义。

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

`LOAD DATA INFILE` 读取的是 MySQL 服务器可访问的文件，受 `secure_file_priv`、服务器文件权限和路径影响；客户端当前目录不等于服务器可读目录。课堂 `red.csv` 只有 `name` 和 `line`，导入自增 `id` 的 `stations` 表时应显式写 `(name, line)`，把文件列明确对应到目标列；原始脚本不是所有环境都能直接成功的完整导入方案。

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


存储过程把操作命名，供以后 `CALL` 调用。先用只读过程区分定义与执行：`CREATE PROCEDURE` 登记过程，直到 `CALL current_collections()` 才按当前底表筛选藏品。本节使用 MySQL 的 MFA 练习库，先按源码说明准备 `collections`、`deleted` 列和 `transactions` 表：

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

过程体含多个分号，mysql 客户端却需要知道整段定义在哪里结束。`DELIMITER //` 暂时改用 `//` 作为客户端分隔符，`END //` 才结束这份定义；随后恢复分号。这个命令只影响客户端切分输入，不是发给服务器的 SQL，也不改变事务边界。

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

第一版把 `sold_id` 用在两处：UPDATE 按编号标记藏品，INSERT SELECT 按同一编号取得标题写流水。若连续调用两次，第二次仍能再次插入 sold 流水；“标记已为 1”并不会自动阻止后续 INSERT。

课堂随后加入 `IF`：编号仍属于未软删除藏品时才执行两条写入。下面只替换过程体，不能独立运行；对照两版时使用独立练习副本，或先明确处理旧的同名过程：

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

第二版第一次调用后，标记已变成 1，串行的下一次调用不再满足 IF，所以跳过更新和流水。这个保护来自条件，而不是来自过程名称或 `BEGIN … END`。此处 BEGIN END 只包围过程体，不自动使多条写入原子提交；并发调用也可能同时通过检查，仍需另行设计事务和锁。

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

`SERIAL` 为列配置序列生成的默认值；`PRIMARY KEY` 另外保证唯一性。它与 MySQL `AUTO_INCREMENT` 都不保证连续编号，事务回滚也可能留下空号。自动生成值和唯一性约束是两件事；外键仍需单独声明，类型迁移不能漏掉关系约束。PostgreSQL 没有与 MySQL 完全相同的 `UNSIGNED` 类型，范围应按当前版本文档核对。

<a href="images/postgresql-integer-ranges.jpg"><img src="images/postgresql-integer-ranges.jpg" alt="PostgreSQL small integer、integer、bigint 的存储大小和范围对照" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

迁移时不能只替换引号：类型名、枚举定义、自增、日期时间、精确小数和客户端命令各有自己的机制，必须逐项对应目标 DBMS。

### 5. 扩展、复制与分片

| 方式 | 做什么 | 取舍 |
|---|---|---|
| 纵向扩展 | 增加单机资源 | 迁移较简单，但有单机上限和单点风险 |
| 横向扩展 | 把工作分散到多台机器 | 复杂度进入网络、路由和数据一致性 |
| 复制 | 多处保存同一批数据 | 提高读可用性，但副本同步可能滞后 |
| 单主复制 | 主节点写，副本读 | 写后立即读副本可能读到旧值 |
| 分片 | 不同记录存到不同节点 | 分散负载，但跨片查询和事务更复杂 |

用同一批记录来辨别：复制让不同机器保存同一批数据，分片则让不同机器分别负责不同记录。复制时要问“读到的是哪一版”，分片时要问“这条记录在哪个节点、查询是否跨片”。增加机器不会自动消除这些问题；服务器和客户端也都可能使用缓存，不能仅凭是否使用 RAM 推断某条查询更快。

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

普通用户可以查询被授权的 `analysis` 视图，但授权对象是视图，不是它引用的底表 `rides`，因此不能由视图权限推出底表权限。收回权限：

```sql
REVOKE SELECT ON `rideshare`.`analysis` FROM 'carter';
```

权限演示需要两个连接：管理员负责创建和授权，普通用户验证可见范围。预期拒绝表明服务器按被授权对象限制访问，不是环境故障。SQLite 视图隐藏列不提供这种服务器级权限隔离。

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

如果应用把用户输入直接拼进 `WHERE id = ...`，输入中的引号或运算符会成为 SQL 文本的一部分，可能改变语句结构，例如引入 `UNION` 或布尔表达式。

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

两次 EXECUTE 使用同一份已准备语句，只替换 `?` 对应的值。第二个字符串里的 UNION 不会被重新解释成 SQL 分支；这与先把输入拼进语句文本的处理顺序不同。参数绑定固定结构，不靠搜索或删除“危险词”。

但结构固定不等于业务输入合法。MySQL 仍可能执行字符串与数字的隐式转换；账号权限决定是否能执行查询，schema 规定值的类型和约束，应用还需检查业务范围。表名、列名、排序方向属于语句结构，也不能一律用值占位符替代，应由受控的允许列表选择。

验证时分别看正常值能否查询、恶意文本是否仍只作为值、业务不合法输入如何拒绝，不要用一次没返回额外行替代全部判断。服务器语句必须在相应 MySQL / PostgreSQL 环境核对；前提和源码状态见[课堂源码说明](../lecture-source/README.md)。

### 8. 方言语法与书写顺序

| 环境 | 语法顺序 |
|---|---|
| MySQL 建表 | 反引号表名 → 列和类型 → 列约束 → 表级约束 |
| MySQL 存储过程 | 客户端改 `DELIMITER` → `CREATE PROCEDURE` → 参数 → `BEGIN ... END` → 恢复 delimiter → `CALL` |
| PostgreSQL 枚举 | 先 `CREATE TYPE`，再在建表列中使用该类型 |
| MySQL 授权 | 用户 → 权限 → 数据库和对象 → 授权或收回 |
| MySQL 预处理 | `PREPARE` → 参数变量 → `EXECUTE USING` → `DEALLOCATE` |

这些形态不能跨方言混用；识别每段代码所属的 DBMS 和客户端，才能知道它由谁解析、哪些类型和语法规则生效。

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
- 推理：`FLOAT` / `DOUBLE` 会引入近似误差；金额要精确十进制，同时检查 5 位总精度、2 位小数能否覆盖业务范围。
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

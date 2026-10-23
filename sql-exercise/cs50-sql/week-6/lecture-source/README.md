# Week 6 · 课堂源码

从 [Week 6 官方视频页](https://cs50.harvard.edu/sql/weeks/6/)实际发现并下载 [Source Code Zip](https://cdn.cs50.net/sql/2023/x/lectures/6/src6.zip)，获取日期为 2026-10-23。完整保留包内 **26 个 SQL 文件和 1 份 CSV**，含新版目录与旧版演示，未因相似而删除；116 行英文注释译成中文，非注释字节保持不变。

[sources.json](sources.json)记录原包 SHA-256、原文件与译后文件的 SHA-256、注释数和视频页哈希。资源路径中的 `2023` 是官方链接的一部分，不表示当前年份。

## 目录与顺序

| 路径 | 方言与用途 |
|---|---|
| [mysql/login.sql](mysql/login.sql)、[mysql/navigate.sql](mysql/navigate.sql) | shell、mysql 客户端和 SQL 混合的登录操作记录 |
| [mysql/types/schema.sql](mysql/types/schema.sql)、[alter.sql](mysql/types/alter.sql) | MySQL 的 MBTA 表、类型与枚举扩展 |
| [mysql/stored-procedures/schema.sql](mysql/stored-procedures/schema.sql)、[procedures.sql](mysql/stored-procedures/procedures.sql) | MySQL 的 MFA 固定数据、软删除和存储过程 |
| [mysql/access-controls/schema.sql](mysql/access-controls/schema.sql)、[privileges.sql](mysql/access-controls/privileges.sql) | MySQL 的视图与分账户权限演示 |
| [mysql/injection-attacks/schema.sql](mysql/injection-attacks/schema.sql)、[injection.sql](mysql/injection-attacks/injection.sql)、[prepared.sql](mysql/injection-attacks/prepared.sql) | MySQL 的课堂 bank 数据及参数绑定对照 |
| [postgresql/login.sql](postgresql/login.sql)、[schema.sql](postgresql/schema.sql) | PostgreSQL 的客户端命令与 MBTA 表 |
| `mbta/`、`mfa/`、`access/`、`injection/`、`postgres/` | 包内旧版目录，完整保留；不是要与新版重复执行的迁移链 |
| [mbta/red.csv](mbta/red.csv)、[load.sql](mbta/load.sql) | 18 站红线数据及需要先检查的 MySQL 导入演示 |

官方包未提供 MySQL/PostgreSQL 数据文件：MySQL 的 `schema.sql` 自带相关演示数据，MBTA/PostgreSQL 结构文件仅建表。`red.csv` 是真实官方数据，不是 SQLite 数据库。

## 运行前提

SQLite 文件通过 `sqlite3 file.db` 打开；MySQL 和 PostgreSQL 需要已运行且获得授权的服务器、正确认证及独立学习用数据库。本机客户端存在、3306/5432 原有服务有响应，但当前无可用认证，未尝试改动其数据、账户或配置。学习者使用说明不自动安装或启动服务。

作者另用项目外临时空实例实际执行笔记中的 MySQL/PostgreSQL 语句及原创练习参考实现，并加载本目录对应 schema；26 个课堂 SQL 中的混合登录记录、旧版过程链、CSV 原始导入演示没有被当作整包脚本批量执行。服务器实测为 MySQL 兼容实例 `VERSION()=26.7.0`、PostgreSQL `18.6`；SQLite CLI 为 `3.51.0`，Python sqlite3 为 `3.53.4`。这些版本是本次环境事实，不代表其他版本都已运行。

官方 `login.sql` 中的 Docker 命令是课程在线环境的示例。不要把整个文件当作 SQL 导入；其中 `/workspaces/$RepositoryName`、`crimson` 是课堂环境设置，不能直接套用到本机。

取得自己学习服务器的凭据后，先交互登录，再确认当前数据库。以下命令不包含实际密码：

```sh
mysql -h 127.0.0.1 -P 3306 -u YOUR_USER -p
psql -X -h 127.0.0.1 -p 5432 -U YOUR_USER -d YOUR_DATABASE
```

在 MySQL 中，先选择对应专用数据库，再按文件分段执行。例如已确认可以使用独立 `mbta` 库且没有同名表时，可从本目录启动客户端后用 `SOURCE mysql/types/schema.sql;`。该文件会主动切换到 `mbta`，MFA 等同理；不要导入生产服务器或已有同名业务库。

在 PostgreSQL 中，先在管理员允许的独立学习数据库里运行表结构文件，或先 `CREATE DATABASE "mbta";` 再 `\c mbta`。原登录脚本中的裸 `\c`/`\connect` 会按默认连接参数重连，**不会自动选择刚创建的 mbta**。在本目录启动 psql 后可使用 `\i postgresql/schema.sql`。

`CREATE TABLE`、`CREATE TYPE` 和 `CREATE PROCEDURE` 多数不能重复执行。重看演示应使用新建的专用练习库，不要将所有文件递归批量执行。

## 需要分段观察的演示

### 权限与预期错误

`mysql/access-controls/privileges.sql` 交替要求管理员和 `carter` 两个连接。授予权限前后分别尝试查询；直接读取 `rides`、授权前创建视图，均是预期拒绝，不是安装故障。普通用户执行 `SHOW DATABASES` 常返回少量可见库，并不必然报错。

该文件会创建用户并修改权限，须在自己管理的隔离服务中操作；示例密码 `password` 只用于课堂。没有授权时不会访问其他人的库。不要假设 SQLite 创建视图就获得同样的服务器权限隔离。

### 存储过程与写入

`mysql/stored-procedures/procedures.sql` 会添加列、软删除藏品并写买卖日志。第一版 `sell` 没有重复调用保护，第二版才增加判断；过程中的多条写入也不会因为放在 `BEGIN … END` 内就自动成为一个事务。

客户端 `delimiter` 用来让 mysql 正确读取过程定义，不是服务端 SQL。按代码段观察，不要在同一个表上重复添加 `deleted` 或重复建表。`CALL sell((SELECT …))` 这种原包写法可能受 MySQL 的调用参数限制，需在目标版本检查；必要时先查询 ID 再传值，不改写原始课堂 SQL。

旧版 [mfa/procedures.sql](mfa/procedures.sql) 最后一段再次 `CREATE PROCEDURE sell`，前面没有再删除同名过程，按全文连续执行会遇到“过程已存在”；它是版本对照记录。切换版本前应在专用库明确处理旧过程，而不是忽略报错继续执行。

### CSV 的服务端路径与列映射

`mbta/load.sql` 使用 `LOAD DATA INFILE 'red.csv'`，文件由**服务器**读取，受 `secure_file_priv`、文件权限和路径影响；不是把文件放到客户端当前目录就必然可用。CSV 只有 `name,line` 两列，而目标表有自增 `id`，原导入演示没有显式列映射。实际导入前需要核对并指定目标列，不能把原文件当作已验证的完整加载器。原 SQL 保留原样，原英文注释误写 riders 的地方已在中文注释说明。

### 注入与参数绑定

注入文件仅针对包内玩具 bank 数据，用于对照字符串拼接与参数绑定。`prepared.sql` 中恶意输入不会变成新的 `UNION` 语句，但 MySQL 仍可能把字符串隐式转换为数字；不能把“未注入”理解成“输入已通过业务校验”。

## 来源与许可

官方课程与源码归 CS50 / Harvard University，中文注释与运行说明为本地整理。按[课程许可](https://cs50.harvard.edu/sql/license/)使用，通常为 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。包内第三方资源按各自许可；本包只有 SQL/CSV。

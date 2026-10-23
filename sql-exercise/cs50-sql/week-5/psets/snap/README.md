# In a Snap：即时图片消息

## 问题背景

即时通信需要毫秒级响应。本题的虚构应用允许用户发送图片；收件人查看后，图片在 30 秒后过期。应用已有数千用户，因此功能查询不仅要正确，还要使用指定索引。

本题编写查询支持活跃用户、消息过期、常联系对象、受欢迎用户和共同好友等功能。无需实现整个应用，也不需要自行补写消息过期或删除逻辑。

## 练习文件

- [snap.db](snap.db)：官方原始数据库，15,245,312 字节。
- [1.sql](1.sql)、[2.sql](2.sql)、[3.sql](3.sql)、[4.sql](4.sql)、[5.sql](5.sql)：官方 distribution 中的空白文件，在对应文件写查询。
- [官方题页](https://cs50.harvard.edu/sql/psets/5/snap/) · [原始 distribution](https://cdn.cs50.net/sql/2024/x/psets/5/snap.zip)。下载与成员哈希见[来源清单](../sources.json)。

## 数据库结构

`users` 一行代表一个用户；按 `id` 识别用户，`username` 和 `phone_number` 各自唯一。

| 字段 | 含义 |
|---|---|
| `id` | 用户编号，整数主键 |
| `username` | 用户名 |
| `phone_number` | 电话号码 |
| `joined_date` | 加入应用的日期 |
| `last_login_date` | 最近登录日期 |

`friends` 一行表示 `user_id` 将 `friend_id` 视作好友，是有方向的关系。A 将 B 视作好友不保证 B 也将 A 视作好友；双方互认会有两行。复合主键按 `user_id`、`friend_id` 排列。

| 字段 | 含义 |
|---|---|
| `user_id` | 发起该条好友关系的用户编号 |
| `friend_id` | 被该用户视作好友的用户编号 |
| `friendship_date` | 建立这条关系的日期 |

`messages` 一行代表一条消息，同一收发用户组合可以有多条消息。

| 字段 | 含义 |
|---|---|
| `id` | 消息编号，整数主键 |
| `from_user_id` | 发件人用户编号 |
| `to_user_id` | 收件人用户编号 |
| `picture` | 图片文件名 |
| `sent_timestamp` | 发送时间 |
| `viewed_timestamp` | 查看时间，未查看时可以为 NULL |
| `expires_timestamp` | 过期时间，可以为 NULL |

外键关系分别指向 `users.id`。原库已有 `search_users_by_last_login`、`search_messages_by_from_user_id`、`search_messages_by_to_user_id` 三个显式索引；`friends` 复合主键的自动索引名是 `sqlite_autoindex_friends_1`。不要先删掉它们重新设计，本题训练的是使用已有索引。

## 作答要求

每题在对应文件写一条实现功能的查询。提交检查时保留普通查询；为观察计划可以临时在前面加 `EXPLAIN QUERY PLAN`，不要让最终文件只剩计划而没有业务结果。

### 第 1 题：近期活跃用户

找出自 `2024-01-01` 起登录过的所有用户，只输出 `username`，每行一个用户。必须使用已有的 `search_users_by_last_login` 索引，其索引列为 `users.last_login_date`。

本地澄清：将官方 “since 2024-01-01” 解释为包括 `2024-01-01` 当日及之后，无上界；不是仅取 2024 全年。官方没有要求排序，不需添加其他活跃门槛。

作答：[1.sql](1.sql)。

### 第 2 题：消息过期时间

查出消息 `id = 151` 的 `expires_timestamp`，只输出这一列；可直接在查询中使用该消息编号。必须通过 `messages` 的整数主键访问记录，不是通过用户编号，也不是计算“现在是否过期”。原有 NULL 不自行替换。

作答：[2.sql](2.sql)。

### 第 3 题：最常发消息的三个对象

找出用户 `creativewisdom377` 发送消息最多的前 3 名收件人，只输出这些人的用户编号 `to_user_id`。以**消息条数**排序，从多到少；同一个收件人只能出现一次，不是返回三个消息编号。

必须使用 `search_messages_by_from_user_id`。题面没有排除未查看、已过期消息，也没有限制必须互为好友，不自行增加这些条件。官方未规定同条数的次序；可额外用收件人编号升序保证复查稳定，但这是本地可选规则，不是原题要求。

作答：[3.sql](3.sql)。

### 第 4 题：最受欢迎的用户

以**收到消息条数最多**定义最受欢迎，返回该用户的 `username`，只输出一列、一个用户；不是发送消息最多，也不是好友最多。必须使用 `search_messages_by_to_user_id`。

官方没有规定并列第一的处理方式；如存在并列，取其中一人即可，也可用编号作为稳定的次序。本题不要求返回消息条数。

作答：[4.sql](4.sql)。

### 第 5 题：共同好友

找出 `lovelytrust487` 与 `exceptionalinspiration482` 的共同好友，只输出好友的用户编号，每个编号一次。共同好友指**两个人都将该用户计入自己的好友**，按 `friends.user_id → friends.friend_id` 的方向判断，不要求对方反向添加他们。

必须使用 `friends` 主键自动建立的 `sqlite_autoindex_friends_1`。官方提示：复习 Week 1 的集合交集；不要求输出用户名，也未指定排序。

作答：[5.sql](5.sql)。

## 使用方式与建议

在本目录运行只读查询，例如：

```sh
sqlite3 -readonly -header -column snap.db < 1.sql
sqlite3 -readonly snap.db '.schema'
sqlite3 -readonly snap.db 'PRAGMA integrity_check;'
sqlite3 -readonly snap.db 'PRAGMA foreign_key_check;'
```

计划不是业务结果，需分别检查。交互终端中先写 `EXPLAIN QUERY PLAN`，紧接自己要检查的完整查询。计划中关注：

- `USING INDEX`：该步骤使用命名索引。
- `USING COVERING INDEX`：该步骤所需字段在索引中已齐全。
- `USING INTEGER PRIMARY KEY`：通过本表的整数主键定位；不一定有单独命名的自动索引文件。
- `SCAN ... USING COVERING INDEX`：遍历索引仍可能有用；不能只凭 SCAN 一词断言未使用索引。
- `USE TEMP B-TREE FOR GROUP BY/ORDER BY` 或交集：分组、排序、集合运算可能还需要临时结构，不与前面的索引使用矛盾。

各子查询、连接步骤可能使用不同索引，需读完整计划。计划具体措辞会随 SQLite 版本变化，不机械比对官方示例的每行缩进。

## 本地自测

原始输入规模：`users` 2,500 行、`friends` 20,000 行、`messages` 125,000 行。完整性检查应为 `ok`，外键检查应无输出。以上只确认输入，并不判定答案。

逐题核对筛选条件、输出列、重复、必要排序及指定索引。官方在线检查使用更小数据集，用户记录不必与本地一一对应；本地练习使用这份真实 distribution，不据别人的用户名输出硬编码答案。无需运行在线检查或提交命令。

## 来源与致谢

- [官方题目与演示入口](https://cs50.harvard.edu/sql/psets/5/snap/)
- [Week 5 官方笔记](https://cs50.harvard.edu/sql/notes/5/)
- [SQLite 查询计划](https://www.sqlite.org/eqp.html)

原作 CS50 / Harvard University。中文整理与本地澄清依[课程许可](https://cs50.harvard.edu/sql/license/)及 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。题页装饰画及第三方服务标志未复制进资料。2026-10-23 核对。

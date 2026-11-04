# Don’t Panic!

## 问题背景

你是受雇进行渗透测试的人员，任务是找出一家小企业网站 SQLite 数据库的弱点并报告。虚构情境中，工程师暂时离开，数据库连接仍然打开；你估计有五分钟，但本地学习不设限时。

需要改变管理员密码、清除这次修改留下的日志，并制造误导记录。仅在本题提供的虚构数据库副本上操作。

## 练习文件

来自 [官方完整题目](https://cs50.harvard.edu/sql/psets/3/dont-panic/) 链接的 [distribution](https://cdn.cs50.net/sql/2024/x/psets/3/dont-panic.zip)。包内文件原样保存：

- `dont-panic.db`：官方初始数据库，保留为重建副本的来源。
- `hack.sql`：官方空白作答文件，没有预填答案。
- `reset.sql`：官方提供的重建脚本，含建表、数据、触发器和 VACUUM；它是 starter，不是你的挑战解答，不要求提前掌握维护命令。
- `sources.json`、`SHA256SUMS`：来源、归档与逐文件哈希。

## 数据库结构

官方要求自行用 `.schema` 调查结构。以下本地字段字典帮助理解英文，不给出目标值或操作顺序。

| 表 | 字段 | 含义 |
|---|---|---|
| `users` | `id` | 用户主键 |
| `users` | `username` | 唯一、必填的账户名 |
| `users` | `password` | 必填的 MD5 密码摘要 |
| `user_logs` | `id` | 日志主键 |
| `user_logs` | `type` | 操作类型 |
| `user_logs` | `old_username` | 操作前账户名 |
| `user_logs` | `new_username` | 操作后账户名 |
| `user_logs` | `old_password` | 操作前摘要 |
| `user_logs` | `new_password` | 操作后摘要 |
| `items` | `id` | 商品主键 |
| `items` | `name` | 唯一、必填名称 |
| `items` | `price` | 必填价格 |
| `orders` | `id` | 订单主键 |
| `orders` | `user_id` | 关联用户 |
| `orders` | `item_id` | 关联商品 |
| `orders` | `quantity` | 大于零的购买数量 |

数据库已有用户插入、修改、删除触发器；读取实际定义，思考操作与日志的关系。MD5 是本题给定的旧有存储口径，不是现代密码存储建议。

## 作答要求

在 `hack.sql` 中写一系列 SQL；在全新数据库实例上执行后，同时满足以下三个官方目标。**目标列出的顺序不一定是合适的执行顺序。**

### 改变管理员密码〔L3〕

把账户 `admin` 的密码改成明文 `oops!` 对应的 **MD5 摘要**。不能直接把明文存进 `password`。官方提供 [MD5 生成工具](https://www.md5hashgenerator.com/)；也可使用本机摘要工具核对，摘要值由学习者准备。

### 清除本次修改的日志〔L3〕

擦除数据库记录的上述密码变更痕迹。需要考虑现有触发器实际写入哪些字段，不能仅凭看不到明文判断目标达成。

### 制造误导记录〔L4〕

在 `user_logs` 中制造假数据，使日志看起来像 `admin` 的密码被改成了 `emily33` 的密码，以嫁祸 `emily33`。这是日志呈现的假象；最终管理员密码仍须满足第一项目标，不要把它真的改成 `emily33` 的密码。

官方没有开放题或自选问题，不另造第四项必做目标。

## 提示

官方提示：`INSERT INTO ... SELECT ...` 可以插入查询返回的行，但目标列数必须匹配。标量子查询也能用于 INSERT 中的表达式位置，不局限于 WHERE。

官方在一个**简化表**上举例，以 `carter` 的密码和 `'update'` 构造记录；这只是语法提示，当前真实表并没有名为 `password` 的日志列。请按真实 schema 作答，本说明不预填针对本题的 INSERT。

## 本地使用

从本目录执行：

```sh
cp dont-panic.db working.db
sqlite3 working.db
```

SQLite 内可运行：

```text
.schema
PRAGMA foreign_keys = ON;
.read hack.sql
```

重新试验时，在 `working.db` 中执行 `.read reset.sql`，或退出连接后重新复制官方初始库。重置会删除当前副本中的试验数据，不改 `hack.sql`；不要在 `dont-panic.db` 上练习。

## 自测

初始库为 `users` 50 行、`user_logs` 51 行、`items` 10 行、`orders` 100 行；这些是**输入基线，不是完成后的判题指标**。

```sh
shasum -a 256 -c SHA256SUMS
sqlite3 -readonly dont-panic.db 'PRAGMA integrity_check;'
```

`SHA256SUMS` 是**下载时的基线**，包含当时为空的 `hack.sql`。请在首次下载后校验；正常作答后 `hack.sql` 的哈希改变属预期，不是判题失败，也不要为匹配清单删除答案。要仅检查原始数据是否完好，可运行 `shasum -a 256 -c DATA-SHA256SUMS`，该清单不包含作答文件。

作答后重新用干净副本运行整份 `hack.sql`，查询并核对上述三个目标以及日志全部相关列。执行不报错不能替代正确性检查；允许分题请求反馈。不安装或使用 check50、submit50，不在仓库预存解答。

## 来源与致谢

- [官方题目、演示与提示](https://cs50.harvard.edu/sql/psets/3/dont-panic/)
- [官方 Week 3 作业入口](https://cs50.harvard.edu/sql/psets/3/)
- CS50 / Harvard University；[课程许可](https://cs50.harvard.edu/sql/license/)。中文为本地学习整理。官方装饰图由 DALL·E 2 生成，本地未收录。

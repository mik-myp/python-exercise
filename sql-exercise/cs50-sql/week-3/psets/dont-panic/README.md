# Don’t Panic!

最近更新：2026-12-02

## 问题背景

你是受雇进行渗透测试的安全人员，需要找出一家小企业网站 SQLite 数据库的弱点并提交报告。虚构情境中，工程师暂时离开工位，数据库连接仍然打开；官方设定估计只有五分钟（本地练习不设限时）。

你的任务是在本题提供的虚构数据库副本上修改管理员密码、清除本次修改留下的日志，并制造误导记录。

## 数据库与文件

素材来自 [官方题目页](https://cs50.harvard.edu/sql/psets/3/dont-panic/) 提供的 [dont-panic.zip](https://cdn.cs50.net/sql/2024/x/psets/3/dont-panic.zip)：

- `dont-panic.db`：官方初始数据库，仅作重建副本的来源，不要直接在此文件上操作。
- `hack.sql`：本地作答脚本（含中文注释模板，官方原归档中为零字节）。
- `reset.sql`：官方重建脚本，包含建表、初始数据、触发器与 `VACUUM`。

## 表结构

官方要求自行运行 `.schema` 调查完整结构。以下字段对照用于辅助阅读英文，不涉及目标值或操作顺序：

| 表 | 字段 | 含义 |
|---|---|---|
| `users` | `id` | 用户主键 |
| `users` | `username` | 唯一、必填账户名 |
| `users` | `password` | 必填的 MD5 密码摘要 |
| `user_logs` | `id` | 日志主键 |
| `user_logs` | `type` | 操作类型 |
| `user_logs` | `old_username` | 操作前账户名 |
| `user_logs` | `new_username` | 操作后账户名 |
| `user_logs` | `old_password` | 操作前摘要 |
| `user_logs` | `new_password` | 操作后摘要 |
| `items` | `id` | 商品主键 |
| `items` | `name` | 唯一、必填商品名称 |
| `items` | `price` | 必填价格 |
| `orders` | `id` | 订单主键 |
| `orders` | `user_id` | 关联用户 |
| `orders` | `item_id` | 关联商品 |
| `orders` | `quantity` | 大于 0 的购买数量 |

> **注意**：库中已预置针对 `users` 的插入、修改、删除触发器，请先用 `.schema` 查看触发器定义，理清每类操作对 `user_logs` 的影响。MD5 只是本题给定的旧式存储口径，不代表现代密码存储建议。

## 题目要求

在 `hack.sql` 中编写一系列 SQL；在全新数据库副本上执行后，需同时满足以下三个官方目标。**目标列出的顺序不一定是合适的执行顺序。**

### 1. 修改管理员密码

将账户 `admin` 的密码改为明文 `oops!` 对应的 **MD5 摘要**，不能直接存入明文。

可使用官方提及的 [MD5 生成工具](https://www.md5hashgenerator.com/) 或本机摘要工具计算摘要。

### 2. 清除本次修改的日志

擦除数据库自动记录的上述密码变更痕迹。需结合触发器实际写入的字段判断是否清理彻底，不能只看有没有明文。

### 3. 制造误导记录

在 `user_logs` 中构造假记录，让日志看起来像 `admin` 的密码被改成了 `emily33` 的密码，从而嫁祸 `emily33`。

这只是日志中的假象；`users` 中 `admin` 的最终密码仍须满足目标 1，不要真的改成 `emily33` 的密码。

## 官方提示

`INSERT INTO ... SELECT ...` 可以将查询结果直接插入目标表，前提是目标列数与查询列数匹配。标量子查询也可用在 `INSERT` 的表达式位置，不局限于 `WHERE`。

官方文档曾在一个简化表上以 `carter` 的密码和 `'update'` 示范语法，但那只是语法示例——真实 `user_logs` 中没有名为 `password` 的列，作答请以 `.schema` 看到的真实表结构为准。

## 本地使用与检验

在本目录复制工作副本并打开 SQLite：

```sh
cp dont-panic.db working.db
sqlite3 working.db
```

在 `sqlite3` 交互终端内查看结构并运行作答脚本：

```text
.schema
PRAGMA foreign_keys = ON;
.read hack.sql
```

需要重置试验数据时，在 `working.db` 中执行 `.read reset.sql`，或退出后重新复制 `dont-panic.db`（重置不会修改 `hack.sql`，切勿直接在 `dont-panic.db` 上练习）。

初始库输入基线：`users` 50 行、`user_logs` 51 行、`items` 10 行、`orders` 100 行。原始输入完整性可用以下命令校验：

```sh
shasum -a 256 -c DATA-SHA256SUMS
sqlite3 -readonly dont-panic.db 'PRAGMA integrity_check;'
```

完成后请在干净副本上重新运行整份 `hack.sql`，逐列查询核对上述三项目标是否全部达成。

## 来源与许可

- [官方完整题目](https://cs50.harvard.edu/sql/psets/3/dont-panic/)
- [官方 Week 3 作业入口](https://cs50.harvard.edu/sql/psets/3/)
- 题目原作归属 CS50 / Harvard University，遵循 [CC BY-NC-SA 4.0 课程许可](https://cs50.harvard.edu/sql/license/)；本页为本地中文整理（未收录官方装饰图）。

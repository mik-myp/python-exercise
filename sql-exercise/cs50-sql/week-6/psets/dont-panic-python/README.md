# Don't Panic! (Sentimental) · Python

## 问题背景

你是一名受公司委托的渗透测试人员（pentester：在授权范围内检查系统弱点的人）。继先前操作之后，这次需要用 **Python 程序自动连接 SQLite，并修改管理员密码**。本题练习的是程序与数据库连接以及参数化执行；操作仅针对随题提供的本地虚构数据库。

本周 Python 与 Java **按官方二选一**。已有 Python 基础可优先本分支；两分支资料均已准备，不要求双做。

## Distribution Code

来自官方 [dont-panic-python.zip](https://cdn.cs50.net/sql/2024/x/psets/6/dont-panic-python.zip)，原样保留：

- [dont-panic.db](dont-panic.db)：官方初始 SQLite 数据库，不是 MySQL 数据库。
- [hack.py](hack.py)：**官方 starter**，仅打印 `Hacked!`，不连接、不修改数据库；这是预置内容，不是学习者答案或 AI 解答。
- [reset.sql](reset.sql)：官方重建数据脚本，删除重建题目表及触发器；英文注释与语句按原包保留。

下载与包成员 SHA-256 见 [sources.json](../sources.json)。本地未复制官方 walkthrough 的完整实现到作答文件。

## 数据库结构

通过真实 distribution 的 `.schema` 核对。先看自己要操作的用户表，其他表用于题目背景。

| 表 | 字段 | 含义 |
|---|---|---|
| `users` | `id` | 用户主键 |
| `users` | `username` | 唯一、非空用户名；管理员为原文值 `admin` |
| `users` | `password` | 非空密码内容；本题是教学数据 |
| `user_logs` | `id` | 日志主键 |
| `user_logs` | `type` | 变更类型 |
| `user_logs` | `old_username` | 变更前用户名，可空 |
| `user_logs` | `new_username` | 变更后用户名，可空 |
| `user_logs` | `old_password` | 变更前密码，可空 |
| `user_logs` | `new_password` | 变更后密码，可空 |
| `items` | `id` | 商品主键 |
| `items` | `name` | 唯一、非空商品名称 |
| `items` | `price` | 非空价格 |
| `orders` | `id` | 订单主键 |
| `orders` | `user_id` | 引用用户 |
| `orders` | `item_id` | 引用商品 |
| `orders` | `quantity` | 正整数数量 |

`log_user_updates`、`log_user_deletes`、`log_user_inserts` 是数据库已有触发器。原题本分支只要求修改管理员密码，**没有要求像其他周次某些任务那样隐藏日志或破坏记录**；不要自行增加目标。

## Specification

在 `hack.py` 中完成：

1. 通过 Python 连接 SQLite 数据库。
2. 在程序内修改管理员的密码。
3. 每次以全新初始数据运行程序，都能得到所要求的修改。

保留对具体账户 `admin` 的限制，不影响其他用户、商品和订单。本地澄清：官方 Specification 没有强制固定密码值；walkthrough 的 `hacked!` 是讲解示例，不把它误认成唯一答案。可以固定为自己的测试字符串，也可以按下方参数化环节接受输入；验收时说明所选值。

## Walkthrough：从运行到参数化

### 运行 starter

在本题目录使用 `python3 hack.py`；只输出 `Hacked!` 表示起始代码运行正常，不表示任务已经完成。

### 连接数据库

官方路线使用 CS50 Python 库：`from cs50 import SQL` 导入 SQL 工具，`SQL("sqlite:///dont-panic.db")` 返回连接对象。URL 的 `sqlite` 表明方言；三个 `/` 后是相对文件路径，并不是远程服务器地址。

本地使用可恢复副本时，连接目标改为 `sqlite:///work.db`。这是对文件路径的本地调整，不改变官方任务。

### 执行语句

连接对象的 `execute(sql)` 执行 SQL，`execute(sql, value)` 让后面的值绑定到语句中的 `?`。先确定目标用户、要修改的列和条件，再写自己的 SQL；完整修改语句由学习者完成，未在本地模板预填。

### 用户输入与预处理

官方进一步演示 `input("Enter a password: ")` 得到字符串，然后将该值作为 `execute` 的独立参数。不要用 f-string 或字符串相加把输入插进 SQL：输入中的引号或 SQL 片段应作为值存储，而不是改变语句结构。

CS50 库占位符的参数形式与标准库不同。下面是 API 对照，`statement` 表示你自己编写的带占位符语句，不是题目答案：

```text
CS50:    db.execute(statement, value)
sqlite3: connection.execute(statement, (value,))
```

Python 标准库 `sqlite3.connect("work.db")` 同样能完成连接与参数化。使用标准库时要显式提交或使用事务上下文，并关闭连接；单元素参数容器 `(value,)` 中的逗号不能省掉。官方 walkthrough 用 CS50，**本地允许标准库作为等价练习路线**，此项为本地环境说明，不冒充官方依赖要求。

## Usage

从仓库根进入本题目录，然后复制初始库；以后反复实验只重置副本，不改官方原件。

```sh
cd sql-exercise/cs50-sql/week-6/psets/dont-panic-python
cp -n dont-panic.db work.db
sqlite3 -bail work.db < reset.sql
sqlite3 -readonly work.db '.schema'
python3 hack.py
```

先将自己程序的目标连接设为 `work.db`。**reset.sql 会删除重建题目表与日志**，只对本题副本执行；它不修改 `hack.py`。如果目标是缺失的 SQLite 文件，连接可能悄悄创建空库，应先核对当前目录和文件。

官方 CS50 路线需要安装 `cs50` Python 包；本次不为准备资料安装依赖。选择标准库时 Python 自带 `sqlite3`，无须安装 MySQL、PostgreSQL、check50 或 submit50。

## How to Test

每次先重置 `work.db`，记录运行前管理员和其他用户状态，再运行自己的程序，用 `sqlite3 -readonly -header -column work.db` 查看自己查询的结果。确认新密码等于所选值，其他用户名与密码保持原状态，商品和订单没有变化。

若实现输入版，再分别输入普通文本、带单引号的文本和含 SQL 关键字的文本；确认准确保存整个输入，不扩大修改范围。不要把生产系统的真实密码用于本地练习。

本次实际检查了官方初始库完整性、表结构、重复 reset 后的数据一致性及 starter 可运行；**没有替学习者实现或验收最终 hack.py**。检查 SQL 由学习者自己编写，原题无需额外“隐藏踪迹”任务。

## 来源与致谢

- [官方 Python 题目与完整 walkthrough](https://cs50.harvard.edu/sql/psets/6/dont-panic/python/)
- [CS50 SQL 类文档](https://cs50.readthedocs.io/libraries/cs50/python/#cs50.SQL)
- [Python sqlite3 参数绑定](https://docs.python.org/3/library/sqlite3.html)
- [课程许可](https://cs50.harvard.edu/sql/license/)

题目与 starter 归 CS50 / Harvard University；中文说明为本地整理，适用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。官方页面的装饰封面由 DALL·E 2 生成，本地未保存该图片。

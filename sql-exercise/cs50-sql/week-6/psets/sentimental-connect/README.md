# Happy to Connect (Sentimental)

## 问题背景

LinkedIn 希望连接全球专业人士。大型平台需要可供多个客户端访问、能够扩展的数据库服务器；本题把 Week 2 的关系设计迁移到 MySQL，而不是只把 SQLite 文件改名。

在 `sentimental-connect/schema.sql` 中，从零设计一个符合下列平台要求的 **MySQL 数据库结构**。实现细节由你决定，可以复用或改进自己 Week 2 的设计；要重新考虑 MySQL 的类型、键、约束与规范化，不能直接假设 SQLite 的类型声明具有相同效果。

## 练习文件

- [schema.sql](schema.sql)：本地创建的空白作答文件，只有中文提示。**官方没有 distribution、初始数据库或 starter schema。**
- [design.md](design.md)：本地 AI 拟题的设计说明空白，方便检查开放设计的口径，不是官方提交必需文件。

本题不是插入既定表的查询作业，不预先提供目标建表语句或数据库。

## 平台结构与要求

### Users

每位用户需要存储以下信息；表名和具体列名由你设计。

| 信息 | 含义 |
|---|---|
| first name | 名 |
| last name | 姓 |
| username | 用户名 |
| password | 密码字段 |

实际应用应存储密码哈希，即由哈希算法计算的不可直接还原的摘要，而非明文密码。本题不要求实现哈希，但需考虑有的哈希结果长达 **128 个字符**，不能选择装不下它的类型。

### Schools and Universities

学校也有官方账户，供曾就读者建立关联。

| 信息 | 含义 |
|---|---|
| name | 学校名称 |
| type | 学校类型 |
| location | 学校所在地 |
| founded | 成立年份 |

学校类型只允许原文值 `Primary`、`Secondary`、`Higher Education`，分别表示小学阶段、中学阶段和高等教育。本题 Harvard University 的类型应表达为高等教育，不把显示用的 “university” 随意加入这三个类型之外。

### Companies

公司可创建页面，供现员工和前员工建立关联。

| 信息 | 含义 |
|---|---|
| name | 公司名称 |
| industry | 公司行业 |
| location | 公司所在地 |

行业只允许 `Technology`、`Education`、`Business`；不要把中文译名存成另一套枚举值。

### Connections with People

支持用户之间**互相、双向**的连接。一方关注另一方而对方未关注的单向关系不在本题范围。明确一条关系的身份与重复口径，不能把两位用户的名称相同理解成同一个人。

### Connections with Schools

用户能关联学校，学校也能查询自己的校友。每段关联还需要保存：

| 信息 | 含义 |
|---|---|
| start date | 开始就读日期 |
| end date | 毕业或结束日期；尚未结束时可以没有 |
| degree | 已获得或正在攻读的学位，如 `BA`、`MA`、`PhD` |

### Connections with Companies

用户能关联公司，公司也能查询现员工和前员工。每段关联需要开始工作日期，以及离职时的结束日期；尚未离职可无结束日期。

官方样例还给出职位 `CEO and Chairman`，因此设计必须能保存**任职职位 title**。这是样例明确需要的信息，即使上面的官方关系 bullet 没有单列职位，也不能省略。

## Sample Data

结构必须能够表达全部以下信息；此处是题目输入情境，不是应由 AI 提供的 DDL 或插入答案。

### 用户 Claudine Gay

- first name：`Claudine`。
- last name：`Gay`。
- username：`claudine`。
- password：`password`。

### 用户 Reid Hoffman

- first name：`Reid`。
- last name：`Hoffman`。
- username：`reid`。
- password：`password`。

### 学校 Harvard University

- name：`Harvard University`。
- location：`Cambridge, Massachusetts`。
- founded：`1636`。
- 类型对应平台允许的 `Higher Education`。

### 公司 LinkedIn

- name：`LinkedIn`。
- industry：`Technology`。
- 总部 location：`Sunnyvale, California`。

### 就读与任职记录

Claudine Gay 在 Harvard University 攻读 `PhD`，关联从 **1993-01-01 至 1998-12-31**，包含这两个记录中的开始与结束日期。

Reid Hoffman 在 LinkedIn 的职位为 `CEO and Chairman`，任职从 **2003-01-01 至 2007-02-01**，包含这两个记录中的开始与结束日期。这里保存的是日期字段，不要求自行推断官方未给出的其他履历。

## Advice

按数据范围选择足够且明确的 MySQL 类型。正整数身份可考虑 `UNSIGNED`，年份、完整日期、固定选项与变长文本不必都用同一种类型；外键两侧的整数类型及 signed/unsigned 属性须兼容。

`VARCHAR(128)` 表示最多 128 个字符，不表示每行固定占 128 字节。需要数据库拒绝不合法值时，应明确约束并检查目标 MySQL 版本及 SQL 模式，而不是仅依靠字段的说明文字。

参考官方建议：[MySQL types](https://dev.mysql.com/doc/refman/8.0/en/data-types.html)、[Choosing types](https://dev.mysql.com/doc/refman/8.0/en/choosing-types.html)。

## 开放设计的具体验收情境

以下为 **AI 拟题**，将官方自由实现转成可开始、可检查的任务，不提供答案。额外政策是本地验收口径，与官方允许自行决定的实现细节分开；已有合理自选设计可说明口径后检查。

### 情境 1：重建与类型说明

在空的 MySQL 学习数据库运行自己的 `schema.sql`，所有表、键、外键均能创建。用 `SHOW TABLES` 和逐表 `DESCRIBE` 保存观察结果，在 `design.md` 写明每表一行的含义以及选择的类型；不要求表名与 AI 预设相同。

### 情境 2：官方样例完整表示

在一次可回滚的测试事务中尝试表示上面两位用户、一所学校、一家公司和两段关联。确认 `PhD`、`CEO and Chairman`、地点、1636 和四个日期能准确保存与读取；没有丢失字段，结束日期不是永久必填。

### 情境 3：域值与密码容量

在隔离测试中确认 128 字符的测试密码内容可完整保存；不必实现哈希。尝试学校类型 `Other` 和公司行业 `Other`，本地口径要求拒绝，不能静默保存成空字符串；记录目标服务的版本、SQL 模式以及实际结果。

### 情境 4：身份和引用

允许两个用户同名，但用户名分别不同；本地口径要求重复 username 被拒绝。关联到不存在的用户、学校或公司应被拒绝，不能仅靠查询时连接不上来忽略孤立关联。

### 情境 5：双向连接与任职

在两位官方样例用户之间建立一段互相连接，从任一端均能找到另一端。本地口径为不允许自连、同一无向用户对不能重复；选择规范化存储一行或其他可解释方案，但不要丢掉双向语义。另加一段 Reid Hoffman 在 LinkedIn、职位 `Advisor`、从 `2008-01-01` 开始且结束日期未定的测试履历，确认与原任职可区分；不把这段 AI 测试数据冒充真实履历。

### 情境 6：日期与清理

本地口径为已填写的结束日期不得早于开始日期，同日开始结束允许。对两个关联分别测试反向日期与缺省结束日期，在测试结束回滚；`schema.sql` 只保存自己的结构作答，不把测试产生的数据库或参考答案提交入库。

## Usage

使用**已有授权且隔离的 MySQL 8.0 学习服务器**。以下说明不自动安装或启动服务。若你自行使用官方在线环境，其 Docker 命令和课堂 `crimson` 密码仅对由自己创建的相应课程容器成立；不要拿它尝试本机现有服务。

```sh
mysql -h 127.0.0.1 -P 3306 -u YOUR_USER -p
```

登录后在有权创建专用数据库的前提下运行：

```sql
CREATE DATABASE `linkedin`;
USE `linkedin`;
```

再从本题目录的 mysql 客户端读取 `SOURCE schema.sql;`，以 `SHOW TABLES;`、`DESCRIBE` 和自行编写的测试确认设计。`quit` 退出。不要在已有生产 `linkedin` 库执行；无创建权限时使用管理员已分配的独立练习库。

## How to Test

这是开放设计，表的数量或能建表不等于满足全部要求。对照每项平台需求、官方样例和 AI 情境检查规范化、字段容量、主外键及关系粒度。测试写入使用 InnoDB 表并在测试事务最终回滚；MySQL DDL 会隐式提交，不能把 `ROLLBACK` 当作撤销所有建表操作的方法。

已在项目外的临时 MySQL 隔离实例中，用参考设计验证六项情境可以实现：官方样例完整保存、128 字符容量、域值与身份约束、双向连接、多段任职、日期边界和回滚均通过。实例自报版本为 `26.7.0`，采用含 `STRICT_TRANS_TABLES` 的 SQL 模式；不把这一结果声称为在全部 MySQL 8.0 版本实测。参考设计没有放入项目，**你的结构作答仍为空白，完成后需按自己的实现重新检查**。无需 check50/submit50。

## 来源与致谢

- [官方题目](https://cs50.harvard.edu/sql/psets/6/connect/)
- [LinkedIn 使命](https://about.linkedin.com/)
- [课程许可](https://cs50.harvard.edu/sql/license/)

题目归 CS50 / Harvard University；中文翻译、`design.md` 和 AI 情境为本地整理，采用课程适用的 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。

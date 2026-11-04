# Happy to Connect：职业社交平台设计

[官方题目](https://cs50.harvard.edu/sql/psets/2/connect/) · [Week 2 练习入口](../README.md)

## 问题背景（Problem to Solve）

LinkedIn 是职业社交平台，用户可以展示工作、教育经历，并与线下或线上认识的人建立联系。原题引用的平台使命是让世界各地的专业人士相互连接，提高效率并取得成功。

在 `connect` 目录的 `schema.sql` 中编写一组 SQL 语句，设计一个 LinkedIn 可以使用的数据库。

## 练习文件（Distribution Code）

原题没有提供 distribution 下载包、现成数据库或官方 SQL 模板。本地已创建空白 [schema.sql](schema.sql)，需要你填写设计；`connect.db` 在自行建库时产生。

本题没有官方给定的 Schema，也没有要求提交 ER 图。

## 设计任务（Specification）

**官方要求**：从零创建 SQLite 数据库，以 `CREATE TABLE` 等语句实现平台需求，并能表示全部示例数据。表、列、键及约束由你设计，原题未指定表名、列名、表数或输出别名。

### 用户（Users）

每位用户需要保存：

- 名和姓（first name、last name）。
- 用户名（username）。
- 密码（password）。

官方提醒，实际应用的密码通常应进行哈希处理，但**本题无需实现密码哈希**。样例中的 `password` 是原题要求能表示的测试字符串。

### 学校与大学（Schools and Universities）

学校可以有官方页面，曾就读的人可以建立关联，学校也能查找校友。每所学校需要保存：

- 学校名称。
- 学校类型，例如 `Elementary School`（小学）、`Middle School`（初中）、`High School`（高中）、`Lower School`、`Upper School`（不同学制下的低年级部、高年级部）、`College`、`University`。
- 学校所在地。
- 创办年份。

这里的类型是**举例而非封闭枚举**；不要把 `etc.` 所表示的其他合理学校类型排除掉。

### 公司（Companies）

公司可以建立自己的页面，员工可以标明过去或当前的雇佣关系。每家公司需要保存：

- 公司名称。
- 行业，例如 `Education`、`Technology`、`Finance` 等。
- 公司所在地。

行业同样只是举例，官方没有要求只能选择这三种。

### 用户之间的联系（Connections with People）

数据库需要表示用户之间**相互的、双向的联系**：A 与 B 建立联系后，从双方都应能查到对方。无需实现 A 单方面关注 B 的关系。

如何存储双向关系由你设计，不要求一定保存一行或两行。

### 用户与学校的关联（Connections with Schools）

用户可以关联一所学校，学校也可以找回与之关联的校友。每段关联需要能表示：

- 开始就读的日期。
- 结束就读的日期，如适用，例如毕业日期。
- 已取得或正在攻读的学位类型，例如 `BA`、`MA`、`PhD` 等。

原文的 alumni 指曾在该校就读的人；关联不仅涉及学校名称，还带有该用户的就读日期与学位信息。结束日期并非始终已知。

### 用户与公司的关联（Connections with Companies）

用户可以关联一家公司，公司也可以找回过去和当前的员工。每段关联需要能表示：

- 开始工作的日期。
- 结束工作的日期，如适用。
- 在此期间的职位名称（title）。

## 示例数据（Sample Data）

**官方要求：设计应能表示以下全部信息。**

1. 用户 `Alan Garber`：名 `Alan`，姓 `Garber`，用户名 `alan`，密码 `password`。
2. 用户 `Reid Hoffman`：名 `Reid`，姓 `Hoffman`，用户名 `reid`，密码 `password`。
3. 学校 `Harvard University`：类型为大学，位于 `Cambridge, Massachusetts`，创办于 `1636` 年。
4. 公司 `LinkedIn`：从事科技行业，总部位于 `Sunnyvale, California`。
5. `Alan Garber` 在 `Harvard University` 的本科教育经历：攻读 `BA`，从 `1973-09-01` 至 `1976-06-01`。
6. `Reid Hoffman` 在 `LinkedIn` 的工作经历：职位为 `CEO and Chairman`，从 `2003-01-01` 至 `2007-02-01`。

**本地澄清**：日期按原文年月日转换为 `YYYY-MM-DD`。上述两段经历的起止日期均需原样保存；没有要求计算持续天数，也没有日期区间筛选，因此不额外解释成排除某个端点。

原文没有为示例学校类型和公司行业加引号指定拼写。**AI 拟题的本地口径**分别选用 `University` 与 `Technology`，便于测试；这不把类型或行业变成只能取这些值的枚举。

## 开放设计的具体验收（AI 拟题）

以下指定测试情境和输出，不规定表结构或查询写法。先只写入全部官方样例，完成 C1～C5；再按顺序累加 AI 数据。英文输出名是本地报告别名，可在查询时设置，不要求成为 schema 列名。

### C1：用户信息可完整找回〔L1〕

依次输出两位用户的 `first_name`、`last_name`、`username`、`password`，按 `username` 升序；预期 **2 行、4 列**。只使用原题的测试密码，不使用真实账号资料。

### C2：学校信息可完整找回〔L1〕

找回 `Harvard University`，依次输出 `school`、`type`、`location`、`founded_year`；预期 **1 行、4 列**，类型按上述 AI 本地口径使用 `University`。

### C3：公司信息可完整找回〔L1〕

找回 `LinkedIn`，依次输出 `company`、`industry`、`location`；预期 **1 行、3 列**，行业使用 `Technology`。

### C4：教育经历属于正确的用户和学校〔L1〕

找回 `alan` 的教育经历，依次输出 `username`、`school`、`start_date`、`end_date`、`degree`；预期 **1 行、5 列**。核对学校、起止日期与 `BA`，不能把经历关联到另一位用户。

### C5：工作经历保留职位与日期〔L1〕

找回 `reid` 的工作经历，依次输出 `username`、`company`、`start_date`、`end_date`、`title`；预期 **1 行、5 列**。职位必须保留 `CEO and Chairman` 完整原文，不拆成另一段没有依据的经历。

### C6：从第一位用户查到联系人〔L2〕

**AI 增加** `alan` 与 `reid` 的一段双向联系，仅建立一次逻辑关系。找回 `alan` 的联系人用户名，输出一列 `connected_username`，按用户名升序；预期 **1 行、1 列**。

### C7：从另一端也能查到同一段联系〔L2〕

使用 C6 的同一段关系，找回 `reid` 的联系人，输出 `connected_username`，按用户名升序；预期 **1 行、1 列**。不能要求调用方再额外建立一次联系才能从另一端查到。

本地情境只涉及两位不同用户间的一段联系；自我联系、重复建联及解除联系不在本次验收范围内。

### C8：尚未结束的教育经历〔L3〕

**AI 增加** `reid` 在 `Harvard University` 自 `2024-09-01` 开始攻读 `MA` 的测试经历，尚无结束日期。这是虚构测试数据，不是对人物真实经历的陈述。

本地测试将“无结束日期”解释为仍在就读。找回该校这种状态的经历，依次输出 `username`、`start_date`、`degree`，按 `username`、`start_date` 升序；预期 **1 行、3 列**。同时确认 C4 的原有经历未被覆盖。

### C9：尚未结束的工作经历〔L3〕

**AI 增加** `alan` 在 `LinkedIn` 自 `2024-01-01` 开始担任 `Advisor`、尚无结束日期的虚构测试经历。

本地测试将“无结束日期”解释为仍在任职，而不是按做题当天日期计算。找回 `LinkedIn` 这种状态的经历，依次输出 `username`、`title`、`start_date`，按 `username`、`start_date` 升序；预期 **1 行、3 列**。C5 的历史任职信息仍须保留。

### C10：同一个人再次到同一家公司任职〔L3〕

**AI 增加** `reid` 在 `LinkedIn` 自 `2008-01-01` 至 `2009-01-01` 担任 `Advisor` 的另一段虚构经历。

找回 `reid` 在该公司的全部工作经历，依次输出 `company`、`title`、`start_date`、`end_date`，按 `start_date` 升序；预期 **2 行、4 列**。不能以新经历覆盖原来的 `CEO and Chairman` 经历。是否允许任期重叠、如何拆分连续升职，不在本次验收范围内。

### C11～C12：完整性检查〔L2〕

- C11：`PRAGMA foreign_key_check;` 预期 **0 行、4 列**。
- C12：`PRAGMA integrity_check;` 预期 **1 行、1 列**，值为 `ok`。

以上 **12 项**已在 `/tmp` 中通过一种独立参考设计验证可实现，行列数为 AI 拟题的本地验证值。参考设计未放入仓库。如何编码尚未结束的日期、如何组织学校与公司信息仍由你决定；不要因为额外约束丢失这些合法情境。

## 使用方式（Usage）

从项目根目录运行：

```sh
cd sql-exercise/cs50-sql/week-2/psets/connect
sqlite3 connect.db
```

在 SQLite 提示符中执行：

```sql
PRAGMA foreign_keys = ON;
```

再执行：

```text
.bail on
.read schema.sql
.tables
.schema
```

官方提示可以用 `DROP TABLE tablename` 删除某张表。修改后在临时空库重建更方便，具体命令见[本周入口](../README.md#使用方式usage)。样例写入及检查查询放在临时文件即可，`schema.sql` 用来提交你的结构设计。

## 自测（How to Test）

官方要求你判断：数据库是否满足平台需求、能否有效表示全部示例，以及是否充分规范化。自动检查无法替你完成这些判断。

可使用本地 `sqlite3` 或可视化客户端检查上述 12 项，特别留意双向联系、可缺省的结束日期，以及同一个人与同一机构的多段经历。没有固定的表数量、物理列名或输出 SQL；本题没有另列可选挑战。

## 来源与致谢（Acknowledgements）

中文根据 [CS50 / Harvard University 官方 Happy to Connect 原题](https://cs50.harvard.edu/sql/psets/2/connect/)整理，并将在线检查、提交流程改为本地练习。

原题引用 [LinkedIn 的介绍](https://about.linkedin.com/)，并链接 [Harvard University 页面](https://www.linkedin.com/school/harvard-university/)与 [LinkedIn 公司页面](https://www.linkedin.com/company/linkedin/)说明机构账号。样例按原题历史情境保留，不据人物或公司后来的变化改写；新增经历均明确标为 AI 测试数据。

题目及中文改编依照[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。来源与页面校验见 [sources.json](../sources.json)。

# Happy to Connect：职业社交平台设计

[官方题目](https://cs50.harvard.edu/sql/psets/2/connect/) · [Week 2 练习入口](../README.md)

## 问题背景

LinkedIn 是职业社交平台，用户可以展示教育和工作经历，并与线下或线上认识的人建立联系。原题引用其平台使命：让世界各地的专业人士相互连接，提高效率并取得成功。

请在 [schema.sql](schema.sql) 中编写一组 SQL 建表语句，设计一个可供 LinkedIn 使用的 SQLite 数据库。

> **文件说明**：本题没有官方 distribution 下载包、现成数据库或 SQL 模板。本目录已建好空白 [schema.sql](schema.sql)，`connect.db` 在自行建库时生成，无需提交 ER 图。

## 设计要求

以下为官方需求：用 `CREATE TABLE` 等语句从零创建 SQLite 数据库，满足平台业务需求并能表示全部示例数据。表数、表名、列名、键和约束均由你设计。

### 用户（Users）

每位用户需保存：

- 名和姓（first name、last name）
- 用户名（username）
- 密码（password）

> **注意**：真实应用的密码必须做哈希处理，但**本题无需实现密码哈希**。样例中的 `password` 仅为原题给定的测试字符串。

### 学校与大学（Schools and Universities）

学校可以拥有官方页面，曾就读的人可以建立关联，学校也能查找校友（alumni）。每所学校需保存：

- 学校名称
- 学校类型，例如 `Elementary School`（小学）、`Middle School`（初中）、`High School`（高中）、`Lower School`（低年级部）、`Upper School`（高年级部）、`College`、`University`
- 学校所在地
- 创办年份

上述类型只是举例（原文带有 `etc.`），不是封闭枚举，不要把其他合理学校类型排除在外。

### 公司（Companies）

公司可以建立官方页面，员工可以标注过去或当前的雇佣关系。每家公司需保存：

- 公司名称
- 行业，例如 `Education`、`Technology`、`Finance` 等（同样只是举例，非封闭枚举）
- 公司所在地

### 用户之间的联系（Connections with People）

数据库需表示用户之间**相互的、双向的联系**：A 与 B 建立联系后，从双方都应能查到对方，无需实现 A 单方面关注 B 的关系。双向关系在表中存一行还是两行，由你自行决定。

### 用户与学校的关联（Connections with Schools）

用户可以关联学校，学校也能查回与之关联的校友（alumni）。每段关联需记录：

- 开始就读日期
- 结束就读日期（如适用，例如毕业日期；并非始终已知）
- 已取得或正在攻读的学位类型，例如 `BA`、`MA`、`PhD` 等

### 用户与公司的关联（Connections with Companies）

用户可以关联公司，公司也能查回过去和当前的员工。每段关联需记录：

- 开始工作日期
- 结束工作日期（如适用）
- 在此期间的职位名称（title）

## 示例数据

以下为官方样例，你的设计必须能够表示全部信息：

1. 用户 `Alan Garber`：名 `Alan`，姓 `Garber`，用户名 `alan`，密码 `password`。
2. 用户 `Reid Hoffman`：名 `Reid`，姓 `Hoffman`，用户名 `reid`，密码 `password`。
3. 学校 `Harvard University`：类型为大学，位于 `Cambridge, Massachusetts`，创办于 `1636` 年。
4. 公司 `LinkedIn`：从事科技行业，总部位于 `Sunnyvale, California`。
5. `Alan Garber` 在 `Harvard University` 的本科教育经历：攻读 `BA`，从 `1973-09-01` 至 `1976-06-01`。
6. `Reid Hoffman` 在 `LinkedIn` 的工作经历：职位为 `CEO and Chairman`，从 `2003-01-01` 至 `2007-02-01`。

> **本地澄清**：日期已按原文年月日转换为 `YYYY-MM-DD`，起止日期原样保存（不涉及天数计算或端点排斥）。原文未用引号限定示例的学校类型和行业拼写，下方本地测试统一使用 `University` 与 `Technology`，但这不代表只能取这两个值。

## 本地验收场景

以下 12 项为本地自测场景，并非官方硬性要求。不限定表结构或查询写法，测试查询也无需写进 `schema.sql`；固定英文列名仅用作查询输出别名。

先仅写入全部官方样例完成 C1～C5，再按顺序累加补充测试数据完成 C6～C12。

### C1：用户信息可完整找回

依次输出两位用户的 `first_name`、`last_name`、`username`、`password`，按 `username` 升序；预期 **2 行、4 列**（只使用原题测试密码）。

### C2：学校信息可完整找回

找回 `Harvard University`，依次输出 `school`、`type`、`location`、`founded_year`；预期 **1 行、4 列**，类型按本地口径使用 `University`。

### C3：公司信息可完整找回

找回 `LinkedIn`，依次输出 `company`、`industry`、`location`；预期 **1 行、3 列**，行业使用 `Technology`。

### C4：教育经历属于正确的用户和学校

找回 `alan` 的教育经历，依次输出 `username`、`school`、`start_date`、`end_date`、`degree`；预期 **1 行、5 列**。核对学校、起止日期与 `BA`，不能关联到另一位用户。

### C5：工作经历保留职位与日期

找回 `reid` 的工作经历，依次输出 `username`、`company`、`start_date`、`end_date`、`title`；预期 **1 行、5 列**。职位必须保留完整的 `CEO and Chairman`，不要拆成两段经历。

### C6：从第一位用户查到联系人

补充 `alan` 与 `reid` 的一段双向联系（仅建立一次逻辑关系）。找回 `alan` 的联系人用户名，输出一列 `connected_username`，按用户名升序；预期 **1 行、1 列**。

### C7：从另一端也能查到同一段联系

基于 C6 的同一段关系，找回 `reid` 的联系人，输出 `connected_username`，按用户名升序；预期 **1 行、1 列**，不能要求额外再建立一次联系。

（本地场景只测两位不同用户间的一段联系；自我联系、重复建联及解除联系不在本次验收范围。）

### C8：尚未结束的教育经历

补充虚构测试经历：`reid` 在 `Harvard University` 自 `2024-09-01` 起攻读 `MA`，尚无结束日期。

本地测试将“无结束日期”视为仍在就读。找回该校处于此状态的经历，依次输出 `username`、`start_date`、`degree`，按 `username`、`start_date` 升序；预期 **1 行、3 列**，并确认 C4 原有经历未被覆盖。

### C9：尚未结束的工作经历

补充虚构测试经历：`alan` 在 `LinkedIn` 自 `2024-01-01` 起担任 `Advisor`，尚无结束日期。

本地测试将“无结束日期”视为仍在任职（不按当天日期推算）。找回 `LinkedIn` 处于此状态的经历，依次输出 `username`、`title`、`start_date`，按 `username`、`start_date` 升序；预期 **1 行、3 列**，并确认 C5 的历史任职信息完整保留。

### C10：同一个人再次到同一家公司任职

补充虚构测试经历：`reid` 在 `LinkedIn` 自 `2008-01-01` 至 `2009-01-01` 担任 `Advisor`。

找回 `reid` 在该公司的全部工作经历，依次输出 `company`、`title`、`start_date`、`end_date`，按 `start_date` 升序；预期 **2 行、4 列**，不能覆盖原有 `CEO and Chairman` 经历。（任期重叠或连续升职拆分不在本次验收范围。）

### C11～C12：完整性检查

- **C11**：执行 `PRAGMA foreign_key_check;`，预期 **0 行、4 列**（无输出）。
- **C12**：执行 `PRAGMA integrity_check;`，预期 **1 行、1 列**，值为 `ok`。

## 使用与自测

从项目根目录运行：

```sh
cd sql-exercise/cs50-sql/week-2/psets/connect
sqlite3 connect.db
```

在 SQLite 提示符中依次开启外键并加载脚本：

```sql
PRAGMA foreign_keys = ON;
```

```text
.bail on
.read schema.sql
.tables
.schema
```

修改设计后，推荐在临时空库重建测试，命令见 [Week 2 练习入口](../README.md#使用方式)；也可使用 `DROP TABLE tablename` 删表。

自测时重点关注双向联系、可缺省的结束日期、同人与同机构的多段经历以及规范化程度，不要因为多余约束误拒上述合法场景。

## 来源与许可

中文整理自 [CS50 / Harvard University 官方 Happy to Connect 原题](https://cs50.harvard.edu/sql/psets/2/connect/)。

原题参考链接：[LinkedIn 介绍](https://about.linkedin.com/)、[Harvard University 页面](https://www.linkedin.com/school/harvard-university/)、[LinkedIn 公司页面](https://www.linkedin.com/company/linkedin/)。样例按原题历史情境保留，补充经历均为虚构测试数据。

题目及中文改编依照[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)；来源校验见 [sources.json](../sources.json)。

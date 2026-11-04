# ATL：机场数据库设计

[官方题目](https://cs50.harvard.edu/sql/psets/2/atl/) · [Week 2 练习入口](../README.md)

## 问题背景（Problem to Solve）

Hartsfield-Jackson International Airport 位于美国 Georgia 州 Atlanta，常以 IATA 三字机场代码 `ATL` 称呼。原题以它自 1998 年以来繁忙的客运业务为背景，并提到 2022 年接待约 9,370 万名旅客；这些是题目背景，不作为当前机场排名的判断。

假设机场聘请你重新设计数据库，用来记录旅客及其航班。在 `atl` 目录的 `schema.sql` 中编写一组 SQL 语句，实现后文需求。

## 练习文件（Distribution Code）

原题明确说明，本周应自己创建目录和文件，**没有提供 distribution 下载包或官方 SQL 模板**。本目录已代为创建空白 [schema.sql](schema.sql)，供你从零作答；还没有 `atl.db`。

官方讲解的文件操作是 `mkdir atl`、`cd atl`、`code schema.sql`，分别用于新建目录、进入目录及用编辑器创建文件。`mkdir` 是终端命令，不是 SQL；它会在当前工作目录下创建目录。本地已有文件，无需重复创建。

## 设计任务（Specification）

**官方要求**：用 `CREATE TABLE` 等语句从零创建 SQLite 数据库，至少满足机场需求，并能表示全部示例数据。实现细节由你决定，没有指定表名、列名、表数或查询别名。

本题没有提供既定 Schema，也没有要求提交 ER 图；关系与约束本身就是你的作答内容。

### 旅客（Passengers）

机场只需要记录旅客的基本信息：

- 名（first name）。
- 姓（last name）。
- 年龄（age）。

官方强调无需额外的个人信息。用于识别记录的技术编号可以自行设计，不需要添加地址、电话等业务字段。

### 值机（Check-Ins）

值机是旅客告知机场“已经到达，准备登机”的过程。机场要记录每次值机：

- 哪位旅客办理了值机。
- 值机发生的准确日期和时间。
- 这次值机对应哪个航班。

不要只保存旅客姓名和航班号的孤立文本；设计应能识别具体旅客与具体一次航班。

### 航空公司（Airlines）

原题列举 `Delta`、`British Airways`、`Air France`、`Korean Air`、`Turkish Airlines` 等航空公司。每家需要记录：

- 航空公司名称。
- 它使用的 concourse：航站楼内的登机区域，机场共有 `A`、`B`、`C`、`D`、`E`、`F`、`T` 七个区域。

**一家航空公司可能使用多个 concourse**，官方示例中的 `Delta` 就属于这种情况。

### 航班（Flights）

机场每天服务的航班可达 1,000 班。每次航班需要记录：

- 航班号，例如 `900`。**航班号可能重复使用**，不能把它理解成天然唯一的航班身份。
- 承运航空公司。官方允许简化为每次航班由一家航空公司运营。
- 出发机场的代码，例如 `ATL` 或 `BOS`。
- 到达机场的代码。
- 预计起飞日期和时间，精确到分钟。
- 预计到达日期和时间，同样精确到分钟。

## 示例数据（Sample Data）

**官方要求：设计必须能表示以下全部信息；原题要求的是“能够表示”，没有提供待导入的数据文件。**

1. 旅客 `Amelia Earhart`，年龄 `39`：名为 `Amelia`，姓为 `Earhart`。
2. 航空公司 `Delta`，使用 `A`、`B`、`C`、`D`、`T` 五个 concourse。
3. `Delta Flight 300`：预计在 `2023-08-03 18:46` 从 `ATL` 起飞，在 `2023-08-03 21:09` 抵达 `BOS`。
4. `Amelia Earhart` 为上述航班办理值机，时间为 `2023-08-03 15:03`。

**本地澄清**：上述时间是原题的 12 小时制时间换算为 24 小时制，日期没有改动。原题没有要求处理时区；本地检查把它们按同一时间口径比较，不另加 UTC 换算。值机时间若保存秒，示例的秒取 `00`；不得因此丢弃日期。

## 开放设计的具体验收（AI 拟题）

官方保留结构设计自由。下面只指定测试情境与找回的信息，不规定表的拆分、命名、主键形式或具体查询写法，也不要求把这些查询写进 `schema.sql`。

先在临时空库中建表，仅写入官方样例，完成 A1～A4。英文列名为本地报告使用的输出别名，不是官方规定的 schema 标识符。

### A1：找回旅客〔L1〕

找回样例旅客，依次输出 `first_name`、`last_name`、`age`，预期 **1 行、3 列**。姓名和年龄都应与原题一致。

### A2：找回航空公司使用的所有区域〔L1〕

找回 `Delta` 使用的全部 concourse，每行一个区域，依次输出 `airline`、`concourse`，按 `concourse` 升序；预期 **5 行、2 列**。不要将五个区域挤成一段不可独立关联的文本后当成一条区域记录。

### A3：找回航班详情〔L1〕

找回官方样例中的具体一次航班，依次输出 `airline`、`flight_number`、`origin`、`destination`、`departure`、`arrival`；预期 **1 行、6 列**。时间显示精确到分钟，航班号作为编号比较，文本或数值表示均可。

### A4：找回值机对应的旅客和航班〔L1〕

仅针对 A3 的具体一次航班，依次输出 `first_name`、`last_name`、`flight_number`、`checked_in_at`；预期 **1 行、4 列**，值机时间显示精确到分钟。

### A5：重复航班号仍能区分航班〔L2〕

在官方样例基础上，**AI 增加**以下两次航班：

- `Delta Flight 300`：`2023-08-04 18:46` 从 `ATL` 起飞，`2023-08-04 21:09` 到达 `BOS`。
- `British Airways Flight 300`：`2023-08-03 19:00` 从 `ATL` 起飞，`2023-08-03 21:30` 到达 `BOS`。该公司使用 `F` 区域。

依次输出全部三个航班的 `airline`、`flight_number`、`departure`，按 `departure` 升序、同时间再按 `airline` 升序；预期 **3 行、3 列**。这同时检查同一公司不同日期、不同公司相同航班号的情形；不额外要求支持完全相同公司、航班号、起飞时间的重复记录。

### A6：同一旅客可为不同航班值机〔L2〕

继续 A5 的数据，**AI 增加** `Amelia Earhart` 在 `2023-08-04 15:03` 为第二天那次 `Delta Flight 300` 的值机记录。

找回她的两次值机，依次输出 `airline`、`departure`、`checked_in_at`，按 `departure` 升序；预期 **2 行、3 列**。每次必须关联正确的日期，不能串到 `British Airways` 或另一天的航班上。是否允许同一旅客对同一次航班重复值机，不在本次判定范围内。

### A7：航空公司之间的区域互不串联〔L2〕

继续已有数据，分别统计两家公司的区域数，依次输出 `airline`、`concourse_count`，按 `airline` 升序；预期 **2 行、2 列**。新增 `British Airways` 不应改变 `Delta` 原有的区域集合。

### A8：同名旅客不必是同一人〔L3〕

**AI 增加**另一位名为 `Amelia Earhart`、年龄 `30` 的旅客，不为她添加值机。找回同名两人的 `first_name`、`last_name`、`age`，按 `age` 升序；预期 **2 行、3 列**。再确认 A6 仍只返回原来那位旅客的两次值机。

### A9～A10：完整性检查〔L2〕

- A9：`PRAGMA foreign_key_check;` 预期无结果，即 **0 行、4 列**。
- A10：`PRAGMA integrity_check;` 预期 **1 行、1 列**，值为 `ok`。

以上 **10 项**在 `/tmp` 中用一种独立参考设计完成了可实现性验证，预期行列数是 AI 拟题的本地验证值。参考设计不在仓库中，也不表示只有一种正确设计；本地验收未添加其他业务字段或固定 SQL 类型。

## 使用方式（Usage）

从项目根目录运行：

```sh
cd sql-exercise/cs50-sql/week-2/psets/atl
sqlite3 atl.db
```

在 SQLite 提示符中先执行：

```sql
PRAGMA foreign_keys = ON;
```

再执行点命令：

```text
.bail on
.read schema.sql
.tables
.schema
```

原题提示 `DROP TABLE tablename` 可以删除表。重新检查改过的设计时，优先在临时空库重建，避免破坏已有数据；完整操作见[本周入口](../README.md#使用方式usage)。

## 自测（How to Test）

官方强调：自动检查不能替你判断设计是否满足机场需求、是否有效表示样例，以及是否充分规范化。可使用本地 `sqlite3` 或可视化客户端执行上述 10 项检查，比较完整数据与关系，不只核对行列数。

本地不设必须使用的额外列名、年龄上限、机场代码清单或时区模型。可用合理约束保护数据，但不要因额外假设拒绝官方及 AI 指定情境。本题没有另列可选挑战。

## 来源与致谢（Acknowledgements）

中文根据 [CS50 / Harvard University 官方 ATL 原题](https://cs50.harvard.edu/sql/psets/2/atl/)整理；在线检查与提交流程按项目约定改为本地练习。原文的机场航拍图署名 Craig Butz，图片未在此复制。

题目链接至 [IATA airport code](https://en.wikipedia.org/wiki/IATA_airport_code) 解释机场代码，以及机场条目的 [Airlines and destinations](https://en.wikipedia.org/wiki/Hartsfield%E2%80%93Jackson_Atlanta_International_Airport#Airlines_and_destinations)、[Terminals](https://en.wikipedia.org/wiki/Hartsfield%E2%80%93Jackson_Atlanta_International_Airport#Terminals) 作为背景参考。本地样例以原题给定信息为准，不要求按当前机场资料更新。

题目及中文改编依照[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。页面校验与来源见 [sources.json](../sources.json)。

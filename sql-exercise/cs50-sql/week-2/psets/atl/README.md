# ATL：机场数据库设计

[官方题目](https://cs50.harvard.edu/sql/psets/2/atl/) · [Week 2 练习入口](../README.md)

## 问题背景

Hartsfield-Jackson International Airport 位于美国 Georgia 州 Atlanta，IATA 三字机场代码为 `ATL`。该机场自 1998 年以来一直客运繁忙，2022 年接待旅客约 9,370 万人次。

假设机场聘请你重新设计一套数据库，用于记录旅客和航班信息。请在 [schema.sql](schema.sql) 中编写一组 SQL 建表语句，实现以下全部需求。

> **文件说明**：本题没有官方 distribution 下载包、现成数据库或 SQL 模板（原题演示的 `mkdir atl`、`cd atl`、`code schema.sql` 为终端建文件操作）。本目录已建好空白 [schema.sql](schema.sql)，`atl.db` 会在你建库时生成，无需提交 ER 图。

## 设计要求

以下为官方需求：用 `CREATE TABLE` 等语句从零创建 SQLite 数据库，至少满足机场的业务要求并能表示全部示例数据。表数、表名、列名、键、类型和约束均由你设计。

### 旅客（Passengers）

机场只需记录旅客的基本信息：

- 名（first name）
- 姓（last name）
- 年龄（age）

官方明确无需额外的个人信息（如地址、电话等业务字段）；用于标识记录的技术编号可自行设计。

### 值机（Check-Ins）

值机是旅客通知机场“已到达并准备登机”的过程。每次值机需记录：

- 办理值机的旅客
- 值机发生的准确日期和时间
- 此次值机对应的航班

设计应能关联到具体旅客与具体一次航班，不能只存孤立的姓名或航班号文本。

### 航空公司（Airlines）

原题列举了 `Delta`、`British Airways`、`Air France`、`Korean Air`、`Turkish Airlines` 等航空公司。每家航空公司需记录：

- 航空公司名称
- 使用的 concourse（航站楼登机区域），机场共有 `A`、`B`、`C`、`D`、`E`、`F`、`T` 七个区域

**一家航空公司可能使用多个 concourse**，例如官方示例中的 `Delta`。

### 航班（Flights）

机场每天服务的航班可达 1,000 班。每次航班需记录：

- 航班号，例如 `900`（**航班号会重复使用**，不能当作唯一航班标识）
- 承运航空公司（官方允许简化为每次航班由一家航空公司运营）
- 出发机场代码，例如 `ATL` 或 `BOS`
- 到达机场代码
- 预计起飞日期和时间（精确到分钟）
- 预计到达日期和时间（精确到分钟）

## 示例数据

以下为官方样例，你的设计必须能够表示全部信息（原题不提供现成数据文件）：

1. 旅客 `Amelia Earhart`：名 `Amelia`，姓 `Earhart`，年龄 `39`。
2. 航空公司 `Delta`：使用 `A`、`B`、`C`、`D`、`T` 五个 concourse。
3. 航班 `Delta Flight 300`：预计 `2023-08-03 18:46` 从 `ATL` 起飞，`2023-08-03 21:09` 抵达 `BOS`。
4. 值机记录：`Amelia Earhart` 于 `2023-08-03 15:03` 为上述航班办理值机。

> **本地澄清**：上述时间已由原题的 12 小时制换算为 24 小时制（日期不变）。原题不要求处理时区，本地测试按同一时间口径比较，不做 UTC 换算；若值机时间保留秒，示例取 `00`，不得丢弃日期。

## 本地验收场景

以下 10 项为本地自测场景，并非官方硬性格式要求。测试不限定表结构、主键形式或查询写法，测试查询也无需写入 `schema.sql`；固定英文列名仅用作查询输出别名。

先在临时空库建表并**仅写入官方样例**完成 A1～A4，再按顺序累加补充测试数据完成 A5～A10。

### A1：找回旅客

找回样例旅客，依次输出 `first_name`、`last_name`、`age`，预期 **1 行、3 列**，姓名与年龄与原题一致。

### A2：找回航空公司使用的所有区域

找回 `Delta` 使用的全部 concourse，每行一个区域，依次输出 `airline`、`concourse`，按 `concourse` 升序；预期 **5 行、2 列**。不要将五个区域拼成一段不可独立关联的文本。

### A3：找回航班详情

找回官方样例中的具体一次航班，依次输出 `airline`、`flight_number`、`origin`、`destination`、`departure`、`arrival`；预期 **1 行、6 列**。时间精确到分钟，航班号用文本或数值均可。

### A4：找回值机对应的旅客和航班

仅针对 A3 的航班，依次输出 `first_name`、`last_name`、`flight_number`、`checked_in_at`；预期 **1 行、4 列**，值机时间精确到分钟。

### A5：重复航班号仍能区分航班

在官方样例基础上，补充两次测试航班：

- `Delta Flight 300`：`2023-08-04 18:46` 从 `ATL` 起飞，`2023-08-04 21:09` 到达 `BOS`。
- `British Airways Flight 300`：`2023-08-03 19:00` 从 `ATL` 起飞，`2023-08-03 21:30` 到达 `BOS`（该公司使用 `F` 区域）。

输出全部三个航班的 `airline`、`flight_number`、`departure`，按 `departure` 升序、同时间再按 `airline` 升序；预期 **3 行、3 列**。本项同时覆盖“同航司不同日期”和“不同航司同航班号”，不要求支持三者完全相同的重复记录。

### A6：同一旅客可为不同航班值机

承接 A5 数据，补充 `Amelia Earhart` 在 `2023-08-04 15:03` 为第二天 `Delta Flight 300` 办理值机的记录。

找回她的两次值机，依次输出 `airline`、`departure`、`checked_in_at`，按 `departure` 升序；预期 **2 行、3 列**。每次必须关联正确日期，不能串到 `British Airways` 或另一天航班；同一旅客对同一次航班是否允许重复值机不在判定范围内。

### A7：航空公司之间的区域互不串联

承接已有数据，统计两家公司的区域数，依次输出 `airline`、`concourse_count`，按 `airline` 升序；预期 **2 行、2 列**。新增 `British Airways` 不应影响 `Delta` 原有的区域集合。

### A8：同名旅客不必是同一人

补充另一位名为 `Amelia Earhart`、年龄 `30` 的旅客（无值机记录）。

找回同名两人的 `first_name`、`last_name`、`age`，按 `age` 升序；预期 **2 行、3 列**；同时确认 A6 仍只返回原旅客的两次值机。

### A9～A10：完整性检查

- **A9**：执行 `PRAGMA foreign_key_check;`，预期 **0 行、4 列**（无输出）。
- **A10**：执行 `PRAGMA integrity_check;`，预期 **1 行、1 列**，值为 `ok`。

## 使用与自测

从项目根目录运行：

```sh
cd sql-exercise/cs50-sql/week-2/psets/atl
sqlite3 atl.db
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

修改设计后，建议直接在内存空库重建测试，详见 [Week 2 练习入口](../README.md#使用方式)；也可使用 `DROP TABLE tablename` 删除旧表。

自测时不仅要核对行列数，还要检查完整数据、关联关系和规范化程度。本地不强制额外列名、年龄上限、机场代码白名单或时区模型；可用合理约束保护数据，但不要因多余假设拒绝上述合法场景。

## 来源与许可

中文整理自 [CS50 / Harvard University 官方 ATL 原题](https://cs50.harvard.edu/sql/psets/2/atl/)；原题航拍图署名 Craig Butz（未复制到本地）。

原题背景参考：[IATA airport code](https://en.wikipedia.org/wiki/IATA_airport_code)、[Airlines and destinations](https://en.wikipedia.org/wiki/Hartsfield%E2%80%93Jackson_Atlanta_International_Airport#Airlines_and_destinations)、[Terminals](https://en.wikipedia.org/wiki/Hartsfield%E2%80%93Jackson_Atlanta_International_Airport#Terminals)（测试数据以原题样例为准）。

题目及中文改编依照[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)；来源校验见 [sources.json](../sources.json)。

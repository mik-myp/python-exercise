# Bed and Breakfast

## 问题背景（Problem to Solve）

Bed and Breakfast（简称 BnB）是提供付费短期住宿的住处。AirBnB 让房东出租整套住宅、私人房间、小屋甚至树屋。你是波士顿市的数据分析员，要用 `bnb.db` 的房源、评价与可预订日期构造视图，观察短租平台对本地旅游的影响。

## 练习文件（Distribution Code）

[官方题页](https://cs50.harvard.edu/sql/psets/4/bnb/)实际给出 [bnb.zip](https://cdn.cs50.net/sql/2024/x/psets/4/bnb.zip)。本目录保留 90,005,504 字节的真实数据库和五个原样空白 SQL starter，见 [sources.json](sources.json)。题页住宿图片是装饰，未复制入库；Demo 的本地替代用法见下方。

## 数据库结构（Schema）

一套房源可以有多条评价、多条按日期记录的可订状态。连接时辨认 `listing_id`，不要把评价编号或可订记录编号当成房源编号；房东姓名不是唯一身份。

### `listings`

每行一套房源，3,973 行。

| 字段 | 含义 |
|---|---|
| `id` | 房源编号，主键 |
| `property_type` | 房源类型，英文值例如 `Entire rental unit`、`Private room in rental unit` |
| `host_name` | 房东在 AirBnB 的用户名 |
| `accommodates` | 最多入住人数 |
| `bedrooms` | 卧室数 |
| `description` | 多行房源描述，直接打印会造成终端显示混乱 |

### `reviews`

每行一条房源评价，174,512 行。

| 字段 | 含义 |
|---|---|
| `id` | 评价编号，主键 |
| `listing_id` | 被评价的房源编号 |
| `date` | 评价日期 |
| `reviewer_name` | 评价者用户名 |
| `comments` | 评价正文 |

### `availabilities`

每行是一套房源在某日期的可订状态，766,906 行。

| 字段 | 含义 |
|---|---|
| `id` | 可订状态记录编号，主键，不是房源编号 |
| `listing_id` | 对应房源编号 |
| `date` | 该条状态对应日期 |
| `available` | 是否可订，数据实际使用文本 `'TRUE'`、`'FALSE'` |
| `price` | 该日期住宿价格 |

**本地核实**：虽然 `available` 声明为 `INTEGER`，分发库里保存的是上述英文文本，不能据字段声明就假定数据为数字 `1`、`0`。本库日期覆盖 2023-06-21 至 2023-12-31；没有记录的更早日期不能当作已确认不可订。两点是数据库口径澄清，非追加筛选条件。

## 作答要求（Specification）

五个文件各写一条 `CREATE VIEW`。**每个视图只依赖原始表，不依赖前面创建的视图。** 未特别要求排序时不额外强制顺序；输出列及顺序按每题列出。

### No Descriptions

在 [no_descriptions.sql](no_descriptions.sql) 创建 `no_descriptions`。保留全部房源，去掉多行 `description`，其余原列顺序为 `id`、`property_type`、`host_name`、`accommodates`、`bedrooms`。不去重房东或房源类型。

### One-Bedrooms

在 [one_bedrooms.sql](one_bedrooms.sql) 创建 `one_bedrooms`。仅包含卧室数**恰好为 1**的房源，每行一套房源。输出顺序：`id`、`property_type`、`host_name`、`accommodates`。不要把至少一间卧室或最多住一人当作条件。

### Available

在 [available.sql](available.sql) 创建 `available`。包含所有房源中仍可预订的全部日期，每行代表“一个房源与一个日期”，同一房源可出现多行。输出顺序：`id`（来自 `listings`）、`property_type`、`host_name`、`date`（来自 `availabilities`）。不要求价格，也不限定月份。

### Frequently Reviewed

在 [frequently_reviewed.sql](frequently_reviewed.sql) 创建 `frequently_reviewed`。找评价次数最多的 **100 套房源**，每行一套。输出顺序：`id`（房源编号）、`property_type`、`host_name`、`reviews`（该房源收到的评价条数）。

按 `reviews` 降序；相同时按 `property_type` 字母升序，再按 `host_name` 字母升序。官方未规定这三项仍相同的次级顺序，不以房东名分组，也不能把多张明细表先全部连接造成重复计数。

### June Vacancies

在 [june_vacancies.sql](june_vacancies.sql) 创建 `june_vacancies`。统计每套房源在 **2023-06-01 至 2023-06-30，两端计入**的可预订天数。输出顺序：`id`（房源编号）、`property_type`、`host_name`、`days_vacant`（范围内标为 available 的天数）。

**原文与本地口径**：Specification 写了 “all listings”，但官方自测要求该视图得到 1,895 套六月有空档的房源；全部房源是 3,973 套。这两处对零空档房源是否出现存在歧义。本地沿用官方自测的口径：输出六月至少一天标为可订的房源；无可订记录的房源不出现，不补零。后续若按合理的“全部房源含零”理解作答，先讨论口径再检查，不能把文本矛盾直接判成 SQL 错误。

## 使用方式（Usage）

在本目录使用原库副本：

```sh
cp bnb.db bnb-work.db
sqlite3 bnb-work.db
```

```text
PRAGMA foreign_keys = ON;
.read no_descriptions.sql
.schema no_descriptions
.headers on
.mode column
SELECT * FROM "no_descriptions" LIMIT 5;
```

重建某个视图前先删除原定义，例如 `DROP VIEW "no_descriptions";`。独立性测试在全新副本中只读取对应文件；不要让其他题的视图成为隐含前提。

## 自测（How to Test）

以下为**官方公开的自测线索**，不是新增任务或预填 SQL：

- `no_descriptions` 应有 3,973 套房源。
- `one_bedrooms` 应有 1,228 套，其中可容纳至少 4 人的有 222 套。
- `available` 中 `date` 为 `'2023-12-31'` 的房源有 2,251 套，其中船类房源有 7 套（官方说 any type of boat，不凭中文捏造一个精确类型字符串）。
- `frequently_reviewed` 最高评价数是 860，房东为 `Tiffany`。
- 按上文口径，`june_vacancies` 有 1,895 套六月存在空档的房源；这不是天数总和。

官方在线检查使用较小样本，因此行数不一定与分发库相同；本地用固定官方分发库自测，不要求 check50 或 submit50。还需核对列名、完整分组和排序，行数正确不能代替语义检查。

## 来源与致谢（Acknowledgements）

数据来自 [Inside Airbnb](https://insideairbnb.com/)。题目归 CS50 / Harvard University；本文件为中文整理，并明确标出数据库与歧义口径核对；[课程许可](https://cs50.harvard.edu/sql/license/)，[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。
